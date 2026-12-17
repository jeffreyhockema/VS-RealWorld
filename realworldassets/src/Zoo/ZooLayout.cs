using System;
using System.Collections.Generic;
using System.Linq;

namespace RealWorldAssets.Zoo
{
    /// <summary>An enclosure in site cells: a pen (a ha-ha round an organic blob), the pinnipeds' pool (a blob with a stone
    /// rim) or a walk-through aviary (a glass box). Front is the step from it toward its viewers (the nearest path).</summary>
    public sealed class SiteEncl
    {
        public PenSlot Pen;
        public string Label;
        public bool Pool, Aviary;
        public readonly List<(int u, int v)> Ring = new(), Inner = new(), Overhang = new(), Beach = new(), Islet = new(), Walk = new(), Posts = new(), Deep = new(), Frame = new();
        public (int u, int v) Door, Sign;
        /// <summary>Sign cells round a shared terrarium (one per species), the front first, each with the direction its reader
        /// stands in.</summary>
        public readonly List<((int u, int v) cell, (int du, int dv) reader)> SpeciesSigns = new();
        public (int du, int dv) Front;
    }

    /// <summary>A plant bed: its sign beside a path, a clear cell, then up to three plants in a row across.</summary>
    public sealed class SiteBed { public int Index; public (int u, int v) Sign; public List<(int u, int v)> Cells = new(); public (int du, int dv) Reader; }

    public sealed class SiteTree { public string Species, Size; public bool Snag; public int U, V, R; }

    public sealed class SiteVerge { public int U, V, Seed; public string Kind, Code; }

    /// <summary>What one habitat's area holds.</summary>
    public sealed class HabLayout
    {
        public ZooHabitat H;
        public int K;
        public readonly List<(int u, int v)> Region = new();
        public readonly List<SiteEncl> Encls = new();
        public readonly List<SiteBed> Beds = new();
        public readonly List<SiteTree> Trees = new();
        public readonly List<(int u, int v, string reader, SiteTree tree)> TreeSigns = new();
        public readonly List<((int u, int v) cell, string reader)> PondSigns = new();
        public SitePond Pond;
        public readonly List<(string code, string name, int u, int v, int du, int dv)> Points = new();
    }

    /// <summary>
    /// The zoo's second plan (docs/zoo/DESIGN.md section 13): what goes in each habitat's area (its enclosures, plant beds,
    /// trees and signs), the verge along the main paths, and the ground's shape (the knoll, its stair, the zones' rolling
    /// terrain). Pure arithmetic over the site plan, no world access: the builder turns it into steps, the offline harness
    /// draws it. An occupancy grid keeps everything apart; the cells that must stay at the build level (the paths and their
    /// edges, the water, the enclosures, the beds and signs, the wall) are marked, and the terrain rises only between them.
    /// </summary>
    public sealed class ZooLayout
    {
        public readonly ZooSite S;
        public readonly int W, D;
        public readonly bool[,] Occ, KeepFlat;
        /// <summary>The ground's height above the build level at each cell: the knoll and its stair, then the terrain.</summary>
        public readonly int[,] H;
        /// <summary>Each cell's distance to the nearest main path (8-neighbour steps).</summary>
        public readonly int[,] MainDist;
        /// <summary>The habitat whose ground an inside cell takes (its own, else the nearest), else -1.</summary>
        public readonly int[,] HabNear;
        /// <summary>The stair up the knoll: its middle line from the foot (height 0) to the plateau, three cells wide across
        /// (StairPU, StairPV the step across).</summary>
        public readonly List<(int u, int v, int h)> Stair = new();
        public int StairPU, StairPV;
        public readonly List<HabLayout> Habs = new();
        public readonly List<SiteVerge> Verge = new();
        readonly Action<string> warn;

        static readonly (int du, int dv)[] Dirs4 = { (0, -1), (0, 1), (-1, 0), (1, 0) };
        public static string PlanSide(int du, int dv) => dv < 0 ? "north" : dv > 0 ? "south" : du > 0 ? "east" : "west";
        static double Hash01(int a, int b, int c = 0) => ZooSite.Noise.Hash01(a, b, c);

