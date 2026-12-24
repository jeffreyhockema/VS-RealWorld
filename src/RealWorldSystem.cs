using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Text;
using Newtonsoft.Json;
using RealWorld.ClimateRules;
using RealWorld.Data;
using RealWorld.Terrain;
using RealWorld.Worldgen;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;

namespace RealWorld
{
    /// <summary>
    /// Real World's core: decides whether this world is a Real World world (its play style), fixes its settings and size
    /// when it is made, puts the real terrain in place of vanilla's, and sets the sea level, climate, latitude and spawn.
    /// Other worlds are left alone.
    /// </summary>
    public class RealWorldSystem : ModSystem
    {
        public const string ParamsKey = "realworld-params", NotesKey = "realworld-notes", GeneratedKey = "realworld-generated";
        /// <summary>The world's data pins (region id → the release it reads, <see cref="DataRegions.Pin"/>), JSON.</summary>
        public const string PinsKey = "realworld-datapins";
        /// <summary>This world's data pins (empty before they are known; the server side only).</summary>
        Dictionary<string, DataRegions.Pin> dataPins = new Dictionary<string, DataRegions.Pin>();

        ICoreServerAPI sapi;
        ICoreClientAPI capi;
        CellStore cells;
        DataRegions regions;
        bool regionsDisposed;
        readonly object regionsGate = new object();
        /// <summary>The data folders of this game and which owns a place (docs/FORMAT.md "Regions"); found when first needed, after the data download.
        /// Null once the system is disposed (nothing is found, or kept open, after that).</summary>
        public DataRegions Regions
        {
            get
            {
                var r = regions;
                if (r != null) return r;
                lock (regionsGate)
                {
                    if (regionsDisposed) return null;
                    return regions ??= DataRegions.Discover(CellsDirectory, s => Mod.Logger.Notification(s), dataPins, Release?.Urls);
                }
            }
        }
        public WorldParams Params { get; private set; }
        public TerrainModel Model { get; private set; }
        public TerrainPass Terrain { get; private set; }
        public SlabPass Slabs { get; private set; }
        public UnderstoryPass Understory { get; private set; }
        public RoadPass RoadPass { get; private set; }
        public RuinsPass Ruins { get; private set; }
        public RuinLoot RuinLoot { get; private set; }
        public BuildingLines Buildings { get; private set; }
        /// <summary>The real climate (.rwk; null without any), which RealClimate gives the game.</summary>
        public ClimateMap Climate { get; private set; }
        /// <summary>The streams, roads and footprints read so far, within the memory budget (ModConfig/realworld.json FeatureCacheMb).</summary>
        public FeatureCache Features { get; private set; }
        /// <summary>The vegetation class of every place (null when the bake has none).</summary>
        public VegetationMap Vegetation { get; private set; }
        /// <summary>The fire mosaic (<c>.rwf</c>: stand age and burns), or null where the data has none.</summary>
        public VegetationMap Fire { get; private set; }
        /// <summary>The coast's sand and bare rock (<c>.rws</c>), or null where the data has none.</summary>
        public VegetationMap Surface { get; private set; }
        /// <summary>Basins below sea level that the sea does not reach (<c>.rwn</c>, docs/FORMAT.md "Basins"), or null where the data has none.</summary>
        public VegetationMap Basins { get; private set; }
        public SurfacePass SurfacePass { get; private set; }
        /// <summary>The soil survey's texture and fertility (null when the bake has none) and the pass that lays it.</summary>
        public VegetationMap Soil { get; private set; }
        public SoilPass SoilPass { get; private set; }
        /// <summary>The real rock (docs/FORMAT.md "Geology"), or null where the data has none.</summary>
        public VegetationMap Geology { get; private set; }
        public RockPass RockPass { get; private set; }
        /// <summary>
        /// Whether this server's world is a Real World world (set in StartPre, before any mod's StartServerSide). Content mods
        /// (Real World Asset Pack) ask it, through <c>api.ModLoader.GetModSystem&lt;RealWorldSystem&gt;()</c>, before changing
        /// anything: vanilla worlds must stay vanilla. On a client, the world configuration's realworldActive says the same.
        /// </summary>
        public bool Active { get; private set; }
        /// <summary>How this world's spawn was picked (null for a world whose spawn was set before this session).</summary>
        public Spawn.Pick SpawnPick { get; private set; }
        /// <summary>The data release (ModConfig/realworld.json) and what its download at this start did.</summary>
        public DataRelease Release { get; private set; }
        /// <summary>The data cells under this world's map (DataRelease.NeededCells).</summary>
        public System.Collections.Generic.List<string> NeededCells { get; private set; }
        bool newWorld;
        /// <summary>Settings of a new world that were unreadable or out of range and were fixed up (WorldParams.FromConfig), for the players.</summary>
        string optionsProblem;
        /// <summary>The new world was sized and started with no map data at all (see CreateParams).</summary>
        bool noDataAtCreation;
        /// <summary>Everything the first start clamped or replaced in the new world's settings (kept in the save, see <see cref="Notes"/>).</summary>
        readonly System.Collections.Generic.List<string> clampNotes = new System.Collections.Generic.List<string>();
        /// <summary>The settings the mod clamped or replaced when this world was made (one per line), or null.</summary>
        public string Notes
        {
            get
            {
                var b = sapi?.WorldManager.SaveGame.GetData(NotesKey);
                return b == null || b.Length == 0 ? null : Encoding.UTF8.GetString(b);
            }
        }
        readonly System.Collections.Generic.HashSet<string> told = new System.Collections.Generic.HashSet<string>();

        // after vanilla's world generators have registered (GenTerra 0, GenMaps) so their handlers can be replaced or followed
        public override double ExecuteOrder() => 0.7;

        public static string CellsDirectory => Path.Combine(GamePaths.DataPath, "ModData", "realworld", "cells");

        public override void Start(ICoreAPI api)
        {
            RealWorld.Blocks.TerrainSlabs.RegisterClasses(api);
        }

        public override void AssetsFinalize(ICoreAPI api)
        {
            RealWorld.Blocks.TerrainSlabs.Setup(api);
            // the patches for things standing on slabs (box queries of every block, tree growth, the chunk mesher) only in
            // Real World worlds: vanilla worlds stay as vanilla made them. The server knows from its save (StartPre, which
            // runs before this); the client from the world configuration the server sends at login, before it finalizes
            // its assets. Dispose takes them off again, so the next world (single player shares the statics) decides anew.
            bool realWorld = api.Side == EnumAppSide.Server ? Active : api.World.Config?.GetBool(WorldParams.ActiveKey, false) == true;
            if (realWorld) RealWorld.Blocks.TerrainSlabs.Patch(api, Mod.Logger);
            else Mod.Logger.Notification("Real World: not a Real World world; no slab patches ({0}).", api.Side);
        }

        public override void StartPre(ICoreAPI api)
        {
            if (api is not ICoreServerAPI sapi) return;
            try { StartWorld(sapi); }
            catch (Exception e) { Refuse(sapi, e); }
            finally
            {
                // last, because a new world's typed location is read first; also when the world could not start as ours
                int n = WorldParams.MakeJsonSafe(sapi.WorldManager.SaveGame?.WorldConfiguration);
                if (n > 0) Mod.Logger.Notification("Real World: {0} world setting(s) rewritten without characters that crash the Edit world screen.", n);
            }
        }

        /// <summary>
        /// Stops the start of a Real World world that cannot be made as one. Going on would fill it with vanilla chunks, saved for
        /// good in a world meant to be real. The game's own way out of a start (GameExitState) is used, as a hard exit: nothing is
        /// saved, so an old world stays as it was and a new one is made at the next start (KeepForm). In single player the loading screen
        /// shows the error. The player pressing Cancel on that screen ends up here too, with nothing to report.
        /// </summary>
        void Refuse(ICoreServerAPI sapi, Exception e)
        {
            Active = false;
            if (sapi.Server.IsShuttingDown) Mod.Logger.Notification("Real World: the start was cancelled.");
            else
            {
                Mod.Logger.Error("Real World: THIS WORLD WAS NOT STARTED: {0} Nothing was generated; its chunks are as they were. The log has the details.", Sentence(e.Message));
                Mod.Logger.Error(e);
            }
            ((Vintagestory.Server.ServerMain)sapi.World).exitState.Mode = EnumExitMode.HardExit;
        }

