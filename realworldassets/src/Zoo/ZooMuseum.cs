using System;
using System.Collections.Generic;
using System.Linq;
using RealWorld.ClimateRules;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The museum (docs/zoo/MUSEUM.md): one lodge under many roofs. River stone, log posts and plank walls, cedar shake roofs at half
    /// pitch in parallel gables, a glass conservatory with a glass lantern for its west wing, and the great hall's log portico between
    /// the two. The plan is ZooMuseumPlan.cs; here are the shell (a tile a step: floor, walls and roof of each cell follow from the
    /// plan), the light, the hall's furnishing and the grounds; the displays are in ZooSiteGalleries.cs and ZooSiteHalls.cs.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        MuseumPlan Mus => site.Mus;

        /// <summary>Queues the museum (after its ground): the shell, then what stands in it, a small step each.</summary>
        void QueueMuseum(ZooCatalogue cat)
        {
            var m = Mus;
            int u0 = m.Rooms.Min(r => r.R.U0) - 1, v0 = m.Rooms.Min(r => r.R.V0) - 6, u1 = m.Rooms.Max(r => r.R.U1) + 1, v1 = m.Rooms.Max(r => r.R.V1) + 1;
            for (int u = u0; u <= u1; u += 16)
                for (int v = v0; v <= v1; v += 16)
                {
                    int a0 = u, b0 = v, a1 = Math.Min(u1, u + 15), b1 = Math.Min(v1, v + 15);
                    QueuePlan("walls and roofs", a0, b0, a1, b1, () => MuseumShell(a0, b0, a1, b1));
                }
            QueuePlan("portico", m.CU - 18, v0, m.CU + 18, m.Front - 6, BuildPortico);
            foreach (var b in m.Backs.Where(b => b.room != "plants"))
            { var c = b; QueuePlan("display walls", b.u, b.v, b.u + b.du * b.len, b.v + b.dv * b.len, () => BackWall(c.u, c.v, c.du, c.dv, c.len, c.room == "wood" ? 4 : 5)); }
            QueueScenes(cat);
            QueueBeds(cat);
            QueueWoodEarth(cat);
            foreach (var t in m.Rows.Where(t => t.Kind == "tree")) { var r = t.Row; var (u2, v2) = r.At(r.Len - 1, r.Depth + 1); QueuePlan("hall trees", r.U, r.V, u2, v2, () => BuildPlanter(r, cat)); }
            foreach (var room in m.Rooms) { var r = room; QueuePlan("lanterns", r.R.U0, r.R.V0, r.R.U1, r.R.V1, () => HangLanterns(r)); }
            foreach (var door in m.Doors) { var d = door; QueuePlan("room names", d.R.U0 - 6, d.R.V0 - 6, d.R.U1 + 6, d.R.V1 + 6, () => NameDoor(d)); }
            QueuePlan("floor plan and directory", m.CU - 16, m.BoardV - 1, m.CU + 16, m.BoardV + 1, BuildMuseumBoards);
            QueueMuseumGrounds(cat);
            QueuePlan("rail", m.RailU - 2, m.RailV0 - 2, m.RailU + 8, m.RailV1 + 2, BuildMuseumRail);
        }

        // ------------------------------------------------------------------ the ground

        /// <summary>Every cell's ground: lawn, the walk, the planting beds' soil.</summary>
        void PlanMuseumGround()
        {
            int W = site.W, D = site.D;
            layout = null; gSlab = null;
            gTop = new Block[W, D]; gUnder = new Block[W, D]; gH = new int[W, D];
            var lawn = B("game:soil-medium-normal"); var under = B("game:soil-medium-none"); var bed = B("game:soil-medium-none"); var edge = B("game:cobblestone-granite");
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    gUnder[u, v] = under;
                    gTop[u, v] = site.PathKind[u, v] != 0 ? B(site.PathBlock[u, v], "path") ?? lawn : lawn;
                    int b = BedRow(u, v);
                    if (b is >= 1 and <= 3) gTop[u, v] = bed; else if (b == 4) gTop[u, v] = edge;
                }
        }

        /// <summary>The planting border along the front walls: its row from the wall (1 to 3), 4 its stone edge, else 0.</summary>
        int BedRow(int u, int v)
        {
            int e = Mus.Front - v, off = Math.Abs(u - Mus.CU);
            return e is >= 1 and <= 4 && off >= 21 && off <= ZooSite.HallHalf + ZooSite.WingLen + 1 ? e : 0;
        }

        // ------------------------------------------------------------------ the shell

        const string MusPlank = "realworldassets:planks-ponderosapine-ud", MusPale = "realworldassets:planks-aspen-ud", MusShake = "realworldassets:planks-redcedar-ud",
            MusShakeSlab = "realworldassets:plankslab-redcedar-down-free", MusPost = "realworldassets:log-placed-douglasfir-ud", MusGlass = "game:glass-plain", MusGlassSlab = "game:glassslab-plain-down-free";

        /// <summary>A tie beam crosses a wing here (counted from the wing's middle).</summary>
        bool OnBeam(int u) => ZooSite.HallHalf < Math.Abs(u - Mus.CU) && Mus.WingMid.Any(m => Math.Abs(u - m) < 50 && (u - m) % MuseumPlan.Bay == 0);
        bool InDrum(int u, int v) => u > Mus.Drum.U0 && u < Mus.Drum.U1 && v > Mus.Drum.V0 && v < Mus.Drum.V1;

        /// <summary>The highest roof over a cell of the building.</summary>
        MuseumRoof RoofAt(int u, int v)
        {
            MuseumRoof best = null; int h = int.MinValue;
            foreach (var r in Mus.Rooms) foreach (var f in r.Roofs)
                if (f.Over(u, v, 0)) { int k = 2 * f.Base + f.Half(u, v); if (k > h) { h = k; best = f; } }
            return best;
        }

        void MuseumShell(int u0, int v0, int u1, int v1)
        {
            var ba = Bulk();
            var m = Mus; int y = siteY0;
            for (int u = u0; u <= u1; u++)
                for (int v = v0; v <= v1; v++)
                {
                    if (!m.Building(u, v))
                    {
                        // the eaves
                        MuseumRoof over = null;
                        foreach (var r in m.Rooms) foreach (var f in r.Roofs) if (f.Over(u, v, 1) && (over == null || f.Level(u, v) > over.Level(u, v))) over = f;
                        if (over != null) SetRoof(ba, over, u, v);
                        continue;
                    }
                    var room = m.At(u, v); var door = m.Door(u, v); var roof = RoofAt(u, v);
                    int top = roof.Level(u, v) - 1;
                    var floor = room != null ? MuseumFloor(room, u, v) : door != null ? "game:rockpolished-slate" : null;
                    if (floor != null && B(floor) is { } fb) ba.SetBlock(fb.Id, P(u, y, v));
                    if (room == null) for (int dy = 1; dy <= top; dy++) { var b = WallBlock(u, v, dy, top, door); if (b != null) ba.SetBlock(b.Id, P(u, y + dy, v)); }
                    else Timber(ba, room, roof, u, v, top);
                    bool drum = m.Drum.Has(u, v);
                    if (!drum) SetRoof(ba, roof, u, v); else DrumCell(ba, u, v, top + 1);
                    // the hall's eaves over its wings
                    var hall = m.Rooms[0].Roofs[0];
                    if (hall != roof && hall.Over(u, v, 1) && !hall.Over(u, v, 0)) SetRoof(ba, hall, u, v);
                }
            ba.Commit();
        }

        void SetRoof(IBlockAccessor ba, MuseumRoof f, int u, int v)
        {
            int k = f.Half(u, v); bool slab = k % 2 == 0, glass = f.Glass;
            if (glass) glass = !(f.AlongU ? Mus.WingMid.Any(w => Math.Abs(u - w) < 50 && (u - w) % 6 == 0) : false) && !(f.AlongU && (v == f.R.V0 - 1 || u == f.R.U0 - 1));   // cedar ribs, and a cedar edge
            else
            {
                // a skylight along the ridge, between the beams
                int span = f.AlongU ? f.R.D : f.R.W, pos = f.AlongU ? u - Mus.WingMid.OrderBy(w => Math.Abs(u - w)).First() : v - (Mus.Front + 23);
                int at = ((pos % MuseumPlan.Bay) + MuseumPlan.Bay) % MuseumPlan.Bay;
                // over the great scene nearly all of the hall's roof is glass: the light falls on what the hall leads to
                bool scene = f == Mus.Rooms[0].Roofs[0] && v >= Mus.Front + 49;
                bool gable = f.Gable is { } g && v <= f.R.CV && Math.Abs(u - g.mid) < g.half;
                glass = !gable && k >= (span + 1) / 2 - (scene ? 13 : 3) && (at is >= 2 and <= 10 || scene && at != 0) && f.Over(u, v, 0) && (f.AlongU ? u > f.R.U0 + 1 && u < f.R.U1 - 1 : v > f.R.V0 + 1 && v < f.R.V1 - 1);
            }
            var b = B(glass ? slab ? MusGlassSlab : MusGlass : slab ? MusShakeSlab : MusShake);
            if (b != null) ba.SetBlock(b.Id, P(u, siteY0 + f.Level(u, v), v));
        }

        /// <summary>The glass lantern over the conservatory: its walls stand on the wing's roofs, its roof is a hip.</summary>
        void DrumCell(IBlockAccessor ba, int u, int v, int from)
        {
            var d = Mus.Drum; int y = siteY0, kk = Math.Min(Math.Min(u - d.U0, d.U1 - u), Math.Min(v - d.V0, d.V1 - v)) + 1;
            bool ring = kk == 1, post = ring && (u == d.U0 || u == d.U1) && (v == d.V0 || v == d.V1 || v == d.CV);
            var log = B(MusPost); var glass = B(MusGlass);
            if (ring)
                for (int dy = post ? 1 : from; dy <= MuseumPlan.DrumBase; dy++)
                {
                    var b = post ? log : dy == MuseumPlan.DrumBase ? TB("realworldassets:log-placed-douglasfir-" + (v == d.V0 || v == d.V1 ? "we" : "ns")) : dy == from ? B(MusShake) : (v == d.V0 || v == d.V1 ? u - d.U0 : v - d.V0) % 6 == 0 ? log : glass;
                    if (b != null) ba.SetBlock(b.Id, P(u, y + dy, v));
                }
            bool rib = Math.Abs(u - d.CU) == Math.Abs(v - d.CV) || u == d.CU || v == d.CV || ring;
            var rb = B(kk % 2 == 0 ? rib ? MusShakeSlab : MusGlassSlab : rib ? MusShake : MusGlass);
            if (rb != null) ba.SetBlock(rb.Id, P(u, y + MuseumPlan.DrumBase + 1 + kk / 2, v));
        }

        /// <summary>The floor: the great hall's limestone in slate bands with a compass star where its two ways cross, boards, gravel.</summary>
        string MuseumFloor(MuseumRoom r, int u, int v)
        {
            if (r.Code != "hall") return r.Floor;
            const string field = "game:rockpolished-limestone", band = "game:rockpolished-slate", light = "game:rockpolished-whitemarble", warm = "game:rockpolished-sandstone";
            int du = u - Mus.CU, dv = v - (Mus.Front + 17), off = Math.Abs(du);
            double d = Math.Sqrt(du * du + dv * dv);
            if (d < 7.5)
            {
                if (d > 6.5) return band;
                if (d > 5.5) return warm;
                int a = Math.Abs(du), b = Math.Abs(dv), big = Math.Max(a, b), low = Math.Min(a, b);
                return low * 4 <= 5.5 - big ? band : a == b && a <= 3 ? warm : light;   // a star of four points
            }
            int way = Math.Min(off, 99);
            if (way == 4 || off == 12 || off < 12 && (v - Mus.Front - 17 + 60) % 12 == 0) return band;
            return field;
        }

        /// <summary>The block of a wall at a height over the floor.</summary>
        Block WallBlock(int u, int v, int dy, int top, MuseumDoor door)
        {
            var m = Mus; int cu = m.CU, j = v - m.Front, off = Math.Abs(u - cu);
            var rooms = m.Rooms.Where(r => r.R.Has(u, v)).ToList();
            bool alongU = m.Wall(u - 1, v) && m.Wall(u + 1, v) || !m.Wall(u, v - 1) && !m.Wall(u, v + 1), alongV = m.Wall(u, v - 1) && m.Wall(u, v + 1);
            bool corner = (m.Wall(u - 1, v) || m.Wall(u + 1, v)) && (m.Wall(u, v - 1) || m.Wall(u, v + 1));
            bool outside = !m.Building(u - 1, v) || !m.Building(u + 1, v) || !m.Building(u, v - 1) || !m.Building(u, v + 1);
            bool hallWall = m.Rooms[0].R.Has(u, v), front = hallWall && v == m.Rooms[0].R.V0;
            var log = B(MusPost); var beam = TB("realworldassets:log-placed-douglasfir-" + (alongV && !alongU ? "ns" : "we")); var stone = B("game:cobblestone-granite"); var glass = B(MusGlass);
            if (door != null)
            {
                if (dy <= door.H) return null;
                if (dy == door.H + 1) return beam;
            }
            else if (dy <= (m.Doors.FirstOrDefault(d => d.Jamb(u, v))?.H ?? -1) + 1) return log;
            // the posts, six apart
            int i = front ? u - cu : !alongV || alongU && !corner ? u - m.WingMid.OrderBy(w => Math.Abs(u - w)).First() : j - 23;
            if (hallWall && alongU && !front) i = u - cu;
            bool post = corner || (front ? off is 10 or 17 : i % 6 == 0) && door == null;
            if (post) return log;
            int plate = rooms.Min(r => r.WallH), at = ((i % 6) + 6) % 6;
            if (dy == plate || dy == rooms.Max(r => r.WallH) || hallWall && dy == 15) return beam;
            if (dy <= (front || hallWall && outside ? 3 : outside ? 2 : 1)) return stone;
            if (front)
            {
                if (dy > 15) return off <= 12 && dy <= top - 2 && off % 4 != 0 ? glass : off % 4 == 0 && off <= 12 ? log : B(MusPlank);
                return off is >= 12 and <= 15 && dy is >= 4 and <= 7 ? glass : B(MusPlank);
            }
            if (hallWall)
            {
                if (dy is >= 11 and <= 14 || dy > 16 && dy <= top - 1) return glass;                  // the hall's windows over the wings' roofs
                return outside ? at is >= 1 and <= 5 && dy is >= 4 and <= 7 ? glass : B(MusPlank) : B(MusPale);
            }
            if (!outside) return B(dy > plate ? MusPlank : MusPale);
            if (rooms.Any(r => r.Glass)) return glass;
            if (dy > plate)
            {
                // a gable: a window in its middle
                var f = RoofAt(u, v);
                int d = alongU ? Math.Abs(u - (f.Gable?.mid ?? u)) : Math.Abs(v - f.R.CV);
                return dy >= plate + 2 && dy <= top - 2 && d <= 7 ? glass : B(MusPlank);
            }
            bool low = rooms.Any(r => r.Code == "wood");   // nothing tall stands before Wood & Earth's walls; the scenes' backs reach higher
            return (low ? at is >= 2 and <= 4 && dy is >= 4 and <= 6 : at is >= 1 and <= 5 && dy is 6 or 7) ? glass : B(MusPlank);
        }

        /// <summary>The timber inside a room: the posts under the valleys between its roofs, the plates along them, the tie beams
        /// with a king post to each ridge.</summary>
        void Timber(IBlockAccessor ba, MuseumRoom r, MuseumRoof f, int u, int v, int top)
        {
            if (InDrum(u, v)) return;
            int y = siteY0; var post = B(MusPost); var alongU = TB("realworldassets:log-placed-douglasfir-we"); var alongV = TB("realworldassets:log-placed-douglasfir-ns");
            void Set(Block b, int dy) { if (b != null) ba.SetBlock(b.Id, P(u, y + dy, v)); }
            if (!f.AlongU)
            {
                // the hall and the reptiles' room: beams across, every twelve cells
                if ((v - Mus.Front - 23) % MuseumPlan.Bay != 0 || r.Code == "hall" && v > Mus.Front + 50) return;
                Set(alongU, r.WallH);
                if (u == Mus.CU) for (int dy = r.WallH + 1; dy <= top; dy++) Set(post, dy);
                else if (Math.Abs(u - Mus.CU) == 8) for (int dy = r.WallH + 1; dy <= top; dy++) Set(post, dy);
                return;
            }
            bool valley = r.Roofs.Count > 1 && r.Roofs.Any(q => q.R.V1 == v) && v != r.R.V1, beam = OnBeam(u);
            if (valley) { if (beam) for (int dy = 1; dy <= top; dy++) Set(post, dy); else { Set(alongU, r.WallH); if (r.Glass) return; } }
            else if (beam) { Set(alongV, r.WallH); if (v == f.R.CV) for (int dy = r.WallH + 1; dy <= top; dy++) Set(post, dy); }
        }

        /// <summary>The portico before the great hall: log columns in pairs on stone piers, a beam across them, the carved name over
        /// the doors.</summary>
        void BuildPortico()
        {
            int y = siteY0, v0 = Mus.Rooms[0].R.V0, cu = Mus.CU;
            var stone = B("game:cobblestone-granite"); var log = B(MusPost); var beamU = TB("realworldassets:log-placed-douglasfir-we"); var beamV = TB("realworldassets:log-placed-douglasfir-ns"); var cap = B("game:cobblestoneslab-granite-down-free");
            foreach (int s in new[] { -1, 1 })
                foreach (int k in new[] { 10, 16 })   // clear of the carved name, seen from the walk
                {
                    for (int a = 0; a <= 1; a++) for (int b = 0; b <= 1; b++)
                        for (int dy = 1; dy <= 15; dy++) { var bl = dy <= 3 ? stone : log; if (bl != null) Read.SetBlock(bl.Id, P(cu + s * (k + a), y + dy, v0 - 5 + b)); }
                    // beams back to the wall
                    for (int v = v0 - 3; v < v0; v++) if (beamV != null) Read.SetBlock(beamV.Id, P(cu + s * k, y + 15, v));
                }
            for (int du = -17; du <= 17; du++) for (int b = 0; b <= 1; b++) if (beamU != null) Read.SetBlock(beamU.Id, P(cu + du, y + 15, v0 - 5 + b));
            // the gable over the beam: posts up to the rafters, boards between them at its sides
            var roof = Mus.Rooms[0].Roofs[0]; var plank = B(MusPlank);
            for (int du = -16; du <= 16; du++)
            {
                int top = roof.Level(cu + du, v0 - 4) - 1;
                for (int dy = 16; dy <= top; dy++) { var b = du % 4 == 0 ? log : Math.Abs(du) > 12 ? plank : null; if (b != null) Read.SetBlock(b.Id, P(cu + du, y + dy, v0 - 4)); }
            }
            Carve("museum", cu, y + 8, v0 - 1, 0, -1, "Real World Museum");
            var lantern = B("game:lantern-large-down");
            foreach (int s in new[] { -1, 1 })
                if (lantern != null && beamU != null) { for (int k = 12; k <= 15; k++) Read.SetBlock(beamU.Id, P(cu + s * k, y + 9, v0 - 5)); Read.SetBlock(lantern.Id, P(cu + s * 14, y + 8, v0 - 5)); }
        }

        /// <summary>The lanterns under a room's beams, over its walks; chandeliers in the great hall.</summary>
        void HangLanterns(MuseumRoom r)
        {
            var lantern = B("game:lantern-large-down"); int F = Mus.Front, y = siteY0;
            if (lantern == null) return;
            void Hang(int u, int v, int dy) { if (Read.GetBlock(P(u, y + dy, v)).Id == 0 && Read.GetBlock(P(u, y + dy + 1, v)).Id != 0) Read.SetBlock(lantern.Id, P(u, y + dy, v)); }
            if (r.Code == "hall")
            {
                var big = B("game:chandelier-candle8");
                for (int v = r.R.V0 + 1; v < F + 50; v++)
                    if ((v - F - 23) % MuseumPlan.Bay == 0) foreach (int du in new[] { -8, 8 }) if (big != null) Read.SetBlock(big.Id, P(Mus.CU + du, y + r.WallH - 1, v));
                // and lanterns on the posts of its side walls
                for (int j = -1; j <= 47; j += 6)
                    foreach (int s in new[] { -1, 1 })
                    {
                        if (j is > 11 and < 23) continue;
                        var wallLamp = B("game:lantern-large-" + frame.Side(s < 0 ? "west" : "east"));
                        var p = P(Mus.CU + s * (ZooSite.HallHalf - 1), y + 8, F + j);
                        if (wallLamp != null && Read.GetBlock(p).Id == 0) Read.SetBlock(wallLamp.Id, p);
                    }
                return;
            }
            if (r.Code == "reptiles")
            {
                for (int v = r.R.V0 + 1; v < r.R.V1; v++)
                    if ((v - F - 23) % MuseumPlan.Bay == 0) foreach (int du in new[] { -12, 0, 12 }) Hang(Mus.CU + du + (du == 0 ? 1 : 0), v, r.WallH - 1);
                return;
            }
            // and on the posts of its long walls, between the beams
            foreach (var (v, side) in new[] { (r.R.V0, "north"), (r.R.V1, "south") })
                for (int u = r.R.U0 + 1; u < r.R.U1; u++)
                {
                    int pos = u - Mus.WingMid.OrderBy(w => Math.Abs(u - w)).First();
                    if (r.Glass || ((pos % MuseumPlan.Bay) + MuseumPlan.Bay) % MuseumPlan.Bay != 6 || Mus.Door(u - 1, v) != null || Mus.Door(u + 1, v) != null) continue;
                    var lamp = B("game:lantern-large-" + frame.Side(side)); var p = P(u, y + 7, v + (side == "north" ? 1 : -1));
                    if (lamp != null && Read.GetBlock(p).Id == 0) Read.SetBlock(lamp.Id, p);
                }
            int[] walks = r.Code switch { "plants" => new[] { 6, 17, 29, 40 }, "wood" => new[] { 6, 17, 29, 40 }, "birds" => new[] { 54, 70, 86 }, "large" => new[] { 50, 57, 63 }, "medium" => new[] { 75, 86 }, _ => new[] { 74, 87 } };
            for (int u = r.R.U0 + 1; u < r.R.U1; u++) if (OnBeam(u)) foreach (int j in walks) Hang(u, F + j, r.WallH - 1);
        }

        /// <summary>A planter in the great hall: a young vine maple over ferns, in a stone edge.</summary>
        void BuildPlanter(StageRow row, ZooCatalogue cat)
        {
            var edge = B("game:rockpolished-granite"); var soil = B("game:soil-medium-normal"); var log = B("realworldassets:log-placed-vinemaple-ud"); var leaves = B("realworldassets:leaves-placed-vinemaple");
            BlockPos At(int a, int e, int dy) { var (u, v) = row.At(a, e); return P(u, siteY0 + dy, v); }
            void Put(Block b, int a, int e, int dy) { if (b != null && Read.GetBlock(At(a, e, dy)).Id == 0) Read.SetBlock(b.Id, At(a, e, dy)); }
            int last = row.Len - 1, mid = last / 2;
            for (int a = 0; a <= last; a++) for (int e = 0; e <= 2; e++) Put(e == 1 && a > 0 && a < last ? soil : edge, a, e, 1);
            for (int dy = 2; dy <= 7; dy++) Put(log, mid, 1, dy);
            for (int dy = 5; dy <= 9; dy++)
                for (int a = -3; a <= 3; a++) for (int e = -2; e <= 2; e++)
                {
                    double q = a * a / 8.0 + e * e / 5.0 + (dy - 7) * (dy - 7) / 5.5;
                    if (q + (Hash01(row.U + a, row.V + e, dy) - 0.5) * 0.5 < 1) Put(leaves, mid + a, 1 + e, dy);
                }
            var ferns = (cat.Habitat("rainforest")?.Plants ?? new()).Where(p => p.onBlock == null && p.block.Contains("fern")).Select(p => p.block).ToList();
            for (int a = 1; a < last; a++)
                if (a != mid && ferns.Count > 0 && QB(ferns[(int)(Hash01(row.U, row.V + a, 91) * ferns.Count) % ferns.Count]) is { } f) { PlacePlant(f, At(a, 1, 2), soil, stageRnd, "hall trees"); counts.Plants++; }
        }

        /// <summary>The carved names over a doorway: on each side the room that lies beyond it, the wings' big boards in the hall.</summary>
        void NameDoor(MuseumDoor d)
        {
            int y = siteY0;
            foreach (int s in new[] { -1, 1 })   // the reader's side: the low one, then the high one
            {
                string here = s < 0 ? d.Low : d.High, there = s < 0 ? d.High : d.Low;
                if (here == null || there == null) continue;
                var room = Mus.Room(there);
                bool big = here == "hall" && there is "plants" or "wood";
                string board = big ? "hall-" + there : room.Board;
                int u = d.AlongU ? d.R.CU : d.R.U0 + s, v = d.AlongU ? d.R.V0 + s : d.R.CV;
                Carve(board, u, y + d.H + 2, v, d.AlongU ? 0 : s, d.AlongU ? s : 0, room.Name);
            }
        }

        // ------------------------------------------------------------------ the boards in the entrance

        /// <summary>The floor plan (the reader's right), the mod key and the directory (the left), between log posts on a stone foot.</summary>
        void BuildMuseumBoards()
        {
            var m = Mus; int y = siteY0, v = m.BoardV;
            var foot = B("game:cobblestone-granite"); var log = B(MusPost); var beam = TB("realworldassets:log-placed-douglasfir-we"); var board = B("realworldassets:zoopaint-brown");
            foreach (var (u, w) in m.Boards())
            {
                int k = u - m.CU; bool post = k is -5 or 5 or 11;
                for (int dy = 1; dy <= 8; dy++)
                {
                    var b = dy == 1 ? foot : dy == 8 ? beam : post ? log : k > 0 ? board : null;
                    if (b != null) Read.SetBlock(b.Id, P(u, y + dy, w));
                }
            }
            if (FloorPlanCarving() is { } plan) Carve(plan, m.MapU, y + 2, v, 0, -1, "Floor plan");
            Carve("directory", m.DirU, y + 7, v, 0, -1, "Directory");
            Carve("modkey", m.KeyU, y + 7, v, 0, -1, "Mod key");
            var lamp = B("game:lantern-large-" + frame.Side("south"));
            // a row of lamps along the beam, and one on each post at reading height: the boards face away from the door's daylight
            if (lamp != null)
            {
                foreach (int k in new[] { -16, -5, -2, 2, 5, 8, 11, 14, 16 }) Read.SetBlock(lamp.Id, P(m.CU + k, y + 8, v - 1));
                foreach (int k in new[] { -5, 5, 11 }) Read.SetBlock(lamp.Id, P(m.CU + k, y + 4, v - 1));
            }
            // the rooms by their numbers, two to a row (the reader faces plan south: the first at the east)
            for (int i = 0; i < m.Rooms.Count; i++)
                OnWall("realworldassets:zoopanel-list-wall", m.DirU + (i % 2 == 0 ? 1 : -1), y + 6 - i / 2, v - 1, "south", $"{m.Rooms[i].Number}  {m.Rooms[i].Name.ToUpperInvariant()}\n{m.Rooms[i].Note}", ListBox);
            KeyPanels(m.KeyU, y + 6, v - 1, 5);
            // from behind, on the way out
            Carve("goodbye", m.MapU, y + 4, v + 1, 0, 1, "Thank you");
        }

        /// <summary>The floor plan, carved from the plan itself: walls, walks, displays, the rooms' numbers; what lies ahead of the
        /// reader (the south) at the top, "you are here" in red.</summary>
        Carving FloorPlanCarving()
        {
            var c = GetCarving("floorplan")?.Copy();
            if (c == null) return null;
            var m = Mus; string Z(string p) => "realworldassets:zoopaint-" + p;
            int u0 = m.Rooms.Min(r => r.R.U0), u1 = m.Rooms.Max(r => r.R.U1), v0 = m.Rooms.Min(r => r.R.V0) - 6, v1 = m.Rooms.Max(r => r.R.V1);
            const int X0 = 5, X1 = 170, Y0 = 15, Y1 = 91;
            double sc = Math.Max((u1 - u0 + 1) / (double)(X1 - X0 + 1), (v1 - v0 + 1) / (double)(Y1 - Y0 + 1));
            double ox = (X0 + X1 + 1) / 2.0 - (u1 - u0 + 1) / sc / 2, oy = (Y0 + Y1 + 1) / 2.0 - (v1 - v0 + 1) / sc / 2;
            (int x, int y) Px(double u, double v) => ((int)Math.Floor(ox + (u1 - u + 0.5) / sc), (int)Math.Floor(oy + (v1 - v + 0.5) / sc));
            void Put(int x, int y, string col, byte depth) { if (x >= X0 && x <= X1 && y >= Y0 && y <= Y1) { c.Paint[x, y] = Z(col); c.Depth[x, y] = depth; } }
            var shown = new Dictionary<(int, int), string>();
            foreach (var r in m.Rows) foreach (var q in r.Row.Cells()) shown[q] = r.Kind switch { "bed" => "leaf", "tank" => "water", "stone" => "stone", "star" => "gold", "wood" => "tan", _ => "sage" };
            for (int x = X0; x <= X1; x++)
                for (int y = Y0; y <= Y1; y++)
                {
                    int u = (int)Math.Round(u1 + 0.5 - (x + 0.5 - ox) * sc), v = (int)Math.Round(v1 + 0.5 - (y + 0.5 - oy) * sc);
                    if (u < u0 || u > u1 || v < v0 || v > v1 || !m.Building(u, v)) continue;
                    if (shown.TryGetValue((u, v), out var col)) Put(x, y, col, 5); else Put(x, y, "cream", 6);
                }
            // the walls by their lines, so none falls between two pixels; the doorways left open
            for (int u = u0; u <= u1; u++)
                for (int v = v0; v <= v1; v++)
                    if (m.Wall(u, v)) { var (x, y) = Px(u, v); bool open = m.Door(u, v) != null; Put(x, y, open ? "cream" : "bark", (byte)(open ? 6 : 3)); }
            string[] digits = { "00100 01100 00100 00100 00100 00100 01110", "01110 10001 00001 00110 01000 10000 11111", "01110 10001 00001 00110 00001 10001 01110", "00010 00110 01010 10010 11111 00010 00010",
                "11111 10000 11110 00001 00001 10001 01110", "01110 10000 11110 10001 10001 10001 01110", "11111 00001 00010 00100 00100 01000 01000", "01110 10001 10001 01110 10001 10001 01110" };
            foreach (var r in m.Rooms)
            {
                var (cx, cy) = Px(r.R.CU, r.Code == "hall" ? m.Front + 33 : r.R.CV);
                for (int dx = -5; dx <= 5; dx++) for (int dy = -6; dy <= 6; dy++) if (Math.Abs(dx) < 5 || Math.Abs(dy) < 6) Put(cx + dx, cy + dy, "pine", 2);
                var rows = digits[(r.Number - 1) % digits.Length].Split(' ');
                for (int dy = 0; dy < 7; dy++) for (int dx = 0; dx < 5; dx++) if (rows[dy][dx] == '1') Put(cx - 2 + dx, cy - 3 + dy, "cream", 1);
            }
            var (hx, hy) = Px(m.CU, m.BoardV - 4);
            for (int dx = -2; dx <= 2; dx++) for (int dy = -2; dy <= 2; dy++) if (Math.Abs(dx) + Math.Abs(dy) <= 2) Put(hx + dx, hy + dy, "red", 1);
            return c;
        }

        // ------------------------------------------------------------------ the grounds

        /// <summary>The border along the front walls (shrubs and ferns at the wall, flowers before them, in drifts of one kind), the young
        /// trees on the lawn and the lamps along the walk.</summary>
        void QueueMuseumGrounds(ZooCatalogue cat)
        {
            var m = Mus; int F = m.Front, v0 = m.Rooms[0].R.V0;
            var native = new[] { "westconifer", "rainforest", "oakwood", "subalpine" }.Select(cat.Habitat).Where(h => h != null).SelectMany(h => h.Plants).Where(p => p.onBlock == null && !IsAquaticPlant(p.block))
                .Select(p => p.block).Distinct().Where(c => !c.Contains("broom") && !c.Contains("blackberry") && !c.Contains("thistle") && !c.Contains("eaten") && c.StartsWith("realworldassets:")).ToList();
            var tall = native.Where(c => c.Contains("shrub") || c.Contains("swordfern") || c.Contains("oregongrape") || c.Contains("huckleberry")).ToList();
            var mid = native.Where(c => c.Contains("fern") || c.Contains("salal") || c.Contains("beargrass") || c.Contains("snowberry")).ToList();
            var low = native.Where(c => c.Contains("flower") || c.Contains("oxalis") || c.Contains("paintbrush")).ToList();
            if (tall.Count == 0 || mid.Count == 0 || low.Count == 0) Warn("no plants for the museum's border");
            else
                for (int u = 0; u < site.W; u += 16)
                {
                    int a0 = u, a1 = Math.Min(site.W - 1, u + 15);
                    if (!Enumerable.Range(a0, a1 - a0 + 1).Any(x => BedRow(x, F - 1) != 0)) continue;
                    QueuePlan("front border", a0, F - 3, a1, F - 1, () =>
                    {
                        var lcg = new LCGRandom(api.World.Seed + 61 + a0); var soil = B("game:soil-medium-normal");
                        for (int x = a0; x <= a1; x++)
                            foreach (var (row, list, odds, run) in new[] { (1, tall, 0.62, 5), (2, mid, 0.7, 4), (3, low, 0.85, 6) })
                            {
                                if (BedRow(x, F - row) != row || Hash01(x, row, 153) > odds) continue;
                                var pb = QB(list[(int)(Hash01((x + row * 2) / run, row, 159) * list.Count) % list.Count]);
                                if (pb == null) continue;
                                PlacePlant(pb, P(x, siteY0 + 1, F - row), soil, lcg, "front border");
                                counts.Plants++;
                            }
                    });
                }
            int seed = 700;
            foreach (var (du, v, sp) in new[] { (-38, 12, "vinemaple"), (38, 12, "vinemaple"), (-98, 10, "bigleafmaple"), (98, 10, "bigleafmaple"), (-74, 7, "pacificdogwood"), (74, 7, "pacificdogwood"), (-112, 18, "douglasfir"), (112, 18, "douglasfir") })
            {
                int u = m.CU + du, sd = seed++; string s = sp;
                QueuePlan("lawn tree", u - 6, v - 6, u + 6, v + 6, () => { string why = TreeRoster.GrowAt(s, "young", P(u, siteY0, v), sd, out _); if (why != null) Warn($"lawn tree {s}: {why}"); else counts.Trees++; });
            }
            QueuePlan("lamps", m.CU - 22, 2, m.CU + 22, F, () =>
            {
                foreach (int s in new[] { -1, 1 }) { foreach (int v in new[] { 3, 10 }) LampPost(m.CU + s * 6, v); LampPost(m.CU + s * 21, v0 - 9); }
            });
            // a few shrubs and flowers round the lawn's trees
            QueuePlan("lawn", 0, 0, site.W - 1, F - 6, () =>
            {
                var lcg = new LCGRandom(api.World.Seed + 67); var grass = QB("game:tallgrass-short-free"); var soil = B("game:soil-medium-normal");
                for (int u = 1; u < site.W - 1; u++)
                    for (int v = 1; v < F - 6; v++)
                    {
                        if (site.PathKind[u, v] != 0 || Math.Abs(u - m.CU) < 24) continue;
                        double n = ZooSite.Noise.Fbm(u, v, 14, 171, 2), r = Hash01(u, v, 172);
                        var p = P(u, siteY0 + 1, v);
                        if (Read.GetBlock(p).Id != 0) continue;
                        if (n > 0.62 && r < 0.45 && low.Count > 0) { if (QB(low[(int)(ZooSite.Noise.Smooth(u, v, 9, 173) * 0.999 * low.Count)]) is { } pb) { PlacePlant(pb, p, soil, lcg, "lawn"); counts.Plants++; } }
                        else if (grass != null && r < 0.22) Read.SetBlock(grass.Id, p);
                    }
            });
        }

        /// <summary>The rail spur beside Wood &amp; Earth: the track between two buffer stops, and a log stack.</summary>
        void BuildMuseumRail()
        {
            var m = Mus; int y = siteY0;
            var rail = TB("realworld:rail-ns"); var post = B(MusPost); var beam = TB("realworldassets:log-placed-douglasfir-we"); var log = TB("realworldassets:log-placed-douglasfir-ns");
            for (int v = m.RailV0; v <= m.RailV1; v++) if (rail != null) Read.SetBlock(rail.Id, P(m.RailU, y + 1, v));
            foreach (int v in new[] { m.RailV0 - 1, m.RailV1 + 1 })
                for (int du = -1; du <= 1; du++) { if (du != 0 && post != null) Read.SetBlock(post.Id, P(m.RailU + du, y + 1, v)); if (beam != null) Read.SetBlock(beam.Id, P(m.RailU + du, y + 2, v)); }
            if (log != null)
                for (int v = m.RailV1 - 8; v <= m.RailV1 - 1; v++)
                    for (int du = 3; du <= 6; du++) { Read.SetBlock(log.Id, P(m.RailU + du, y + 1, v)); if (du is 4 or 5) Read.SetBlock(log.Id, P(m.RailU + du, y + 2, v)); }
        }

        // ------------------------------------------------------------------ the spots

        void MuseumPoints(ZooRecord rec)
        {
            var m = Mus; int F = m.Front, cu = m.CU, west = m.Room("birds").R.U1, east = m.Room("large").R.U0;
            void Add(string code, string name, int u, int v, int du, int dv, float pitch = 0, int dy = 1, bool fly = false)
            {
                var (x, z) = frame.W(u, v);
                rec.Points.Add(new SitePoint { Code = code, Name = name, X = x + 0.5, Y = siteY0 + dy, Z = z + 0.5, Heading = frame.Heading(du, dv), Pitch = pitch, Fly = fly });
            }
            Add("entrance", "the museum's doors, from the walk", cu, F - 17, 0, 1, 12);
            Add("front", "the museum, from before its lawn", cu, 2, 0, 1, 12, 2, true);
            Add("hall", "the great hall, inside the doors", cu, F + 2, 0, 1, 6);
            Add("animals", "the great scene at the hall's end", cu, F + 38, 0, 1, 4);
            Add("map", "the floor plan", m.MapU, m.BoardV - 6, 0, 1, 14);
            Add("directory", "the mod key and the directory", m.CU + 11, m.BoardV - 5, 0, 1, 14);
            Add("plants", "the Plant Conservatory, inside its doorway", west - 3, F + 17, -1, 0, 2);
            Add("birds", "the Bird House, inside its doorway", west - 3, F + 56, -1, 0, 0);
            Add("reptiles", "the reptiles and amphibians", cu, F + 63, 0, 1, 2);
            Add("small", "the small animals", east + 2, F + 87, 1, 0, 4);
            Add("medium", "the medium animals", m.Room("medium").R.U1 - 3, F + 86, -1, 0, 2);
            Add("large", "the large animals, from the hall", east + 2, F + 57, 1, 0, 0);
            Add("wood", "Wood & Earth, inside its doorway", east + 3, F + 17, 1, 0, 4);
            Add("rail", "the rail spur", m.RailU + 1, m.RailV0 - 5, 0, 1, -16, 3, true);
            Add("overview", "above the museum", cu, F + 47, 0, 1, -88, 112, true);
        }
    }
}