        public ZooLayout(ZooSite s, Action<string> warn)
        {
            S = s; W = s.W; D = s.D; this.warn = warn ?? (_ => { });
            Occ = new bool[W, D]; KeepFlat = new bool[W, D]; H = new int[W, D];
            MainDist = ZooSite.DistanceFrom(W, D, (u, v) => s.PathKind[u, v] == ZooSite.PathMain);
            HabNear = new int[W, D];
            var q = new Queue<(int, int)>();
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    HabNear[u, v] = s.HabOf[u, v];
                    if (HabNear[u, v] >= 0) q.Enqueue((u, v));
                }
            while (q.Count > 0)
            {
                var (u, v) = q.Dequeue();
                foreach (var (du, dv) in Dirs4)
                {
                    int a = u + du, b = v + dv;
                    if (!s.In(a, b) || HabNear[a, b] >= 0 || !s.Inside[a, b] || s.Front[a, b]) continue;
                    HabNear[a, b] = HabNear[u, v]; q.Enqueue((a, b));
                }
            }
            // the knoll, and its stair: straight up the side toward the nearest path, never more than a block a step
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                    if (s.NearKnoll(u, v, 2)) H[u, v] = s.BermHeight(u, v);
            if (s.BermR > 0 && (s.StairDU != 0 || s.StairDV != 0))
            {
                StairPU = -s.StairDV; StairPV = s.StairDU;
                var line = new List<(int u, int v, int h)>();
                int prev = s.BermH;
                for (int k = 0; k <= s.BermR + s.BermH + 2; k++)
                {
                    int u = s.BermU + s.StairDU * k, v = s.BermV + s.StairDV * k;
                    if (!s.In(u, v)) break;
                    int h = Math.Max(prev - 1, Math.Min(prev, s.BermHeight(u, v)));
                    if (k <= s.BermTop) h = s.BermH;
                    line.Add((u, v, h));
                    prev = h;
                    if (h == 0) break;
                }
                line.Reverse();
                Stair.AddRange(line);
                foreach (var (u, v, h) in Stair)
                    for (int w = -1; w <= 1; w++)
                    {
                        int a = u + StairPU * w, b = v + StairPV * w;
                        if (s.In(a, b)) H[a, b] = h;
                    }
            }
            InitOcc();
        }

        public bool InSite(int u, int v) => u >= 0 && v >= 0 && u < W && v < D;
        public bool Free(int u, int v) => InSite(u, v) && !Occ[u, v] && H[u, v] == 0;
        public void Occupy(int u, int v) { if (InSite(u, v)) Occ[u, v] = true; }
        public void Flat(int u, int v, int m = 0) { for (int du = -m; du <= m; du++) for (int dv = -m; dv <= m; dv++) if (InSite(u + du, v + dv)) KeepFlat[u + du, v + dv] = true; }

        /// <summary>The step from a cell toward the nearest path (the 4-neighbour with the smallest path distance).</summary>
        public (int du, int dv) TowardPath(int u, int v)
        {
            (int, int) best = (0, 1); int bd = int.MaxValue;
            foreach (var (du, dv) in Dirs4)
                if (InSite(u + du, v + dv) && S.PathDist[u + du, v + dv] < bd) { bd = S.PathDist[u + du, v + dv]; best = (du, dv); }
            return best;
        }

