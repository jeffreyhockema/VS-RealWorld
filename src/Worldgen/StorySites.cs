using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using HarmonyLib;
using Newtonsoft.Json;
using RealWorld.Data;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;
using Vintagestory.ServerMods;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Vanilla's story locations (the village, Tobias' cave, the Resonance Archives, the lazaret, the devastation area, the
    /// treasure hunter) on real ground (docs/GAMEPLAY.md, "Structures and spawn"). Vanilla puts the surface ones at sea
    /// level after forcing flat land, and the archive at the world's floor under a high plateau; our terrain ignores the
    /// forced landforms, so they ended up hundreds of blocks inside the hills. Here:
    /// <list type="bullet">
    /// <item>where: vanilla's own offsets from the spawn (or from the location each depends on) are drawn as vanilla draws
    /// them, then the best free site is searched around that spot, within vanilla's range plus a quarter: dry, off roads
    /// and town ruins, and fitting the place (the village on a flat valley floor by water, Tobias in a quiet valley away
    /// from roads, the archive under a mountain, the devastation area away from towns);</item>
    /// <item>surface locations sit on a level pad cut and filled into the ground (<see cref="Pads"/>, in the terrain pass)
    /// at the height their schematic expects the ground; the archive sits as deep under its entrance as vanilla's does
    /// under a high plateau, and vanilla's own entrance hook builds its stairs up to the real surface;</item>
    /// <item>the story's own hints (the locator maps, Tobias' translocator, the devastation effects) all read the
    /// location vanilla stores, so they lead to the new spots.</item>
    /// </list>
    /// Only Real World worlds, and only when a location is first chosen; worlds made before keep theirs.
    /// </summary>
    public static class StorySites
    {
        public const string SaveKey = "realworld-storysites";

        /// <summary>One placed story location (saved with the world).</summary>
        public sealed class Site
        {
            public string Code;
            public int CX, CZ;
            /// <summary>The schematic's footprint (inclusive corners).</summary>
            public int X0, Z0, X1, Z1;
            /// <summary>The pad's ground height (top block) and blend margin; no pad for underground locations.</summary>
            public bool Pad;
            public int Level, Margin;
            /// <summary>The schematic's lowest y.</summary>
            public int Y1;
            /// <summary>The archive's entrance (where its stairs come up), or the centre.</summary>
            public int EX, EZ;
            public double Score;
            public string Why;
        }

        /// <summary>The ground (y of the top block) at a place: a story location's pad, or the terrain model's.</summary>
        public static int GroundAt(double x, double z)
        {
            foreach (var s in sites)
                if (s.Pad && x >= s.X0 && x <= s.X1 && z >= s.Z0 && z <= s.Z1) return s.Level;
            return (check?.Model ?? rw?.Model)?.TopY(x, z) ?? 0;
        }

        static Harmony harmony;
        static ICoreServerAPI sapi;
        static RealWorldSystem rw;
        static SiteCheck check;
        static Places places;
        static volatile bool active;
        static volatile Site[] sites = Array.Empty<Site>();
        /// <summary>The saved list is there but could not be read: it is never overwritten with a partial one.</summary>
        static volatile bool loadFailed;

        static AccessTools.FieldRef<GenStoryStructures, LCGRandom> fStrucRand;
        static AccessTools.FieldRef<WorldGenStoryStructure, BlockSchematicPartial> fSchematic;
        static AccessTools.FieldRef<GenStoryStructures, bool> fFailed;

        /// <summary>The story locations placed in this world (empty in other worlds).</summary>
        public static IReadOnlyList<Site> Sites => sites;

        // the schematic's ground (top block of the pad) above its lowest layer, for surface locations: vanilla puts them at
        // sea level + offset on "veryflat" land, whose ground is about 2 blocks above sea level
        const int VanillaGroundAboveSea = 2;
        // the archive: vanilla's floor at y 1 under a high plateau about 190 high: its entrance hook (at 121, 70, 161 in
        // the schematic) climbs about 116 blocks to the surface, and about 88 blocks of rock cover its roof
        const int ArchiveBelowEntrance = 189, ArchiveMinCover = 20;

        public static void Enable(ICoreServerAPI api, RealWorldSystem system, SiteCheck sitecheck)
        {
            sapi = api; rw = system; check = sitecheck;
            sites = Array.Empty<Site>();
            // the saved sites first: vanilla's InitWorldGen may add a location (a story structure new to this world, or one
            // a crashed first session never got to) before our postfix runs, and that must add to the list, not replace it
            Load();
            places = Places.Load(api);
            try
            {
                fStrucRand = AccessTools.FieldRefAccess<GenStoryStructures, LCGRandom>("strucRand");
                fSchematic = AccessTools.FieldRefAccess<WorldGenStoryStructure, BlockSchematicPartial>("schematicData");
                fFailed = AccessTools.FieldRefAccess<GenStoryStructures, bool>("FailedToGenerateLocation");
                harmony ??= new Harmony("realworld.storysites");
                var t = typeof(GenStoryStructures);
                harmony.Patch(AccessTools.Method(t, "TryAddStoryLocation") ?? throw new MissingMethodException(t.FullName, "TryAddStoryLocation"),
                    prefix: new HarmonyMethod(typeof(StorySites), nameof(TryAddPrefix)));
                harmony.Patch(AccessTools.Method(t, nameof(GenStoryStructures.InitWorldGen)) ?? throw new MissingMethodException(t.FullName, "InitWorldGen"),
                    postfix: new HarmonyMethod(typeof(StorySites), nameof(InitWorldGenPostfix)));
                active = true;
            }
            catch (Exception e)
            {
                api.Logger.Error("Real World: story locations could not be hooked ({0}); they generate as in vanilla (buried under real hills).", e.Message);
                Disable();
            }
        }

        public static void Disable()
        {
            active = false;
            harmony?.UnpatchAll("realworld.storysites");
            harmony = null;
            sites = Array.Empty<Site>();
            loadFailed = false;
            sapi = null; rw = null; check = null;
        }

        // ------------------------------------------------------------------ the pads, in the terrain pass

        /// <summary>Cuts and fills the story locations' pads in a chunk column (terrain pass, after the soil layers).</summary>
        public static void ApplyPads(IChunkColumnGenerateRequest request)
        {
            var list = sites;
            if (list.Length == 0) return;
            int bx0 = request.ChunkX * 32, bz0 = request.ChunkZ * 32;
            var mc = request.Chunks[0].MapChunk;
            Keep keep = null;
            foreach (var s in list)
            {
                if (!s.Pad || !Pads.Touches(s.X0, s.Z0, s.X1, s.Z1, s.Margin, bx0, bz0, bx0 + 31, bz0 + 31)) continue;
                keep ??= new Keep(check, bx0, bz0);
                for (int lz = 0; lz < 32; lz++)
                    for (int lx = 0; lx < 32; lx++)
                    {
                        int x = bx0 + lx, z = bz0 + lz;
                        int i2 = lz * 32 + lx;
                        int h = mc.WorldGenTerrainHeightMap[i2];
                        int target = Pads.Target(x, z, s.X0, s.Z0, s.X1, s.Z1, s.Level, s.Margin, h);
                        if (target == h) continue;
                        // the blend margin (not the footprint, which the location's schematic covers) leaves whatever was
                        // built there alone: a ruin's walls or a bridge deck standing above the ground, a road, a railway or
                        // a tunnel; cutting under them would leave them floating, a fill would bury them
                        bool inMargin = x < s.X0 || x > s.X1 || z < s.Z0 || z > s.Z1;
                        if (inMargin && (mc.RainHeightMap[i2] != h || keep.At(x, z))) continue;
                        Pads.ReshapeColumn(request.Chunks, lx, lz, target);
                    }
            }
        }

        /// <summary>What a pad's blend margin must not reshape in one chunk: roads, railways, bridges, tunnels and town ruins.</summary>
        sealed class Keep
        {
            readonly SiteCheck check;
            readonly RoadLines roads;
            readonly RoadSet near = new RoadSet();
            readonly bool buildings;

            public Keep(SiteCheck check, int bx0, int bz0)
            {
                this.check = check;
                roads = check?.Model?.Roads;
                roads?.Candidates(bx0 - 4, bz0 - 4, bx0 + 35, bz0 + 35, near);
                buildings = check != null && check.BuildingsIn(bx0, bz0, bx0 + 31, bz0 + 31, 3) > 0;
            }

            public bool At(int x, int z)
            {
                if (near.Count > 0)
                {
                    double px = x + 0.5, pz = z + 0.5;
                    if (roads.Query(px, pz, near, out var g) && g.D <= g.HalfWidth + 1) return true;
                    if (roads.Query(px, pz, near, out var b, RoadLines.Kind.Bridge) && b.D <= b.HalfWidth + 1) return true;
                    if (roads.Query(px, pz, near, out var t, RoadLines.Kind.Tunnel) && t.D <= t.HalfWidth + 1) return true;
                }
                return buildings && check.BuildingsIn(x, z, x, z, 2) > 0;
            }
        }

        // ------------------------------------------------------------------ vanilla's hooks

        /// <summary>What a story location is placed from, for messages: "spawn" means the world's centre unless a spawn is already set (vanilla's own anchor at world start).</summary>
        static string AnchorName(WorldGenStoryStructure s) =>
            s.DependsOnStructure == "spawn" ? (sapi?.WorldManager.SaveGame.DefaultSpawn != null ? "the spawn" : "the world's centre") : "the " + s.DependsOnStructure;

        /// <summary>In place of vanilla's TryAddStoryLocation: the same draws, then a site on real ground.</summary>
        static bool TryAddPrefix(GenStoryStructures __instance, WorldGenStoryStructure storyStructure)
        {
            if (!active || sapi == null) return true;
            try
            {
                int ax, az, dirX;
                StoryStructureLocation dep = null;
                if (storyStructure.DependsOnStructure == "spawn")
                {
                    var sp = sapi.WorldManager.SaveGame.DefaultSpawn;
                    if (sp != null) { ax = sp.x; az = sp.z; }
                    else { ax = sapi.WorldManager.MapSizeX / 2; az = sapi.WorldManager.MapSizeZ / 2; }
                }
                else
                {
                    if (string.IsNullOrEmpty(storyStructure.DependsOnStructure)) return true; // vanilla's own error path
                    dep = __instance.Structures.Get(storyStructure.DependsOnStructure);
                    // the location it is placed from was skipped (no room for it in this world): so is this one
                    if (dep == null) { Skip(__instance, storyStructure, $"it is placed from {storyStructure.DependsOnStructure}, which this world does not have"); return false; }
                    ax = dep.CenterPos.X; az = dep.CenterPos.Z;
                }
                // vanilla's draws, in vanilla's order
                var rand = fStrucRand(__instance);
                dirX = dep?.DirX ?? (rand.NextFloat() > 0.5 ? -1 : 1);
                if (dirX == 0) dirX = 1;
                int dirZ = rand.NextFloat() > 0.5 ? -1 : 1;
                int dx = storyStructure.MinSpawnDistX + rand.NextInt(storyStructure.MaxSpawnDistX + 1 - storyStructure.MinSpawnDistX);
                int dz = storyStructure.MinSpawnDistZ + rand.NextInt(storyStructure.MaxSpawnDistZ + 1 - storyStructure.MinSpawnDistZ);

                var sch = fSchematic(storyStructure);
                var site = Choose(storyStructure, sch, ax, az, dirX, dirZ, dx, dz, Others(__instance, storyStructure), out int usedDirX);
                if (site == null)
                {
                    Skip(__instance, storyStructure, FormattableString.Invariant(
                        $"no free site on real ground (dry, above sea level, off roads and ruins, clear of the other story locations) within {check.Model.P.RadiusKm * 1000 - EdgeKeepOff:0} m of this world's centre (radius {check.Model.P.RadiusKm:0.#} km; vanilla wants it {Range(storyStructure.MinSpawnDistX, storyStructure.MaxSpawnDistX)} east-west and {Range(storyStructure.MinSpawnDistZ, storyStructure.MaxSpawnDistZ)} north-south of {AnchorName(storyStructure)})"));
                    return false;
                }
                int x1 = site.CX - sch.SizeX / 2, z1 = site.CZ - sch.SizeZ / 2;
                var loc = new StoryStructureLocation
                {
                    Code = storyStructure.Code,
                    CenterPos = new BlockPos(site.CX, site.Y1, site.CZ, 0),
                    Location = new Cuboidi(x1, site.Y1, z1, x1 + sch.SizeX, site.Y1 + sch.SizeY, z1 + sch.SizeZ),
                    LandformRadius = storyStructure.LandformRadius,
                    GenerationRadius = storyStructure.GenerationRadius,
                    DirX = usedDirX,
                    SkipGenerationFlags = storyStructure.SkipGenerationFlags
                };
                ApplyHeights(storyStructure, loc, site);
                __instance.Structures.Set(storyStructure.Code, loc);
                __instance.StoryStructureInstancesDirty = true;
                var list = sites.Where(s => s.Code != site.Code).ToList();
                list.Add(site);
                sites = list.ToArray();
                Save();
                sapi.Logger.Notification("Real World: story location {0}: {1}", site.Code, Describe(site));
                return false;
            }
            catch (Exception e)
            {
                sapi.Logger.Error("Real World: could not place story location {0} on real ground ({1}); vanilla places it.", storyStructure?.Code, e);
                return true;
            }
        }

        /// <summary>
        /// Leaves a story location out of this world, as vanilla does one it cannot place (its "failed to generate" flag, so
        /// /wgen story listmissing names it and an admin is told on joining): one log line says why, and that
        /// /wgen story setpos places it by hand. Vanilla does not try again (the location is on its attempted list).
        /// </summary>
        static void Skip(GenStoryStructures gen, WorldGenStoryStructure s, string why)
        {
            if (fFailed != null) fFailed(gen) = true;
            sapi.Logger.Warning("Real World: story location {0} skipped: {1}. /wgen story setpos {0} places it by hand.", s.Code, why);
        }

        /// <summary>The story locations already in the world (centre and the room each keeps around it), for spacing.</summary>
        static List<(int X, int Z, int R)> Others(GenStoryStructures gen, WorldGenStoryStructure self)
        {
            var list = new List<(int, int, int)>();
            foreach (var cfg in gen.scfg?.Structures ?? Array.Empty<WorldGenStoryStructure>())
            {
                if (cfg.Code == self.Code) continue;
                var loc = gen.Structures.Get(cfg.Code);
                if (loc?.CenterPos == null) continue;
                list.Add((loc.CenterPos.X, loc.CenterPos.Z, Room(cfg)));
            }
            return list;
        }

        /// <summary>The room a story location keeps around its centre: its forced landform or generation radius (the
        /// devastation area's blight), or half its footprint's diagonal if larger.</summary>
        static int Room(WorldGenStoryStructure s)
        {
            var sch = fSchematic(s);
            int half = sch == null ? 0 : (int)Math.Ceiling(Math.Sqrt(sch.SizeX * (double)sch.SizeX + sch.SizeZ * (double)sch.SizeZ) / 2);
            return Math.Max(half, Math.Max(s.LandformRadius, s.GenerationRadius));
        }

        /// <summary>Whether a centre keeps clear of the other story locations (their rooms and this one's do not meet).</summary>
        static bool Spaced(int cx, int cz, int room, List<(int X, int Z, int R)> others)
        {
            foreach (var o in others)
            {
                double dx = cx - o.X, dz = cz - o.Z, need = room + o.R;
                if (dx * dx + dz * dz < need * need) return false;
            }
            return true;
        }

        /// <summary>Whether a centre is in the playable part of the world: inside the radius, clear of its edge's slope to the
        /// open sea (the test <see cref="Evaluate"/> makes).</summary>
        static bool Playable(int cx, int cz) => check.Model.DistanceFromCenter(cx, cz) <= check.Model.P.RadiusKm * 1000 - EdgeKeepOff;

        /// <summary>How far (blocks) a story location's centre keeps from the world's radius.</summary>
        const int EdgeKeepOff = 3000;

        /// <summary>After vanilla's InitWorldGen (which reloads saved locations with their heights reset): the heights again.</summary>
        static void InitWorldGenPostfix(GenStoryStructures __instance)
        {
            if (!active || sapi == null || __instance.scfg?.Structures == null) return;
            try
            {
                // the saved sites were read in Enable, before vanilla could add one
                foreach (var site in sites)
                {
                    var loc = __instance.Structures.Get(site.Code);
                    var cfg = __instance.scfg.Structures.FirstOrDefault(s => s.Code == site.Code);
                    if (loc == null || cfg == null) continue;
                    ApplyHeights(cfg, loc, site);
                }
                __instance.StoryStructureInstancesDirty = true;
                if (sites.Length > 0) sapi.Logger.Notification("Real World: {0} story locations on real ground ({1}).", sites.Length, string.Join(", ", sites.Select(s => s.Code)));
            }
            catch (Exception e)
            {
                sapi.Logger.Error("Real World: could not restore the story locations' heights ({0}).", e.Message);
            }
        }

        /// <summary>
        /// The heights vanilla reads when it places a location: surface ones go by a stored "world generation height" (as
        /// vanilla's treasure hunter does), so they sit on the pad and not at sea level; the archive by its stored y.
        /// </summary>
        static void ApplyHeights(WorldGenStoryStructure cfg, StoryStructureLocation loc, Site site)
        {
            var sch = fSchematic(cfg);
            int y1 = site.Y1;
            if (cfg.UseWorldgenHeight || cfg.Placement == EnumStructurePlacement.Surface)
            {
                cfg.UseWorldgenHeight = true;
                loc.WorldgenHeight = y1 - sch.OffsetY;
            }
            else if (cfg.Placement == EnumStructurePlacement.SurfaceRuin)
                loc.WorldgenHeight = y1 + sch.SizeY - sch.OffsetY;
            loc.CenterPos.Y = y1;
            loc.Location.Y1 = y1;
            loc.Location.Y2 = y1 + sch.SizeY;
        }

        // ------------------------------------------------------------------ choosing a site

        enum Kind { Village, Tobias, Archive, Lazaret, Devastation, Treasure, Surface, Underground }

        static Kind KindOf(WorldGenStoryStructure s) => s.Code switch
        {
            "village" => Kind.Village,
            "tobiascave" => Kind.Tobias,
            "resonancearchive" => Kind.Archive,
            "lazaret" => Kind.Lazaret,
            "devastationarea" => Kind.Devastation,
            "treasurehunter" => Kind.Treasure,
            _ => s.Placement == EnumStructurePlacement.Underground ? Kind.Underground : Kind.Surface
        };

        static int MaxRelief(Kind k) => k switch
        {
            Kind.Village or Kind.Tobias => 24,
            Kind.Devastation => 20,
            Kind.Lazaret or Kind.Surface => 16,
            Kind.Treasure => 6,
            _ => int.MaxValue
        };

        // past MaxRelief a site is still taken when nothing gentler is free (the Coast Range has few flat 200 m spots off the
        // rivers and roads), on a wider, blended pad, up to this much relief
        static int HardRelief(Kind k) => k == Kind.Treasure ? 16 : MaxRelief(k) == int.MaxValue ? int.MaxValue : MaxRelief(k) * 4;

        struct Candidate
        {
            public bool Ok;
            /// <summary>Within <see cref="MaxRelief"/>.</summary>
            public bool Strict;
            public double Score;
            public Site Site;
        }

        /// <summary>
        /// Where a location goes: the best free site within vanilla's range (plus slack) of its anchor; else vanilla's own spot,
        /// levelled, when that is in the playable world and clear of the other locations; else (a world too small for
        /// vanilla's distances, or the spot past its edge) the best free site anywhere in the playable world; else null
        /// (skipped). Every site is inside the playable world and keeps its room from the other locations.
        /// </summary>
        static Site Choose(WorldGenStoryStructure s, BlockSchematicPartial sch, int ax, int az, int dirX, int dirZ, int dx, int dz,
            List<(int X, int Z, int R)> others, out int usedDirX)
        {
            int room = Room(s);
            var kind = KindOf(s);
            int minX = Math.Min(s.MinSpawnDistX, s.MaxSpawnDistX), maxX = Math.Max(s.MinSpawnDistX, s.MaxSpawnDistX);
            int minZ = Math.Min(s.MinSpawnDistZ, s.MaxSpawnDistZ), maxZ = Math.Max(s.MinSpawnDistZ, s.MaxSpawnDistZ);
            double typX = (Math.Abs(minX) + Math.Abs(maxX)) / 2.0, typZ = (Math.Abs(minZ) + Math.Abs(maxZ)) / 2.0;
            double typical = Math.Sqrt(typX * typX + typZ * typZ);
            int slack = (int)Math.Clamp(0.25 * typical, 300, 2500);
            int step = (int)Math.Clamp(Math.Max(sch.SizeX, sch.SizeZ) * 0.75, 48, 200);
            var tries = new List<(int sx, int sz, bool flipped)> { (dirX, dirZ, false), (dirX, -dirZ, true), (-dirX, dirZ, true), (-dirX, -dirZ, true) };
            Candidate best = default;
            int bestDirX = dirX;
            foreach (var (sx, sz, flipped) in tries)
            {
                for (int ox = minX - slack; ox <= maxX + slack; ox += step)
                {
                    for (int oz = minZ - slack; oz <= maxZ + slack; oz += step)
                    {
                        int cx = ax + ox * sx, cz = az + oz * sz;
                        if (!Spaced(cx, cz, room, others)) continue;
                        bool outside = ox < minX || ox > maxX || oz < minZ || oz > maxZ;
                        double off = Math.Sqrt((ox - dx) * (double)(ox - dx) + (oz - dz) * (double)(oz - dz));
                        double penalty = off / 1500 + (outside ? 1 : 0) + (flipped ? 3 : 0);
                        // the costly checks (water, roads and ruins over the whole pad) only for a spot that could win
                        var c = Evaluate(kind, s, sch, cx, cz, ax, az, best.Ok ? best.Score + penalty : double.NegativeInfinity);
                        if (!c.Ok) continue;
                        double score = c.Score - penalty;
                        if (!best.Ok || score > best.Score)
                        {
                            best = c; best.Score = score; bestDirX = sx;
                            c.Site.Why += outside ? "; a little past vanilla's range" : "";
                        }
                    }
                }
                // a gentle site in vanilla's own directions wins; the others only when there is none (the sea, the world's edge)
                if (best.Ok && best.Strict) break;
            }
            usedDirX = bestDirX;
            if (best.Ok)
            {
                best.Site.Score = best.Score;
                best.Site.Why += $"; {DistanceText(best.Site.CX - ax, best.Site.CZ - az)} from {(s.DependsOnStructure == "spawn" ? "the spawn" : "the " + s.DependsOnStructure)} (vanilla: {Range(minX, maxX)} east-west, {Range(minZ, maxZ)} north-south)";
                return best.Site;
            }
            // nowhere free: vanilla's own spot, on a pad at its median height, if it is in the world
            int vx = ax + dx * dirX, vz = az + dz * dirZ;
            if (!Playable(vx, vz) || !Spaced(vx, vz, room, others))
            {
                var far = ChooseAnywhere(kind, s, sch, ax, az, vx, vz, room, others);
                if (far != null)
                {
                    usedDirX = far.CX >= ax ? 1 : -1;
                    far.Why += $"; {DistanceText(far.CX - ax, far.CZ - az)} from {AnchorName(s)}, vanilla's spot ({DistanceText(vx - ax, vz - az)}) being {(Playable(vx, vz) ? "taken by another story location" : "outside the playable world")}";
                }
                return far;
            }
            var site = NewSite(s, sch, vx, vz);
            var hs = check.HeightsIn(site.X0, site.Z0, site.X1, site.Z1, 8);
            site.Level = hs.Median;
            site.Margin = Math.Clamp((int)Math.Round(1.5 * hs.Relief) + 6, 8, 96);
            site.Pad = s.Placement != EnumStructurePlacement.Underground;
            site.Y1 = kind is Kind.Archive or Kind.Underground ? Math.Max(2, hs.Min - sch.SizeY - ArchiveMinCover) : SurfaceY1(s, sch, site.Level);
            site.Why = "no free site within reach: vanilla's own spot, levelled";
            return site;
        }

        /// <summary>
        /// The best free site anywhere in the playable world (a grid over its disc), the nearest to vanilla's spot
        /// (<paramref name="vx"/>, <paramref name="vz"/>) winning among equals; null when there is none.
        /// </summary>
        static Site ChooseAnywhere(Kind kind, WorldGenStoryStructure s, BlockSchematicPartial sch, int ax, int az, int vx, int vz, int room, List<(int X, int Z, int R)> others)
        {
            var model = check.Model;
            int r = (int)(model.P.RadiusKm * 1000) - EdgeKeepOff;
            if (r <= 0) return null;
            int ox = model.P.MapSizeX / 2, oz = model.P.MapSizeZ / 2;
            int step = Math.Max((int)Math.Clamp(Math.Max(sch.SizeX, sch.SizeZ) * 0.75, 48, 200), r / 15);
            Candidate best = default;
            for (int x = ox - r; x <= ox + r; x += step)
            {
                for (int z = oz - r; z <= oz + r; z += step)
                {
                    if (!Playable(x, z) || !Spaced(x, z, room, others)) continue;
                    double off = Math.Sqrt((x - vx) * (double)(x - vx) + (z - vz) * (double)(z - vz));
                    double penalty = off / 1500;
                    var c = Evaluate(kind, s, sch, x, z, ax, az, best.Ok ? best.Score + penalty : double.NegativeInfinity);
                    if (!c.Ok) continue;
                    double score = c.Score - penalty;
                    if (!best.Ok || score > best.Score) { best = c; best.Score = score; }
                }
            }
            if (!best.Ok) return null;
            best.Site.Score = best.Score;
            best.Site.Why += "; outside vanilla's range: the world has no room for it there";
            return best.Site;
        }

        static string Range(int a, int b) => FormattableString.Invariant($"{a / 1000.0:0.#}–{b / 1000.0:0.#} km");

        static Site NewSite(WorldGenStoryStructure s, BlockSchematicPartial sch, int cx, int cz)
        {
            int x0 = cx - sch.SizeX / 2, z0 = cz - sch.SizeZ / 2;
            return new Site { Code = s.Code, CX = cx, CZ = cz, X0 = x0, Z0 = z0, X1 = x0 + sch.SizeX - 1, Z1 = z0 + sch.SizeZ - 1, EX = cx, EZ = cz };
        }

        /// <summary>A surface location's lowest y for a pad at ground height <paramref name="level"/>.</summary>
        static int SurfaceY1(WorldGenStoryStructure s, BlockSchematicPartial sch, int level)
        {
            if (s.UseWorldgenHeight) return level + sch.OffsetY;                       // vanilla: the ground + offset
            if (s.Placement == EnumStructurePlacement.SurfaceRuin) return level - sch.SizeY + sch.OffsetY; // its top at the ground
            return level - VanillaGroundAboveSea + sch.OffsetY;                         // vanilla: sea level + offset, ground ~2 above
        }

        /// <summary>A site's fit (higher is better), or not Ok when it cannot take the location or cannot score above <paramref name="beat"/>.</summary>
        static Candidate Evaluate(Kind kind, WorldGenStoryStructure s, BlockSchematicPartial sch, int cx, int cz, int ax, int az, double beat)
        {
            var model = check.Model;
            var none = default(Candidate);
            var site = NewSite(s, sch, cx, cz);
            if (!Playable(cx, cz)) return none;
            int sea = model.SeaLevel;
            bool under = kind is Kind.Archive or Kind.Underground;
            // a quick look first: corners, edges and centre
            var quick = check.HeightsIn(site.X0, site.Z0, site.X1, site.Z1, Math.Max(sch.SizeX, sch.SizeZ) / 2);
            if (!quick.InData || quick.Min < sea + 2) return none;
            if (!under && quick.Relief > HardRelief(kind)) return none;
            if (kind == Kind.Treasure && Math.Sqrt((cx - ax) * (double)(cx - ax) + (cz - az) * (double)(cz - az)) < 200) return none;
            var hs = check.HeightsIn(site.X0, site.Z0, site.X1, site.Z1, Math.Clamp(Math.Max(sch.SizeX, sch.SizeZ) / 12, 4, 16));
            if (!hs.InData || hs.Min < sea + 2) return none;
            double score;
            var why = new StringBuilder();
            if (under)
            {
                // the entrance: where vanilla's hook builds the stairs up (the archive's hook block), on gentle free ground
                if (kind == Kind.Archive) { site.EX = site.X0 + 121; site.EZ = site.Z0 + 161; }
                var ent = check.HeightsIn(site.EX - 8, site.EZ - 8, site.EX + 8, site.EZ + 8, 4);
                if (!ent.InData || ent.Relief > 6) return none;
                int gE = check.TopAt(site.EX, site.EZ);
                int y1 = Math.Min(gE - ArchiveBelowEntrance, hs.Min - sch.SizeY - ArchiveMinCover);
                y1 = Math.Max(2, y1);
                if (y1 + sch.SizeY > hs.Min - ArchiveMinCover / 2) return none; // too low ground to bury it
                site.Y1 = y1;
                // a mountain: high ground standing above its surroundings
                double ring = RingMean(cx, cz, 1500, 16);
                double prominence = hs.Mean - ring;
                score = Math.Clamp(prominence / 40, -2, 6) + (gE - sea) / 250.0 - ent.Relief / 3.0;
                why.Append(FormattableString.Invariant($"under high ground {hs.Mean - sea + 1:0} m up, {prominence:0} m above its surroundings; entrance on gentle ground at {gE - sea + 1} m, archive floor {gE - y1} blocks below it"));
                string peak = NearPlace(cx, cz, 3000, "peak");
                if (peak != null) { score += 2; why.Append($"; by {peak}"); }
                if (score <= beat || !check.Free(site.EX - 10, site.EZ - 10, site.EX + 10, site.EZ + 10, 0, out _)) return none;
            }
            else
            {
                if (hs.Relief > HardRelief(kind)) return none;
                int margin = Math.Clamp((int)Math.Round(1.5 * hs.Relief) + 6, 8, 96);
                site.Pad = true;
                site.Level = hs.Median;
                site.Margin = margin;
                site.Y1 = SurfaceY1(s, sch, site.Level);
                double valley = RingMean(cx, cz, 500, 12) - hs.Mean;
                why.Append($"ground {hs.Median - sea + 1} m, {hs.Relief} m of relief levelled");
                switch (kind)
                {
                    case Kind.Village:
                    {
                        int towns = check.BuildingsIn(site.X0, site.Z0, site.X1, site.Z1, 500);
                        score = -hs.Relief / 3.0 + Math.Clamp(valley / 15, -2, 3) + (towns == 0 ? 1 : 0);
                        if (score + 1.5 <= beat) return none;
                        double water = check.FreshWaterDistance(cx, cz, Math.Max(sch.SizeX, sch.SizeZ) / 2 + 300);
                        score += double.IsInfinity(water) ? 0 : 1.5;
                        why.Append(valley > 10 ? FormattableString.Invariant($"; a valley floor {valley:0} m below its surroundings") : "; open flat ground");
                        if (!double.IsInfinity(water)) why.Append("; fresh water close by");
                        break;
                    }
                    case Kind.Tobias:
                    {
                        bool roadNear = AnyRoadNear(cx, cz, Math.Max(sch.SizeX, sch.SizeZ) / 2 + 350);
                        int towns = check.BuildingsIn(site.X0, site.Z0, site.X1, site.Z1, 800);
                        score = -hs.Relief / 4.0 + Math.Clamp(valley / 10, -2, 4) + (roadNear ? 0 : 2) + (towns == 0 ? 1 : 0);
                        if (score + 0.5 <= beat) return none;
                        double water = check.FreshWaterDistance(cx, cz, Math.Max(sch.SizeX, sch.SizeZ) / 2 + 400);
                        score += double.IsInfinity(water) ? 0 : 0.5;
                        why.Append(valley > 10 ? FormattableString.Invariant($"; a quiet valley {valley:0} m below its surroundings") : "; quiet ground");
                        if (!roadNear) why.Append(", no road within 350 m");
                        break;
                    }
                    case Kind.Devastation:
                    {
                        int towns = check.BuildingsIn(site.X0, site.Z0, site.X1, site.Z1, s.GenerationRadius > 0 ? s.GenerationRadius : 700);
                        score = -hs.Relief / 4.0 - towns / 20.0 - (AnyRoadNear(cx, cz, 400) ? 1 : 0);
                        why.Append(towns == 0 ? "; no town within its blight" : $"; {towns} buildings within its blight");
                        break;
                    }
                    case Kind.Treasure:
                    {
                        score = -hs.Relief + (AnyRoadNear(cx, cz, 100) ? 0 : 0.5);
                        break;
                    }
                    default:
                    {
                        int towns = check.BuildingsIn(site.X0, site.Z0, site.X1, site.Z1, 300);
                        score = -hs.Relief / 3.0 + (towns == 0 ? 1 : 0);
                        break;
                    }
                }
            }
            bool strict = under || hs.Relief <= MaxRelief(kind);
            // steeper than wanted: a heavy cost, so any gentle free site wins over it
            if (!strict) { score -= 4 + (hs.Relief - MaxRelief(kind)) / 4.0; why.Append("; steeper than wanted (no gentler free ground in reach), on a wide blended pad"); }
            // free over the whole blend margin too: the pad reshapes all of it (ApplyPads leaves anything built there alone,
            // which would stand on a step)
            if (!under && (score <= beat || !check.Free(site.X0, site.Z0, site.X1, site.Z1, site.Margin, out _))) return none;
            string place = NearPlace(cx, cz, 40000, null);
            if (place != null) why.Append("; ").Append(place);
            site.Why = why.ToString();
            return new Candidate { Ok = true, Strict = strict, Score = score, Site = site };
        }

        static double RingMean(int cx, int cz, double r, int n)
        {
            var model = check.Model;
            double sum = 0; int k = 0;
            for (int i = 0; i < n; i++)
            {
                double a = 2 * Math.PI * i / n;
                double h = model.ElevationAt(cx + Math.Cos(a) * r, cz + Math.Sin(a) * r, out bool ok, out double lat, out double lon);
                if (!ok) continue;
                sum += model.TopOf(model.Halves(h, model.InBasinGeo(lat, lon))); k++;
            }
            return k == 0 ? check.TopAt(cx, cz) : sum / k;
        }

        /// <summary>Whether any road or railway is in the map buckets within about r blocks (a coarse, cheap look).</summary>
        static bool AnyRoadNear(int cx, int cz, int r)
        {
            var roads = check.Model.Roads;
            if (roads == null) return false;
            var set = new RoadSet();
            roads.Candidates(cx - r, cz - r, cx + r, cz + r, set);
            return set.Count > 0;
        }

        /// <summary>"3.2 km SW of Alsea" for the nearest named place (of a type, or any) within a distance; null for none.</summary>
        static string NearPlace(int x, int z, double within, string type)
        {
            if (places == null) return null;
            var model = check.Model;
            string best = null; double bestD = within;
            foreach (var p in places.All)
            {
                if (type != null && p.Type != type) continue;
                model.ToBlock(p.Lat, p.Lon, out double px, out double pz);
                double d = Math.Sqrt((px - x) * (px - x) + (pz - z) * (pz - z));
                if (d < bestD) { bestD = d; best = type != null ? p.Name : FormattableString.Invariant($"{d / 1000:0.0} km {Places.Compass(x - px, z - pz)} of {p.Name}"); }
            }
            return best;
        }

        static string DistanceText(int dx, int dz) => FormattableString.Invariant($"{Math.Sqrt(dx * (double)dx + dz * (double)dz) / 1000:0.0} km {Places.Compass(dx, dz)}");

        public static string Describe(Site s)
        {
            var model = check?.Model ?? rw?.Model;
            string geo = "";
            if (model != null)
            {
                model.ToGeo(s.CX + 0.5, s.CZ + 0.5, out double lat, out double lon);
                geo = FormattableString.Invariant($" ({lat:0.#####}, {lon:0.#####})");
            }
            return $"centre {s.CX}, {s.CZ}{geo}, " + (s.Pad ? $"pad at y {s.Level} (±{s.Margin} blend), " : $"floor y {s.Y1}, entrance {s.EX}, {s.EZ}, ") + $"schematic from y {s.Y1}: {s.Why}";
        }

        // ------------------------------------------------------------------ saved with the world

        static void Save()
        {
            // a saved list that could not be read stays as it is: writing ours would drop every site in it for good
            if (loadFailed) { sapi.Logger.Warning("Real World: the story locations are not saved this session (the saved list could not be read; it is kept as it is)."); return; }
            try { sapi.WorldManager.SaveGame.StoreData(SaveKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(sites))); }
            catch (Exception e) { sapi.Logger.Error("Real World: could not save the story locations ({0}).", e.Message); }
        }

        static void Load()
        {
            loadFailed = false;
            byte[] data = sapi.WorldManager.SaveGame.GetData(SaveKey);
            if (data == null) return;
            try { sites = (JsonConvert.DeserializeObject<Site[]>(Encoding.UTF8.GetString(data)) ?? Array.Empty<Site>()).Where(s => s?.Code != null).ToArray(); }
            catch (Exception e)
            {
                loadFailed = true;
                sapi.Logger.Error("Real World: could not read the saved story locations ({0}); they are not re-levelled this session, and the saved list is left as it is.", e.Message);
            }
        }
    }
}
