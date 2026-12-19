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
        public (int u, int v) Door;
        /// <summary>The cells its furniture stands on: no animal is put there.</summary>
        public readonly HashSet<(int u, int v)> Taken = new();
        /// <summary>An aviary's outer size, the row (from the front) of the partition before its birds of prey (0 none), its
        /// way out at the back (a path runs there) and that path's cells.</summary>
        public int BoxW, BoxD, Partition;
        public (int u, int v)? BackDoor;
        /// <summary>Where its panels stand, the first beside the way in, all read from the front: one for a species' pen, more
        /// when a shared enclosure's list runs on.</summary>
        public readonly List<(int u, int v)> Panels = new();
        /// <summary>A pen's viewing place: a low rail across its front (the panels stand in it) and the paving before it.</summary>
        public readonly List<(int u, int v)> Rail = new(), Pad = new();
        public (int du, int dv) Front;
    }

    /// <summary>A plant bed: a cell beside a path (its label there, if this is where the zoo labels the species), a clear cell,
    /// then up to three plants in a row across.</summary>
    public sealed class SiteBed { public int Index; public bool Labelled; public (int u, int v) Sign; public List<(int u, int v)> Cells = new(); public (int du, int dv) Reader; }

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
    /// trees and signs), the lamps and the verge along the main paths, and the ground's shape (the knoll, its stair, the zones' rolling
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
        /// <summary>The lamp posts along the main paths.</summary>
        public readonly List<(int u, int v)> Lamps = new();
        readonly Action<string> warn;

        // ---- the signs' rules (docs/zoo/DESIGN.md section 15): a plant or tree species is labelled once in the whole zoo (the
        // Plant Conservatory labels every one), a habitat labels at most LabelsPerHabitat of its plants, and no label stands
        // within SignGap cells of another sign
        public const int SignGap = 8, LabelsPerHabitat = 8;
        readonly List<(int u, int v)> signCells = new();
        readonly HashSet<string> labelled = new();
        readonly Func<string, string> plantName;
        bool SignClear(int u, int v, int gap = SignGap) => !signCells.Any(c => Math.Max(Math.Abs(c.u - u), Math.Abs(c.v - v)) < gap);
        public IReadOnlyList<(int u, int v)> SignCells => signCells;

        static readonly (int du, int dv)[] Dirs4 = { (0, -1), (0, 1), (-1, 0), (1, 0) };
        public static string PlanSide(int du, int dv) => dv < 0 ? "north" : dv > 0 ? "south" : du > 0 ? "east" : "west";
        static double Hash01(int a, int b, int c = 0) => ZooSite.Noise.Hash01(a, b, c);

        /// <param name="plantName">A plant block's display name: variants of one name share one label.</param>
        public ZooLayout(ZooSite s, Action<string> warn, Func<string, string> plantName = null)
        {
            S = s; W = s.W; D = s.D; this.warn = warn ?? (_ => { }); this.plantName = plantName ?? (c => c);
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
            // the banks between the areas
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (s.BankH[u, v] > 0) H[u, v] = s.BankH[u, v];
            foreach (var p in s.Problems) this.warn(p);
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
                    if (S.NearKnoll(u, v, 4) || S.Border[u, v] != 0) Occ[u, v] = true;
                }
            foreach (var p in S.Ponds) foreach (var (u, v) in p.Cells) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(u + du, v + dv); Flat(u, v, 2); }
            foreach (var g in S.Signs) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(g.U + du, g.V + dv); Flat(g.U, g.V, 1); }
            foreach (var m in S.Monuments)
            {
                for (int k = -5; k <= 4; k++) for (int e = -1; e <= SiteMonument.Open; e++) { var (u, v) = m.At(k, e); Occupy(u, v); Flat(u, v, 1); }
                signCells.Add((m.U, m.V));
            }
            foreach (var p in S.Fingerposts) { for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Occupy(p.U + du, p.V + dv); Flat(p.U, p.V, 1); signCells.Add((p.U, p.V)); }
            foreach (var g in S.Signs) signCells.Add((g.U, g.V));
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
                SiteEncl en = null;
                // an aviary smaller when the area has no room for the full one; a pen at least keeps two thirds of its size
                foreach (double f in pen.Aviary ? new[] { 1, 0.85, 0.7 } : new[] { 1, 0.9, 0.8, 0.67 })
                {
                    en = Fit(k, near, (int)Math.Round(pen.W * f), (int)Math.Round(pen.D * f), !pen.Aviary, 200 + k * 31 + salt++);
                    if (en != null) break;
                }
                if (en == null) { warn($"{h.Code}: no room for the enclosure of {label}"); continue; }
                en.Pen = pen; en.Pool = pool; en.Aviary = pen.Aviary; en.Label = label;
                hl.Encls.Add(en);
            }
            string nm = h.SignName ?? h.Name;
            var pen0 = hl.Encls.FirstOrDefault(e => !e.Aviary && !e.Pool);
            if (pen0 != null)
            {
                // seven cells before it, nearer where that is water
                int far = 7; while (far > 3 && S.In(pen0.Door.u + pen0.Front.du * far, pen0.Door.v + pen0.Front.dv * far) && S.Stream[pen0.Door.u + pen0.Front.du * far, pen0.Door.v + pen0.Front.dv * far]) far--;
                hl.Points.Add((h.Code + "-pens", nm, pen0.Door.u + pen0.Front.du * far, pen0.Door.v + pen0.Front.dv * far, -pen0.Front.du, -pen0.Front.dv));
            }
            var av = hl.Encls.FirstOrDefault(e => e.Aviary);
            if (av != null) hl.Points.Add(("aviary-" + S.Zones[S.HabZone[k]].Code, "the aviary of " + S.Zones[S.HabZone[k]].Name, av.Door.u + av.Front.du * 6, av.Door.v + av.Front.dv * 6, -av.Front.du, -av.Front.dv));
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
                en.Door = M(0, 0);
                if (!organic)
                {
                    // an aviary's timber frame: the corners and every third cell of the ring; its perch posts along the back
                    // and sides, a cell in from the glass, clear of the door's lane
                    foreach (var (a, e) in ring)
                    {
                        int i = a - a0, jj = e;
                        bool side = i == 0 || i == w - 1, end = jj == 0 || jj == d - 1;
                        if ((side && end) || (side ? jj % 4 == 0 : i % 4 == 0)) en.Frame.Add(M(a, e));
                    }
                    en.BoxW = w; en.BoxD = d;
                    // its way out at the back, with a path to the nearest other path
                    var bdoor = M(0, d - 1); var outside = M(0, d); var box = new HashSet<(int, int)>(set.Select(x => M(x.a, x.e)));
                    if (Free(outside.u, outside.v))
                    {
                        var back = ZooSite.Route(W, D, outside, (u, v) => S.PathKind[u, v] != 0 && Math.Abs(u - en.Door.u) + Math.Abs(v - en.Door.v) > 30,
                            (u, v) => S.PathKind[u, v] != 0 ? 1 : Free(u, v) && S.HabOf[u, v] >= 0 && S.ZoneOf[u, v] == S.HabZone[k] && !box.Contains((u, v)) && !box.Contains((u + 1, v)) && !box.Contains((u - 1, v)) && !box.Contains((u, v + 1)) && !box.Contains((u, v - 1)) ? 1 : double.PositiveInfinity);
                        if (back.Count is > 0 and < 70) { en.BackDoor = bdoor; walk.AddRange(back.Where(c => S.PathKind[c.u, c.v] == 0)); }
                    }
                }
                int railRow = 0;
                if (organic)
                {
                    // the viewing place: a rail straight across the front, just clear of the edge, as wide as fits (nine cells
                    // down to five), and two rows of paving before it
                    railRow = set.Where(x => Math.Abs(x.a) <= 4).Min(x => x.e) - 1;
                    bool RailFits(int hw) { for (int a = -hw; a <= hw; a++) { var (u, v) = M(a, railRow); if (!Free(u, v)) return false; } return true; }
                    int half = (w >= 14 ? new[] { 5, 4, 3, 2 } : new[] { 4, 3, 2 }).FirstOrDefault(RailFits);
                    for (int a = -half; a <= half && half > 0; a++)
                    {
                        en.Rail.Add(M(a, railRow));
                        for (int e = railRow - 1; e >= railRow - 2; e--) { var (u, v) = M(a, e); if (Free(u, v)) en.Pad.Add((u, v)); }
                    }
                    foreach (int a in half >= 3 ? new[] { -2, 2 } : new[] { -1 }) if (half > 0) en.Panels.Add(M(a, railRow));
                }
                else
                    // a glass box: the panels against the glass either side of its door
                    foreach (int a in new[] { -2, 2, -4, 4 }) { var (u, v) = M(a, -1); if (InShape(a, 0) && Free(u, v)) en.Panels.Add((u, v)); }
                if (en.Panels.Count == 0)
                    foreach (var (a, e) in new[] { (-2, -1), (-2, 0), (2, -1), (-3, 0) })
                        if (!InShape(a, e)) { var (u, v) = M(a, e); if (Free(u, v) || margin.Contains((a, e))) { en.Panels.Add((u, v)); break; } }
                if (organic && en.Rail.Count > 0) walk.RemoveAll(c => { for (int j = 1; j <= -railRow; j++) if (M(0, -j) == c) return true; return false; });
                en.Walk.AddRange(walk);
                foreach (var (a, e) in set.Concat(margin)) { var (u, v) = M(a, e); Occupy(u, v); }
                foreach (var (a, e) in set) { var (u, v) = M(a, e); Flat(u, v, 2); }
                foreach (var (u, v) in walk) { Occupy(u, v); Flat(u, v, 1); }
                foreach (var (u, v) in en.Rail.Concat(en.Pad).Concat(en.Panels)) { Occupy(u, v); Flat(u, v, 1); }
                signCells.AddRange(en.Panels);
                return en;
            }
            return null;
        }

        /// <summary>A pond's panel: one listing everything that lives in it (two when the list is long), two cells out from the
        /// water on the side nearest a path, read from the side away from the water.</summary>
        void PlanPondSigns(HabLayout hl, List<(int u, int v)> pond)
        {
            var h = hl.H;
            int species = h.Aquatic.Select(a => ZooPlan.SpeciesKey(a.entity)).Distinct().Count() + h.Plants.Count(pl => IsAquaticPlant(pl.block));
            if (species == 0 || pond.Count == 0) return;
            int want = species > 8 ? 2 : 1;
            var water = new HashSet<(int, int)>(pond);
            var cand = new List<((int u, int v) c, (int du, int dv) away, double cost)>();
            foreach (int dist in new[] { 2, 3 })
                foreach (var (pu, pv) in pond)
                    foreach (var (du, dv) in Dirs4)
                    {
                        var c = (u: pu + du * dist, v: pv + dv * dist);
                        bool wet = false;
                        for (int st = 1; st <= dist; st++) wet |= water.Contains((pu + du * st, pv + dv * st));
                        if (wet || !Free(c.u, c.v) || !Free(c.u + du, c.v + dv)) continue;
                        // the reader comes from a path: the side that looks toward it first
                        int gain = S.PathDist[c.u, c.v] - (InSite(c.u + du * 2, c.v + dv * 2) ? S.PathDist[c.u + du * 2, c.v + dv * 2] : 0);
                        cand.Add((c, (du, dv), S.PathDist[c.u, c.v] * 2 - gain * 3 + (SignClear(c.u, c.v, 5) ? 0 : 60)));
                    }
            foreach (var (c, away, _) in cand.OrderBy(x => x.cost).ThenBy(x => Hash01(x.c.u, x.c.v, 51)))
            {
                var second = (u: c.u - away.dv * 2, v: c.v + away.du * 2);
                if (want == 2 && (!Free(second.u, second.v) || water.Contains(second))) continue;
                foreach (var p in want == 2 ? new[] { c, second } : new[] { c })
                {
                    hl.PondSigns.Add((p, PlanSide(away.du, away.dv)));
                    signCells.Add(p); Occupy(p.u, p.v); Occupy(p.u + away.du, p.v + away.dv); Flat(p.u, p.v, 1);
                }
                break;
            }
            if (hl.PondSigns.Count < want) warn($"{h.Code}: no room for the pond's panel");
        }

        /// <summary>A bed per plant species along the area's paths (its trails first, from where the visitor comes in): a cell
        /// beside the path, a clear cell, then up to three plants in a row across. A species not labelled yet gets its label on
        /// the first cell, while the habitat has labels left and no other sign stands near.</summary>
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
            int next = 0, labels = 0;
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
                string name = plantName(h.Plants[bed.Index].block);
                if (labels < LabelsPerHabitat && !labelled.Contains(name) && SignClear(u, v)) { bed.Labelled = true; labelled.Add(name); labels++; signCells.Add((u, v)); }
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

        /// <summary>A label per tree species, once in the zoo: beside the path nearest its first tree, read from the path, clear
        /// of the other signs. A species with no such place here may get it in another of its habitats.</summary>
        void PlanTreeSigns(HabLayout hl)
        {
            foreach (var t in hl.Trees)
            {
                if (t.Snag || labelled.Contains("tree:" + t.Species)) continue;
                (int u, int v)? best = null; double bd = double.MaxValue;
                for (int u = t.U - 16; u <= t.U + 16; u++)
                    for (int v = t.V - 16; v <= t.V + 16; v++)
                    {
                        if (!InSite(u, v) || S.PathDist[u, v] != 1 || !Free(u, v) || S.HabOf[u, v] != hl.K) continue;
                        double dd = Math.Abs(u - t.U) + Math.Abs(v - t.V);
                        if (dd < bd && SignClear(u, v)) { bd = dd; best = (u, v); }
                    }
                if (best is not { } b) continue;
                labelled.Add("tree:" + t.Species); signCells.Add(b);
                var r = TowardPath(b.u, b.v);
                hl.TreeSigns.Add((b.u, b.v, PlanSide(r.du, r.dv), t));
                Occupy(b.u, b.v); Flat(b.u, b.v, 1);
            }
        }

        // ------------------------------------------------------------------ the lamps

        /// <summary>Lamp posts on the main paths' edge, some twenty cells apart, clear of the signs.</summary>
        public void PlanLamps()
        {
            var cand = new List<(int u, int v)>();
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (S.Body(u, v) && MainDist[u, v] == 1 && S.PathDist[u, v] == 1 && Free(u, v)) cand.Add((u, v));
            foreach (var (u, v) in cand.OrderBy(c => (c.u + c.v) / 6).ThenBy(c => Hash01(c.u, c.v, 611)))
            {
                if (Lamps.Any(l => (l.u - u) * (l.u - u) + (l.v - v) * (l.v - v) < 20 * 20) || !SignClear(u, v, 3)) continue;
                Lamps.Add((u, v)); Occupy(u, v); Flat(u, v, 1);
            }
        }

        // ------------------------------------------------------------------ the borders

        /// <summary>The banks' planting, each side in its own area's (<see cref="ZooBorder"/>): young trees along the crest, a
        /// rock here and there, the rest low plants in patches of a kind; along the wall the same, the trees closer to the
        /// wall and the plants thinner.</summary>
        public void PlanBorder()
        {
            var trees = new List<(int u, int v)>();
            var cells = new List<(int u, int v)>();
            for (int u = 1; u < W - 1; u++) for (int v = 1; v < D - 1; v++) if (S.Border[u, v] != 0) cells.Add((u, v));
            bool NearSign(int u, int v, int m) => signCells.Any(c => Math.Abs(c.u - u) <= m && Math.Abs(c.v - v) <= m);
            foreach (var (u, v) in cells.OrderBy(c => Hash01(c.u, c.v, 151)))
            {
                if (S.Monuments.Any(m => m.InView(u, v))) continue;
                var b = S.Zones[S.ZoneOf[u, v]].Border;
                bool bank = S.Border[u, v] == ZooSite.BorderBank;
                // the trees: on the crest of a bank, five cells and more from a path (their crowns keep off it)
                if (b.Trees.Count > 0 && S.PathDist[u, v] >= 5 && (bank ? H[u, v] >= 3 : Hash01(u, v, 157) < 0.6) && !NearSign(u, v, 4))
                {
                    int gap = bank ? b.TreeGap : b.TreeGap + 3;
                    if (!trees.Any(t => (t.u - u) * (t.u - u) + (t.v - v) * (t.v - v) < gap * gap))
                    {
                        Banks.Add(new SiteVerge { U = u, V = v, Kind = "tree", Code = b.Trees[(int)(Hash01(u, v, 152) * b.Trees.Count) % b.Trees.Count], Seed = (int)(Hash01(u, v, 153) * 100000) });
                        trees.Add((u, v));
                        continue;
                    }
                }
                if (b.Rock != null && bank && Hash01(u, v, 154) < 0.05) { Banks.Add(new SiteVerge { U = u, V = v, Kind = "rock", Code = b.Rock, Seed = 1 + (int)(Hash01(u, v, 155) * 2) }); continue; }
                if (b.Plants.Count == 0 || Hash01(u, v, 156) > b.Cover * (bank ? 1 : 0.6)) continue;
                // the kinds in drifts: the noise picks, so neighbours are mostly alike
                int i = (int)(ZooSite.Noise.Fbm(u, v, 7, 158, 2) * 1.6 * b.Plants.Count + Hash01(u, v, 159) * 1.5) % b.Plants.Count;
                Banks.Add(new SiteVerge { U = u, V = v, Kind = "shrub", Code = b.Plants[i] });
            }
            Banks.RemoveAll(x => x.Kind != "tree" && trees.Contains((x.U, x.V)));
        }

        public readonly List<SiteVerge> Banks = new();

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
            PlanGroves();
        }

        // how close the trees of a habitat's groves stand (a habitat that is not here has none)
        static readonly Dictionary<string, int> GroveGap = new()
        {
            ["rainforest"] = 8, ["westconifer"] = 8, ["redwood"] = 9, ["sierra"] = 10, ["subalpine"] = 12, ["eastpine"] = 12, ["wetland"] = 13, ["oakwood"] = 13, ["oasis"] = 16,
            ["chaparral"] = 18, ["coast"] = 20, ["desert"] = 20, ["steppe"] = 22,
        };

        /// <summary>The land between the exhibits: the habitat's young trees in loose groves with clearings between them, its low plants in drifts
        /// under and beside them; clear of the paths, the enclosures and the beds.</summary>
        void PlanGroves()
        {
            var trees = Verge.Where(g => g.Kind == "tree").Select(g => (g.U, g.V)).ToList();
            var cand = new List<(int u, int v)>();
            for (int u = 4; u < W - 4; u++) for (int v = 4; v < D - 4; v++) if (HabNear[u, v] >= 0 && S.Body(u, v) && S.PathDist[u, v] >= 4 && Free(u, v)) cand.Add((u, v));
            foreach (var (u, v) in cand.OrderBy(c => Hash01(c.u, c.v, 311)))
            {
                var h = S.Habs[HabNear[u, v]];
                if (!GroveGap.TryGetValue(h.Code, out int gap) || ZooSite.Noise.Fbm(u, v, 26, 312, 2) < 0.43) continue;
                if (trees.Any(t => (t.Item1 - u) * (t.Item1 - u) + (t.Item2 - v) * (t.Item2 - v) < gap * gap)) continue;
                bool ok = true;
                for (int du = -3; du <= 3 && ok; du++) for (int dv = -3; dv <= 3 && ok; dv++) if (InSite(u + du, v + dv) && Occ[u + du, v + dv]) ok = false;
                if (!ok) continue;
                var sp = h.Trees.Where(t => t.sizes.Contains("young")).Select(t => t.species).ToList();
                if (sp.Count == 0) continue;
                // the kinds by stands
                int i = (int)(ZooSite.Noise.Smooth(u, v, 30, 313) * sp.Count * 0.999 + Hash01(u, v, 314) * 1.4) % sp.Count;
                Verge.Add(new SiteVerge { U = u, V = v, Kind = "tree", Code = sp[i], Seed = (int)(Hash01(u, v, 315) * 100000) });
                trees.Add((u, v));
                Occupy(u, v);
            }
            foreach (var (u, v) in cand)
            {
                if (!Free(u, v) || ZooSite.Noise.Fbm(u, v, 11, 316, 2) < 0.52 || Hash01(u, v, 317) > 0.10) continue;
                var h = S.Habs[HabNear[u, v]];
                var pl = h.Plants.Where(q => q.onBlock == null && !IsAquaticPlant(q.block)).Select(q => q.block).Where(x => x.Contains("shrub-") || x.Contains("fern") || x.Contains("grass-") || x.Contains("flower")).ToList();
                if (pl.Count == 0) continue;
                Verge.Add(new SiteVerge { U = u, V = v, Kind = "plant", Code = pl[(int)(ZooSite.Noise.Smooth(u, v, 14, 318) * pl.Count * 0.999 + Hash01(u, v, 319) * 1.6) % pl.Count] });
                Occupy(u, v);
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
