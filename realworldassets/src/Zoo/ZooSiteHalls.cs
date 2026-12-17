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
    /// Stage 3 of the zoo site (docs/zoo/DESIGN.md section 6): the three halls on the plaza, national-park rustic: a river-stone
    /// base course, Douglas-fir log posts and plates, ponderosa plank walls with windows, a red cedar roof at half pitch
    /// (slab, plank, slab a step up...), tie beams with hanging lanterns. The Hall of Animals holds a frozen statue of every
    /// animal species on a polished plinth; the Plant Conservatory (glass walls and roof) a labelled bed of every plant on its
    /// own ground; the Wood &amp; Earth hall the woodyard (a row per species' wood products) and the geology samples.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        const int HallWallH = 7;

        /// <summary>Queues the halls (after the ground). The door side is the plan side toward the plaza.</summary>
        void QueueHalls(ZooCatalogue cat)
        {
            var ha = site.HallAnimals; var hp = site.HallPlants; var hw = site.HallWood;
            QueuePlan("hall of animals", ha.U0 - 1, ha.V0 - 1, ha.U1 + 8, ha.V1 + 1, () => BuildHall(ha, (1, 0), false, "realworldassets:planks-ponderosapine-ud", "Hall of Animals"));
            QueuePlan("statues", ha.U0, ha.V0, ha.U1, ha.V1, () => BuildStatues(cat, ha));
            QueuePlan("plant conservatory", hp.U0 - 8, hp.V0 - 1, hp.U1 + 1, hp.V1 + 1, () => BuildHall(hp, (-1, 0), true, "game:gravel-granite", "Plant Conservatory"));
            QueuePlan("conservatory beds", hp.U0, hp.V0, hp.U1, hp.V1, () => BuildConservatory(cat, hp));
            QueuePlan("wood and earth hall", hw.U0 - 1, hw.V0 - 1, hw.U1 + 8, hw.V1 + 1, () => BuildHall(hw, (1, 0), false, "game:cobblestone-granite", "Wood & Earth"));
            QueuePlan("woodyard", hw.U0, hw.V0, hw.U1, hw.V1, () => BuildWoodEarth(cat, hw));
            // the spots: inside each door, looking in
            exhibitPoints.Add(("animals", "the Hall of Animals, inside the door", ha.U1 - 3, ha.CV, -1, 0));
            exhibitPoints.Add(("plants", "the Plant Conservatory, inside the door", hp.U0 + 3, hp.CV, 1, 0));
            exhibitPoints.Add(("wood", "the Wood & Earth hall, inside the door", hw.U1 - 3, hw.CV, -1, 0));
        }

        /// <summary>A hall's shell on rectangle r: walls, door (3 wide, 4 high) in the middle of the door side, floor, roof
        /// with the ridge along the longer side, tie beams and lanterns, the name sign outside the door and a walk to the
        /// plaza.</summary>
        void BuildHall(SiteRect r, (int du, int dv) door, bool glassy, string floorCode, string name)
        {
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);
            int y = siteY0, WH = HallWallH;
            var stone = B("game:cobblestone-granite"); var post = B("realworldassets:log-placed-douglasfir-ud");
            var plank = B("realworldassets:planks-ponderosapine-ud"); var glass = B("game:glass-plain");
            var roofFull = glassy ? glass : B("realworldassets:planks-redcedar-ud");
            var roofSlab = glassy ? glass : B("realworldassets:plankslab-redcedar-down-free");
            var gable = glassy ? glass : plank;
            var floor = B(floorCode) ?? stone;
            var plateU = TB("realworldassets:log-placed-douglasfir-we"); var plateV = TB("realworldassets:log-placed-douglasfir-ns");
            bool alongU = r.W >= r.D;   // the ridge runs along the longer side
            // the door cells
            var doorCells = new HashSet<(int, int)>();
            int du0 = door.du, dv0 = door.dv;
            (int u, int v) doorMid = du0 > 0 ? (r.U1, r.CV) : du0 < 0 ? (r.U0, r.CV) : dv0 < 0 ? (r.CU, r.V0) : (r.CU, r.V1);
            for (int k = -1; k <= 1; k++) doorCells.Add(du0 != 0 ? (doorMid.u, doorMid.v + k) : (doorMid.u + k, doorMid.v));
            // floor and walls
            for (int u = r.U0; u <= r.U1; u++)
                for (int v = r.V0; v <= r.V1; v++)
                {
                    bool ring = u == r.U0 || u == r.U1 || v == r.V0 || v == r.V1;
                    if (!ring) { if (floor != null) ba.SetBlock(floor.Id, P(u, y, v)); continue; }
                    int along = (u == r.U0 || u == r.U1) ? v - r.V0 : u - r.U0;
                    bool corner = (u == r.U0 || u == r.U1) && (v == r.V0 || v == r.V1);
                    bool isPost = corner || along % 6 == 0;
                    bool isDoor = doorCells.Contains((u, v));
                    for (int dy = 1; dy <= WH; dy++)
                    {
                        if (isDoor && dy <= 4) { ba.SetBlock(0, P(u, y + dy, v)); continue; }
                        Block b;
                        if (dy == WH && !corner) b = (v == r.V0 || v == r.V1) ? plateU : plateV;
                        else if (isPost) b = post;
                        else if (dy <= 2) b = stone;
                        else if (glassy) b = glass;
                        else if ((dy == 4 || dy == 5) && (along / 6) % 2 == 1) b = glass;
                        else b = plank;
                        if (b != null) ba.SetBlock(b.Id, P(u, y + dy, v));
                    }
                }
            // the roof: half pitch, eaves one cell out, ridge along the longer side; the gable ends closed
            int half = alongU ? (r.D + 1) / 2 : (r.W + 1) / 2;
            for (int u = r.U0 - 1; u <= r.U1 + 1; u++)
                for (int v = r.V0 - 1; v <= r.V1 + 1; v++)
                {
                    int kk = alongU ? Math.Min(v - (r.V0 - 1), (r.V1 + 1) - v) : Math.Min(u - (r.U0 - 1), (r.U1 + 1) - u);
                    int level = y + WH + 1 + kk / 2;
                    var b = kk % 2 == 0 ? roofSlab : roofFull;
                    if (b != null) ba.SetBlock(b.Id, P(u, level, v));
                    bool gableEnd = alongU ? (u == r.U0 || u == r.U1) : (v == r.V0 || v == r.V1);
                    if (gableEnd && gable != null && kk >= 1)
                        for (int yy = y + WH + 1; yy < level; yy++) ba.SetBlock(gable.Id, P(u, yy, v));
                }
            // tie beams across the short side every 8 cells, at the plate
            var tie = alongU ? plateV : plateU;
            var beamsAt = new List<int>();
            if (alongU) for (int u = r.U0 + 8; u < r.U1 - 3; u += 8) { beamsAt.Add(u); for (int v = r.V0 + 1; v < r.V1; v++) if (tie != null) ba.SetBlock(tie.Id, P(u, y + WH, v)); }
            else for (int v = r.V0 + 8; v < r.V1 - 3; v += 8) { beamsAt.Add(v); for (int u = r.U0 + 1; u < r.U1; u++) if (tie != null) ba.SetBlock(tie.Id, P(u, y + WH, v)); }
            // the walk from the door to the plaza
            var concrete = B("realworld:roadsurface-concrete");
            for (int k = 1; k <= 8; k++)
                for (int w = -1; w <= 1; w++)
                {
                    int u = doorMid.u + du0 * k + (du0 == 0 ? w : 0), v = doorMid.v + dv0 * k + (dv0 == 0 ? w : 0);
                    if (!InSite(u, v) || site.Plaza.Has(u, v)) continue;
                    if (concrete != null) ba.SetBlock(concrete.Id, P(u, y, v));
                }
            ba.Commit();
            // lanterns under the tie beams (not in the conservatory: the sun lights it)
            if (!glassy)
            {
                var lantern = B("game:lantern-large-down") ?? B("game:lantern-small-down");
                if (lantern != null)
                {
                    if (alongU) foreach (int u in beamsAt) for (int v = r.V0 + 6; v < r.V1 - 2; v += 10) Read.SetBlock(lantern.Id, P(u, y + WH - 1, v));
                    else foreach (int v in beamsAt) for (int u = r.U0 + 6; u < r.U1 - 2; u += 10) Read.SetBlock(lantern.Id, P(u, y + WH - 1, v));
                }
            }
            // the name sign outside the door, beside the walk
            var (fu, fv) = (doorMid.u + du0 * 2 + (du0 == 0 ? 3 : 0), doorMid.v + dv0 * 2 + (dv0 == 0 ? 0 : 3));
            var (t, font) = FitSign(name);
            PlaceSignOn(fu, fv, t, frame.Side(PlanSide(du0, dv0)), font);
        }

        /// <summary>Freezes an entity into a statue: every server behaviour gone (no AI, no physics, no health: it neither
        /// moves nor dies), tagged so a reload freezes it again.</summary>
        void Freeze(Entity e)
        {
            e.WatchedAttributes.SetBool("rwzoostatue", true);
            try
            {
                var bs = e.SidedProperties?.Behaviors;
                if (bs != null) foreach (var b in bs.ToList()) e.RemoveBehavior(b);
            }
            catch { }
        }

        void BuildStatues(ZooCatalogue cat, SiteRect r)
        {
            // the species: ours (zoo.json's animals) then the vanilla ones of the habitats, then the other vanilla ones of the
            // region; an adult male of each where there is one
            var codes = new List<string>();
            var seen = new HashSet<string>();
            void Add(string code)
            {
                string key = ZooPlan.SpeciesKey(code);
                if (key.Contains("horse") || key.Contains("burro")) key = key.Split('-')[0];   // the coat colours are one species
                if (!seen.Add(key)) return;
                if (api.World.GetEntityType(new AssetLocation(code)) == null) { Warn($"statue: unknown entity {code}"); return; }
                codes.Add(code);
            }
            string Pick(IEnumerable<string> group) => group.FirstOrDefault(c => c.EndsWith("adult-male") || c.EndsWith("-male")) ?? group.First();
            foreach (var z in cat.Zones)
                foreach (var hc in z.Habitats)
                {
                    var h = cat.Habitat(hc);
                    if (h == null) continue;
                    foreach (var g in h.Animals.Select(a => a.entity).GroupBy(ZooPlan.SpeciesKey)) Add(Pick(g));
                }
            foreach (var z in cat.Zones)
                foreach (var hc in z.Habitats)
                {
                    var h = cat.Habitat(hc);
                    if (h == null) continue;
                    foreach (var g in h.VanillaContext.GroupBy(ZooPlan.SpeciesKey)) Add(Pick(g));
                    foreach (var g in h.AviaryGuests.Select(a => a.entity).GroupBy(ZooPlan.SpeciesKey)) Add(Pick(g));
                }
            // without the live spawn conditions (zoo.json has no climates) the region's other two vanilla animals by hand
            if (!cat.Habitats.Any(h => h.HasClim)) { Add("game:deer-moose-adult-male"); Add("game:pig-eurasian-adult-male"); }
            var plinth = B("game:rockpolished-granite") ?? B("game:cobblestone-granite");
            // two galleries down the hall's length, each an aisle between two rows of plinths that face it (the north row
            // faces south, the south row north), the door's corridor between the galleries; a sign at the aisle edge of
            // each plinth with a clear cell before it. Rows from the door inward, the four rows filled in turn
            // (plinth middles: v0+3, v0+12 | corridor | v1-12, v1-3; signs v0+6, v0+9, v1-9, v1-6)
            var rowsV = new[] { (cv: r.V0 + 3, face: 1, sv: r.V0 + 6), (cv: r.V0 + 12, face: -1, sv: r.V0 + 9), (cv: r.V1 - 12, face: 1, sv: r.V1 - 9), (cv: r.V1 - 3, face: -1, sv: r.V1 - 6) };
            // plinths five apart, or four (a cell between) when five leaves too few places
            int pitch = 4 * Math.Max(1, (r.W - 8) / 5 + 1) >= codes.Count ? 5 : 4;
            int perRow = Math.Max(1, (r.W - 8) / pitch + 1), i = 0;
            foreach (var code in codes)
            {
                int row = i % 4, k = i / 4;
                if (k >= perRow) { Warn($"statue: no room for {code}"); break; }
                i++;
                var (rcv, face, rsv) = rowsV[row];
                int cu = r.U1 - 5 - k * pitch, cv = rcv;
                var (fx, fz) = frame.Dir(0, face);
                float yaw = (float)Math.Atan2(fx, fz);
                for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) if (plinth != null) Read.SetBlock(plinth.Id, P(cu + du, siteY0 + 1, cv + dv));
                var (x, z) = frame.W(cu, cv);
                var e = SpawnEntity(code, x + 0.5, siteY0 + 2.02, z + 0.5);
                if (e != null)
                {
                    e.ServerPos.Yaw = yaw; e.Pos.Yaw = yaw;
                    Freeze(e);
                    counts.Animals++;
                }
                string nm = EntityName(code);
                int paren = nm.IndexOf(" (", StringComparison.Ordinal);
                if (paren > 0) nm = nm.Substring(0, paren);
                if (new AssetLocation(code).Domain == "game") nm += "\nVintage Story";
                var (t, font) = FitSign(nm);
                PlaceSignOn(cu, rsv, t, frame.Side(face > 0 ? "south" : "north"), font);
            }
        }

        /// <summary>Every plant of the zoo once, in beds of two on its own ground (its onBlock, else its first habitat's
        /// ground), rows across the hall, a sign in front of each with a clear cell between.</summary>
        void BuildConservatory(ZooCatalogue cat, SiteRect r)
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
            var lcg = new LCGRandom(api.World.Seed + 11);
            var soil = B("game:soil-medium-normal");
            // bed rows along the hall: (plant row, sign row, the side the reader stands on); aisles three wide between
            // pairs of rows, a double row in the middle (see DESIGN.md section 6)
            var rows = new List<(int pv, int sv, string reader)>();
            for (int b = r.V0; ; b += 18)
            {
                var add = new[] { (b + 2, b + 4, "south"), (b + 10, b + 8, "north"), (b + 11, b + 13, "south"), (b + 19, b + 17, "north") };
                foreach (var row in add) if (row.Item1 < r.V1 && row.Item2 < r.V1) rows.Add(row);
                if (b + 19 >= r.V1) break;
            }
            int perRow = Math.Max(1, (r.W - 4) / 3), n = 0;
            foreach (var (code, onBlock, h) in list)
            {
                int ri = n / perRow, ci = n % perRow;
                if (ri >= rows.Count) { Warn($"conservatory: room for {n} of {list.Count} plants"); break; }
                var (pv, sv, reader) = rows[ri];
                int u = r.U0 + 2 + ci * 3;
                n++;
                var pb = B(code, "conservatory");
                if (pb == null) continue;
                var ground = B(onBlock ?? h.GroundTop) ?? soil;
                BlockPos first = null;
                bool wet = IsAquaticPlant(code);
                var water = wet ? B(h.WaterKind == "salt" ? "game:saltwater-still-7" : "game:water-still-7") : null;
                var sand = B("game:sand-granite");
                for (int k = 0; k < 2; k++)
                {
                    var wp = P(u + k, siteY0 + 1, pv);
                    if (wet && water != null)
                    {
                        // a water plant: a pool one deep sunk into the floor, sand under it
                        var bp = wp.DownCopy();
                        if (sand != null) Read.SetBlock(sand.Id, bp.DownCopy());
                        Read.SetBlock(0, bp); Read.SetBlock(water.Id, bp);
                        PlaceInWater(pb, bp, water);
                        first ??= bp;
                        counts.Plants++;
                        continue;
                    }
                    if (ground != null) Read.SetBlock(ground.Id, wp.DownCopy());
                    PlacePlant(pb, wp, soil, lcg, "conservatory");
                    first ??= wp;
                    counts.Plants++;
                }
                string nm; try { nm = pb.GetPlacedBlockName(api.World, first); } catch { nm = pb.Code.Path; }
                if (pb.Code.Domain == "game") nm += "\nVintage Story";
                var (t, font) = FitSign(nm);
                PlaceSignOn(u, sv, t, frame.Side(reader), font);
            }
            // the butterfly house: every butterfly of the zoo's climates flies among the beds, kept inside by the keeper
            if (cat.Butterflies.Count > 0)
            {
                var inner = new List<(int u, int v)>();
                for (int u = r.U0 + 1; u < r.U1; u++) for (int v = r.V0 + 1; v < r.V1; v++) inner.Add((u, v));
                var box = WorldBox(inner);
                string tag = FormattableString.Invariant($"{box.x1},{box.z1},{box.x2},{box.z2}");
                int k = 0;
                foreach (var code in cat.Butterflies)
                    for (int j = 0; j < 2; j++, k++)
                    {
                        var (bu, bv) = inner[(int)(Hash01(k, 71, 3) * inner.Count) % inner.Count];
                        var (x, z) = frame.W(bu, bv);
                        var e = SpawnEntity(code, x + 0.5, siteY0 + 2.5, z + 0.5);
                        if (e == null) continue;
                        e.WatchedAttributes.SetString("rwzoopen", tag);
                        counts.Animals++;
                    }
                var (bt, bf) = FitSign($"Butterfly house\n{cat.Butterflies.Count} species fly here");
                PlaceSignOn(r.U0 - 2, r.CV - 3, bt, frame.Side("west"), bf);
            }
        }

        /// <summary>A plant at wp by its own placement check; on refusal on a soil patch, else set by hand (and said).</summary>
        void PlacePlant(Block pb, BlockPos wp, Block soil, LCGRandom lcg, string what)
        {
            Read.SetBlock(0, wp);
            bool put;
            try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
            if (!put && soil != null)
            {
                var old = Read.GetBlock(wp.DownCopy());
                Read.SetBlock(soil.Id, wp.DownCopy());
                try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
                if (!put) Read.SetBlock(old.Id, wp.DownCopy());
            }
            if (!put) { Read.SetBlock(pb.Id, wp); Warn($"{what}: plant {pb.Code}: its own placement check refused the spot; set by hand"); }
        }

        /// <summary>The woodyard (a row of each species' wood products, its name sign at the row's start) and the geology
        /// samples (each with its sign beside it) behind it.</summary>
        void BuildWoodEarth(ZooCatalogue cat, SiteRect r)
        {
            var wood = cat.Habitat("woodyard");
            var geo = cat.Habitat("geology");
            var post = B("realworldassets:log-placed-douglasfir-ud");
            // rows of bays: a bay per species, its pieces two deep in the woodyard's order, a log post after it and a gap;
            // the sign at the bay's front with a clear cell, an aisle three wide in front of each row (pitch 7)
            int u = r.U0 + 2, v = r.V0 + 6, u1 = r.U1 - 2;
            if (wood != null)
            {
                var blocksW = wood.Blocks.Select(c => (c, b: B(c, "woodyard"))).Where(t => t.b != null).ToList();
                foreach (var grp in blocksW.GroupBy(t => BlockKey(t.c)))
                {
                    var items = grp.ToList();
                    int bw = (items.Count + 1) / 2;
                    if (u + bw + 1 > u1) { u = r.U0 + 2; v += 7; }
                    if (v + 1 >= r.V1 - 8) { Warn("woodyard: no room for all the species"); break; }
                    for (int k = 0; k < items.Count; k++)
                    {
                        Read.SetBlock(items[k].b.Id, P(u + k % bw, siteY0 + 1, v + k / bw));
                        counts.Blocks++;
                    }
                    if (post != null) { Read.SetBlock(post.Id, P(u + bw, siteY0 + 1, v)); Read.SetBlock(post.Id, P(u + bw, siteY0 + 1, v + 1)); }
                    string key = grp.Key;
                    string nm = Lang.GetIfExists("treegen-species-" + key) ?? Lang.GetIfExists("realworldassets:treegen-species-" + key) ?? Pretty(key.Contains(':') ? key.Substring(key.IndexOf(':') + 1) : key);
                    var (t, font) = FitSign(nm);
                    PlaceSignOn(u + bw / 2, v - 2, t, frame.Side("north"), font);
                    u += bw + 2;
                }
            }
            if (geo != null)
            {
                // the geology samples: a row, each with its sign in front, two cells apart
                u = r.U0 + 2; v += 7;
                foreach (var c in geo.Blocks)
                {
                    var b = B(c, "geology");
                    if (b == null) continue;
                    if (u > u1) { u = r.U0 + 2; v += 6; }
                    if (v >= r.V1) { Warn("geology: no room for all the samples"); break; }
                    var p = P(u, siteY0 + 1, v);
                    Read.SetBlock(b.Id, p);
                    counts.Blocks++;
                    string nm; try { nm = b.GetPlacedBlockName(api.World, p); } catch { nm = b.Code.Path; }
                    if (b.Code.Domain == "game") nm += "\nVintage Story";
                    var (t, font) = FitSign(nm);
                    PlaceSignOn(u, v - 2, t, frame.Side("north"), font);
                    u += 2;
                }
            }
        }
    }
}