        void InitOcc()
        {
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (!S.Body(u, v)) { Occ[u, v] = true; KeepFlat[u, v] = true; }
                    if (S.PathKind[u, v] != 0) { Occ[u, v] = true; Flat(u, v, 2); }
                    if (S.Stream[u, v]) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(u + du, v + dv); Flat(u, v, 2); }
                    if (S.NearKnoll(u, v, 4)) Occ[u, v] = true;
                }
            foreach (var p in S.Ponds) foreach (var (u, v) in p.Cells) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(u + du, v + dv); Flat(u, v, 2); }
            foreach (var g in S.Signs) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(g.U + du, g.V + dv); Flat(g.U, g.V, 1); }
            foreach (var (u, v) in S.WallCells) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(u + du, v + dv); Flat(u, v, 2); }
        }

        /// <summary>A plant that grows in water (vanilla's aquatic plants, seaweed, kelp, sea grass, water lilies; ours by name).</summary>
        public static bool IsAquaticPlant(string code)
        {
            string p = code.Contains(':') ? code.Substring(code.IndexOf(':') + 1) : code;
            return p.StartsWith("aquatic") || p.StartsWith("seaweed") || p.StartsWith("waterlily") || p.Contains("kelp") || p.Contains("seagrass") || p.Contains("eelgrass");
        }

        // ------------------------------------------------------------------ a habitat

        /// <summary>Plans habitat k's area: the enclosures (the aviary, the pool, then the pens; each as near a path as it fits,
        /// fronting it), the pond's signs, the plant beds along its paths, its trees and their signs.</summary>
        public HabLayout PlanHabitat(int k, IList<(PenSlot pen, string label, bool pool)> pens)
        {
            var h = S.Habs[k];
            var hl = new HabLayout { H = h, K = k };
            Habs.Add(hl);
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (S.HabOf[u, v] == k) hl.Region.Add((u, v));
            if (hl.Region.Count == 0) { warn($"{h.Code}: no area in the plan"); return hl; }
            var near = hl.Region.Where(c => S.PathDist[c.u, c.v] >= 3 && S.PathDist[c.u, c.v] <= 40)
                .OrderBy(c => S.PathDist[c.u, c.v]).ThenBy(c => Hash01(c.u, c.v, 81)).ToList();
            int salt = 0;
            foreach (var (pen, label, pool) in pens)
            {
                var en = Fit(k, near, pen.W, pen.D, !pen.Aviary, 200 + k * 31 + salt++);
                if (en == null) { warn($"{h.Code}: no room for the enclosure of {label}"); continue; }
                en.Pen = pen; en.Pool = pool; en.Aviary = pen.Aviary; en.Label = label;
                hl.Encls.Add(en);
            }
            string nm = h.SignName ?? h.Name;
            var pen0 = hl.Encls.FirstOrDefault(e => !e.Aviary && !e.Pool);
            if (pen0 != null) hl.Points.Add((h.Code + "-pens", nm, pen0.Door.u + pen0.Front.du * 7, pen0.Door.v + pen0.Front.dv * 7, -pen0.Front.du, -pen0.Front.dv));
            var av = hl.Encls.FirstOrDefault(e => e.Aviary);
            if (av != null) hl.Points.Add((h.Code + "-aviary", "the aviary of " + nm, av.Door.u + av.Front.du * 6, av.Door.v + av.Front.dv * 6, -av.Front.du, -av.Front.dv));
            var pl = hl.Encls.FirstOrDefault(e => e.Pool);
            if (pl != null) hl.Points.Add(("sealioncove", pl.Label, pl.Door.u + pl.Front.du * 5, pl.Door.v + pl.Front.dv * 5, -pl.Front.du, -pl.Front.dv));

            hl.Pond = S.Ponds.FirstOrDefault(p => p.H == h);
            var pond = hl.Pond?.Cells ?? new List<(int u, int v)>();
            if (hl.Pond != null && hl.Pond.Boardwalk.Count > 0)
            {
                var (bu, bv) = hl.Pond.Boardwalk[hl.Pond.Boardwalk.Count / 2];
                var (a, b) = hl.Pond.Boardwalk[0]; var (c, d) = hl.Pond.Boardwalk[^1];
                hl.Points.Add(("boardwalk", "the " + (h.Code == "wetland" ? "wetland " : "") + "boardwalk", bu, bv, Math.Sign(c - a) == 0 ? 1 : 0, Math.Sign(c - a) == 0 ? 0 : 1));
            }
            PlanPondSigns(hl, pond);
            PlanBeds(hl, pond.Count > 0);
            PlanTrees(hl);
            PlanTreeSigns(hl);
            return hl;
        }

        /// <summary>The first spot (nearest a path) where an enclosure of w x d fits in habitat k: its front toward the path, a
        /// free cell all round it and a clear walk from its door to the path. A pen or pool is an organic blob of that size
        /// (a rounded square, its edge wavering), an aviary the box itself.</summary>
        SiteEncl Fit(int k, List<(int u, int v)> near, int w, int d, bool organic, int salt)
        {
            // the shape in local cells: a across (0 the door's column), e back from the front (0 the door's row)
            int a0 = -(w / 2), a1 = a0 + w - 1;
            var raw = new HashSet<(int a, int e)>();
            if (!organic) { for (int a = a0; a <= a1; a++) for (int e = 0; e < d; e++) raw.Add((a, e)); }
            else
            {
                double rx = w / 2.0 + 0.7, ry = d / 2.0 + 0.7, ca = (a0 + a1) / 2.0, ce = (d - 1) / 2.0;
                for (int a = a0 - 2; a <= a1 + 2; a++)
                    for (int e = -2; e < d + 2; e++)
                    {
                        double x = Math.Abs((a - ca) / rx), y = Math.Abs((e - ce) / ry);
                        double r = Math.Pow(Math.Pow(x, 2.4) + Math.Pow(y, 2.4), 1 / 2.4) + (ZooSite.Noise.Smooth(a + 64, e + 64, 3.5, salt) - 0.5) * 0.3;
                        if (r < 1) raw.Add((a, e));
                    }
            }
            if (!raw.Any(c => c.a == 0)) return null;
            int eFront = raw.Where(c => c.a == 0).Min(c => c.e);
            var set = new HashSet<(int a, int e)>(raw.Select(c => (c.a, c.e - eFront)));
            bool InShape(int a, int e) => set.Contains((a, e));
            var margin = new HashSet<(int a, int e)>();
            foreach (var (a, e) in set) for (int da = -1; da <= 1; da++) for (int de = -1; de <= 1; de++) if (!InShape(a + da, e + de)) margin.Add((a + da, e + de));

            foreach (var c in near)
            {
                var f = TowardPath(c.u, c.v);
                var ac = (du: -f.dv, dv: f.du); var bk = (du: -f.du, dv: -f.dv);
                (int u, int v) M(int a, int e) => (c.u + ac.du * a + bk.du * e, c.v + ac.dv * a + bk.dv * e);
                bool ok = true;
                foreach (var (a, e) in set) { var (u, v) = M(a, e); if (!Free(u, v) || S.HabOf[u, v] != k) { ok = false; break; } }
                if (!ok) continue;
                foreach (var (a, e) in margin) { var (u, v) = M(a, e); if (!Free(u, v)) { ok = false; break; } }
                if (!ok) continue;
                var walk = new List<(int u, int v)>();
                bool reached = false;
                for (int j = 1; j <= 40; j++)
                {
                    var (u, v) = M(0, -j);
                    if (!InSite(u, v)) break;
                    if (S.PathKind[u, v] != 0) { reached = true; break; }
                    if (!Free(u, v)) break;
                    walk.Add((u, v));
                }
                if (!reached) continue;

                var en = new SiteEncl { Front = f };
                var ring = new HashSet<(int a, int e)>(set.Where(x => !InShape(x.a + 1, x.e) || !InShape(x.a - 1, x.e) || !InShape(x.a, x.e + 1) || !InShape(x.a, x.e - 1)));
                int eBack = set.Where(x => x.a == 0).Max(x => x.e);
                foreach (var (a, e) in set.OrderBy(x => x.e).ThenBy(x => x.a))
                {
                    var cell = M(a, e);
                    if (ring.Contains((a, e))) { en.Ring.Add(cell); continue; }
                    en.Inner.Add(cell);
                    bool overhang = ring.Contains((a + 1, e)) || ring.Contains((a - 1, e)) || ring.Contains((a, e + 1)) || ring.Contains((a, e - 1));
                    if (overhang) en.Overhang.Add(cell);
                    if (overhang && e <= 2) en.Beach.Add(cell);
                    if ((a == 0 || a == -1) && (e == eBack - 1 || e == eBack - 2)) en.Islet.Add(cell);
                    bool deep = true;
                    for (int da = -2; da <= 2 && deep; da++) for (int de = -2; de <= 2; de++) if (!InShape(a + da, e + de)) { deep = false; break; }
                    if (deep) en.Deep.Add(cell);
                }
                if (!organic)
                {
                    // an aviary's timber frame: the corners and every third cell of the ring; its perch posts along the back
                    // and sides, a cell in from the glass, clear of the door's lane
                    foreach (var (a, e) in ring)
                    {
                        int i = a - a0, jj = e;
                        bool side = i == 0 || i == w - 1, end = jj == 0 || jj == d - 1;
                        if ((side && end) || (side ? jj % 3 == 0 : i % 3 == 0)) en.Frame.Add(M(a, e));
                    }
                    foreach (var (pi, pj) in new[] { (1, d - 2), (w - 2, d - 2), (w / 2 + 2, d - 2), (1, d / 2), (w - 2, d / 2), (w / 2 - 2, d - 2) })
                        if (pi >= 1 && pj >= 2 && pi <= w - 2 && pj <= d - 2 && Math.Abs(a0 + pi) >= 1) en.Posts.Add(M(a0 + pi, pj));
                }
                en.Door = M(0, 0);
                (int a, int e) signAt = (-2, -1);
                foreach (var t in new[] { (-2, -1), (-2, 0), (-3, 0), (2, -1), (-1, -2) })
                    if (!InShape(t.Item1, t.Item2) && t.Item1 != 0) { var (u, v) = M(t.Item1, t.Item2); if (Free(u, v) || margin.Contains(t)) { signAt = t; break; } }
                en.Sign = M(signAt.a, signAt.e);
                // the species signs: margin cells beside the shape, the front first, never two side by side
                var picked = new List<(int a, int e)> { signAt };
                foreach (var (a, e) in margin.OrderBy(x => x.e).ThenBy(x => Math.Abs(x.a)))
                {
                    if (a == 0 && e < 0) continue;
                    if (picked.Any(p => Math.Abs(p.a - a) <= 1 && Math.Abs(p.e - e) <= 1)) continue;
                    (int, int)? toward = null;
                    foreach (var (da, de) in Dirs4) if (InShape(a + da, e + de)) { toward = (da, de); break; }
                    if (toward is not { } tw) continue;
                    var cell = M(a, e); var inner = M(a + tw.Item1, e + tw.Item2);
                    en.SpeciesSigns.Add((cell, (cell.u - inner.u, cell.v - inner.v)));
                    picked.Add((a, e));
                }
                en.Walk.AddRange(walk);
                foreach (var (a, e) in set.Concat(margin)) { var (u, v) = M(a, e); Occupy(u, v); }
                foreach (var (a, e) in set) { var (u, v) = M(a, e); Flat(u, v, 2); }
                foreach (var (u, v) in walk) { Occupy(u, v); Flat(u, v, 1); }
                Occupy(en.Sign.u, en.Sign.v); Flat(en.Sign.u, en.Sign.v, 1);
                return en;
            }
            return null;
        }

        /// <summary>A sign per water animal species and water plant round the pond: free cells two (else three) out from the
        /// water, each read from the side away from it, spread round the pond.</summary>
        void PlanPondSigns(HabLayout hl, List<(int u, int v)> pond)
        {
            var h = hl.H;
            int want = h.Aquatic.Select(a => ZooPlan.SpeciesKey(a.entity)).Distinct().Count() + h.Plants.Count(pl => IsAquaticPlant(pl.block));
            if (want == 0 || pond.Count == 0) return;
            var water = new HashSet<(int, int)>(pond);
            var cand = new List<((int u, int v) c, (int du, int dv) away, int dist)>();
            foreach (int dist in new[] { 2, 3 })
                foreach (var (pu, pv) in pond)
                    foreach (var (du, dv) in Dirs4)
                    {
                        var c = (pu + du * dist, pv + dv * dist);
                        bool wet = false;
                        for (int st = 1; st <= dist; st++) wet |= water.Contains((pu + du * st, pv + dv * st));
                        if (wet || !Free(c.Item1, c.Item2)) continue;
                        cand.Add((c, (du, dv), dist));
                    }
            foreach (var (c, away, _) in cand.OrderBy(x => x.dist).ThenBy(x => Hash01(x.c.u, x.c.v, 51)))
            {
                if (hl.PondSigns.Count >= want) break;
                if (hl.PondSigns.Any(l => Math.Abs(l.cell.u - c.u) + Math.Abs(l.cell.v - c.v) < 3) || !Free(c.u, c.v)) continue;
                hl.PondSigns.Add((c, PlanSide(away.du, away.dv)));
                Occupy(c.u, c.v); Flat(c.u, c.v, 1);
            }
            if (hl.PondSigns.Count < want) warn($"{h.Code}: room for {hl.PondSigns.Count} of {want} pond signs");
        }

        /// <summary>A bed per plant species along the area's paths (its trails first, from where the visitor comes in): the
        /// sign beside the path, a clear cell, then up to three plants in a row across.</summary>
        void PlanBeds(HabLayout hl, bool pond)
        {
            var h = hl.H; int k = hl.K;
            var order = Enumerable.Range(0, h.Plants.Count).Where(i => !(pond && IsAquaticPlant(h.Plants[i].block))).ToList();
            if (order.Count == 0) return;
            var spot = S.HabSpots.FirstOrDefault(x => x.h == h);
            double su = spot.h != null ? spot.u : hl.Region.Average(c => c.u), sv = spot.h != null ? spot.v : hl.Region.Average(c => c.v);
            var cand = new List<(int u, int v, (int du, int dv) t, int pri)>();
            foreach (var (u, v) in hl.Region)
            {
                if (S.PathDist[u, v] != 1) continue;
                foreach (var (du, dv) in Dirs4)
                {
                    if (!InSite(u + du, v + dv)) continue;
                    byte pk = S.PathKind[u + du, v + dv];
                    if (pk == 0) continue;
                    int pri = pk is ZooSite.PathTrail or ZooSite.PathOverlook or ZooSite.PathBoardwalk ? 0 : pk == ZooSite.PathMain ? 1 : 2;
                    cand.Add((u, v, (du, dv), pri));
                    break;
                }
            }
            int next = 0;
            foreach (var (u, v, t, _) in cand.OrderBy(c => c.pri).ThenBy(c => Math.Abs(c.u - su) + Math.Abs(c.v - sv)))
            {
                if (next >= order.Count) break;
                if (hl.Beds.Any(b => Math.Abs(b.Sign.u - u) <= 3 && Math.Abs(b.Sign.v - v) <= 3)) continue;
                var bk = (du: -t.du, dv: -t.dv); var pp = (du: -t.dv, dv: t.du);
                var clear = (u: u + bk.du, v: v + bk.dv);
                var mid = (u: u + bk.du * 2, v: v + bk.dv * 2);
                int n = Math.Clamp(h.Plants[order[next]].count, 1, 3);
                var cells = new[] { 0, -1, 1 }.Take(n).Select(s => (u: mid.u + pp.du * s, v: mid.v + pp.dv * s)).ToList();
                if (!Free(u, v) || !Free(clear.u, clear.v) || cells.Any(c => !Free(c.u, c.v) || S.HabOf[c.u, c.v] != k)) continue;
                var bed = new SiteBed { Index = order[next++], Sign = (u, v), Reader = t, Cells = cells };
                hl.Beds.Add(bed);
                Occupy(u, v); Occupy(clear.u, clear.v); Flat(u, v, 1);
                foreach (var (cu, cv) in cells) { foreach (var (du, dv) in Dirs4) Occupy(cu + du, cv + dv); Occupy(cu, cv); Flat(cu, cv, 1); }
            }
            if (next < order.Count) warn($"{h.Code}: room for {next} of {order.Count} plant beds along its paths");
        }

        static int Crown(string size) => size switch { "sapling" => 2, "young" => 4, "mature" => 7, "old" => 10, "snag" => 3, _ => 7 };

        /// <summary>The trees and a snag: a young and a mature one per species, scattered over the area where the paths see
        /// them (five to fifteen cells off a path first), spaced by their crowns, their crowns clear of the paths.</summary>
        void PlanTrees(HabLayout hl)
        {
            var h = hl.H;
            var want = new List<SiteTree>();
            foreach (var t in h.Trees)
            {
                var sz = t.sizes.Where(x => x != "sapling").ToList();
                if (sz.Count == 0) sz = t.sizes.ToList();
                string young = sz.Contains("young") ? "young" : null;
                string mature = sz.Contains("mature") ? "mature" : sz.Contains("old") ? "old" : sz.LastOrDefault(x => x != "young");
                if (mature != null) want.Add(new SiteTree { Species = t.species, Size = mature });
                if (young != null) want.Add(new SiteTree { Species = t.species, Size = young });
                if (young == null && mature == null && sz.Count > 0) want.Add(new SiteTree { Species = t.species, Size = sz[0] });
            }
            foreach (var t in h.Snags.Take(1)) want.Add(new SiteTree { Species = t.species, Size = "snag", Snag = true });
            var order = hl.Region.Where(c => S.PathDist[c.u, c.v] >= 4)
                .OrderBy(c => S.PathDist[c.u, c.v] <= 15 ? 0 : 1).ThenBy(c => Hash01(c.u, c.v, 7)).ToList();
            foreach (var t in want.OrderByDescending(t => Crown(t.Size)))
            {
                t.R = Crown(t.Size) / 2;
                bool done = false;
                foreach (var (u, v) in order)
                {
                    if (S.PathDist[u, v] < t.R + 2) continue;
                    bool ok = true;
                    for (int du = -1; du <= 1 && ok; du++) for (int dv = -1; dv <= 1 && ok; dv++) if (!Free(u + du, v + dv)) ok = false;
                    if (!ok) continue;
                    foreach (var p in hl.Trees)
                    {
                        double need = Math.Max(3, (p.R + t.R) * 0.8), dd = Math.Sqrt((p.U - u) * (double)(p.U - u) + (p.V - v) * (double)(p.V - v));
                        if (dd < need) { ok = false; break; }
                    }
                    if (!ok) continue;
                    t.U = u; t.V = v; hl.Trees.Add(t); done = true;
                    for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(u + du, v + dv);
                    break;
                }
                if (!done) warn($"{h.Code}: no room for the {t.Size} {t.Species}");
            }
        }

        /// <summary>A sign per tree species (and the snag): beside the path nearest its first tree, read from the path.</summary>
        void PlanTreeSigns(HabLayout hl)
        {
            var seen = new HashSet<string>();
            foreach (var t in hl.Trees)
            {
                if (!seen.Add(t.Species + (t.Snag ? "/snag" : ""))) continue;
                (int u, int v)? best = null; double bd = double.MaxValue;
                for (int u = t.U - 24; u <= t.U + 24; u++)
                    for (int v = t.V - 24; v <= t.V + 24; v++)
                    {
                        if (!InSite(u, v) || S.PathDist[u, v] != 1 || !Free(u, v) || !S.Body(u, v)) continue;
                        double dd = Math.Abs(u - t.U) + Math.Abs(v - t.V) + (S.HabOf[u, v] == hl.K ? 0 : 12);
                        if (dd < bd) { bd = dd; best = (u, v); }
                    }
                if (best is not { } b) { warn($"{hl.H.Code}: no room for the sign of {t.Species}"); continue; }
                var r = TowardPath(b.u, b.v);
                hl.TreeSigns.Add((b.u, b.v, PlanSide(r.du, r.dv), t));
                Occupy(b.u, b.v); Flat(b.u, b.v, 1);
            }
        }

        // ------------------------------------------------------------------ the verge

        /// <summary>Along the main paths: young trees of the nearest habitat's own species four cells off the asphalt, spaced
        /// like an informal avenue; clumps of its shrubs and flowers two off; a boulder here and there.</summary>
        public void PlanVerge()
        {
            var trees = new List<(int u, int v)>(); var plants = new List<(int u, int v)>(); var rocks = new List<(int u, int v)>();
            var cand = new List<(int u, int v)>();
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (S.Body(u, v) && MainDist[u, v] >= 2 && MainDist[u, v] <= 5 && S.PathDist[u, v] == MainDist[u, v]) cand.Add((u, v));
            foreach (var (u, v) in cand.OrderBy(c => Hash01(c.u, c.v, 301)))
            {
                int md = MainDist[u, v];
                int hk = HabNear[u, v];
                if (hk < 0) continue;
                var h = S.Habs[hk];
                if (md == 4)
                {
                    if (trees.Any(t => Math.Abs(t.u - u) < 15 && Math.Abs(t.v - v) < 15)) continue;
                    bool ok = true;
                    for (int du = -1; du <= 1 && ok; du++) for (int dv = -1; dv <= 1 && ok; dv++) if (!Free(u + du, v + dv)) ok = false;
                    if (!ok) continue;
                    var sp = h.Trees.Where(t => t.sizes.Contains("young")).Select(t => t.species).ToList();
                    if (sp.Count == 0) continue;
                    Verge.Add(new SiteVerge { U = u, V = v, Kind = "tree", Code = sp[(int)(Hash01(u, v, 31) * sp.Count) % sp.Count], Seed = (int)(Hash01(u, v, 32) * 100000) });
                    trees.Add((u, v));
                    for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(u + du, v + dv);
                }
                else if (md == 2)
                {
                    if (plants.Any(t => Math.Abs(t.u - u) < 7 && Math.Abs(t.v - v) < 7) || !Free(u, v)) continue;
                    var pl = h.Plants.Select(p => p.block).Where(c => !IsAquaticPlant(c) && (c.Contains("shrub-") || c.Contains("flower") || c.Contains("fern") || c.Contains("grass-"))).ToList();
                    if (pl.Count == 0) continue;
                    Verge.Add(new SiteVerge { U = u, V = v, Kind = "plant", Code = pl[(int)(Hash01(u, v, 34) * pl.Count) % pl.Count] });
                    plants.Add((u, v));
                    Occupy(u, v);
                }
                else if (md == 5)
                {
                    if (rocks.Any(t => Math.Abs(t.u - u) < 24 && Math.Abs(t.v - v) < 24) || !Free(u, v)) continue;
                    Verge.Add(new SiteVerge { U = u, V = v, Kind = "boulder" });
                    rocks.Add((u, v));
                    Occupy(u, v);
                }
            }
        }

        // ------------------------------------------------------------------ the terrain

        /// <summary>The zones' ground shapes, between what must stay at the build level: rolling hills (the forests' the
        /// highest, the basin's the lowest), the deserts' flat-topped mesas with sheer sides. Rises from nothing at the flat
        /// cells' edge, at most a block a cell; never under the knoll. Returns the raised cells.</summary>
        public List<(int u, int v)> PlanTerrain()
        {
            var src = ZooSite.DistanceFrom(W, D, (u, v) => KeepFlat[u, v] || !S.Body(u, v) || S.NearKnoll(u, v, 6) || H[u, v] != 0);
            var raised = new List<(int u, int v)>();
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (src[u, v] <= 1 || !S.Body(u, v)) continue;
                    var z = S.Zones[S.ZoneOf[u, v]];
                    var (amp, mesa) = z.Code switch
                    {
                        "nwforests" => (4, false), "coast" => (3, false), "california" => (3, false), "deserts" => (5, true),
                        "greatbasin" => (2, false), "sierra" => (3, false), _ => (2, false),
                    };
                    double n = ZooSite.Noise.Fbm(u, v, 34, 300 + S.ZoneOf[u, v] * 13, 3);
                    double hv;
                    if (mesa) hv = n > 0.60 ? amp : n > 0.56 ? amp * (n - 0.56) / 0.04 : 0;
                    else { double x = Math.Clamp((n - 0.42) / 0.22, 0, 1); hv = amp * x * x * (3 - 2 * x); }
                    double ramp = Math.Min(1, (src[u, v] - 1) / (mesa ? 2.0 : 5.0));
                    int hh = (int)Math.Round(Math.Min(hv, (src[u, v] - 1) * (mesa ? 2.5 : 1.0)) * (mesa ? 1 : ramp));
                    if (hh <= 0) continue;
                    H[u, v] = hh;
                    raised.Add((u, v));
                }
            return raised;
        }
    }
}
