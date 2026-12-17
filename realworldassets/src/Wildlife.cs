using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using RealWorld;
using RealWorld.Worldgen;

namespace RealWorldAssets
{
    /// <summary>
    /// Lets vanilla's elk and Oregon's fish spawn in Real World worlds, widens deer, fox, black bear and feral pig to California's
    /// warmer lowlands, and spawns the black-tailed jackrabbit (docs/GAMEPLAY.md, "Wildlife"), when Real World -
    /// Oregon is installed (<see cref="AssetPackSystem"/>). Their vanilla spawn
    /// climates are colder than Oregon (elk -14 to -2 °C, salmon at most 0 °C, trout at most 3 °C), so they never appear.
    /// The entity types' spawn conditions are edited in memory, once, only when the world is a Real World world; vanilla
    /// worlds never reach this code, and no asset file is patched. Sheep and goats are changed for a different reason: their
    /// vanilla heights are fractions of a 256-high world (bighorn from 1.4: 40 percent of the way to the sky), which here is
    /// 600 m or more of real height and rain-soaked, so they are moved to the real elevations where Oregon's wild sheep and
    /// goats live (<see cref="Hooved"/>). Both the worldgen and the runtime spawner read these
    /// objects after the ModsAndConfigReady phase (GenCreatures.initWorldGen, ServerSystemEntitySpawner), so nothing else is needed.
    /// </summary>
    public static class Wildlife
    {
        /// <summary>
        /// Wild sheep and goats by real place. Height is in metres above the sea; the climate limits keep them where they
        /// belong (rain and forest for open dry rangeland, temperature for the alpine goats).
        /// <list type="bullet">
        /// <item>bighorn: the dry country east of the Cascades, Hells Canyon, Steens, Owyhee rimrock, Wallowa foothills; desert bighorn
        /// on the Mojave's and Death Valley's ranges (to 27 C).</item>
        /// <item>mountain goat: the high Cascades and the Wallowas, above the trees.</item>
        /// <item>angora and valais: feral goats on dry rimrock and open foothills. The wild goats of other continents (ibexes,
        /// markhor, takin, tur, musk ox) and the hot-climate breeds are shut out (<see cref="FromHere"/>).</item>
        /// </list>
        /// </summary>
        static readonly (string prefix, double minM, double maxM, float minT, float maxT, float minRain, float maxRain, float maxForest, float maxShrubs)[] Hooved =
        {
            ("sheep-bighorn-",   300, 1e5, -12, 27, 0.00f, 0.55f, 0.40f, 1f),
            ("goat-mountain-",  1500, 1e5, -20,  8, 0.00f, 0.85f, 0.30f, 1f),
            ("goat-valais-",     150, 1600,  -5, 12, 0.00f, 0.60f, 0.40f, 1f),
            ("goat-angora-",     400, 2000,  -5, 14, 0.00f, 0.50f, 0.40f, 1f),
        };

        /// <summary>Spawn height as vanilla reads it (1 at the sea, then 1 + height above it / blocks to the sky) for a real elevation in metres above the sea.</summary>
        internal static float RelativeY(double metres, WorldParams p, int sea, int mapSizeY)
        {
            double blocks = metres;
            if (p != null && p.Vertical == "compressed" && metres > p.CompressAboveM) blocks = p.CompressAboveM + (metres - p.CompressAboveM) * p.CompressFactor;
            return (float)(1.0 + blocks / System.Math.Max(1, mapSizeY - sea));
        }

