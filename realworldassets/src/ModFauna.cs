using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.API.Util;
using RealWorld;
using RealWorld.Terrain;

namespace RealWorldAssets
{
    /// <summary>
    /// Optional animal mods in a Real World world (docs/GAMEPLAY.md, "Animal mods"): Tentharchitect's Fauna of the Stone Age modules,
    /// Hieronymus's reptiles collection and the Critters Pack. Every wild animal of theirs is shut out of a Real World world unless a row of
    /// <see cref="Rows"/> lets it in: a species that lives on the West Coast 100 years after people (natives, and the persisting
    /// non-natives). A row lets it in at a real elevation band, with climate limits for our real climate where the mod's own do not
    /// fit, and inside its real range (latitude and longitude boxes, checked at each spawn try: a climate alone puts moose in the
    /// Sierra and island foxes on the mainland). Nothing is changed in other worlds, or for a mod that is not installed; the
    /// entity types' spawn conditions are edited in memory, like <see cref="Wildlife"/>.
    /// <para>Where a module brings a species we built, the module's replaces ours and ours was removed (the coyote: Caninae's
    /// <c>canis-latrans</c>, 2026-12-14). The modules switch off vanilla's own foxes, wolves and most deer when installed; <see cref="Wildlife"/>
    /// leaves those alone then (<see cref="Loaded"/>). A mod's bird that our birds already have (crow, mallard) is
    /// shut out: ours stays.</para>
    /// </summary>
    public static class ModFauna
    {
        /// <summary>Asset domains of the supported mods. Fauna of the Stone Age: one per module (only the West Coast ones have rows; the
        /// rest, lions to moas, are all shut out). Hieronymus's reptiles collection: one per creature set inside the one mod. The
        /// Critters Pack (its 1.22 continuation keeps the domain): one. Equus: Wild Horses is not supported (2026-12-15): our own
        /// horse is the horse, and an Equus install spawns by its own rules with no change from us.</summary>
        static readonly string[] Domains =
        {
            "capreolinae", "caninae", "felinae", "chelonioidea", "cervinae", "bovinae", "pantherinae", "machairodontinae", "elephantidae",
            "rhinocerotidae", "sirenia", "spheniscidae", "manidae", "viverridae", "meiolaniidae", "thylacinidae", "vombatidae", "iniidae",
            "casuariidae", "dinornithidae", "moschidae",
            "africanmonitorlizards", "asianmonitorlizards", "bandedgeckos", "beardeddragons", "ensatinas", "knobtailedgeckos", "leopardgeckos",
            "newworldgianttortoises", "newzealandfrogs", "pacificnewts", "pondfrogsi", "pondfrogsiii", "rainfrogs",
            "thecritterpack",
        };

        /// <summary>A latitude and longitude box (degrees, west negative).</summary>
        public readonly struct Box
        {
            public readonly double S, N, W, E;
            public Box(double s, double n, double w, double e) { S = s; N = n; W = w; E = e; }
            public bool Has(double lat, double lon) => lat >= S && lat <= N && lon >= W && lon <= E;
        }

        internal static Box B(double s, double n, double w = -180, double e = 180) => new Box(s, n, w, e);

        /// <summary>
        /// A species let in. <c>Token</c> ends the entity code (after "-"); <c>Wider</c> widens the mod's own temperature limits by
        /// that much each side (the reptile collection's narrow bands are set for vanilla's climate); a set limit replaces the
        /// mod's. No boxes: anywhere the climate allows.
        /// </summary>
        public sealed class Row
        {
            public string Domain, Token, Name;
            /// <summary>Instead of <c>Token</c>: a wildcard on the whole entity path (for codes the token rule cannot pick out).</summary>
            public string Match;
            public double MinM, MaxM;
            public float? MinT, MaxT, MinRain, MaxRain, MinForest, MaxForest;
            /// <summary>A shrub cap to set (our rain and shrub maps differ from the mod's numbers).</summary>
            public float? MaxShrubs;
            /// <summary>Spawn cells (block codes) added to the mod's own list, worldgen and runtime.</summary>
            public string[] Cells;
            /// <summary>Share of tries kept when the cell is river water (the cell list gained rivers for it): 1 = all.</summary>
            public float RiverShare = 1;
            public float Wider;
            public Box[] Range = Array.Empty<Box>();
            /// <summary>Lives on the Channel Islands. Every other land species is kept off them (their fauna is the island fox's own).</summary>
            public bool Islands;
            public bool Land => MinM > -9999;
        }

