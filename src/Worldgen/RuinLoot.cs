using System;
using System.Collections.Generic;
using System.Threading;
using RealWorld.Terrain;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Vanilla-style loot in the ruins of real buildings (PLAN.md "Gameplay over accuracy": our ruins carry vanilla-style
    /// loot), in Real World worlds with Ruins on. In the vegetation pass, after vanilla's trees and plants, so nothing grows
    /// over it, through the world-generation block accessor, which can place block entities:
    /// <list type="bullet">
    /// <item><b>Loot vessels</b> (vanilla's <c>lootvessel-*</c>: broken open for vanilla's own loot lists), scarce: about one
    /// house in four has one; shops, offices and public buildings one or two (<see cref="VesselCount"/>).
    /// The kinds suit the building: seed, food and farming vessels in houses, tools and ore in factories.</item>
    /// <item><b>A collapsed chest</b> (vanilla's chest, types collapsed1-4: take-only, 8 slots, rubble once emptied, as in
    /// vanilla's ruins) in one in ten of the big buildings, never a house, filled from vanilla's own loot tables
    /// (the <c>stackrandomizer-*</c> items: gears with the odd temporal gear, scrap and resources, copper tools, kitchen
    /// things, mining and building materials, ingots).</item>
    /// <item><b>What other mods ask for</b> (<see cref="ModRuinLoot"/>), in that chest, or where the building has none in a collapsed
    /// chest of its own.</item>
    /// </list>
    /// Everything is worked out from the footprint and a hash, so a building's loot spots and their contents are the same
    /// whichever chunk generates first; only whether a spot by a chunk's edge is usable can depend on it (see StandY: a tree
    /// grown over the edge from the neighbour). A spot holds loot only where it stands on a full block (the floor, or a full block
    /// of rubble) inside the walls with open air above it: never in a wall, on a half slab or under the ground.
    /// </summary>
    public sealed class RuinLoot
    {
        readonly ICoreServerAPI sapi;
        readonly TerrainModel model;
        readonly BuildingLines b;
        readonly RuinsPass ruins;
        IWorldGenBlockAccessor ba;
        readonly Dictionary<string, int> vessel = new Dictionary<string, int>();
        readonly Block chest;
        readonly ThreadLocal<Dictionary<ulong, Plan>> planCache = new(() => new Dictionary<ulong, Plan>());
        readonly ThreadLocal<List<Bldg>> cands = new(() => new List<Bldg>());
        /// <summary>Vanilla's loot tables (the stacks of a stackrandomizer item, read from its attributes): stack, chance,
        /// quantity average and spread.</summary>
        readonly Dictionary<string, List<(ItemStack st, float chance, float avg, float var)>> tables = new();

        /// <summary>A building's loot, worked out from its footprint alone: the spots of its vessels and chest, what other mods
        /// put in it, and the spots to try for the extra chest that holds it (none when the building has a chest).</summary>
        sealed class Plan
        {
            public List<(int x, int z)> Spots;
            public List<ModRuinLoot.Find> Finds;
            public readonly List<(int x, int z)> Stash = new();
        }

        /// <summary>How many spots the extra chest may try: the first may be under rubble, on a slab or in a tree.</summary>
        const int StashTries = 6;

        /// <summary>What other mods put in the ruins.</summary>
        public readonly ModRuinLoot Mods;
        /// <summary>What the buildings were; read when a mod's loot asks for it, or a report does.</summary>
        readonly Lazy<BuildingUses> uses;
        public int UsesOf(Bldg i) => uses.Value.Of(b, i, model);

        public long Vessels, Chests, Stashes, Skipped, Failed;
        int noInventoryWarnings, noEntityWarnings;
        public static readonly string[] VesselKinds = { "seed", "food", "forage", "ore", "tool", "farming" };

        public RuinLoot(ICoreServerAPI sapi, TerrainModel model, BuildingLines buildings, RuinsPass ruins)
        {
            this.sapi = sapi;
            this.model = model;
            b = buildings;
            this.ruins = ruins;
            foreach (var k in VesselKinds)
            {
                var bl = sapi.World.GetBlock(new AssetLocation("game:lootvessel-" + k));
                if (bl != null && bl.Id != 0) vessel[k] = bl.Id;
            }
            chest = sapi.World.GetBlock(new AssetLocation("game:chest-east"));
            foreach (var t in new[] { "gear", "resource", "coppertool", "kitchen", "materials-building", "materials-mining", "ingot", "fuel", "cloth-lowstatus", "lantern", "seed" })
            {
                var list = ReadTable(t);
                if (list.Count > 0) tables[t] = list;
            }
            Mods = ModRuinLoot.Load(sapi);
            uses = new Lazy<BuildingUses>(() => BuildingUses.Load(sapi));
            if (Mods.NeedsUses) _ = uses.Value;
            sapi.Logger.Notification("Real World: ruin loot: {0} loot vessel kinds, chest {1}, {2} vanilla loot tables.", vessel.Count, chest?.Id > 0 ? "found" : "missing", tables.Count);
        }

        List<(ItemStack, float, float, float)> ReadTable(string t)
        {
            var list = new List<(ItemStack, float, float, float)>();
            var item = sapi.World.GetItem(new AssetLocation("game:stackrandomizer-" + t));
            var arr = item?.Attributes?["stacks"];
            if (arr == null || !arr.Exists) return list;
            foreach (var j in arr.AsArray())
            {
                try
                {
                    var js = new JsonItemStack
                    {
                        Type = j["type"].AsString("item") == "block" ? EnumItemClass.Block : EnumItemClass.Item,
                        Code = new AssetLocation(j["code"].AsString()),
                        Attributes = j["attributes"].Exists ? j["attributes"] : null,
                    };
                    if (!js.Resolve(sapi.World, "Real World ruin loot", false) || js.ResolvedItemstack == null) continue;
                    list.Add((js.ResolvedItemstack, j["chance"].AsFloat(1), j["quantity"]["avg"].AsFloat(1), j["quantity"]["var"].AsFloat(0)));
                }
                catch (Exception) { }
            }
            return list;
        }

        public bool HasAccessor => ba != null;

        public void SetBlockAccessor(IChunkProviderThread provider) => ba = provider.GetBlockAccessor(false);

        double Hash(Bldg i, int x, int z, int salt) => WorldgenHash.Unit(b.Seed(i), x, z, salt + 900);

        // ------------------------------------------------------------------ how much loot a building gets

        /// <summary>
        /// Loot vessels for footprint i. Scarce (the user's choice: about one building in four has loot): a house, flat,
        /// farm building or small building of unknown use has one in a quarter of cases, else none; a factory or big building
        /// of unknown use (over 400 m²) one in half; shops, offices and public buildings (class from building=, amenity=,
        /// shop= or office=) always one, and two in 40% of them.
        /// </summary>
        int VesselCount(Bldg i)
        {
            double h = Hash(i, 0, 0, 1);
            return b.Class(i) switch
            {
                BuildingLines.ClassCommercial or BuildingLines.ClassCivic => h < 0.6 ? 1 : 2,
                BuildingLines.ClassIndustrial => h < 0.5 ? 1 : 0,
                BuildingLines.ClassOther when b.Area(i) > 400 => h < 0.5 ? 1 : 0,
                _ => h < 0.25 ? 1 : 0,
            };
        }

        /// <summary>Whether footprint i has a collapsed chest: one in ten of the big buildings (shops, offices, public
        /// buildings, and any other footprint over 400 m² but a house or farm building); never a house.</summary>
        bool HasChest(Bldg i)
        {
            byte c = b.Class(i);
            bool big = c == BuildingLines.ClassCommercial || c == BuildingLines.ClassCivic
                || b.Area(i) > 400 && c != BuildingLines.ClassHouse && c != BuildingLines.ClassFarm;
            return big && Hash(i, 0, 0, 2) < 0.10;
        }

        string VesselKind(Bldg i, int k)
        {
            string[] pool = b.Class(i) switch
            {
                BuildingLines.ClassIndustrial => new[] { "tool", "tool", "ore", "ore", "forage" },
                BuildingLines.ClassCommercial => new[] { "food", "tool", "forage", "seed", "food" },
                BuildingLines.ClassCivic => new[] { "food", "forage", "tool", "seed" },
                BuildingLines.ClassFarm => new[] { "farming", "seed", "forage" },
                BuildingLines.ClassOther when b.Area(i) > 400 => new[] { "tool", "ore", "forage", "food" },
                _ => new[] { "food", "seed", "farming", "forage", "tool" },
            };
            return pool[(int)(Hash(i, k, 0, 3) * pool.Length)];
        }

        string[] ChestTables(Bldg i) => b.Class(i) switch
        {
            BuildingLines.ClassIndustrial => new[] { "gear", "materials-mining", "materials-building", "ingot", "resource", "fuel" },
            BuildingLines.ClassCommercial => new[] { "kitchen", "resource", "coppertool", "lantern", "cloth-lowstatus", "gear" },
            BuildingLines.ClassCivic => new[] { "resource", "cloth-lowstatus", "kitchen", "lantern", "gear" },
            BuildingLines.ClassFarm => new[] { "seed", "resource", "coppertool", "fuel" },
            BuildingLines.ClassOther when b.Area(i) > 400 => new[] { "gear", "materials-building", "resource", "fuel", "coppertool" },
            _ => new[] { "kitchen", "resource", "cloth-lowstatus", "seed", "gear" },
        };

        // ------------------------------------------------------------------ where

        /// <summary>
        /// Whether (x, z) is within a block of a spot where footprint i's loot stands: the first <see cref="VesselCount"/> (+1 for a
        /// chest) of its inner columns (inside the walls, 1.5 blocks or more from the outline, off the chimney) in hash order, the
        /// chest on the first, then those the extra chest for other mods' loot may take.
        /// </summary>
        public bool NearSpot(Bldg i, int x, int z)
        {
            var p = PlanOf(i);
            foreach (var (sx, sz) in p.Spots) if (Math.Abs(sx - x) <= 1 && Math.Abs(sz - z) <= 1) return true;
            foreach (var (sx, sz) in p.Stash) if (Math.Abs(sx - x) <= 1 && Math.Abs(sz - z) <= 1) return true;
            return false;
        }

        Plan PlanOf(Bldg i)
        {
            var cache = planCache.Value;
            if (cache.TryGetValue(i.Id, out var p)) return p;
            if (cache.Count > 4096) cache.Clear();
            int want = VesselCount(i) + (HasChest(i) ? 1 : 0);
            p = new Plan
            {
                Spots = new List<(int, int)>(want),
                Finds = Mods.Entries.Count == 0 ? null : Mods.Roll(b.Seed(i), ModRuinLoot.KindsOf(b.Class(i), b.Area(i), Mods.NeedsUses ? UsesOf(i) : 0)),
            };
            bool stash = p.Finds != null && !HasChest(i);
            if (want > 0 || stash)
            {
                b.Box(i, out float x0, out float z0, out float x1, out float z1);
                var all = new List<(double h, int x, int z)>();
                for (int z = (int)Math.Floor(z0); z <= (int)Math.Ceiling(z1); z++)
                    for (int x = (int)Math.Floor(x0); x <= (int)Math.Ceiling(x1); x++)
                    {
                        double px = x + 0.5, pz = z + 0.5;
                        if (!b.Inside(i, px, pz) || b.EdgeDistance(i, px, pz, out _, out _) < 1.5) continue;
                        if (ruins.IsChimneyColumn(i, x, z)) continue;
                        all.Add((Hash(i, x, z, 4), x, z));
                    }
                all.Sort((a, c) => a.h.CompareTo(c.h));
                int k = 0;
                for (; k < all.Count && p.Spots.Count < want; k++) p.Spots.Add((all[k].x, all[k].z));
                // the extra chest's spots all lie in one chunk column, so there is one chest whichever column comes first
                for (; stash && k < all.Count && p.Stash.Count < StashTries; k++)
                    if (p.Stash.Count == 0 || all[k].x >> 5 == p.Stash[0].x >> 5 && all[k].z >> 5 == p.Stash[0].z >> 5) p.Stash.Add((all[k].x, all[k].z));
            }
            return cache[i.Id] = p;
        }

        // ------------------------------------------------------------------ placing

        /// <summary>Vegetation pass, after vanilla's: the loot of every footprint spot in this chunk column.</summary>
        public void Place(IChunkColumnGenerateRequest request)
        {
            if (ba == null) return;
            int cx = request.ChunkX, cz = request.ChunkZ;
            var list = cands.Value;
            b.Candidates(cx * 32, cz * 32, cx * 32 + 31, cz * 32 + 31, list);
            if (list.Count == 0) return;
            // like vanilla's passes: the accessor remembers the last chunk it was asked about, and this column's chunks are new
            ba.BeginColumn();
            var pos = new BlockPos(0);
            int maxY = sapi.WorldManager.MapSizeY - 4;
            foreach (var i in list)
            {
                if (!b.Floor(i, model, out int floor) || b.BelowSea(i, model, floor) || floor > maxY - 8) continue;
                var plan = PlanOf(i);
                var spots = plan.Spots;
                bool chestHere = HasChest(i) && chest != null && chest.Id != 0;
                for (int k = 0; k < spots.Count; k++)
                {
                    var (x, z) = spots[k];
                    if (x >> 5 != cx || z >> 5 != cz) continue;
                    int y = StandY(pos, x, z, FloorAt(x, z));
                    if (y < 0)
                    {
                        Interlocked.Increment(ref Skipped);
                        if (k == 0 && chestHere) Lose(plan);
                        continue;
                    }
                    pos.Set(x, y, z);
                    if (k == 0 && chestHere)
                    {
                        if (PlaceChest(i, pos, true, plan.Finds)) { Interlocked.Increment(ref Chests); continue; }
                        Interlocked.Increment(ref Failed);
                        Lose(plan);
                    }
                    if (vessel.TryGetValue(VesselKind(i, k), out int vid))
                    {
                        ba.SetBlock(vid, pos);
                        Interlocked.Increment(ref Vessels);
                    }
                }
                if (plan.Finds == null || HasChest(i)) continue;
                // other mods' loot in a building without a chest: a chest of its own, on the first of its spots with room
                if (plan.Stash.Count == 0)
                {
                    // too narrow inside for one: counted once, in the column of the building's corner
                    b.Box(i, out float bx, out float bz, out _, out _);
                    if ((int)Math.Floor(bx) >> 5 == cx && (int)Math.Floor(bz) >> 5 == cz) Lose(plan);
                    continue;
                }
                if (plan.Stash[0].x >> 5 != cx || plan.Stash[0].z >> 5 != cz) continue;
                bool stood = false;
                if (chest != null && chest.Id != 0)
                    foreach (var (x, z) in plan.Stash)
                    {
                        int y = StandY(pos, x, z, FloorAt(x, z));
                        if (y < 0) continue;
                        pos.Set(x, y, z);
                        stood = PlaceChest(i, pos, false, plan.Finds);
                        if (stood) Interlocked.Increment(ref Stashes); else Interlocked.Increment(ref Failed);
                        break;
                    }
                if (!stood) Lose(plan);

                // the floor in a column: the ruin's floor follows the ground within a few blocks (RuinsPass), and the pass left its
                // height in the map (unless a road kept the column)
                int FloorAt(int x, int z)
                {
                    int fl = request.Chunks[0].MapChunk.WorldGenTerrainHeightMap[(z & 31) * 32 + (x & 31)];
                    return Math.Abs(fl - floor) > 8 ? floor : fl;
                }
            }
        }

        void Lose(Plan plan)
        {
            if (plan.Finds != null) Interlocked.Add(ref Mods.Lost, plan.Finds.Count);
        }

        /// <summary>
        /// The y a loot block goes at in column (x, z) of a ruin whose floor is at <paramref name="floor"/>: on the top full
        /// block between the floor and three above it (the floor itself, or rubble), where that block and the one above
        /// it are free (air or a plant). -1 where there is no such place (a half slab, a tree, a wall, debris to the top).
        /// What stands there includes trees grown over the edge from the neighbouring column, so a spot at a chunk edge can come
        /// out differently depending on which of the two was generated first.
        /// </summary>
        int StandY(BlockPos pos, int x, int z, int floor)
        {
            for (int y = floor + 3; y >= floor; y--)
            {
                pos.Set(x, y, z);
                var bl = ba.GetBlock(pos);
                if (bl == null || bl.Id == 0 || bl.Replaceable >= 5000) continue;
                // something stands here: it must be a full block to stand on, not wood of a tree or leaves
                if (!bl.SideSolid[BlockFacing.UP.Index] || bl.BlockMaterial == EnumBlockMaterial.Leaves) return -1;
                if (bl.Code?.Path?.StartsWith("log") == true) return -1;
                if (ba.GetBlock(pos, BlockLayersAccess.Fluid)?.Id is int f && f != 0) return -1;
                pos.Set(x, y + 1, z);
                if (ba.GetBlock(pos, BlockLayersAccess.Fluid)?.Id is int f1 && f1 != 0) return -1;
                pos.Set(x, y + 2, z);
                var above = ba.GetBlock(pos);
                if (above != null && above.Id != 0 && above.Replaceable < 5000 && above.BlockMaterial != EnumBlockMaterial.Leaves) return -1;
                return y + 1;
            }
            return -1;
        }

        /// <summary>A collapsed chest at pos, filled from the building's vanilla loot tables (<paramref name="vanilla"/>), then with what
        /// other mods put in this building, as far as there is room. False if it could not be made.</summary>
        bool PlaceChest(Bldg i, BlockPos pos, bool vanilla, List<ModRuinLoot.Find> finds)
        {
            try
            {
                string type = "collapsed" + (1 + (int)(Hash(i, 0, 0, 5) * 4));
                var stack = new ItemStack(chest);
                stack.Attributes.SetString("type", type);
                ba.SetBlock(chest.Id, pos);
                ba.SpawnBlockEntity(chest.EntityClass, pos, stack);
                if (ba.GetBlockEntity(pos) is not BlockEntityGenericTypedContainer be)
                {
                    if (Interlocked.Increment(ref noEntityWarnings) <= 3)
                        sapi.Logger.Warning("Real World: no chest block entity at {0} after placing ({1}); a loot vessel instead.", pos, ba.GetBlockEntity(pos)?.GetType().Name ?? "none");
                    ba.SetBlock(0, pos);
                    return false;
                }
                // in world generation the block entity is not initialised (no Api) and has no inventory yet: set it up the
                // way a saved chest is read back (as vanilla's schematics do), which makes the inventory for the chest type
                var tree = new TreeAttribute();
                tree.SetInt("posx", pos.X); tree.SetInt("posy", pos.Y); tree.SetInt("posz", pos.Z);
                tree.SetString("blockCode", chest.Code.ToShortString());
                tree.SetString("type", type);
                tree.SetString("forBlockCode", chest.Code.ToShortString());
                tree.SetFloat("meshAngle", (int)(Hash(i, 0, 0, 6) * 4) * GameMath.PIHALF);
                var invTree = new TreeAttribute();
                invTree.SetInt("qslots", 8);
                invTree["slots"] = new TreeAttribute();
                tree["inventory"] = invTree;
                be.FromTreeAttributes(tree, sapi.World);
                var inv = be.Inventory;
                if (inv == null || inv.Count == 0)
                {
                    if (Interlocked.Increment(ref noInventoryWarnings) <= 3)
                        sapi.Logger.Warning("Real World: a ruin chest at {0} has no inventory after set-up (type {1}); a loot vessel instead.", pos, be.type);
                    ba.SetBlock(0, pos);
                    return false;
                }
                var names = ChestTables(i);
                string was = finds == null ? null : string.Join("+", BuildingUses.NamesOf(Mods.NeedsUses ? UsesOf(i) : 0));
                int n = vanilla ? Math.Min(inv.Count, 2 + (int)(Hash(i, 0, 0, 7) * 4)) : 0;
                for (int s = 0; s < n; s++)
                {
                    var t = names[(int)(Hash(i, s, 1, 8) * names.Length)];
                    var got = Roll(t, i, s);
                    if (got != null) inv[s].Itemstack = got;
                }
                if (finds == null) return true;
                int slot = 0;
                foreach (var find in finds)
                {
                    while (slot < inv.Count && !inv[slot].Empty) slot++;
                    if (slot >= inv.Count) { Interlocked.Increment(ref Mods.Lost); continue; }
                    var st = inv[slot].Itemstack = find.Stack();
                    Interlocked.Increment(ref Mods.Finds);
                    Interlocked.Increment(ref find.Entry.Placed);
                    sapi.Logger.VerboseDebug("Real World: ruin find: {0} {1} {2} in a {3} at {4}, building class {5}, use {6}.", st.StackSize, find.Entry.Code, st.Attributes.ToJsonToken(), vanilla ? "chest" : "stash", pos, b.Class(i), was.Length > 0 ? was : "not known");
                }
                return true;
            }
            catch (Exception e)
            {
                sapi.Logger.Warning("Real World: a ruin chest at {0} could not be filled ({1}); a loot vessel instead.", pos, e.Message);
                try { ba.SetBlock(0, pos); } catch (Exception) { }
                return false;
            }
        }

        /// <summary>One stack from vanilla's loot table t (an ItemStackRandomizer's stacks, by their chances), the pick and
        /// the quantity from the building's hash.</summary>
        ItemStack Roll(string t, Bldg i, int s)
        {
            if (!tables.TryGetValue(t, out var table)) return null;
            double total = 0;
            foreach (var rs in table) total += rs.chance;
            double r = Hash(i, s, 2, 9) * total;
            foreach (var rs in table)
            {
                r -= rs.chance;
                if (r > 0) continue;
                var st = rs.st.Clone();
                float q = rs.avg + rs.var * (float)(2 * Hash(i, s, 3, 10) - 1);
                st.StackSize = Math.Clamp((int)Math.Round(q), 1, Math.Max(1, st.Collectible.MaxStackSize));
                return st;
            }
            return null;
        }

        /// <summary>
        /// For /rw lootqa: the loot vessels and collapsed chests within radius of the player (loaded chunks, 20 blocks up and
        /// down), what each holds (a chest's slots; for a vessel, one roll of the drops it gives when broken, without breaking
        /// it), and the player moved three blocks above and two south of the nearest, to look at it.
        /// </summary>
        static BlockPos markedPos;
        static string markedContents;

        /// <summary>A stack for the loot checks: how many of what, and what a liquid container holds.</summary>
        static string Name(ItemStack st)
        {
            string s = $"{st.StackSize} {st.Collectible.Code.ToShortString()}";
            if (st.Collectible is BlockLiquidContainerBase lc)
                s += lc.GetContent(st) is ItemStack liquid ? FormattableString.Invariant($" ({lc.GetCurrentLitres(st):0.0} l {liquid.Collectible.Code.ToShortString()})") : " (empty)";
            return s;
        }

        static string Contents(IBlockAccessor acc, BlockPos p)
        {
            if (acc.GetBlockEntity(p) is not BlockEntityGenericTypedContainer be || be.Inventory == null) return null;
            var parts = new List<string>();
            foreach (var slot in be.Inventory)
                if (!slot.Empty) parts.Add(Name(slot.Itemstack));
            return be.type + ": " + (parts.Count == 0 ? "empty" : string.Join(", ", parts));
        }

        /// <summary>
        /// /rw lootqa [radius] [mode]. Mode "chest": only collapsed chests standing inside a building footprint (ours), the
        /// nearest marked to check later. Mode "check": whether the marked chest's chunk is loaded now, and if so whether it
        /// still holds what it held when marked (move far away to have its chunk saved and unloaded, check, come back, check).
        /// </summary>
        public static string Qa(ICoreServerAPI api, IServerPlayer plr, int radius, BuildingLines b, TerrainModel model, string mode)
        {
            var acc = api.World.BlockAccessor;
            if (mode == "check")
            {
                if (markedPos == null) return "loot QA check: no chest marked (use /rw lootqa <radius> chest first)";
                var mp = markedPos;
                string Compare(string how)
                {
                    string now = Contents(api.World.BlockAccessor, mp);
                    return $"loot QA check: the marked chest's chunk {how}; now {now ?? "no chest there"}; marked with {markedContents}; "
                        + (now == markedContents ? "SAME contents" : "DIFFERENT contents");
                }
                if (api.WorldManager.GetChunk(mp) != null) return Compare("is loaded");
                if (radius > 8)
                    return $"loot QA check: the marked chest's chunk is not loaded (saved and unloaded); marked with {markedContents}";
                // radius 8 (the least): load it back from the save and compare
                api.WorldManager.LoadChunkColumnPriority(mp.X >> 5, mp.Z >> 5, new ChunkLoadOptions
                {
                    KeepLoaded = false,
                    OnLoaded = () =>
                    {
                        string msg = Compare("was loaded back from the save");
                        api.Logger.Notification(msg);
                        plr.SendMessage(0, msg, EnumChatType.Notification);
                    },
                });
                return "loot QA check: the marked chest's chunk is not loaded; loading it back from the save, the result follows";
            }
            bool chestsOnly = mode == "chest";
            var cands = new List<Bldg>();
            var me = plr.Entity.Pos.AsBlockPos;
            var pos = new BlockPos(0);
            var found = new List<(int d, BlockPos p, Block bl)>();
            for (int dz = -radius; dz <= radius; dz++)
                for (int dx = -radius; dx <= radius; dx++)
                {
                    if (api.WorldManager.GetMapChunk((me.X + dx) >> 5, (me.Z + dz) >> 5) == null) continue;
                    for (int dy = -20; dy <= 20; dy++)
                    {
                        pos.Set(me.X + dx, me.Y + dy, me.Z + dz);
                        var bl = acc.GetBlock(pos);
                        string p = bl?.Code?.Path;
                        if (p == null || !(p.StartsWith("lootvessel-") || p.StartsWith("chest-"))) continue;
                        if (p.StartsWith("chest-") && !(acc.GetBlockEntity(pos) is BlockEntityGenericTypedContainer c && c.type?.StartsWith("collapsed") == true)) continue;
                        if (chestsOnly)
                        {
                            if (!p.StartsWith("chest-") || b == null) continue;
                            b.Candidates(pos.X, pos.Z, pos.X, pos.Z, cands);
                            bool inside = false;
                            // on the ruin's floor (vanilla's buried ruins can lie under a footprint too)
                            foreach (var i in cands)
                                if (b.Inside(i, pos.X + 0.5, pos.Z + 0.5) && b.Floor(i, model, out int fl) && pos.Y > fl - 4 && pos.Y <= fl + 8) { inside = true; break; }
                            if (!inside) continue;
                        }
                        found.Add((dx * dx + dz * dz + dy * dy, pos.Copy(), bl));
                    }
                }
            found.Sort((a, b) => a.d.CompareTo(b.d));
            int vessels = 0, chests = 0;
            foreach (var f in found) if (f.bl.Code.Path.StartsWith("chest-")) chests++; else vessels++;
            var sb = new System.Text.StringBuilder();
            sb.Append($"loot QA r{radius}: {vessels} loot vessels, {chests} collapsed chests");
            for (int k = 0; k < found.Count && k < 8; k++)
            {
                var (_, p, bl) = found[k];
                var parts = new List<string>();
                try
                {
                    if (acc.GetBlockEntity(p) is BlockEntityGenericTypedContainer be && be.Inventory != null)
                    {
                        foreach (var slot in be.Inventory)
                            if (!slot.Empty) parts.Add(Name(slot.Itemstack));
                    }
                    else
                    {
                        var drops = bl.GetDrops(api.World, p, plr);
                        if (drops != null) foreach (var st in drops) if (st != null) parts.Add($"{st.StackSize} {st.Collectible.Code.ToShortString()}");
                    }
                }
                catch (Exception e) { parts.Add("(" + e.Message + ")"); }
                sb.Append($" | {bl.Code.Path} at {p.X - api.World.DefaultSpawnPosition.XYZInt.X},{p.Y},{p.Z - api.World.DefaultSpawnPosition.XYZInt.Z}: {(parts.Count == 0 ? "nothing" : string.Join(", ", parts))}");
            }
            if (found.Count > 0)
            {
                var n = found[0].p;
                plr.Entity.TeleportToDouble(n.X + 0.5, n.Y + 2, n.Z + 3.5);
                sb.Append(" | moved beside the nearest (look north, down)");
                if (chestsOnly)
                {
                    markedPos = n.Copy();
                    markedContents = Contents(acc, n);
                    sb.Append($" | marked the chest at {n.X},{n.Y},{n.Z}: {markedContents}");
                }
            }
            return sb.ToString();
        }

        /// <summary>For /rw townqa: loot blocks standing in footprint i (vessels, chests), and the contents of its chest.</summary>
        public static (int vessels, int chests, string contents) Count(ICoreServerAPI api, BuildingLines b, Bldg i, int floor)
        {
            var acc = api.World.BlockAccessor;
            var pos = new BlockPos(0);
            int v = 0, c = 0;
            string contents = null;
            b.Box(i, out float x0, out float z0, out float x1, out float z1);
            for (int z = (int)Math.Floor(z0); z <= (int)Math.Ceiling(z1); z++)
                for (int x = (int)Math.Floor(x0); x <= (int)Math.Ceiling(x1); x++)
                {
                    if (!b.Inside(i, x + 0.5, z + 0.5)) continue;
                    for (int y = floor + 1; y <= floor + 4; y++)
                    {
                        pos.Set(x, y, z);
                        var bl = acc.GetBlock(pos);
                        string p = bl?.Code?.Path;
                        if (p == null) continue;
                        if (p.StartsWith("lootvessel-")) v++;
                        else if (p.StartsWith("chest-"))
                        {
                            c++;
                            if (acc.GetBlockEntity(pos) is BlockEntityGenericTypedContainer be && be.Inventory != null)
                            {
                                var parts = new List<string>();
                                foreach (var slot in be.Inventory)
                                    if (!slot.Empty) parts.Add(Name(slot.Itemstack));
                                contents = $"{be.type} at {x},{y},{z}: " + (parts.Count == 0 ? "empty" : string.Join(", ", parts));
                            }
                        }
                    }
                }
            return (v, c, contents);
        }
    }
}