        /// <summary>
        /// Writes a new world's save with the options its form gave it, before a download that may take an hour. The game has written
        /// the save without them by now and would write them only at the end of the start: a start cut off in between left a world
        /// that had lost its place and size.
        /// </summary>
        void KeepForm(ICoreServerAPI sapi)
        {
            try
            {
                var server = (Vintagestory.Server.ServerMain)sapi.World;
                var db = (Vintagestory.Common.GameDatabase)HarmonyLib.Traverse.Create(server).Field("chunkThread").Field("gameDatabase").GetValue();
                db.StoreSaveGame((SaveGame)sapi.WorldManager.SaveGame);
            }
            catch (Exception e) { Mod.Logger.Warning("Real World: this world's options could not be saved before the start ({0}); if it is cut off, make the world again.", e.Message); }
        }

        static string Sentence(string s) => string.IsNullOrWhiteSpace(s) ? "an unknown error." : s.TrimEnd().EndsWith('.') ? s.TrimEnd() : s.TrimEnd() + ".";

        void StartWorld(ICoreServerAPI sapi)
        {
            var save = sapi.WorldManager.SaveGame;
            bool isRealWorld = save.PlayStyle == WorldParams.PlayStyleCode
                || save.WorldConfiguration?.GetBool(WorldParams.ActiveKey, false) == true;
            byte[] stored = save.GetData(ParamsKey);
            if (stored != null)
            {
                try { Params = WorldParams.FromSave(Encoding.UTF8.GetString(stored)); }
                catch (Exception e) { throw new InvalidDataException($"its saved Real World settings could not be read ({e.Message}); restore a backup of the world.", e); }
                if (Params.MapSizeX <= 0 || Params.MapSizeY <= 0 || Params.MapSizeZ <= 0)
                    throw new InvalidDataException("its saved Real World settings are incomplete; restore a backup of the world.");
                if (Params.Format > new WorldParams().Format)
                    Mod.Logger.Warning("Real World: this world was made by a newer version of Real World (settings format {0}); update the mod, or it may not generate as it did.", Params.Format);
                if (Params.Ruins && Params.RuinKeys < 1)
                    Mod.Logger.Warning("Real World: this world was made before ruins were keyed by their buildings' stable ids (settings format {0}); ruins in chunks not generated yet use the stable key, so they may differ from the ones already generated.", Params.Format);
                Mod.Logger.Notification("Real World: saved settings: centre {0:0.######}, {1:0.######}, radius {2:0.##} km (kept; the form is not read again).", Params.CenterLat, Params.CenterLon, Params.RadiusKm);
                // the releases this world reads: saved, or (a world made before data pins) the ones installed now, where older
                // versions of the mod put them, so a new release of a state never lands under its old chunks
                if (!LoadPins(save)) PinData(sapi, save, preferOldest: true);
                EnsureData(sapi, Params.CenterLat, Params.CenterLon, Params.MapSizeX);
                PinData(sapi, save, preferOldest: false);
                if (Params.Pending) TryResolvePending(sapi, save);
            }
            else if (isRealWorld)
            {
                if (!save.IsNew && save.GetData("BlockIDs") == null)
                {
                    // the game writes its block ids into a save the first time a start gets past its mods: without them that never
                    // happened (the download was cancelled, the game closed during it), so there is no chunk and the world is still to be made
                    if (save.WorldConfiguration == null || save.WorldConfiguration.Count == 0)
                        throw new InvalidDataException("its first start was cut off before its options were saved; delete it and make it again.");
                    ((SaveGame)save).IsNewWorld = true;
                    Mod.Logger.Notification("Real World: this world's first start was not finished; it is made now, with the options it was given.");
                }
                if (!save.IsNew)
                {
                    Mod.Logger.Warning("Real World: this world has the Real World play style but no Real World settings saved; it generates as vanilla.");
                    save.WorldConfiguration?.SetBool(WorldParams.ActiveKey, false);   // and its players' games draw it as one
                    return;
                }
                newWorld = true;
                KeepForm(sapi);
                var p0 = WorldParams.FromConfig(save.WorldConfiguration, out string problem, out var request);
                if (problem != null) { Mod.Logger.Warning("Real World: " + problem); optionsProblem = problem; clampNotes.Add(problem); }
                PrepareRelease(sapi);
                ResolveStart(p0, request);
                // the data first: the new world's height comes from it
                EnsureData(sapi, p0.CenterLat, p0.CenterLon, WorldParams.MapSizeFor(p0.RadiusKm));
                PinData(sapi, save, preferOldest: false);
                Params = CreateParams(sapi, p0);
                if (Params == null) return;
                save.StoreData(ParamsKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(Params)));
                // what was clamped or replaced at creation, for /rw info (the form is not read again)
                if (clampNotes.Count > 0) save.StoreData(NotesKey, Encoding.UTF8.GetBytes(string.Join("\n", clampNotes)));
            }
            else return;

            ApplyMapSize(sapi, Params);
            Active = true;
            // the climate and tree-picker patches only in Real World worlds: vanilla worlds stay as vanilla made them
            ClimatePatches.Patch(sapi.Logger);
            HeightReaders.Patch(sapi.Logger);
            SnowHeights.Patch(sapi);
            TreeRoster.Patch(sapi);
            serverPatched = true;
            // clients tell a Real World world (and its latitude) from the world configuration they are sent: make it say
            // what the save says, also for a world whose configuration lacks the flag or whose centre was edited since
            var wc = save.WorldConfiguration;
            if (wc != null)
            {
                wc.SetBool(WorldParams.ActiveKey, true);
                wc.SetString(WorldParams.CenterKey, FormattableString.Invariant($"{Params.CenterLat:0.##########}, {Params.CenterLon:0.##########}"));
                if (newWorld)
                {
                    // what the first start resolved, in the world's own configuration too: later starts read the saved settings
                    // (ParamsKey) and never work any of this out again; these keep the form honest if anything ever looks at it
                    wc.SetString(WorldParams.RadiusKey, FormattableString.Invariant($"{Params.RadiusKm:0.##}"));
                    wc.SetString(WorldParams.PlaceKey, StartResolver.CustomPlace);
                    wc.SetString(WorldParams.AddressLookupKey, "false");
                    wc.SetString(WorldParams.ResolvedKey, resolvedHow ?? "");
                }
            }
        }

        /// <summary>
        /// The data this world needs, before anything reads it (docs/PLAN.md "Data distribution"): the cells under its map
        /// are downloaded from the data release when they are missing, unless the folder holds a bake of one's own. Blocks
        /// the server's start while it runs; progress goes to the log, and problems also to players when they join.
        /// </summary>
        int featureCacheMb = 1536;
        /// <summary>One line on how the first start resolved this world's centre and radius (kept in the saved configuration, so
        /// without the typed location text or a matched street address).</summary>
        string resolvedHow;
        /// <summary>What to tell the first player when the centre fell back to the default (an address nothing matched, a name nobody knows).</summary>
        string resolveNotice;
        bool resolveNoticeSent;

