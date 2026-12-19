using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The museum's growing and raw things (docs/zoo/MUSEUM.md): the Plant Conservatory, a stone-edged bed of every plant on its own
    /// ground with the butterflies among them, and Wood &amp; Earth, a stepped bench for every wood's products and the rocks, sands and
    /// soils along the walls. The rows come from the plan (ZooMuseumPlan.cs).
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>Freezes an entity into a statue: every server behaviour gone (no AI, no physics, no health: it neither
        /// moves nor dies), tagged so a reload freezes it again.</summary>
        void Freeze(Entity e)
        {
            e.WatchedAttributes.SetBool("rwzoostatue", true);
            try
            {
                var bs = e.SidedProperties?.Behaviors;
                if (bs != null)
                    foreach (var b in bs.ToList())
                    {
                        // its physics is ticked apart from it (a fish would sink to the tank's floor)
                        if (b is IPhysicsTickable t && api is Vintagestory.API.Server.ICoreServerAPI sapi) sapi.Server.RemovePhysicsTickable(t);
                        e.RemoveBehavior(b);
                    }
            }
            catch { }
        }

        /// <summary>A plant at wp by its own placement check; on refusal on a soil patch, else set by hand (and said).</summary>
        void PlacePlant(Block pb, BlockPos wp, Block soil, LCGRandom lcg, string what)
        {
            Read.SetBlock(0, wp);
            // a mushroom's own placement only seeds the mycelium under it, which fruits in its season: the mushroom itself goes here
            if (pb is BlockMushroom) { Read.SetBlock(pb.Id, wp); return; }
            bool put;
            try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
            // said to be placed, but nothing stands there
            if (put && Read.GetBlock(wp).Id == 0 && Read.GetBlock(wp, BlockLayersAccess.Fluid).Id == 0)
            {
                Read.SetBlock(pb.Id, wp);
                if (Read.GetBlock(wp).Id == 0) Warn($"{what}: plant {pb.Code}: its own placement left the spot empty, and so does setting it by hand");
                return;
            }
            if (!put && soil != null)
            {
                var old = Read.GetBlock(wp.DownCopy());
                Read.SetBlock(soil.Id, wp.DownCopy());
                try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
                if (!put) Read.SetBlock(old.Id, wp.DownCopy());
            }
            if (!put) { Read.SetBlock(pb.Id, wp); Warn($"{what}: plant {pb.Code}: its own placement check refused the spot; set by hand"); }
        }

        /// <summary>Queues the conservatory: every plant of the zoo once, in a bed two by two on its own ground (its onBlock, else its
        /// first habitat's ground), the variants of one name side by side under one label.</summary>
        void QueueBeds(ZooCatalogue cat)
        {
            var list = new List<(string code, string onBlock, ZooHabitat h)>();
            var seen = new HashSet<string>();
            foreach (var z in cat.Zones)
                foreach (var hc in z.Habitats)
                {
                    var h = cat.Habitat(hc);
                    if (h == null) continue;
                    foreach (var pl in h.Plants) if (seen.Add(pl.block)) list.Add((pl.block, pl.onBlock, h));
                }
            list = list.Where(x => B(x.code, "conservatory") != null).GroupBy(x => PlantName(x.code)).SelectMany(g => g).ToList();
            var rows = Mus.Rows.Where(r => r.Kind == "bed").Select(r => r.Row).ToList();
            int room = rows.Sum(r => (r.Len - 1) / 3), n = 0;
            if (room < list.Count) Warn($"conservatory: room for {room} of {list.Count} plants");
            for (int ri = 0; ri < rows.Count; ri++)
            {
                var row = rows[ri];
                int beds = (row.Len - 1) / 3, upTo = (int)Math.Round(list.Count * (double)rows.Take(ri + 1).Sum(r => (r.Len - 1) / 3) / Math.Max(room, list.Count));
                int mine = Math.Min(beds, (ri == rows.Count - 1 ? list.Count : upTo) - n), a0 = (row.Len - 3 * mine - 1) / 2, first = n;
                for (int k = 0; k < mine; k += 6)
                {
                    int k0 = k, k1 = Math.Min(mine, k + 6), all = mine;
                    var (u0, v0) = row.At(a0 + 3 * k0, 0); var (u1, v1) = row.At(a0 + 3 * k1, row.Depth);
                    QueuePlan("conservatory beds", u0, v0, u1, v1, () => { for (int q = k0; q < k1; q++) BuildBed(row, a0 + 3 * q, list, first + q, q == 0, q == all - 1); });
                }
                n += Math.Max(0, mine);
            }
            // between two rows of beds, a stone kerb along the posts' line
            foreach (var b in Mus.Backs.Where(b => b.room == "plants"))
            { var c = b; QueuePlan("conservatory kerbs", c.u, c.v, c.u + c.len - 1, c.v, () => Kerb(c.u, c.v, c.len)); }
            var hall = Mus.Room("plants").R;
            if (cat.Butterflies.Count > 0) QueuePlan("butterflies", hall.U0, hall.V0, hall.U1, hall.V1, () => StockButterflies(cat, hall));
        }

        void Kerb(int u0, int v, int len)
        {
            var edge = B("game:rockpolished-granite");
            for (int a = 0; a < len; a++) { var p = P(u0 + a, siteY0 + 1, v); if (edge != null && Read.GetBlock(p).Id == 0) Read.SetBlock(edge.Id, p); }
        }

        void BuildBed(StageRow row, int a0, List<(string code, string onBlock, ZooHabitat h)> list, int index, bool first, bool last)
        {
            var (code, onBlock, h) = list[index];
            var pb = B(code); var edge = B("game:rockpolished-granite"); var soil = B("game:soil-medium-normal"); var sand = B("game:sand-granite");
            var ground = B(onBlock ?? h.GroundTop) ?? soil;
            bool wet = IsAquaticPlant(code);
            var water = wet ? B(h.WaterKind == "salt" ? "game:saltwater-still-7" : "game:water-still-7") : null;
            BlockPos At(int a, int e, int dy) { var (u, v) = row.At(a0 + a, e); return P(u, siteY0 + dy, v); }
            for (int a = 0; a <= (last ? 3 : 2); a++)
                for (int e = 0; e <= row.Depth; e++)
                    if ((e == 0 || a % 3 == 0) && edge != null) Read.SetBlock(edge.Id, At(a, e, 1));
            for (int a = 1; a <= 2; a++)
                for (int e = 1; e <= row.Depth; e++)
                {
                    var p = At(a, e, 1);
                    if (water != null)
                    {
                        if (sand != null) Read.SetBlock(sand.Id, At(a, e, 0));
                        Read.SetBlock(0, p); Read.SetBlock(water.Id, p);
                        PlaceInWater(pb, p, water);
                    }
                    else
                    {
                        if (ground != null) Read.SetBlock(ground.Id, p);
                        PlacePlant(pb, p.UpCopy(), soil, stageRnd, "conservatory");
                    }
                    counts.Plants++;
                }
            string nm = PlantName(code);
            if (!first && PlantName(list[index - 1].code) == nm) return;   // one label for a name
            var (lu, lv) = row.At(a0 + 1, -1);
            GuideNote("plants", nm, RoomPlace("plants"), lu, lv);
            OnWall("realworldassets:zoolabel-wall", lu, siteY0 + 1, lv, PlanSide(row.Back.du, row.Back.dv), WithSource(nm, code), PlaqueBox);
        }

        /// <summary>Every butterfly of the zoo's climates flies among the beds, kept inside by the keeper.</summary>
        void StockButterflies(ZooCatalogue cat, SiteRect r)
        {
            var inner = new List<(int u, int v)>();
            for (int u = r.U0 + 1; u < r.U1; u++) for (int v = r.V0 + 1; v < r.V1; v++) inner.Add((u, v));
            string tag = EnclosureTag(inner, siteY0 + 2.5);
            int k = 0;
            foreach (var code in cat.Butterflies)
            {
                for (int j = 0; j < 4; j++, k++)
                {
                    var (bu, bv) = inner[(int)(Hash01(k, 71, 3) * inner.Count) % inner.Count];
                    var (x, z) = frame.W(bu, bv);
                    var e = SpawnEntity(code, x + 0.5, siteY0 + 4.5, z + 0.5);
                    if (e == null) continue;
                    e.WatchedAttributes.SetString("rwzoopen", tag);
                    counts.Animals++;
                }
                GuideNote("animals", AnimalName(code), RoomPlace("plants"), r.U1 - 4, r.V0 + 17);
            }
            string mod = WithSource("", cat.Butterflies[0]).Trim();
            Panel(r.U1 - 3, r.V0 + 13, frame.Side("south"), "Butterfly house", $"{cat.Butterflies.Count} kinds of butterfly fly among the plants. Walk slowly and they may come to you.\n{mod}");
        }

        static readonly string[] Surfaces = { "realworld:roadsurface-asphalt", "realworld:roadsurface-concrete", "realworld:roadsurface-gravel", "realworld:roadsurface-ballast" };

        /// <summary>Queues Wood &amp; Earth: the woods on stepped benches, a bay a species with a log post between, and along the walls
        /// the rocks, sands and soils, with the surfaces the zoo's paths are made of (they carry no signs outdoors).</summary>
        void QueueWoodEarth(ZooCatalogue cat)
        {
            var benches = Mus.Rows.Where(r => r.Kind == "wood").Select(r => r.Row).ToList();
            var walls = Mus.Rows.Where(r => r.Kind == "stone").Select(r => r.Row).ToList();
            const int bay = 8;
            var woods = (cat.Habitat("woodyard")?.Blocks ?? new()).Where(c => B(c, "woodyard") != null).GroupBy(BlockKey).Select(g => (g.Key, items: g.ToList())).ToList();
            int room = benches.Sum(r => (r.Len - 1) / bay), n = 0;
            if (room < woods.Count) Warn($"woodyard: room for {room} of {woods.Count} species");
            for (int ri = 0; ri < benches.Count; ri++)
            {
                var row = benches[ri];
                int mine = Math.Max(0, Math.Min((row.Len - 1) / bay, (int)Math.Ceiling((woods.Count - n) / (double)(benches.Count - ri)))), a0 = (row.Len - bay * mine - 1) / 2;
                for (int k = 0; k < mine && n < woods.Count; k++, n++)
                {
                    TreeName(woods[n].Key);   // looked up here, so no step has to wait for it
                    var (key, items) = woods[n]; int a = a0 + bay * k; bool last = k == mine - 1 || n == woods.Count - 1;
                    var (u0, v0) = row.At(a, 0); var (u1, v1) = row.At(a + bay, row.Depth);
                    QueuePlan("woodyard", u0, v0, u1, v1, () => BuildBay(row, a, bay, key, items, last));
                }
            }
            var stones = (cat.Habitat("geology")?.Blocks ?? new()).Concat(cat.Zones.Select(z => z.Trail)).Concat(Surfaces).Where(c => !string.IsNullOrEmpty(c) && B(c, "geology") != null).Distinct().ToList();
            int places = walls.Sum(r => r.Len / 2), i = 0;
            if (places < stones.Count) Warn($"geology: room for {places} of {stones.Count} samples");
            foreach (var row in walls)
            {
                var (eu, ev) = row.At(row.Len - 1, row.Depth);
                QueuePlan("benches", row.U, row.V, eu, ev, () => { for (int a = 0; a < row.Len; a++) Bench(row, a); });
                int cap = Math.Min(row.Len / 2, stones.Count - i);
                for (int k = 0; k < cap; k += 8)
                {
                    int k0 = k, k1 = Math.Min(cap, k + 8), at = i + k;
                    var (u0, v0) = row.At(2 * k0, 0); var (u1, v1) = row.At(2 * k1 - 1, row.Depth);
                    QueuePlan("geology", u0, v0, u1, v1, () => { for (int q = k0; q < k1; q++) BuildSample(row, 2 * q + row.Len % 2, stones[at + q - k0]); });
                }
                i += cap;
            }
        }

        /// <summary>A bench's cell: polished stone, a step up at its back.</summary>
        void Bench(StageRow row, int a)
        {
            var edge = B("game:rockpolished-granite");
            if (edge == null) return;
            var (u, v) = row.At(a, 0); Read.SetBlock(edge.Id, P(u, siteY0 + 1, v));
            (u, v) = row.At(a, 1); Read.SetBlock(edge.Id, P(u, siteY0 + 1, v)); Read.SetBlock(edge.Id, P(u, siteY0 + 2, v));
        }

        void BuildBay(StageRow row, int a0, int bay, string key, List<string> items, bool last)
        {
            var post = B("realworldassets:log-placed-douglasfir-ud");
            // the leaves stand at the back, or they hang over the label
            items = items.OrderBy(c => c.Contains("leaves") ? 1 : 0).ToList();
            for (int a = 0; a <= (last ? bay : bay - 1); a++)
            {
                Bench(row, a0 + a);
                if (a % bay != 0 || post == null) continue;
                var (pu, pv) = row.At(a0 + a, 1); Read.SetBlock(post.Id, P(pu, siteY0 + 3, pv));
            }
            int wide = bay - 1, rest = Math.Min(items.Count - wide, wide);
            for (int k = 0; k < items.Count && k < 2 * wide; k++)
            {
                bool back = k >= wide; int a = back ? 1 + (wide - rest) / 2 + k - wide : 1 + k;
                var (u, v) = row.At(a0 + a, back ? 1 : 0);
                Read.SetBlock(B(items[k]).Id, P(u, siteY0 + (back ? 3 : 2), v));
                counts.Blocks++;
            }
            string nm = TreeName(key);
            var (lu, lv) = row.At(a0 + bay / 2, -1);
            OnWall("realworldassets:zoolabel-wall", lu, siteY0 + 1, lv, PlanSide(row.Back.du, row.Back.dv), WithSource(nm, items[0]), PlaqueBox);
            GuideNote("woods", nm, RoomPlace("wood"), lu, lv);
        }

        void BuildSample(StageRow row, int a, string code)
        {
            var b = B(code);
            var (u, v) = row.At(a, 0); var (bu, bv) = row.At(a, 1); var (lu, lv) = row.At(a, -1);
            var p = P(u, siteY0 + 2, v);
            Read.SetBlock(b.Id, p); Read.SetBlock(b.Id, P(bu, siteY0 + 3, bv));
            counts.Blocks++;
            string nm; try { nm = b.GetPlacedBlockName(api.World, p); } catch { nm = b.Code.Path; }
            OnWall("realworldassets:zoolabel-wall", lu, siteY0 + 1, lv, PlanSide(row.Back.du, row.Back.dv), WithSource(nm, code), PlaqueBox);
            GuideNote("stone", nm, RoomPlace("wood"), lu, lv);
        }
    }
}