        /// <summary>The Channel Islands: Santa Cruz, Santa Rosa and San Miguel; Santa Barbara; Santa Catalina; San Clemente.</summary>
        internal static readonly Box[] ChannelIslands = { B(33.85, 34.10, -120.50, -119.40), B(33.20, 33.30, -119.60, -119.40), B(33.30, 33.50, -118.62, -118.28), B(32.78, 33.05, -118.62, -118.33) };

        // -------------------------------------------------------------------------------------------------------------------
        // the rows. Ranges: the species' range today (IUCN, state wildlife agencies), on our map (WA, OR, CA and the edges)

        /// <summary>Frogs also sit at river and stream edges: Real World river water and our reeds, sedges and rushes (a lower rate: RiverShare).</summary>
        static readonly string[] FrogCells = { "realworld:riverwater-*", "realworldassets:tallplant-*" };

        static readonly Row[] Rows =
        {
            // ---- Capreolinae
            new Row { Domain = "capreolinae", Token = "odocoileushemionus", Name = "mule and black-tailed deer", MinM = -100, MaxM = 3500,
                MinT = -8, MaxT = 24, MinRain = 0.05f },
            new Row { Domain = "capreolinae", Token = "odocoileusvirginianus", Name = "white-tailed deer (Columbian on the lower Columbia and Umpqua, northeastern Washington's)",
                MinM = -10, MaxM = 1500, MinT = 2, MaxT = 13, MinRain = 0.35f,
                // lower Columbia, Umpqua basin, the Willamette Valley floor between them; northeastern Washington, the Blue Mountains
                Range = new[] { B(45.8, 46.6, -124.1, -122.6), B(42.7, 43.8, -123.8, -122.7), B(43.8, 45.8, -123.4, -122.7),
                                B(47.0, 49.1, -120.0, -116.9), B(45.7, 46.6, -118.6, -116.9) } },
            new Row { Domain = "capreolinae", Token = "alcesalces", Name = "moose (northeastern Washington, the Blue Mountains and Wallowas)",
                MinM = 600, MaxM = 2500, Range = new[] { B(45.0, 90, -120.0) } },
            // ---- Caninae
            new Row { Domain = "caninae", Token = "canis-latrans", Name = "coyote", MinM = -150, MaxM = 3500, MinT = -5, MaxT = 30, MinRain = 0, MaxForest = 0.6f },
            new Row { Domain = "caninae", Token = "canis-lupus", Name = "gray wolf (Washington, Oregon, northern California)", MinM = 200, MaxM = 2800,
                MaxT = 12, Range = new[] { B(40.0, 90) } },
            new Row { Domain = "caninae", Token = "vulpes-vulpes", Name = "red fox (Cascade and Sierra Nevada red foxes, lowland red foxes)", MinM = -10, MaxM = 3800, MaxT = 22 },
            new Row { Domain = "caninae", Token = "vulpes-macrotis", Name = "kit fox (the Mojave, the San Joaquin Valley, southeastern Oregon)", MinM = -100, MaxM = 2000,
                MinT = 10, MaxT = 25, MinRain = 0, MaxRain = 0.4f, Range = new[] { B(0, 43.5) } },
            new Row { Domain = "caninae", Token = "urocyon-cinereoargenteus", Name = "gray fox (California, western Oregon)", MinM = -10, MaxM = 2500, Range = new[] { B(0, 46.3) } },
            // Channel Islands only (each island's box keeps off the mainland shore, which runs north of them)
            new Row { Domain = "caninae", Token = "urocyon-littoralis", Name = "island fox (the Channel Islands)", MinM = 0, MaxM = 800, MinT = 10, MaxT = 20, MinRain = 0, MaxRain = 1,
                Islands = true, Range = ChannelIslands },
            // ---- Felinae (no cougar in the module: our cougar stays). The bobcat is ours: a "lynxrufus" type patched into the module
            // (patches/felinae-bobcat.json from tools/assets/fauna/make_bobcat_patch.py; texture by make_bobcat.py).
            new Row { Domain = "felinae", Token = "lynxrufus", Name = "bobcat (everywhere: forest, chaparral, desert)", MinM = -100, MaxM = 2600, MinT = -6, MaxT = 30,
                MinRain = 0.05f, MaxRain = 1, MinForest = 0, MaxForest = 1 },
            new Row { Domain = "felinae", Token = "lynxcanadensis", Name = "Canada lynx (the Okanogan and Kettle highlands)", MinM = 1200, MaxM = 2800, MaxT = 5, MinForest = 0.4f,
                Range = new[] { B(48.0, 90, -121.5) } },
            // ---- Chelonioidea: at sea by the module's own conditions (salt water below the sea's surface)
            new Row { Domain = "chelonioidea", Token = "dermochelyscoriacea", Name = "leatherback sea turtle (offshore, the whole coast)", MinM = -9999, MaxM = 0, MinT = 6 },
            new Row { Domain = "chelonioidea", Token = "cheloniamydas", Name = "green sea turtle (southern California)", MinM = -9999, MaxM = 0, Range = new[] { B(0, 34.5) } },
            new Row { Domain = "chelonioidea", Token = "carettacaretta", Name = "loggerhead sea turtle (southern California)", MinM = -9999, MaxM = 0, MinT = 8, Range = new[] { B(0, 34.5) } },
            new Row { Domain = "chelonioidea", Token = "lepidochelysolivacea", Name = "olive ridley sea turtle (southern California)", MinM = -9999, MaxM = 0, MinT = 8, Range = new[] { B(0, 34.0) } },
            // ---- Hieronymus's reptiles collection: ensatinas (all seven are ours)
            new Row { Domain = "ensatinas", Token = "eschscholtzii", Name = "Monterey ensatina", MinM = 0, MaxM = 1500, Wider = 3, Range = new[] { B(32.5, 37.5) } },
            new Row { Domain = "ensatinas", Token = "xanthoptica", Name = "yellow-eyed ensatina", MinM = 0, MaxM = 1600, Wider = 3, Range = new[] { B(36.5, 39.5) } },
            new Row { Domain = "ensatinas", Token = "oregonensis", Name = "Oregon ensatina", MinM = 0, MaxM = 1800, Wider = 3, MinRain = 0.6f, MaxShrubs = 1f, Range = new[] { B(38.5, 49.5) } },
            new Row { Domain = "ensatinas", Token = "picta", Name = "painted ensatina", MinM = 0, MaxM = 1200, Wider = 3, MinRain = 0.6f, MaxShrubs = 1f, Range = new[] { B(40.5, 42.6, -124.6, -123.0) } },
            new Row { Domain = "ensatinas", Token = "platensis", Name = "Sierra Nevada ensatina", MinM = 300, MaxM = 2600, Wider = 3, Range = new[] { B(35.5, 40.5, -122.0) } },
            new Row { Domain = "ensatinas", Token = "croceater", Name = "yellow-blotched ensatina", MinM = 600, MaxM = 2200, Wider = 3, Range = new[] { B(34.5, 35.7) } },
            new Row { Domain = "ensatinas", Token = "klauberi", Name = "large-blotched ensatina", MinM = 900, MaxM = 2600, Wider = 3, Range = new[] { B(32.5, 34.4, -117.5) } },
            // Pacific newts (all four)
            new Row { Domain = "pacificnewts", Token = "granulosa", Name = "rough-skinned newt", MinM = 0, MaxM = 2000, Wider = 3, MinRain = 0.6f, MaxShrubs = 1f, Range = new[] { B(36.8, 49.5, -125, -121.3) } },
            new Row { Domain = "pacificnewts", Token = "rivularis", Name = "red-bellied newt", MinM = 0, MaxM = 1200, Wider = 3, MinRain = 0.6f, MaxShrubs = 1f, Range = new[] { B(38.3, 40.6, -124.5, -122.3) } },
            new Row { Domain = "pacificnewts", Token = "torosa", Name = "California newt", MinM = 0, MaxM = 1800, Wider = 3, Range = new[] { B(32.6, 38.6, -124, -116.5) } },
            new Row { Domain = "pacificnewts", Token = "sierrae", Name = "Sierra newt", MinM = 100, MaxM = 2000, Wider = 3, Range = new[] { B(35.5, 40.8, -122.2) } },
            // western frogs (pond frogs III: all eight)
            new Row { Domain = "pondfrogsiii", Token = "aurora", Name = "northern red-legged frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 0, MaxM = 1200, Wider = 3, MinRain = 0.6f, Range = new[] { B(39.0, 49.5, -125, -121.8) } },
            new Row { Domain = "pondfrogsiii", Token = "draytonii", Name = "California red-legged frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 0, MaxM = 1500, Wider = 3, Range = new[] { B(32.5, 39.6) } },
            new Row { Domain = "pondfrogsiii", Token = "boylii", Name = "foothill yellow-legged frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 0, MaxM = 1900, Wider = 3, Range = new[] { B(33.5, 44.2, -124.5, -118.5) } },
            new Row { Domain = "pondfrogsiii", Token = "sierrae", Name = "Sierra Nevada yellow-legged frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 1400, MaxM = 3700, Wider = 3, Range = new[] { B(36.4, 40.2, -121.5) } },
            new Row { Domain = "pondfrogsiii", Token = "muscosa", Name = "mountain yellow-legged frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 350, MaxM = 3700, Wider = 3, Range = new[] { B(33.0, 37.2, -119.5) } },
            new Row { Domain = "pondfrogsiii", Token = "luteiventris", Name = "Columbia spotted frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 0, MaxM = 3000, Wider = 3, Range = new[] { B(42.5, 49.5, -121.5) } },
            new Row { Domain = "pondfrogsiii", Token = "pretiosa", Name = "Oregon spotted frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 0, MaxM = 1600, Wider = 3, Range = new[] { B(42.0, 49.5, -123.5, -121.0) } },
            new Row { Domain = "pondfrogsiii", Token = "cascadae", Name = "Cascades frog", Cells = FrogCells, RiverShare = 0.3f, MinM = 700, MaxM = 2700, Wider = 3, MinRain = 0.6f, Range = new[] { B(40.3, 49.5, -122.6, -120.6) } },
            // banded geckos: the two of the California deserts
            new Row { Domain = "bandedgeckos", Token = "variegatus", Name = "western banded gecko", MinM = -100, MaxM = 1700, Wider = 3, Range = new[] { B(32.5, 37.6, -118.8) } },  // deserts and the inland south coast
            new Row { Domain = "bandedgeckos", Token = "switaki", Name = "barefoot banded gecko", MinM = 0, MaxM = 900, Wider = 3, Range = new[] { B(32.6, 33.6, -116.7, -115.8) } },
            // ---- The Critters Pack. Shut out: hedgehog, yak, Pekin and call ducks, mute and black swans, European robin, tawny owl,
            // the rubber-duck isopod, the dark brown squirrel, the house sparrow (bound to people: it would not outlast them); and its crow
            // and mallard (our birds have both)
            new Row { Domain = "thecritterpack", Match = "squirrel-*-black", Name = "western gray squirrel (its grey squirrel: oak and pine west of the Cascades and Sierra crest)",
                MinM = 0, MaxM = 2000, MinT = 2, MaxT = 22, MinRain = 0.25f, MaxRain = 1f, MinForest = 0.3f, Range = new[] { B(33.8, 48.9, -124.6, -119.3) } },
            new Row { Domain = "thecritterpack", Match = "squirrel-*-red", Name = "Douglas and American red squirrels (its red squirrel: conifer forest)",
                MinM = 0, MaxM = 3000, MinT = -6, MaxT = 16, MinRain = 0.3f, MaxRain = 1f, MinForest = 0.5f, Range = new[] { B(35.6, 49.5) } },
            new Row { Domain = "thecritterpack", Match = "squirrel-*-brown", Name = "eastern fox squirrel (its brown squirrel: introduced, valley towns and orchards)",
                MinM = -10, MaxM = 900, MinT = 6, MaxT = 22, MinRain = 0.25f, MaxRain = 1f, MinForest = 0.05f, MaxForest = 0.8f },
            new Row { Domain = "thecritterpack", Match = "chipmunk-*", Name = "chipmunks (yellow-pine, Townsend's, Allen's, least, lodgepole, Merriam's)",
                MinM = 0, MaxM = 3600, MinT = -8, MaxT = 20, MinRain = 0.15f, MinForest = 0.25f },
            new Row { Domain = "thecritterpack", Match = "fieldmus*", Name = "deer mouse (its field mouse)", MinM = -100, MaxM = 3800, MinT = -10, MaxT = 30, MinRain = 0 },
            new Row { Domain = "thecritterpack", Match = "trumpeter-swan-*", Name = "trumpeter swan (lowland lakes and fields, Washington and Oregon)",
                MinM = -10, MaxM = 1500, MaxT = 14, Islands = true, Range = new[] { B(42.0, 49.5) } },
            new Row { Domain = "thecritterpack", Match = "waxwing*", Name = "Bohemian waxwing (winter, east of the Cascades)", MinM = 200, MaxM = 2000, MaxT = 10, MinRain = 0,
                Islands = true, Range = new[] { B(44.0, 49.5, -121.5) } },
            new Row { Domain = "thecritterpack", Match = "crab-*", Name = "shore crabs (rocky and sandy shores)", Cells = new[] { "realworld:wetsand-*" }, MinM = -20, MaxM = 20, MinT = 4, MaxT = 26, MinRain = 0, Islands = true },
            new Row { Domain = "thecritterpack", Match = "snail-*", Name = "garden snails (the brown garden snail is introduced and everywhere)", MinM = -50, MaxM = 1500, MinT = 4, MaxT = 26, MinRain = 0.2f, Islands = true },
            new Row { Domain = "thecritterpack", Match = "isopod-woodlouse", Name = "woodlice (introduced pill bugs and sow bugs)", MinM = -50, MaxM = 2500, MinT = 0, MaxT = 30, MinRain = 0.1f, Islands = true },
        };

        // -------------------------------------------------------------------------------------------------------------------

        static readonly HashSet<string> domains = new HashSet<string>(Domains);
        /// <summary>The entity types let in, by code, and their rows.</summary>
        static readonly Dictionary<AssetLocation, Row> allowed = new Dictionary<AssetLocation, Row>();
        /// <summary>Types of the supported mods that are shut out: a try of one (a companion of an allowed herd) is refused.</summary>
        static readonly HashSet<AssetLocation> shut = new HashSet<AssetLocation>();
        static ICoreServerAPI sapi;
        static TerrainModel model;

        /// <summary>Lets go of the server and the terrain model when the world closes, so they can be collected.</summary>
        internal static void Release()
        {
            allowed.Clear(); shut.Clear(); present.Clear();
            sapi = null; model = null;
        }

        /// <summary>The supported domains with entity types loaded (their mod is installed).</summary>
        static readonly SortedSet<string> present = new SortedSet<string>();

        /// <summary>Whether a Fauna of the Stone Age module is installed (its mod id is its domain).</summary>
        public static bool Loaded(ICoreServerAPI api, string modid) => api.ModLoader.IsModEnabled(modid);

        static Row RowFor(AssetLocation code)
        {
            foreach (var r in Rows)
                if (r.Domain == code.Domain && (r.Match != null ? WildcardUtil.Match(r.Match, code.Path)
                    : code.Path.EndsWith("-" + r.Token) || code.Path.Contains("-" + r.Token + "-"))) return r;
            return null;
        }

        /// <summary>The supported mods' species let in (their elevation, climate and range) and the rest shut out. Returns
        /// (let in, shut out) in entity types.</summary>
        public static (int allowed, int denied) Apply(ICoreServerAPI api, WorldParams wp, int sea, int top)
        {
            sapi = api;
            model = api.ModLoader.GetModSystem<RealWorldSystem>()?.Model;
            allowed.Clear(); shut.Clear(); present.Clear();
            int a = 0, d = 0;
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                var sc = type.Server?.SpawnConditions;
                if (type.Code == null || !domains.Contains(type.Code.Domain)) continue;
                present.Add(type.Code.Domain);
                Row r = RowFor(type.Code);
                // the young and mates (no spawn conditions of their own) come through the try handler one by one as companions of a
                // herd: they get the same decision as their adults (a row: its range; none: shut out), or a herd whose leader was
                // refused would spawn as young only
                if (sc == null || (sc.Worldgen == null && sc.Runtime == null))
                {
                    if (r != null) allowed[type.Code] = r; else shut.Add(type.Code);
                    continue;
                }
                if (r == null)
                {
                    shut.Add(type.Code);
                    if (sc.Runtime != null) { sc.Runtime.Chance = 0; sc.Runtime.MaxQuantity = 0; }
                    if (sc.Worldgen != null) sc.Worldgen.TriesPerChunk = NatFloat.createUniform(0f, 0f);
                    d++;
                    continue;
                }
                float minY = r.MinM <= -9999 ? -1 : Wildlife.RelativeY(r.MinM, wp, sea, top);
                float maxY = r.MaxM >= 1e5 ? 99f : Wildlife.RelativeY(r.MaxM, wp, sea, top);
                bool sea0 = r.MaxM <= 0;   // at sea: the module's own depth band stays
                Wildlife.Edit(sc, c =>
                {
                    if (!sea0) { c.MinY = minY; c.MaxY = maxY; }
                    if (r.Wider > 0) { c.MinTemp -= r.Wider; c.MaxTemp += r.Wider; }
                    if (r.MinT.HasValue) c.MinTemp = r.MinT.Value;
                    if (r.MaxT.HasValue) c.MaxTemp = r.MaxT.Value;
                    if (r.MinRain.HasValue) c.MinRain = r.MinRain.Value;
                    if (r.MaxRain.HasValue) c.MaxRain = r.MaxRain.Value;
                    if (r.MinForest.HasValue) c.MinForest = r.MinForest.Value;
                    if (r.MaxForest.HasValue) c.MaxForest = r.MaxForest.Value;
                    if (r.MaxShrubs.HasValue) c.MaxShrubs = r.MaxShrubs.Value;
                });
                if (r.Cells != null) AddCells(sc, r.Cells);
                allowed[type.Code] = r;
                a++;
            }
            if (allowed.Count > 0 || shut.Count > 0) api.Event.OnTrySpawnEntity += InRange;
            return (a, d);
        }

        /// <summary>Adds block codes to a type's spawn cells (worldgen and runtime).</summary>
        static void AddCells(SpawnConditions sc, string[] cells)
        {
            foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc.Worldgen, sc.Runtime })
            {
                if (b?.InsideBlockCodes == null) continue;
                var codes = new List<AssetLocation>(b.InsideBlockCodes);
                foreach (string s in cells) { var l = new AssetLocation(s); if (!codes.Exists(x => x.Equals(l))) codes.Add(l); }
                b.InsideBlockCodes = codes.ToArray();
            }
        }

        /// <summary>Each spawn try of a species with a range: no spawn outside its boxes.</summary>
        static bool InRange(IBlockAccessor ba, ref EntityProperties properties, Vec3d pos, long herdId)
        {
            if (properties?.Code != null && shut.Contains(properties.Code)) return false;
            if (properties?.Code == null || pos == null || model == null || !allowed.TryGetValue(properties.Code, out Row r)) return true;
            if (r.RiverShare < 1 && ba != null)
            {
                var b = ba.GetBlock(new BlockPos((int)pos.X, (int)pos.Y, (int)pos.Z));
                if (b?.Code?.Path != null && b.Code.Path.StartsWith("riverwater") && DensityPlan.Uniform(herdId) >= r.RiverShare) return false;
            }
            if (r.Range.Length == 0 && (r.Islands || !r.Land)) return true;
            model.ToGeo(pos.X, pos.Z, out double lat, out double lon);
            if (r.Land && !r.Islands) foreach (var b in ChannelIslands) if (b.Has(lat, lon)) return false;
            if (r.Range.Length == 0) return true;
            foreach (var b in r.Range) if (b.Has(lat, lon)) return true;
            return false;
        }

        /// <summary>Whether an entity code is a supported mod's species let in (for /rw wildlife).</summary>
        public static bool IsAllowed(AssetLocation code) => code != null && allowed.ContainsKey(code);

        /// <summary>For /rw wildlife: which supported mods are installed and what they bring here.</summary>
        public static string Summary()
        {
            if (sapi == null) return "";
            var sb = new System.Text.StringBuilder();
            var names = new SortedSet<string>();
            foreach (var r in allowed.Values) names.Add(r.Domain + ": " + r.Name);
            sb.AppendLine(present.Count == 0 ? "animal mods: none of the supported ones installed (Fauna of the Stone Age, Hieronymus's reptiles, the Critters Pack)" : "animal mods (their domains): " + string.Join(", ", present));
            foreach (var n in names) sb.AppendLine("  lets in " + n);
            // the check: loaded animals of these mods that should not be here (shut out, or outside their range)
            int shut = 0, outside = 0;
            var odd = new SortedSet<string>();
            foreach (var e in sapi.World.LoadedEntities.Values)
            {
                if (e.Code == null || !domains.Contains(e.Code.Domain) || !e.Alive || e.WatchedAttributes.GetBool("rwzoo")) continue;
                if (!allowed.TryGetValue(e.Code, out Row r))
                {
                    if (e.Properties?.Server?.SpawnConditions != null) { shut++; odd.Add(e.Code.ToString()); }
                    continue;
                }
                EntityProperties p = e.Properties;
                if ((r.Range.Length > 0 || (r.Land && !r.Islands)) && !InRange(null, ref p, e.Pos.XYZ, 0)) { outside++; odd.Add(e.Code + " (outside its range)"); }
            }
            if (present.Count > 0) sb.AppendLine($"  loaded and not meant to be here: {shut} shut-out, {outside} outside their range" + (odd.Count > 0 ? ": " + string.Join(", ", odd) : ""));
            return sb.ToString().TrimEnd();
        }
    }
}