        /// <returns>How many entity types were changed.</returns>
        public static int Apply(ICoreServerAPI api)
        {
            int n = 0;
            WorldParams wp = api.ModLoader.GetModSystem<RealWorldSystem>()?.Params;
            int sea = wp != null && wp.SeaLevel > 0 ? wp.SeaLevel : 110;
            int top = wp != null && wp.MapSizeY > 0 ? wp.MapSizeY : api.WorldManager.MapSizeY;
            // Fauna of the Stone Age's Capreolinae and Caninae switch off vanilla's deer (all but the elk and moose's own patch), foxes
            // and wolves, and bring the West Coast's own (ModFauna): those vanilla types are left switched off
            bool fotsaDeer = ModFauna.Loaded(api, "capreolinae"), fotsaFox = ModFauna.Loaded(api, "caninae");
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                string path = type.Code?.Path;
                var sc = type.Server?.SpawnConditions;
                if (path == null || sc == null) continue;
                if ((fotsaDeer && path.StartsWith("deer-whitetail-")) || (fotsaFox && path.StartsWith("fox-red-"))) continue;
                if (type.Code.Domain == "game" || type.Code.Domain == "survival")
                {
                    if (path.StartsWith("deer-elk-"))
                        // Roosevelt and Rocky Mountain elk in forest and meadow; tule elk on California's open valley grassland (to 19 C, no forest needed)
                        n += Edit(sc, c => { c.MinTemp = -6; c.MaxTemp = 19; c.MinForest = 0; c.MaxForest = 1; c.MaxShrubs = 1; c.MinForestOrShrubs = 0; c.MinY = 0.9f; c.MaxY = RelativeY(2700, wp, sea, top); });
                    // California's lowlands are 15-22 C: vanilla's deer, fox and black bear stop at 15-20 C (the West Coast plan, 2026-12-12)
                    else if (path.StartsWith("deer-whitetail-"))
                    {
                        // the black-tailed and mule deer: up to 22 C, and up the mountains (vanilla's maxY 1.4 is a few hundred metres here)
                        float maxY = RelativeY(1800, wp, sea, top);
                        // and into the dense, shrubby forest of the Coast Range (vanilla's 0.75 forest and shrub caps shut it out of the Alsea: 2026-12-16 round 4)
                        // and a low rain floor: Fort Rock reads 0.21 on our rain map and holds mule deer (vanilla 0.25; spawn audit 2026-12-16)
                        n += Edit(sc, c => { c.MaxTemp = 22; c.MaxY = maxY; c.MaxForest = 1; c.MaxShrubs = 1; c.MinRain = 0.12f; });
                    }
                    else if (path.StartsWith("fox-red-"))
                        n += Edit(sc, c => { c.MaxTemp = 22; c.MinRain = 0.12f; c.MaxForest = 1; c.MaxShrubs = 1; });   // foxes live in sagebrush and forest alike
                    else if (path.StartsWith("deer-moose-"))
                        // moose of cold, snowy winters (the plan's climate rule: coldest month, latitude): vanilla's annual mean of -19 to -4 C is below any Real World ground
                        n += Edit(sc, c => { c.MinTemp = -30; c.MaxTemp = 30; c.MinRain = 0.3f; c.MinForest = 0; c.MaxForest = 1; c.MinShrubs = 0; c.MaxShrubs = 1; c.MinForestOrShrubs = 0; c.MinY = RelativeY(500, wp, sea, top); c.MaxY = RelativeY(2500, wp, sea, top); });
                    else if (path.StartsWith("bear-black-"))
                        n += Edit(sc, c => { c.MaxTemp = 22; c.MinForest = 0.3f; c.MaxY = RelativeY(3000, wp, sea, top); });   // vanilla 1.6 is a few hundred metres here
                    else if (path.StartsWith("bear-brown-"))
                        n += Edit(sc, c => c.MaxY = RelativeY(3000, wp, sea, top));
                    else if (path.StartsWith("pig-eurasian-"))
                        // feral pigs in California's oak woodland and chaparral foothills
                        n += Edit(sc, c => { c.MaxTemp = 24; c.MinRain = 0.2f; c.MinForestOrShrubs = 0.3f; c.MaxY = RelativeY(1500, wp, sea, top); });
                    else if (path.StartsWith("fish-freshwater-salmon-") || path.StartsWith("fish-freshwater-trout-"))
                    {
                        // worldgen also checks height as a fraction of sea level (1.0 = sea level, above it 1 + height above / headroom):
                        // vanilla's maxY 1.0 admits only water at or below the sea, but our rivers and lakes lie above it
                        n += Edit(sc, c => { c.MaxTemp = 15; c.MinY = 0.8f; c.MaxY = 2; });
                        // vanilla's 0.05 tries a chunk suits wide lakes and seas; a chunk of Oregon is rarely more than a thin river
                        // (a few percent water), so a try seldom finds it. Twice the tries (10x gave over 400 of each species on Fern Ridge Lake); same group size and map density.
                        if (sc.Worldgen != null) sc.Worldgen.TriesPerChunk = NatFloat.createUniform(0.1f, 0f);
                        // rivers are Real World's own block (realworld:riverwater-<flow>-<level>), not vanilla's water-still-7
                        // that lakes still use; without it these fish could only spawn in lakes
                        foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc.Worldgen, sc.Runtime })
                            if (b != null && System.Array.FindIndex(b.InsideBlockCodes, a => a.Equals(TerrainPass.RiverWaterWildcard)) < 0)
                                b.InsideBlockCodes = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Append(b.InsideBlockCodes, TerrainPass.RiverWaterWildcard.Clone()));
                    }
                    else if (RiverFish.Exists(f => path.StartsWith(f)))
                    {
                        // fish of rivers as well as lakes: Real World's river water too (spawn audit 2026-12-16)
                        foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc.Worldgen, sc.Runtime })
                            if (b?.InsideBlockCodes != null && System.Array.FindIndex(b.InsideBlockCodes, a => a.Equals(TerrainPass.RiverWaterWildcard)) < 0)
                            {
                                b.InsideBlockCodes = System.Linq.Enumerable.ToArray(System.Linq.Enumerable.Append(b.InsideBlockCodes, TerrainPass.RiverWaterWildcard.Clone()));
                                n++;
                            }
                    }
                    else if (path.StartsWith("fish-saltwater-salmon-"))
                        n += Edit(sc, c => c.MaxTemp = 14);
                    else
                    {
                        foreach (var h in Hooved)
                        {
                            if (!path.StartsWith(h.prefix)) continue;
                            float minY = RelativeY(h.minM, wp, sea, top), maxY = h.maxM >= 1e5 ? 99f : RelativeY(h.maxM, wp, sea, top);
                            n += Edit(sc, c => { c.MinTemp = h.minT; c.MaxTemp = h.maxT; c.MinRain = h.minRain; c.MaxRain = h.maxRain; c.MinForest = 0; c.MaxForest = h.maxForest; c.MinShrubs = 0; c.MaxShrubs = h.maxShrubs; c.MinForestOrShrubs = 0; c.MinY = minY; c.MaxY = maxY; });
                            break;
                        }
                    }
                }
            }
            var (modIn, modOut) = ModFauna.Apply(api, wp, sea, top);
            n += modIn + modOut;
            n += OwnFauna.Apply(api, wp, sea, top);
            n += Pinnipeds(api, wp, sea, top);
            n += Jackrabbit(api);
            n += NotFromHere(api);
            n += OurPlantsAsSpawnCells(api);
            n += SlabCells(api);
            n += DensityPlan.Apply(api, wp, sea, top);
            return n;
        }

        /// <summary>
        /// Real World's terrain slabs (forest floor, gravel, soil, sand, rock ... slabs: half-height ground blocks) lie in the cell above the height map, where
        /// both spawners look for a cell (surface tries: height map + 1). No species lists them, so most columns failed the cell test (round 8 probe: 13 of 400
        /// columns passed for deer at the Alsea, 63-74 at Fort Rock). Every species that spawns on the surface and accepts <c>air</c> now accepts every
        /// terrain slab too, worldgen and runtime; the animal is stood on the slab (runtime: by the spawner; worldgen: TerrainSlabs.SpawnOnSlab).
        /// Water, underwater and burrowing species have no <c>air</c> cell and keep their own.
        /// </summary>
        static int SlabCells(ICoreServerAPI api)
        {
            var patterns = new System.Collections.Generic.List<AssetLocation>();
            foreach (Block b in api.World.Blocks)
            {
                if (b?.Code == null || !(b is RealWorld.Blocks.ITerrainSlab)) continue;
                string p = b.Code.Path; int i = p.IndexOf('-');
                var loc = new AssetLocation(b.Code.Domain, i > 0 ? p.Substring(0, i) + "-*" : p);
                if (!patterns.Exists(x => x.Equals(loc))) patterns.Add(loc);
            }
            if (patterns.Count == 0) return 0;
            int n = 0;
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                var sc = type.Server?.SpawnConditions;
                if (sc == null) continue;
                bool changed = false;
                foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc.Worldgen, sc.Runtime })
                {
                    if (b?.InsideBlockCodes == null || !b.TryOnlySurface || System.Array.FindIndex(b.InsideBlockCodes, c => c.Path == "air") < 0) continue;
                    var codes = new System.Collections.Generic.List<AssetLocation>(b.InsideBlockCodes);
                    foreach (var l in patterns) if (!codes.Exists(x => x.Equals(l))) { codes.Add(l); changed = true; }
                    b.InsideBlockCodes = codes.ToArray();
                }
                if (changed) n++;
            }
            api.Logger.Notification("Real World: {0} terrain slab families added as spawn cells of {1} entity types", patterns.Count, n);
            return n;
        }

        static readonly System.Collections.Generic.List<string> RiverFish = new System.Collections.Generic.List<string>
        {
            "fish-freshwater-bass-", "fish-freshwater-carp-", "fish-freshwater-catfish-", "fish-freshwater-walleye-", "fish-freshwater-pike-", "fish-freshwater-alewife-",
        };

        /// <summary>Vanilla's wild animal families: every spawning type of these is either a West Coast animal (<see cref="FromHere"/>) or shut out.</summary>
        static readonly string[] VanillaWild =
        {
            "bear-", "chicken-", "deer-", "fish-freshwater-", "fish-saltwater-", "fish-reef-", "fox-", "gazelle-", "goat-", "hare-",
            "hyena-", "pig-", "raccoon-", "sheep-", "wolf-",
        };

        /// <summary>
        /// The vanilla animals that live on the West Coast 100 years after people (natives, and the non-natives that persist):
        /// the rest of vanilla's wild animals are shut out of a Real World world. Vanilla's own climates kept most of them away,
        /// but not where our real climate matches theirs: the zoo's spawn check (ZooFauna, 2026-12-14) found Thomson's gazelles,
        /// Nubian ibex and goats able to spawn in the Mojave, chital, fallow deer, chickens and European hares in the chaparral,
        /// and Atlantic fish on the coast. Stand-ins named for another species stay out (Atlantic herring for the Pacific's).
        /// </summary>
        static readonly string[] FromHere =
        {
            "bear-black-", "bear-brown-",                    // black bear; the grizzly, back 100 years on
            "deer-whitetail-", "deer-elk-", "deer-moose-",   // black-tailed and mule deer (vanilla's whitetail), elk, moose of NE Washington
            "fox-red-", "wolf-eurasian-", "raccoon-common-", "hare-jackblack-", "pig-eurasian-",
            "sheep-bighorn-",                                // (the mouflon is shut out: feral flocks do not outlast people on the mainland)
            "goat-mountain-", "goat-angora-", "goat-valais-", // mountain goat; feral goats (domestic breeds gone wild)
            // native and persisting fish: coho and rainbow trout; brown trout, bass, carp, catfish, crappie, yellow perch, walleye,
            // northern pike and American shad, all brought and here to stay
            "fish-freshwater-salmon-coho-", "fish-freshwater-trout-", "fish-freshwater-bass-", "fish-freshwater-carp-common-",
            "fish-freshwater-catfish-", "fish-freshwater-crappie-", "fish-freshwater-perch-yellow-", "fish-freshwater-walleye-",
            "fish-freshwater-pike-northern-", "fish-freshwater-alewife-shad-",
            // the Pacific's: pink salmon, Pacific perch, Alaska pollock; skipjack and yellowtail off southern California
            "fish-saltwater-salmon-pink-", "fish-saltwater-perch-pacific-", "fish-saltwater-pollock-alaska-",
            "fish-saltwater-tuna-skipjack-", "fish-saltwater-amberjack-yellowtail-",
        };

        /// <summary>Shuts out vanilla's wild animals not of the West Coast (<see cref="FromHere"/>). Runs after <see cref="Jackrabbit"/>,
        /// which copies the European hare's conditions. Returns how many entity types were shut out.</summary>
        static int NotFromHere(ICoreServerAPI api)
        {
            int n = 0;
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                string path = type.Code?.Path;
                var sc = type.Server?.SpawnConditions;
                if (path == null || sc == null || (type.Code.Domain != "game" && type.Code.Domain != "survival")) continue;
                if (path.StartsWith("chicken-")) continue;   // feral chickens: DensityPlan allows them on valley farmland only
                if (System.Array.FindIndex(VanillaWild, p => path.StartsWith(p)) < 0 || System.Array.FindIndex(FromHere, p => path.StartsWith(p)) >= 0) continue;
                if (sc.Runtime != null) { sc.Runtime.Chance = 0; sc.Runtime.MaxQuantity = 0; }
                if (sc.Worldgen != null) sc.Worldgen.TriesPerChunk = NatFloat.createUniform(0f, 0f);
                n++;
            }
            return n;
        }

        /// <summary>
        /// Vanilla's spawn conditions name the blocks a creature may spawn inside with game-domain wildcards (flower-*, fern-*,
        /// tallgrass-*, leaves-*), which never match our plants and leaves (realworldassets:...), so a creature could not spawn
        /// where our understory stands: most of a West Coast forest floor. Each such wildcard gets our matching families beside it,
        /// for the worldgen and the runtime spawner. Returns how many entity types were changed.
        /// </summary>
        static int OurPlantsAsSpawnCells(ICoreServerAPI api)
        {
            int n = 0;
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                var sc = type.Server?.SpawnConditions;
                if (sc == null) continue;
                bool changed = false;
                foreach (BaseSpawnConditions b in new BaseSpawnConditions[] { sc.Worldgen, sc.Runtime })
                {
                    if (b?.InsideBlockCodes == null) continue;
                    var codes = new System.Collections.Generic.List<AssetLocation>(b.InsideBlockCodes);
                    foreach (AssetLocation c in b.InsideBlockCodes)
                    {
                        if (c.Domain != "game" || !OurFamilies.TryGetValue(c.Path, out string[] ours)) continue;
                        foreach (string o in ours)
                        {
                            var loc = new AssetLocation("realworldassets", o);
                            if (!codes.Exists(x => x.Equals(loc))) { codes.Add(loc); changed = true; }
                        }
                    }
                    if (codes.Count != b.InsideBlockCodes.Length) b.InsideBlockCodes = codes.ToArray();
                }
                if (changed) n++;
            }
            return n;
        }

        /// <summary>Vanilla's spawn-cell wildcards and our block families of the same kind of plant (docs/ASSET-INTEGRATION.md).</summary>
        static readonly System.Collections.Generic.Dictionary<string, string[]> OurFamilies = new System.Collections.Generic.Dictionary<string, string[]>
        {
            ["flower-*"] = new[] { "flower-*", "wildflower-*", "oxalis", "pickleweed", "groundcover-*" },
            ["fern-*"] = new[] { "fern-*" },
            ["tallgrass-*"] = new[] { "grass-*", "beargrass" },
            ["leaves-*"] = new[] { "leaves-*", "leavesbranchy-*" },
            ["leavesbranchy-*"] = new[] { "leavesbranchy-*" },
        };

        /// <summary>
        /// The black-tailed jackrabbit (vanilla's hare-jackblack, which vanilla never spawns) on dry open ground: California's grassland,
        /// chaparral and desert scrub, the sagebrush east of the Cascades. Its conditions are the European hare's (rarity, group, light,
        /// the blocks it spawns in) with a dry, warm climate. Returns 1 if they were set.
        /// </summary>
        static int Jackrabbit(ICoreServerAPI api)
        {
            EntityProperties from = api.World.GetEntityType(new AssetLocation("game:hare-european-adult-male"));
            EntityProperties to = api.World.GetEntityType(new AssetLocation("game:hare-jackblack-adult-male"));
            var src = from?.Server?.SpawnConditions;
            if (to?.Server == null || src?.Worldgen == null || src.Runtime == null || to.Server.SpawnConditions?.Worldgen != null) return 0;
            AssetLocation[] mates = { new AssetLocation("game:hare-jackblack-adult-female"), new AssetLocation("game:hare-jackblack-baby-male"), new AssetLocation("game:hare-jackblack-baby-female") };
            var w = src.Worldgen;
            var wg = new WorldGenSpawnConditions
            {
                TriesPerChunk = w.TriesPerChunk, TryOnlySurface = w.TryOnlySurface, HerdSize = w.HerdSize, InsideBlockCodes = w.InsideBlockCodes,
                MinLightLevel = w.MinLightLevel, MaxLightLevel = w.MaxLightLevel, LightLevelType = w.LightLevelType, Group = w.Group,
                RequireSolidGround = w.RequireSolidGround, ClimateValueMode = w.ClimateValueMode, Companions = mates,
            };
            var rt = src.Runtime.Clone();
            rt.Companions = mates;
            to.Server.SpawnConditions = new SpawnConditions { Worldgen = wg, Runtime = rt };
            return Edit(to.Server.SpawnConditions, c => { c.MinTemp = 5; c.MaxTemp = 30; c.MinRain = 0; c.MaxRain = 0.4f; c.MinForest = 0; c.MaxForest = 0.3f;
                c.MinShrubs = 0; c.MaxShrubs = 1; c.MinForestOrShrubs = 0; c.MinY = 0.8f; c.MaxY = 99f; });
        }

        /// <summary>How high above the sea seals and sea lions spawn, in real metres: beaches, low rocks and estuary banks.</summary>
        const double PinnipedMaxM = 8;

        /// <summary>
        /// Seals and sea lions: the entity file's height band (0.98 to 1.035) is a few blocks either side of the sea in a 256-high
        /// world, but its top here is 3.5 percent of the way from the sea to the sky, 160 m of real height in a 1:1 world, and the
        /// band admits air: they spawned on dry land up the valleys (a sea lion by a house in the Alsea valley, 2026-12-12). The
        /// top becomes <see cref="PinnipedMaxM"/> of real height; the bottom (the sea's surface) and their climates stay.
        /// Returns how many entity types were changed.
        /// </summary>
        static int Pinnipeds(ICoreServerAPI api, WorldParams wp, int sea, int top)
        {
            int n = 0;
            float maxY = RelativeY(PinnipedMaxM, wp, sea, top);
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                var sc = type.Server?.SpawnConditions;
                if (sc == null || type.Code?.Domain != "realworldassets" || type.Code.Path?.StartsWith("pinniped-") != true) continue;
                n += Edit(sc, c => c.MaxY = maxY);
            }
            return n;
        }

        internal static int Edit(SpawnConditions sc, System.Action<ClimateSpawnCondition> set)
        {
            // Climate (when present) was copied into Worldgen and Runtime when the type loaded; each now holds its own values
            int n = 0;
            if (sc.Climate != null) { set(sc.Climate); n++; }
            if (sc.Worldgen != null) { set(sc.Worldgen); n++; }
            if (sc.Runtime != null) { set(sc.Runtime); n++; }
            return n > 0 ? 1 : 0;
        }

        static bool IsHooved(string path)
        {
            foreach (var h in Hooved) if (path.StartsWith(h.prefix)) return true;
            return false;
        }

        static bool Ours(AssetLocation code) => ModFauna.IsAllowed(code) || OwnFauna.Is(code) || Ours(code.Path);

        static bool Ours(string path) => path.StartsWith("deer-elk-") || path.StartsWith("deer-whitetail-") || path.StartsWith("fox-red-") ||
            path.StartsWith("bear-black-") || path.StartsWith("pig-eurasian-") || path.StartsWith("hare-jackblack-") || path.StartsWith("fish-freshwater-salmon-") || path.StartsWith("fish-freshwater-trout-") || path.StartsWith("fish-saltwater-salmon-") || path.StartsWith("pinniped-") || IsHooved(path);

        /// <summary>For /rw wildlife: how many elk, salmon, trout, wild sheep and goats are loaded, the nearest of each, and the conditions now in force.</summary>
        public static string Report(ICoreServerAPI api, Vintagestory.API.MathTools.Vec3d from)
        {
            var sb = new System.Text.StringBuilder();
            var count = new System.Collections.Generic.SortedDictionary<string, (int n, double near, Vintagestory.API.MathTools.Vec3d at)>();
            foreach (var e in api.World.LoadedEntities.Values)
            {
                string path = e.Code?.Path;
                if (path == null || !Ours(e.Code) || !e.Alive) continue;
                string key = path.Replace("-adult", "").Replace("-male", "").Replace("-female", "");
                double d = from == null ? 0 : e.Pos.XYZ.DistanceTo(from);
                count.TryGetValue(key, out var c);
                if (c.n == 0 || d < c.near) c = (c.n, d, e.Pos.XYZ);
                count[key] = (c.n + 1, c.near, c.at);
            }
            foreach (var kv in count) sb.AppendLine(System.FormattableString.Invariant($"{kv.Key}: {kv.Value.n} loaded, nearest {kv.Value.near:0} m at {kv.Value.at.X:0} {kv.Value.at.Y:0} {kv.Value.at.Z:0}"));
            if (count.Count == 0) sb.AppendLine("no elk, salmon, trout, sheep, goats or our animals loaded");
            var shown = new System.Collections.Generic.HashSet<string>();
            foreach (EntityProperties t in api.World.EntityTypes)
            {
                var path = t.Code?.Path;
                bool mod = ModFauna.IsAllowed(t.Code);
                var own = OwnFauna.RowFor(t.Code);
                if (own != null)
                {
                    // one line pair per row: the first type of it with spawn conditions (a prefix's adults, not its young)
                    if (t.Server?.SpawnConditions?.Worldgen == null && t.Server?.SpawnConditions?.Runtime == null) continue;
                    if (!shown.Add("own:" + own.Prefix)) continue;
                }
                else if (path == null || !Ours(t.Code) || (IsHooved(path) && !path.EndsWith("-adult-male")) || (mod && path.Contains("female"))
                    || !shown.Add(mod ? t.Code.ToString() : path.Substring(0, System.Math.Min(path.Length, path.StartsWith("deer") ? 14 : 28)))) continue;
                var w = t.Server?.SpawnConditions?.Worldgen; var r = t.Server?.SpawnConditions?.Runtime;
                if (w != null) sb.AppendLine(System.FormattableString.Invariant($"{path} worldgen: temp {w.MinTemp}..{w.MaxTemp} rain {w.MinRain}..{w.MaxRain} forest {w.MinForest}..{w.MaxForest} shrubs {w.MinShrubs}..{w.MaxShrubs} y {w.MinY}..{w.MaxY}"));
                if (r != null) sb.AppendLine(System.FormattableString.Invariant($"{path} runtime: temp {r.MinTemp}..{r.MaxTemp} rain {r.MinRain}..{r.MaxRain} forest {r.MinForest}..{r.MaxForest}"));
            }
            sb.AppendLine(OwnFauna.Summary());
            sb.AppendLine(ModFauna.Summary());
            sb.AppendLine(DensityPlan.Summary());
            foreach (string pr in new[] { "deer-whitetail-adult-male", "deer-elk-adult-male", "rattlesnake-northernpacific", "fencelizard-", "hornedlizard-desert", "goat-angora" })
                { string t = SpawnProbe.Run(api, from, pr); if (t.Length > 0) sb.AppendLine(t); }
            return sb.ToString().TrimEnd();
        }
    }
}