        /// <summary>
        /// A new world's centre and radius from its form, once (docs/PLAN.md "World creation"): the "Start at" place, else the
        /// location box (coordinates, a place name offline, an address online when the player allowed it), else the default; and
        /// Auto as the largest radius whose data is all installed or not offered. The result goes into the saved settings.
        /// </summary>
        void ResolveStart(WorldParams p, WorldParams.StartRequest req)
        {
            // how the centre was found, for the world configuration (saved with the world and sent to every client) and the log
            // (players share it): never the text typed in the location box or the address the geocoder matched, only its kind
            string centreShown;
            bool lookedUp = req.PlaceId != StartResolver.CustomPlace || req.CenterText != null;
            if (lookedUp)
            {
                Places curated = null; NameIndex names = null;
                try
                {
                    var own = new PlaceLookup.OwnFiles(Mod.SourcePath, Mod.SourceType == EnumModSourceType.ZIP);
                    curated = PlaceLookup.LoadCurated(own, s => Mod.Logger.Warning("Real World: " + s));
                    names = NameIndex.Parse(own.ReadText(PlaceLookup.NamesAsset));
                    if (names.Count == 0) Mod.Logger.Warning("Real World: the place-name index ({0}) is missing or empty; only the curated places are known.", PlaceLookup.NamesAsset);
                }
                catch (Exception e) { Mod.Logger.Warning("Real World: could not read the place lists ({0}).", e.Message); }
                var def = new WorldParams();
                var r = StartResolver.Resolve(req.PlaceId, req.CenterText, req.AddressLookup, def.CenterLat, def.CenterLon, curated, names,
                    req.AddressLookup ? CensusGeocoder.Lookup : null);
                p.CenterLat = r.Lat; p.CenterLon = r.Lon;
                centreShown = r.Kind switch
                {
                    "place" => r.How,   // a curated place, its name from the mod's own list
                    "address" => "a street address (US Census Bureau geocoder)",
                    "name" => "a place name",
                    "coordinates" => "coordinates",
                    _ => "the default centre",
                };
                if (r.Problem != null)
                {
                    // the log (players share it) without the typed text; the notice in full, to an admin only (TellDataStatus)
                    string typed = req.CenterText?.Trim();
                    Mod.Logger.Warning("Real World: " + (string.IsNullOrEmpty(typed) ? r.Problem : r.Problem.Replace(typed, "(the location box's text)")));
                    resolveNotice = r.Problem;
                }
            }
            else centreShown = "coordinates";
            string radiusHow;
            if (req.RadiusAuto)
            {
                var status = Release.Check(AutoRadius.CellsFor(p.CenterLat, p.CenterLon, WorldParams.MaxRadiusKm));
                p.RadiusKm = AutoRadius.Choose(p.CenterLat, p.CenterLon, AutoRadius.FromStatus(status, Release.Urls.All(DataRelease.IsPlaceholder)), WorldParams.MaxRadiusKm, out string why);
                radiusHow = "auto (" + why + ")";
            }
            else radiusHow = "chosen";
            if (p.SpawnRadiusKm > p.RadiusKm)
            {
                Mod.Logger.Notification("Real World: spawn radius {0} km kept within the world's radius, {1} km.", p.SpawnRadiusKm, p.RadiusKm);
                clampNotes.Add(FormattableString.Invariant($"The spawn radius {p.SpawnRadiusKm:0.##} km is outside the world's radius; using {p.RadiusKm:0.##} km."));
                p.SpawnRadiusKm = p.RadiusKm;
            }
            resolvedHow = FormattableString.Invariant($"centre {p.CenterLat:0.######}, {p.CenterLon:0.######} from {centreShown}; radius {p.RadiusKm:0.##} km {radiusHow}");
            // (the log too gets only the kind: no typed text, no matched street address)
            Mod.Logger.Notification("Real World: first start resolved: " + resolvedHow + ".");
        }

        void PrepareRelease(ICoreServerAPI sapi)
        {
            DataConfig cfg = null;
            try { cfg = sapi.LoadModConfig<DataConfig>("realworld.json"); }
            catch (Exception e) { Mod.Logger.Error("Real World: ModConfig/realworld.json could not be read ({0}); using the default settings.", e.Message); cfg = new DataConfig(); }
            if (cfg == null)
            {
                cfg = new DataConfig();
                try { sapi.StoreModConfig(cfg, "realworld.json"); } catch (Exception) { }
            }
            featureCacheMb = cfg.FeatureCacheMb;
            Release = new DataRelease(CellsDirectory, cfg, s => Mod.Logger.Notification(s), s => Mod.Logger.Warning(s), s => Mod.Logger.Error(s));
            // the single-player loading screen shows only story events: the download's progress lines go there too ("{0}": the
            // screen formats each line, so no brace of ours is read as a placeholder)
            Release.Story = s => Mod.Logger.StoryEvent("{0}", s);
            Release.Stopping = () => sapi.Server.IsShuttingDown;
        }

        /// <summary>Reads the world's saved data pins; false when it has none.</summary>
        bool LoadPins(ISaveGame save)
        {
            byte[] b = save.GetData(PinsKey);
            if (b == null) return false;
            try { dataPins = JsonConvert.DeserializeObject<Dictionary<string, DataRegions.Pin>>(Encoding.UTF8.GetString(b)) ?? new Dictionary<string, DataRegions.Pin>(); }
            catch (Exception e) { Mod.Logger.Warning("Real World: this world's data pins could not be read ({0}); taking the releases installed now.", e.Message); return false; }
            return true;
        }

        /// <summary>Pins each region not pinned yet to the release this world reads it from (<see cref="DataRegions.PinChosen"/>)
        /// and saves the pins; the download then keeps to them.</summary>
        void PinData(ICoreServerAPI sapi, ISaveGame save, bool preferOldest)
        {
            if (Release == null) PrepareRelease(sapi);
            if (DataRegions.PinChosen(CellsDirectory, dataPins, Release.Urls, preferOldest, s => Mod.Logger.Notification(s)) || save.GetData(PinsKey) == null)
                save.StoreData(PinsKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(dataPins)));
            Release.Pins = dataPins;
        }

        void EnsureData(ICoreServerAPI sapi, double lat, double lon, int mapSize)
        {
            if (Release == null) PrepareRelease(sapi);
            Release.Pins = dataPins;
            NeededCells = DataRelease.NeededCells(lat, lon, mapSize / 2.0);
            Release.Ensure(NeededCells, automatic: true);
            if (Release.Stopped) throw new OperationCanceledException("the map data download was stopped.");
        }

        WorldParams CreateParams(ICoreServerAPI sapi, WorldParams p)
        {
            cells ??= new CellStore(Regions, s => Mod.Logger.Notification(s));
            var coverage = cells.ReadCoverage();
            double elevMax = (double?)coverage?["elevMax"] ?? 0;
            // the highest ground inside this world's square, not in all the data: with several states installed, an Oregon
            // world need not be as tall as Rainier (a taller world is slower to generate and uses more memory)
            if (coverage != null)
            {
                var needed = DataRelease.NeededCells(p.CenterLat, p.CenterLon, WorldParams.MapSizeFor(p.RadiusKm) / 2.0);
                double? inWorld = Regions.ElevMaxIn(new System.Collections.Generic.HashSet<string>(needed, StringComparer.Ordinal));
                // and the ground of the cells that did not download (a failed or refused download): the height is fixed for the
                // world's life, and a later start fetches them
                var missing = Release?.Check(needed);
                double? later = missing == null ? null : DataRelease.MissingElevMax(missing);
                if (later != null && later.Value > (inWorld ?? double.MinValue))
                {
                    inWorld = Math.Max(inWorld ?? 0, later.Value);
                    elevMax = Math.Max(elevMax, inWorld.Value);
                    Mod.Logger.Warning("Real World: {0} of the map data cells this world needs are not installed; the world is sized for {1:0} m so that the ground in them fits once they are.", missing.Missing.Count + missing.Unknown.Count, inWorld.Value);
                }
                if (inWorld != null && inWorld.Value < elevMax)
                {
                    Mod.Logger.Notification("Real World: sizing the world for its own highest ground, {0:0} m (all the data: {1:0} m).", inWorld.Value, elevMax);
                    elevMax = inWorld.Value;
                }
            }
            p.Pending = coverage == null;
            if (coverage == null)
            {
                // the height is fixed for the world's life: size it for the highest real ground (Oregon's 4,500 m) rather than
                // for none, so a world made before its data was in place can still have mountains once the data is
                elevMax = 4500;
                noDataAtCreation = true;
                clampNotes.Add("No map data was installed when this world was made, so its height was sized for 4,500 m.");
                Mod.Logger.Error("Real World: no data found in {0} (coverage.json is missing): nothing was downloaded (see above) and there is no bake of your own (tools/baker). New chunks will be open sea until the data is in place; sizing the world for 4,500 m so it can use the data later.", CellsDirectory);
            }
            else if (coverage["elevMax"] == null)
            {
                elevMax = 4500;
                Mod.Logger.Warning("Real World: coverage.json has no elevMax; sizing the world for 4,500 m.");
            }
            p.ElevMax = elevMax;
            // real bathymetry (baker 0.4): compressed deep water and an edge with no wall (WorldParams.SeaRules)
            p.SeaRules = 1;
            // caves and the rest of the underground at vanilla's depth below the real ground (WorldParams.HeightRules)
            p.HeightRules = 1;
            // dry washes in dry country (WorldParams.StreamRules)
            p.StreamRules = 1;
            // ruin and loot choices keyed by the building's feature id (WorldParams.RuinKeys)
            p.RuinKeys = 1;
            // the open sea beyond the data, as deep as the baker's edge ramp ends (80 m from baker 0.4; older bakes end at 20 m)
            p.OpenSeaDepthM = Math.Clamp((double?)coverage?["openSeaDepthM"] ?? 20, 1, 1000);
            int size = WorldParams.MapSizeFor(p.RadiusKm);
            p.MapSizeX = p.MapSizeZ = size;
            // the sea, the highest ground and room above it for trees and building: whole chunks
            double topBlocks = p.SeaLevel + (p.Vertical == "compressed" && elevMax > p.CompressAboveM
                ? p.CompressAboveM + (elevMax - p.CompressAboveM) * p.CompressFactor : elevMax);
            p.MapSizeY = Math.Max(256, (int)Math.Ceiling((topBlocks + 128) / 32.0) * 32);
            Mod.Logger.Notification("Real World: new world centred on {0:0.######}, {1:0.######}, radius {2} km, {3} heights: {4} × {5} × {6} blocks, sea level {7}, highest data {8:0} m.",
                p.CenterLat, p.CenterLon, p.RadiusKm, p.Vertical == "compressed" ? "compressed" : "1:1", p.MapSizeX, p.MapSizeY, p.MapSizeZ, p.SeaLevel, elevMax);
            return p;
        }

        bool generatedMarked;
        /// <summary>A pending world's first chunk: from now on it keeps its size (called from the world generator's threads).</summary>
        void MarkGenerated()
        {
            if (generatedMarked) return;
            generatedMarked = true;
            sapi.Event.EnqueueMainThreadTask(() => sapi.WorldManager.SaveGame.StoreData(GeneratedKey, new byte[] { 1 }), "realworld-generated");
        }

        /// <summary>
        /// A world made with no map data (<see cref="WorldParams.Pending"/>): while no chunk of it exists, the start sizes it from the
        /// data once there is some (the height comes from the highest ground inside it) and the spawn is picked at this start's
        /// WorldReady, then the mark is cleared and the settings saved. Once a chunk exists the world is never resized.
        /// </summary>
        void TryResolvePending(ICoreServerAPI sapi, ISaveGame save)
        {
            if (save.GetData(GeneratedKey) != null)
            {
                Mod.Logger.Warning("Real World: this world was made with no map data and chunks of it already exist, so it keeps its size ({0} blocks high); it is no longer pending.", Params.MapSizeY);
                Params.Pending = false;
                save.StoreData(ParamsKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(Params)));
                return;
            }
            cells ??= new CellStore(Regions, s => Mod.Logger.Notification(s));
            if (cells.ReadCoverage() == null)
            {
                Mod.Logger.Warning("Real World: this world was made with no map data and there is still none in {0}: it stays pending (no chunks yet); the first start with data sizes it and picks its spawn.", CellsDirectory);
                noDataAtCreation = true;
                return;
            }
            int oldY = Params.MapSizeY;
            var fresh = CreateParams(sapi, Params);
            Params = fresh;
            save.StoreData(ParamsKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(Params)));
            save.StoreData(NotesKey, Encoding.UTF8.GetBytes("The map data was missing when this world was made; it was sized from the data at a later start, before any chunk was generated."));
            pendingResolved = true;
            Mod.Logger.Notification("Real World: this world was made with no map data; the data is here now and no chunk exists, so it is sized from it (height {0} -> {1} blocks) and its spawn is picked at this start.", oldY, Params.MapSizeY);
        }
        /// <summary>The world was pending and this start sized it: players who joined before have a spawn point of the old default.</summary>
        bool pendingResolved;

        /// <summary>The world's size into the save and the server's map, before anything reads it (as Earth does for its height).</summary>
        void ApplyMapSize(ICoreServerAPI sapi, WorldParams p)
        {
            try
            {
                var save = sapi.WorldManager.SaveGame;
                var t = save.GetType();
                FieldInfo fx = t.GetField("MapSizeX"), fy = t.GetField("MapSizeY"), fz = t.GetField("MapSizeZ");
                if (fx == null || fy == null || fz == null) throw new MissingMemberException(t.FullName, "MapSizeX/Y/Z");
                if ((int)fx.GetValue(save) == p.MapSizeX && (int)fy.GetValue(save) == p.MapSizeY && (int)fz.GetValue(save) == p.MapSizeZ) return;
                fx.SetValue(save, p.MapSizeX);
                fy.SetValue(save, p.MapSizeY);
                fz.SetValue(save, p.MapSizeZ);
                object map = sapi.World.GetType().GetField("WorldMap", BindingFlags.Public | BindingFlags.Instance)?.GetValue(sapi.World);
                var init = map?.GetType().GetMethod("Init", BindingFlags.Public | BindingFlags.Instance, null, new[] { typeof(int), typeof(int), typeof(int) }, null);
                init?.Invoke(map, new object[] { p.MapSizeX, p.MapSizeY, p.MapSizeZ });
                Mod.Logger.Notification("Real World: world size set to {0} × {1} × {2}.", p.MapSizeX, p.MapSizeY, p.MapSizeZ);
            }
            catch (Exception e)
            {
                throw new InvalidOperationException($"its size could not be set ({e.Message}); this version of Real World may not fit this version of the game.", e);
            }
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            api.Event.ServerRunPhase(EnumServerRunPhase.RunGame, () => LogOwnPatches(Mod.Logger, "server"));
            if (!Active) return;
            try { StartOurs(api); }
            catch (Exception e)
            {
                // the game would drop this system from its list and never dispose it: its patches would stay for the next world
                Refuse(api, e);
                Dispose();
            }
        }

        void StartOurs(ICoreServerAPI api)
        {
            ModConflicts.Check(api, Mod.Logger);
            BiomesAside.Step(api);
            ClimatePatches.Active = true;
            RealWorld.Worldgen.SaltpeterGuard.Patch(Mod.Logger);
            RealWorld.Worldgen.WorldgenLight.Patch(api, Mod.Logger);
            RealWorld.Worldgen.WildBushes.Patch(Mod.Logger);
            RealWorld.Worldgen.BlockLayersRaiseGuard.Patch(Mod.Logger);
            RealWorld.Worldgen.ForcedLoadGuard.Patch(Mod.Logger);
            cells ??= new CellStore(Regions, s => Mod.Logger.Notification(s));
            if (cells.ReadCoverage() == null)
                Mod.Logger.Error("Real World: no map data in {0} (no coverage.json): new chunks will be open sea. The data downloads when a world starts (ModConfig/realworld.json), or bake it yourself (README).", CellsDirectory);
            Model = new TerrainModel(Params, cells);
            Model.Detail = DetailDem.Open(Regions, s => Mod.Logger.Notification(s));
            Model.Ephemeral = EphemeralLakes.Load(api, s => Mod.Logger.Notification(s));
            Vegetation = VegetationMap.Load(Regions, Model, s => Mod.Logger.Notification(s));
            Fire = VegetationMap.LoadFire(Regions, Model, s => Mod.Logger.Notification(s));
            Surface = VegetationMap.LoadSurface(Regions, Model, s => Mod.Logger.Notification(s));
            Model.Surface = Surface;
            Basins = VegetationMap.LoadBasins(Regions, Model, s => Mod.Logger.Notification(s));
            Model.Basins = Basins;
            Soil = VegetationMap.LoadSoil(Regions, Model, s => Mod.Logger.Notification(s));
            Geology = VegetationMap.LoadGeology(Regions, Model, s => Mod.Logger.Notification(s));
            Climate = ClimateMap.Load(Regions, s => Mod.Logger.Notification(s));
            // which streams are dry washes (WorldParams.StreamRules): known before the first stream is read (the spawn's search reads them)
            if (Climate is ClimateMap rain)
                Model.RainMm = (lat, lon) => { var v = rain.Sample(lat, lon); return v.InData ? v.Ppt : double.PositiveInfinity; };
            // streams, roads and building footprints are read cell by cell as chunks need them, and held within this budget
            Features = new FeatureCache(long.TryParse(Environment.GetEnvironmentVariable("REALWORLD_FEATURE_CACHE_MB"), out long envMb) ? envMb : featureCacheMb);
            Model.Lines = WaterLines.Open(Regions, Model, Features, s => Mod.Logger.Notification(s));
            Model.Points = WaterPoints.Load(Regions, Model, s => Mod.Logger.Notification(s));
            RealWorld.Worldgen.UndergroundHeights.Terrain = Model;
            if (Params.Roads || Params.Railways)
                Model.Roads = RoadLines.Open(Regions, Model, Features, Params.Roads, Params.Railways, s => Mod.Logger.Notification(s));

            api.Event.ServerRunPhase(EnumServerRunPhase.WorldReady, OnWorldReady);
            api.Event.InitWorldGenerator(() =>
            {
                Terrain = new TerrainPass(api, Model);
                api.World.Calendar.OnGetLatitude = LatitudeAt;
                RemoveVanillaWater(api);
            }, "standard");
            if (Params.Ruins)
                Buildings = BuildingLines.Open(Regions, Model, Features, s => Mod.Logger.Notification(s));
            // the loads above go through large temporary lists (for a 610 km world over a whole state, gigabytes of them):
            // compact once so that memory goes back now, not after the player has been in the world a while
            System.Runtime.GCSettings.LargeObjectHeapCompactionMode = System.Runtime.GCLargeObjectHeapCompactionMode.CompactOnce;
            GC.Collect();
            ReplaceGenTerra(api);
            if (Geology != null) AddRockPass(api);
            // the running water goes in after vanilla's block layers (order 0.4), before the roads over it
            api.Event.ChunkColumnGeneration(r => Terrain?.ApplyWater(r), EnumWorldGenPass.Terrain, "standard");
            if (Soil != null) AddSoilPass(api);
            if (Surface != null) AddSurfacePass(api);
            if (Model.Roads != null) AddRoadPasses(api);
            if (Buildings != null) AddRuinsPass(api);
            AddSlabPass(api);
            api.Event.InitWorldGenerator(() =>
            {
                var v = api.ModLoader.GetModSystem<GenVegetationAndPatches>();
                if (v != null) { var old = Understory; Understory = new UnderstoryPass(api, v, s => Mod.Logger.Notification(s)); RegisterPatchModifier(v, old, Understory); }
                // trees, shrubs and plants by vegetation class where there is data (docs/VEGETATION.md "Placement")
                VegetationPlacement.Fire = Vegetation == null ? null : Fire;
                VegetationPlacement.Enable(api, Vegetation, Understory);
                // loose stones, flint, reeds, clay and the like at vanilla's rates (docs/GAMEPLAY.md "Surface resources")
                SurfaceResources.Enable(api, Buildings);
            }, "standard");
            VegetationPlacement.RegisterCommands(api);
            api.Event.MapRegionGeneration(OnMapRegion, "standard");
            api.Event.PlayerJoin += TellDataStatus;
            api.Event.PlayerNowPlaying += p => { RefreshSpawn(p); CheckSpawn(new[] { p }); ArriveClear(api, p); Welcome(p); };
            api.Event.PlayerRespawn += p => ArriveClear(api, p);
            Commands.Register(api, this);
        }

        /// <summary>A player who joins or respawns inside a solid block, leaves or a bush (or in water at the world's spawn) is moved
        /// to the nearest clear spot (<see cref="ClearArrival.Rescue"/>); everyone else stays where they are.</summary>
        void ArriveClear(ICoreServerAPI api, IServerPlayer player)
        {
            // the spawn is still being searched for (a thread of its own): they are moved there when it is found
            if (spawnPending) { awaitingSpawn.Add(player); return; }
            ClearArrival.Rescue(api, player);
        }

        /// <summary>What the data download at this start did, to each player once when they join: a failure (so a world
        /// with holes in its data never goes unexplained), or what was downloaded.</summary>
        void TellDataStatus(IServerPlayer player)
        {
            if (Release == null || !told.Add(player.PlayerUID)) return;
            // settings that were fixed up (an unreadable centre becomes the default one), so nobody believes the world is elsewhere
            if (optionsProblem != null)
                player.SendMessage(GlobalConstants.GeneralChatGroup, "Real World: some of this world's settings were not usable and were replaced. " + optionsProblem, EnumChatType.Notification);
            var problems = Release.Problems;
            if (problems.Count > 0)
            {
                string msg = "Real World: the map data for this world is incomplete: " + string.Join(" ", problems)
                    + (newWorld || noDataAtCreation ? " Until the data is in place, the parts of the map it covers are open sea (chunks already generated stay that way)." : " Where it is missing, new chunks are open sea.")
                    + " Details are in the server log; /rw data shows the cells.";
                Mod.Logger.Notification("Real World: told {0}: {1}", player.PlayerName, msg);
                player.SendMessage(GlobalConstants.GeneralChatGroup, msg, EnumChatType.Notification);
            }
            else if (Release.Summary != null)
                player.SendMessage(GlobalConstants.GeneralChatGroup, "Real World: " + Release.Summary, EnumChatType.Notification);
            // the centre fell back to the default: tell the first admin who joins (in single player, the player), who made the
            // world; the notice quotes what was typed in the location box, so not just anyone who happens to join first
            if (resolveNotice != null && !resolveNoticeSent && player.HasPrivilege(Privilege.controlserver))
            {
                resolveNoticeSent = true;
                player.SendMessage(GlobalConstants.GeneralChatGroup, "Real World: " + resolveNotice, EnumChatType.Notification);
            }
            if (Params.Pending)
                player.SendMessage(GlobalConstants.GeneralChatGroup, Lang.GetL(player.LanguageCode, "realworld:world-pending"), EnumChatType.Notification);
            if (SpawnPick?.Warning != null)
                player.SendMessage(GlobalConstants.GeneralChatGroup, "Real World: the spawn is not a normal one: " + SpawnPick.Warning + ".", EnumChatType.Notification);
        }

        void ReplaceGenTerra(ICoreServerAPI api)
        {
            var handlers = api.Event.GetRegisteredWorldGenHandlers("standard");
            var list = handlers?.OnChunkColumnGen?[(int)EnumWorldGenPass.Terrain];
            int idx = list?.FindIndex(d => d?.Target is GenTerra) ?? -1;
            ChunkColumnGenerationDelegate ours = request =>
            {
                if (Params.Pending) MarkGenerated();
                try { Terrain.Generate(request); }
                catch (Exception e)
                {
                    Mod.Logger.Error("Real World: terrain of chunk column {0},{1} failed: {2}", request.ChunkX, request.ChunkZ, e);
                    throw;
                }
            };
            if (idx >= 0)
            {
                list[idx] = ours;
                Mod.Logger.Notification("Real World: real terrain in place of vanilla's terrain generator.");
            }
            else
            {
                Mod.Logger.Error("Real World: vanilla's terrain generator (GenTerra) was not found in the terrain pass; real terrain is added after whatever is there.");
                api.Event.ChunkColumnGeneration(ours, EnumWorldGenPass.Terrain, "standard");
            }
        }

        /// <summary>
        /// Roads: surfaces after vanilla's soil in the terrain pass (GenBlockLayers registered before us, at 0.4), keeping
        /// vegetation off them (GenVegetationAndPatches' patch modifiers), and a clean-up after vegetation.
        /// </summary>
        void AddRoadPasses(ICoreServerAPI api)
        {
            api.Event.InitWorldGenerator(() =>
            {
                var oldRoads = RoadPass;
                RoadPass = new RoadPass(api, Model, s => Mod.Logger.Warning(s));
                var veg = api.ModLoader.GetModSystem<GenVegetationAndPatches>();
                if (veg != null) RegisterPatchModifier(veg, oldRoads, RoadPass);
                else Mod.Logger.Warning("Real World: vanilla's vegetation generator was not found; trees may grow on roads.");
            }, "standard");
            api.Event.ChunkColumnGeneration(r => RoadPass?.PlaceSurfaces(r), EnumWorldGenPass.Terrain, "standard");
            api.Event.ChunkColumnGeneration(r => RoadPass?.ClearRoads(r), EnumWorldGenPass.Vegetation, "standard");
            Mod.Logger.Notification("Real World: {0}{1} on ({2}).", Params.Roads ? "roads" : "", Params.Roads && Params.Railways ? " and railways" : Params.Railways ? "railways" : "", Model.Roads.Attribution);
        }

        /// <summary>
        /// Registers a vegetation patch modifier in place of the one an earlier run of the world generator registered:
        /// vanilla appends without checking, and /wgen regen restarts the generator, so the old instances (each holding its
        /// data readers, each doing its work again for every chunk) would stay next to the new ones. The old one is taken out
        /// of vanilla's list by reflection; if that cannot be done the new one is still registered.
        /// </summary>
        void RegisterPatchModifier(GenVegetationAndPatches veg, IBlockPatchModifier old, IBlockPatchModifier modifier)
        {
            if (old != null)
            {
                try
                {
                    var f = HarmonyLib.AccessTools.Field(typeof(GenVegetationAndPatches), "patchMod");
                    if (f?.GetValue(veg) is IBlockPatchModifier[] arr)
                        f.SetValue(veg, arr.Where(m => !ReferenceEquals(m, old)).ToArray());
                }
                catch (Exception e) { Mod.Logger.Warning("Real World: could not take the earlier patch modifier out of vanilla's vegetation generator ({0}); it stays registered next to the new one.", e.Message); }
            }
            veg.RegisterPatchModifier(modifier);
        }

        /// <summary>The soil survey's texture and fertility, in the terrain pass after vanilla's soil and the running water and
        /// before the coast's surface (SoilPass).</summary>
        void AddSoilPass(ICoreServerAPI api)
        {
            api.Event.InitWorldGenerator(() =>
            {
                SoilPass = new SoilPass(api, Model, Soil, s => Mod.Logger.Notification(s));
                SoilPass.Attach(Vegetation, Geology);
                RealWorld.Worldgen.BlockLayersRaiseGuard.Soil = SoilPass;
            }, "standard");
            api.Event.ChunkColumnGeneration(r => SoilPass?.Place(r), EnumWorldGenPass.Terrain, "standard");
            SoilPass.RegisterCommand(api, Model, () => SoilPass);
        }

        /// <summary>
        /// The coast's sand and bare rock: in the terrain pass after vanilla's soil and the running water (before the roads
        /// and ruins, which lay their own ground over it), with trees and shrubs kept off (a patch modifier) and plant
        /// patches kept off sand and rock (SurfaceResources).
        /// </summary>
        void AddSurfacePass(ICoreServerAPI api)
        {
            api.Event.InitWorldGenerator(() =>
            {
                var old = SurfacePass;
                SurfacePass = new SurfacePass(api, Model, Surface, s => Mod.Logger.Warning(s));
                SurfaceResources.Surface = SurfacePass;
                var veg = api.ModLoader.GetModSystem<GenVegetationAndPatches>();
                if (veg != null) RegisterPatchModifier(veg, old, SurfacePass);
            }, "standard");
            api.Event.ChunkColumnGeneration(r => SurfacePass?.Place(r), EnumWorldGenPass.Terrain, "standard");
        }

        /// <summary>
        /// The real rock: in the terrain pass right after vanilla's rock strata (GenRockStrataNew, order 0.1), before the
        /// caves and the soil, which take their rock from the column. Our handlers register after vanilla's (order 0.7), so
        /// this one is moved up in vanilla's list; if the strata are not found it runs where it is (after the soil, whose
        /// sand and gravel then keep vanilla's rock).
        /// </summary>
        void AddRockPass(ICoreServerAPI api)
        {
            api.Event.InitWorldGenerator(() =>
            {
                RockPass = new RockPass(api, Model, Geology, Params?.RealRockDepthM ?? RockPass.DefaultDepthBlocks, s => Mod.Logger.Warning(s));
                Mod.Logger.Notification(RockPass.DepthBlocks > 0 ? "Real World: real rock to {0} blocks deep." : "Real World: real rock off (depth {0}); vanilla's rock strata everywhere.", RockPass.DepthBlocks);
            }, "standard");
            ChunkColumnGenerationDelegate ours = r => RockPass?.Place(r);
            api.Event.ChunkColumnGeneration(ours, EnumWorldGenPass.Terrain, "standard");
            var list = api.Event.GetRegisteredWorldGenHandlers("standard")?.OnChunkColumnGen?[(int)EnumWorldGenPass.Terrain];
            int strata = list?.FindIndex(d => d?.Target is GenRockStrataNew) ?? -1;
            if (strata >= 0 && list.Remove(ours))
            {
                list.Insert(strata + 1, ours);
                Mod.Logger.Notification("Real World: real rock after vanilla's rock strata (its depth comes from the world's settings).");
            }
            else Mod.Logger.Warning("Real World: vanilla's rock strata (GenRockStrataNew) were not found in the terrain pass; the real rock goes in after the soil.");
        }

        /// <summary>The half-height slabs, last in the vegetation pass (after the roads are cleared of plants).</summary>
        void AddSlabPass(ICoreServerAPI api)
        {
            api.Event.InitWorldGenerator(() => Slabs = new SlabPass(api), "standard");
            api.Event.ChunkColumnGeneration(r => Slabs?.Place(r), EnumWorldGenPass.Vegetation, "standard");
        }

        /// <summary>Ruins at real buildings, in the terrain pass after the roads, with trees kept out of them.</summary>
        void AddRuinsPass(ICoreServerAPI api)
        {
            api.Event.InitWorldGenerator(() =>
            {
                var oldRuins = Ruins;
                Ruins = new RuinsPass(api, Model, Buildings);
                var veg = api.ModLoader.GetModSystem<GenVegetationAndPatches>();
                if (veg != null) RegisterPatchModifier(veg, oldRuins, Ruins);
            }, "standard");
            api.Event.ChunkColumnGeneration(r => Ruins?.Place(r), EnumWorldGenPass.Terrain, "standard");
            // vanilla-style loot in the ruins, after vanilla's trees and plants (RuinLoot)
            // (the block accessor may be handed out before or after the world generator starts)
            IChunkProviderThread provider = null;
            api.Event.GetWorldgenBlockAccessor(p => { provider = p; RuinLoot?.SetBlockAccessor(p); });
            api.Event.InitWorldGenerator(() =>
            {
                if (Ruins == null) return;
                RuinLoot = new RuinLoot(api, Model, Buildings, Ruins);
                if (provider != null) RuinLoot.SetBlockAccessor(provider);
            }, "standard");
            api.Event.ChunkColumnGeneration(r => RuinLoot?.Place(r), EnumWorldGenPass.Vegetation, "standard");
            Mod.Logger.Notification("Real World: ruins on ({0}).", Buildings.Attribution);
        }

        /// <summary>
        /// Vanilla's made-up water: its rivulets (one-block springs and streams anywhere) and its ponds. The real streams and
        /// lakes come from the data. They register after this system (orders 0.9 and 0.4 in other passes), so they are taken
        /// out here, when the world generator starts.
        /// </summary>
        void RemoveVanillaWater(ICoreServerAPI api)
        {
            var lists = api.Event.GetRegisteredWorldGenHandlers("standard")?.OnChunkColumnGen;
            if (lists == null) return;
            int removed = 0;
            foreach (var list in lists)
                if (list != null) removed += list.RemoveAll(d => d?.Target is GenRivulets || d?.Target is GenPonds);
            Mod.Logger.Notification("Real World: {0} of vanilla's made-up water generators taken out (rivulets, ponds).", removed);
        }

        void OnWorldReady()
        {
            int sea = Params.SeaLevel;
            sapi.WorldManager.SetSeaLevel(sea);
            TerraGenConfig.seaLevel = sea;
            Vintagestory.API.Common.Climate.Sealevel = sea;
            sapi.World.Calendar.OnGetLatitude = LatitudeAt;
            Mod.Logger.Notification("Real World: sea level {0}, map {1} × {2} × {3}.", sea, sapi.WorldManager.MapSizeX, sapi.WorldManager.MapSizeY, sapi.WorldManager.MapSizeZ);

            if (sapi.WorldManager.SaveGame.GetData("realworld-spawnset") == null && (cells ??= new CellStore(Regions, s => Mod.Logger.Notification(s))).ReadCoverage() == null)
                // no data yet: a spawn picked now would be on open water for good; the next start with data picks it
                Mod.Logger.Warning("Real World: no map data, so no spawn is picked yet; it is picked at the first start that has data.");
            else if (sapi.WorldManager.SaveGame.GetData("realworld-spawnset") == null)
                StartSpawnSearch();
        }

        bool spawnPending;
        volatile bool disposed;
        /// <summary>This (server) instance applied the climate, height, snow and roster patches in <see cref="StartWorld"/>.</summary>
        bool serverPatched;
        /// <summary>Players who joined while the spawn was still being searched for: moved to it when it is found.</summary>
        readonly System.Collections.Generic.List<IServerPlayer> awaitingSpawn = new System.Collections.Generic.List<IServerPlayer>();

        /// <summary>
        /// A good start (docs/GAMEPLAY.md, "Structures and spawn"): water, trees, open flat ground nearby. The search reads a lot
        /// of data (up to a few seconds in a big world), so it runs on its own thread and the world starts meanwhile; the result is
        /// applied on the main thread (<see cref="ApplySpawn"/>).
        /// </summary>
        void StartSpawnSearch()
        {
            spawnPending = true;
            var model = Model; var veg = Vegetation; int seed = sapi.WorldManager.Seed;
            var sites = new SiteCheck(model, Buildings);
            var classes = VegetationClasses.Load(sapi, null);   // assets: on the main thread
            System.Threading.Tasks.Task.Run(() =>
            {
                Spawn.Pick pick = null; Exception err = null;
                try { pick = Spawn.Find(model, seed, sites, veg, classes, () => disposed); }
                catch (Exception e) { err = e; }
                if (disposed) return;   // the world closed meanwhile, and the data with it
                sapi.Event.EnqueueMainThreadTask(() => ApplySpawn(pick, err), "realworld-spawn");
            });
        }

        void ApplySpawn(Spawn.Pick pick, Exception err)
        {
            spawnPending = false;
            if (disposed) return;
            if (pick == null)
            {
                Mod.Logger.Error("Real World: the spawn search failed ({0}); the spawn is picked again at the next start.", err?.Message);
                MoveWaiting(null);
                return;
            }
            SpawnPick = pick;
            int x = pick.X, y = pick.Y, z = pick.Z;
            // a new world has no default spawn yet at WorldReady (vanilla makes it later, at the map's centre)
            var save = sapi.WorldManager.SaveGame;
            var prop = save.GetType().GetProperty("DefaultSpawn");
            if (prop != null && prop.GetValue(save) == null) prop.SetValue(save, new PlayerSpawnPos(x, y, z));
            else sapi.WorldManager.SetDefaultSpawnPosition(x, y, z);
            save.StoreData("realworld-spawnset", new byte[] { 1 });
            Model.ToGeo(x + 0.5, z + 0.5, out double lat, out double lon);
            Mod.Logger.Notification("Real World: spawn at {0}, {1}, {2} ({3:0.#####}, {4:0.#####}): {5}", x, y, z, lat, lon, SpawnPick);
            var waiting = awaitingSpawn.ToArray();
            MoveWaiting(pick);
            // players who joined while it was searched for skipped the spawn check at their join: it runs now
            if (waiting.Length > 0) CheckSpawn(waiting);
        }

        /// <summary>Players who arrived before the spawn was known go to it now (their own spawn point too).</summary>
        void MoveWaiting(Spawn.Pick pick)
        {
            var list = awaitingSpawn.ToArray();
            awaitingSpawn.Clear();
            foreach (var plr in list)
            {
                if (plr.ConnectionState != EnumClientState.Playing || plr.Entity == null) continue;
                if (pick == null) { ArriveClear(sapi, plr); continue; }
                plr.SetSpawnPosition(new PlayerSpawnPos(pick.X, pick.Y, pick.Z));
                ClearArrival.TeleportToGround(sapi, plr, pick.X + 0.5, pick.Z + 0.5, () => pick.Y, null);
                Mod.Logger.Notification("Real World: {0} moved to the spawn found while they were joining.", plr.PlayerName);
            }
        }

        /// <summary>
        /// The spawn column, checked once at the first join (docs/reviews/ux-ideas, decision 2): the spawn was placed from the model's
        /// height, but the generated ground may hold a tree, water or a ruin there. The column is loaded and, when no clear
        /// standing spot is at the spawn, the world's spawn moves to the nearest one.
        /// </summary>
        void CheckSpawn(System.Collections.Generic.IEnumerable<IServerPlayer> players)
        {
            var save = sapi.WorldManager.SaveGame;
            if (spawnPending || save.GetData("realworld-spawnset") == null || save.GetData("realworld-spawnchecked") != null) return;
            save.StoreData("realworld-spawnchecked", new byte[] { 1 });
            var sp = sapi.World.DefaultSpawnPosition;
            int x = (int)Math.Floor(sp.X), z = (int)Math.Floor(sp.Z);
            double sy = sp.Y;
            var told = new System.Collections.Generic.List<IServerPlayer>(players ?? Array.Empty<IServerPlayer>());
            // the clearing (SpawnClearing) takes down trees reaching that far, and the clear spot may be up to ClearArrival.Radius off
            ClearArrival.WhenAreaLoaded(sapi, x, z, ClearArrival.Radius + SpawnClearing.Reach + 8, () =>
            {
                if (disposed) return;
                // a small clearing first: a spawn in the woods is then in the open, and the spot check below sees it so
                SpawnClearing.Clear(sapi, x, z);
                bool found = ClearArrival.TryFind(sapi, x, z, ClearArrival.Radius, out double fx, out double fy, out double fz);
                if (!found)
                {
                    Mod.Logger.Warning("Real World: spawn check: no clear standing spot within {0} blocks of the spawn {1}, {2}, {3} (water or dense trees?); the spawn is left as it is.", ClearArrival.Radius, x, sy, z);
                    return;
                }
                double dh = Math.Sqrt((fx - sp.X) * (fx - sp.X) + (fz - sp.Z) * (fz - sp.Z));
                if (dh < 1.5 && Math.Abs(Math.Floor(fy) - sy) <= 1) { Mod.Logger.Notification("Real World: spawn check: the generated ground at {0}, {1}, {2} is clear.", x, sy, z); return; }
                int nx = (int)Math.Floor(fx), ny = (int)Math.Floor(fy), nz = (int)Math.Floor(fz);
                sapi.WorldManager.SetDefaultSpawnPosition(nx, ny, nz);
                Mod.Logger.Warning("Real World: spawn check: the ground at the spawn {0}, {1}, {2} was not clear; the spawn moved to {3}, {4}, {5}.", x, sy, z, nx, ny, nz);
                // moved off a ruin or the water's edge: the clearing goes with it
                if (dh >= 2) SpawnClearing.Clear(sapi, nx, nz);
                foreach (var player in told)
                    if (player.ConnectionState == EnumClientState.Playing && player.Entity != null) player.SetSpawnPosition(new PlayerSpawnPos(nx, ny, nz));
            });
        }

        const string RefreshedKey = "realworld-spawnrefreshed";

        /// <summary>
        /// A pending world sized at this start: a player who joined it before has the old default as their spawn point (and may still
        /// stand there). Once, they get the new spawn.
        /// </summary>
        void RefreshSpawn(IServerPlayer player)
        {
            if (!pendingResolved || spawnPending) return;   // (a spawn still being searched for moves the player when found: MoveWaiting)
            var data = player.ServerData?.CustomPlayerData;
            if (data == null || data.ContainsKey(RefreshedKey)) return;
            data[RefreshedKey] = "1";
            var sp = sapi.World.DefaultSpawnPosition;
            if (sp == null || player.Entity == null) return;
            var old = player.GetSpawnPosition(false);
            var pos = player.Entity.Pos;
            bool atOld = Math.Abs(pos.X - old.X) < 8 && Math.Abs(pos.Z - old.Z) < 8;
            player.SetSpawnPosition(new PlayerSpawnPos((int)sp.X, (int)sp.Y, (int)sp.Z));
            if (atOld) ClearArrival.TeleportToGround(sapi, player, sp.X, sp.Z, () => (int)sp.Y, null);
        }

        const string WelcomedKey = "realworld-welcomed";

        /// <summary>One welcome line, the first time a player joins a Real World world.</summary>
        void Welcome(IServerPlayer player)
        {
            var data = player.ServerData?.CustomPlayerData;
            if (data == null || data.ContainsKey(WelcomedKey)) return;
            data[WelcomedKey] = "1";
            player.SendMessage(GlobalConstants.GeneralChatGroup, Lang.GetL(player.LanguageCode, "realworld:world-welcome"), EnumChatType.Notification);
        }

        /// <summary>The latitude (as a fraction of 90°, as vanilla's calendar wants it) of a block z: north is −z.</summary>
        double LatitudeAt(double z)
        {
            double lat = Params.CenterLat + (Params.MapSizeZ / 2.0 - z) / 111132.0;
            return Math.Clamp(lat / 90.0, -1, 1);
        }

        /// <summary>
        /// The fallback climate map: one mild, wet climate everywhere, about the Oregon Coast Range's: 11 °C at sea level
        /// (cooling with height at the real lapse rate, ClimatePatches) and heavy rain. RealClimate writes the real climate
        /// over it where climate files (.rwk) exist; this stays for places without them.
        /// </summary>
        void OnMapRegion(IMapRegion region, int regionX, int regionZ, ITreeAttribute chunkGenParams)
        {
            var map = region.ClimateMap;
            if (map?.Data == null) return;
            int temp = Vintagestory.API.Common.Climate.DescaleTemperature(11f);
            // wet, but not at the end of vanilla's tint map (rain grows near the sea and with height there): 175 reads as green
            int rain = 175;
            int pixel = (temp << 16) | (rain << 8);
            var data = map.Data;
            // the low byte is vanilla's geologic activity (hot springs, and the lava in deep caves: GenCaves): kept
            for (int i = 0; i < data.Length; i++) data[i] = pixel | (data[i] & 0xFF);
            // the Coast Range is forest nearly everywhere: vanilla's forest noise, squeezed into the dense end
            var forest = region.ForestMap?.Data;
            if (forest != null)
                for (int i = 0; i < forest.Length; i++) forest[i] = 170 + (forest[i] & 0xFF) * 85 / 255;
            // where there is vegetation data, the forest and shrub maps follow the classes instead
            VegetationPlacement.FillRegionMaps(region, regionX, regionZ);
        }

        public override void StartClientSide(ICoreClientAPI api)
        {
            capi = api;
            // the world configuration arrives with the server's identification, before client mods start
            if (api.World.Config?.GetBool(WorldParams.ActiveKey, false) == true)
            {
                ShaderTint.Patch(api, Mod.Logger);
                ClimatePatches.Patch(Mod.Logger);
                HeightReaders.Patch(Mod.Logger);
                ClimatePatches.PatchClient(api, Mod.Logger);
                RealWorld.Worldgen.WildBushes.PatchClient(Mod.Logger);
            }
            api.Event.LevelFinalize += () =>
            {
                api.Event.RegisterCallback(_ => LogOwnPatches(Mod.Logger, "client"), 1000);
                bool active = api.World.Config?.GetBool(WorldParams.ActiveKey, false) == true;
                ClimatePatches.Active = active || Active;
                ShaderTint.Active = active;
                if (ShaderTint.Applied != active)
                {
                    api.Event.RegisterCallback(_ =>
                    {
                        if (!api.Shader.ReloadShaders()) Mod.Logger.Warning("Real World: reloading the shaders for the grass tint failed.");
                        // a vanilla world after a Real World one (single player): the loader is no longer patched, so the
                        // reload above gave vanilla's shaders
                        if (!active) ShaderTint.Applied = false;
                    }, 500);
                }
                if (!active) return;
                string c = api.World.Config.GetString(WorldParams.CenterKey, null);
                if (!WorldParams.TryParseLatLon(c, out double lat, out _)) lat = new WorldParams().CenterLat;
                double mapZ = api.World.BlockAccessor.MapSizeZ;
                api.World.Calendar.OnGetLatitude = z => Math.Clamp((lat + (mapZ / 2.0 - z) / 111132.0) / 90.0, -1, 1);
            };
        }

        /// <summary>
        /// One log line with Real World's Harmony patches in place (by owner): in a vanilla world none are expected. Single player shares one process, so
        /// either side sees both sides' patches.
        /// </summary>
        static void LogOwnPatches(ILogger log, string side)
        {
            try
            {
                var owners = new System.Collections.Generic.SortedDictionary<string, int>(StringComparer.Ordinal);
                foreach (var m in HarmonyLib.Harmony.GetAllPatchedMethods())
                {
                    var info = HarmonyLib.Harmony.GetPatchInfo(m);
                    if (info == null) continue;
                    foreach (var o in info.Owners)
                        if (o.StartsWith("realworld", StringComparison.Ordinal)) owners[o] = owners.TryGetValue(o, out int n) ? n + 1 : 1;
                }
                log.Notification("Real World: Harmony patches on the {0}: {1}.", side, owners.Count == 0 ? "none" : string.Join(", ", owners.Select(kv => $"{kv.Key} {kv.Value}")));
            }
            catch (Exception e) { log.Warning("Real World: could not list the Harmony patches ({0}).", e.Message); }
        }

        public override void Dispose()
        {
            disposed = true;
            RealWorld.Blocks.TerrainSlabs.Unpatch();
            RealWorld.Worldgen.SaltpeterGuard.Unpatch();
            RealWorld.Worldgen.WorldgenLight.Unpatch();
            RealWorld.Worldgen.WildBushes.Unpatch();
            RealWorld.Worldgen.BlockLayersRaiseGuard.Unpatch();
            RealWorld.Worldgen.ForcedLoadGuard.Unpatch();
            if (sapi != null && Params != null) VegetationPlacement.Disable();
            if (sapi != null && Params != null) SurfaceResources.Disable();
            // (also when the start was cut off after StartPre patched and before StartServerSide ran: in single player the
            // next world would otherwise keep the patches)
            if ((sapi != null && Params != null) || serverPatched) { ClimatePatches.Active = false; ClimatePatches.Unpatch(); HeightReaders.Unpatch(); SnowHeights.Unpatch(); }
            // the roster's static state must not outlive this world
            if (sapi != null || serverPatched) TreeRoster.Unpatch();
            if (capi != null) { ClimatePatches.Active = false; ClimatePatches.Unpatch(); HeightReaders.Unpatch(); ShaderTint.Active = false; ShaderTint.Unpatch(); }
            Vegetation?.Dispose();
            Vegetation = null;
            if (Model != null) { Model.Surface = null; Model.Basins = null; }
            Basins?.Dispose();
            Basins = null;
            Surface?.Dispose();
            Surface = null;
            Soil?.Dispose();
            Soil = null;
            Geology?.Dispose();
            Geology = null;
            Fire?.Dispose();
            Fire = null;
            SurfaceResources.Surface = null;
            if (Model != null) { Model.Detail?.Dispose(); Model.Detail = null; }
            cells?.Dispose();
            cells = null;
            lock (regionsGate)
            {
                regionsDisposed = true;
                regions?.Dispose();
                regions = null;
            }
        }
    }
}
