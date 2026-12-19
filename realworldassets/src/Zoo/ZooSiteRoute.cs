using System;
using System.Collections.Generic;
using System.Linq;

namespace RealWorldAssets.Zoo
{
    /// <summary>Where the main path goes through the border between two areas, in an S-bend between two overlapping banks: the
    /// next area shows only past the bend. The bend has its own cells: n runs from area A into area B, t across.</summary>
    public sealed class SitePortal
    {
        /// <summary>The areas it joins (indexes into the site's zones; -1 is the entry band).</summary>
        public int A, B;
        public int U, V, NU, NV, TU, TV;
        /// <summary>How far the bend reaches: along the border, and into each area.</summary>
        public const int HalfT = 28, HalfN = 17, LegT = 17;
        public (int u, int v) At(int t, int n) => (U + TU * t + NU * n, V + TV * t + NV * n);
        public (int t, int n) Local(int u, int v) => ((u - U) * TU + (v - V) * TV, (u - U) * NU + (v - V) * NV);
        public (int u, int v) EndA => At(LegT, -HalfN);
        public (int u, int v) EndB => At(-LegT, HalfN);
        /// <summary>Inside the bend's rounded box.</summary>
        public bool Has(int u, int v) { var (t, n) = Local(u, v); double a = t / (double)HalfT, b = n / (double)HalfN; return a * a * a * a + b * b * b * b <= 1; }
        /// <summary>The path's middle line through the bend, from A to B.</summary>
        public List<(double u, double v)> Line() =>
            new[] { (LegT, -HalfN), (LegT, -11), (LegT - 2, -4), (9, 0), (0, 0), (-9, 0), (-LegT + 2, 4), (-LegT, 11), (-LegT, HalfN) }
                .Select(p => { var (u, v) = At(p.Item1, p.Item2); return ((double)u, (double)v); }).ToList();
    }

    /// <summary>The route and the borders (docs/zoo/DESIGN.md section 17): one main path through the middle of every area in
    /// turn, planted banks between the areas, and the side trails that leave the main path and come back to it.</summary>
    public sealed partial class ZooSite
    {
        /// <summary>The borders: 0 none, <see cref="BorderBank"/> a bank between two areas (or an area and the entry band),
        /// <see cref="BorderBelt"/> the planting along the perimeter wall.</summary>
        public byte[,] Border;
        public const byte BorderBank = 1, BorderBelt = 2;
        /// <summary>The banks' height above the build level.</summary>
        public int[,] BankH;
        public readonly List<SitePortal> Portals = new();
        /// <summary>The main path's middle line in walking order, from the plaza round and back, and the short cut's.</summary>
        public readonly List<(int u, int v)> Loop = new(), ShortCut = new();
        /// <summary>Where the main path branches: the fingerposts stand there.</summary>
        public readonly List<(int u, int v)> Junctions = new();

        /// <summary>Half a bank's depth (each side of the line between two areas), its depth along the entry band, and the
        /// depth of the planting along the wall.</summary>
        const int BankHalf = 5, BankFront = 10, BeltDepth = 8;

        /// <summary>The places for an S-bend between two areas, with how good each is: both its ends well inside their areas,
        /// clear of any third area and of the wall; near <paramref name="ideal"/> when one is given. The best of every
        /// sixteen cells.</summary>
        List<(SitePortal p, double score)> FindPortals(int a, int b, int[,] wallDist, int[,] edgeDist, bool[,] blocked, (double u, double v)? ideal, int side = 0)
        {
            var best = new Dictionary<(int, int), (SitePortal p, double score)>();
            bool InA(int u, int v) => In(u, v) && (a < 0 ? Front[u, v] : ZoneOf[u, v] == a);
            bool InB(int u, int v) => In(u, v) && ZoneOf[u, v] == b;
            for (int u = 2; u < W - 2; u++)
                for (int v = 2; v < D - 2; v++)
                {
                    if (!InB(u, v) || (u + v) % 3 != 0) continue;
                    foreach (var (nu, nv) in new[] { (0, 1), (0, -1), (1, 0), (-1, 0) })
                    {
                        if (!InA(u - nu, v - nv) || a < 0 && side != 0 && nu != side) continue;
                        foreach (int sg in new[] { 1, -1 })
                        {
                            // between two areas the bend straddles the line; from the entry band it lies wholly in the area
                            int off = a < 0 ? HalfNIn : 0;
                            var p = new SitePortal { A = a, B = b, U = u + nu * off, V = v + nv * off, NU = nu, NV = nv, TU = nv * sg, TV = nu * sg };
                            bool ok = true;
                            for (int t = -SitePortal.HalfT; t <= SitePortal.HalfT && ok; t += 4)
                                for (int n = -SitePortal.HalfN; n <= SitePortal.HalfN && ok; n += 4)
                                {
                                    var (x, y) = p.At(t, n);
                                    if (!p.Has(x, y)) continue;
                                    ok = (InA(x, y) || InB(x, y)) && wallDist[x, y] >= 9 && !blocked[x, y];
                                }
                            if (!ok) continue;
                            var ea = p.EndA; var eb = p.EndB;
                            if (!InB(eb.u, eb.v) || a >= 0 && !InA(ea.u, ea.v)) continue;
                            double s = Math.Min(edgeDist[eb.u, eb.v], 20) + (a >= 0 ? Math.Min(edgeDist[ea.u, ea.v], 20) : 20)
                                     + Math.Min(wallDist[u, v], 70) * 0.35 + Noise.Hash01(u, v, 77) * 2;
                            if (ideal is { } id) s -= Math.Sqrt((u - id.u) * (u - id.u) + (v - id.v) * (v - id.v)) * 0.5;
                            if (!best.TryGetValue((u / 16, v / 16), out var b0) || s > b0.score) best[(u / 16, v / 16)] = (p, s);
                        }
                    }
                }
            return best.OrderBy(b => b.Key).Select(b => b.Value).ToList();
        }

        const int HalfNIn = 16;

        /// <summary>A line smoothed (its points averaged with their neighbours, the ends kept) so a path curves instead of
        /// following the grid's eight directions.</summary>
        static List<(double u, double v)> SmoothLine(List<(int u, int v)> l, int radius, int passes)
        {
            var p = l.Select(c => (u: (double)c.u, v: (double)c.v)).ToList();
            for (int k = 0; k < passes; k++)
            {
                var q = new List<(double u, double v)>(p.Count);
                for (int i = 0; i < p.Count; i++)
                {
                    int r = Math.Min(radius, Math.Min(i, p.Count - 1 - i));
                    double su = 0, sv = 0;
                    for (int j = i - r; j <= i + r; j++) { su += p[j].u; sv += p[j].v; }
                    q.Add((su / (2 * r + 1), sv / (2 * r + 1)));
                }
                p = q;
            }
            return p;
        }

        /// <summary>The cells a line of points passes, each step at most one cell.</summary>
        static List<(int u, int v)> Trace(List<(double u, double v)> p)
        {
            var o = new List<(int u, int v)>();
            for (int i = 0; i < p.Count; i++)
            {
                var a = p[Math.Max(0, i - 1)]; var b = p[i];
                int n = Math.Max(1, (int)Math.Ceiling(Math.Max(Math.Abs(b.u - a.u), Math.Abs(b.v - a.v)) * 1.5));
                for (int k = 1; k <= n; k++)
                {
                    var c = ((int)Math.Round(a.u + (b.u - a.u) * k / n), (int)Math.Round(a.v + (b.v - a.v) * k / n));
                    if (o.Count == 0 || o[^1] != c) o.Add(c);
                }
            }
            return o;
        }

        /// <summary>A bend's line rounded: corner cutting, three passes.</summary>
        static List<(double u, double v)> Round(List<(double u, double v)> p)
        {
            for (int k = 0; k < 3; k++)
            {
                var q = new List<(double u, double v)> { p[0] };
                for (int i = 0; i + 1 < p.Count; i++)
                {
                    var (a, b) = (p[i], p[i + 1]);
                    q.Add((a.u * 0.75 + b.u * 0.25, a.v * 0.75 + b.v * 0.25));
                    q.Add((a.u * 0.25 + b.u * 0.75, a.v * 0.25 + b.v * 0.75));
                }
                q.Add(p[^1]); p = q;
            }
            return p;
        }

        /// <summary>Plans the main path: from the plaza through every area in visiting order and back, each area crossed through
        /// its middle, each border in an S-bend; then the short cut from the middle of the way home through the core area.
        /// Marks the middle lines in <paramref name="main"/>.</summary>
        void PlanLoop(bool[,] body, bool[,] blocked, int[,] wallDist, bool[,] main, int core)
        {
            // each body cell's distance to its area's edge (another area, the entry band, the wall)
            var edge = DistanceFrom(W, D, (u, v) =>
            {
                if (!body[u, v]) return true;
                int z = ZoneOf[u, v];
                return In(u + 1, v) && ZoneOf[u + 1, v] != z || In(u - 1, v) && ZoneOf[u - 1, v] != z || In(u, v + 1) && ZoneOf[u, v + 1] != z || In(u, v - 1) && ZoneOf[u, v - 1] != z;
            });
            int n = Zones.Count;
            var stops = new List<SitePortal>();
            // the bends' places: of all of them the row that takes the path through the middle of every area (the line from the
            // way in to the way out passes near the area's middle, and is long)
            var mid = Enumerable.Range(0, n).Select(_ => (u: 0.0, v: 0.0, n: 0)).ToArray();
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (body[u, v]) { var m = mid[ZoneOf[u, v]]; mid[ZoneOf[u, v]] = (m.u + u, m.v + v, m.n + 1); }
            double Across(int z, SitePortal a, SitePortal b)
            {
                double mu = mid[z].u / mid[z].n, mv = mid[z].v / mid[z].n, du = b.U - a.U, dv = b.V - a.V, l = Math.Sqrt(du * du + dv * dv);
                double t = l < 1 ? 0 : Math.Clamp(((mu - a.U) * du + (mv - a.V) * dv) / (l * l), 0, 1);
                double eu = a.U + du * t - mu, ev = a.V + dv * t - mv;
                // and it goes on the way the bends point, without turning back on itself
                double outA = l < 1 ? 0 : (a.NU * du + a.NV * dv) / l, inB = l < 1 ? 0 : (b.A == z ? 1 : -1) * (b.NU * du + b.NV * dv) / l;
                double back = Math.Max(0, 0.25 - outA) + Math.Max(0, 0.25 - inB);
                return Math.Min(l, 170) * 0.5 - Math.Sqrt(eu * eu + ev * ev) * 0.9 - back * 45;
            }
            var rows = new List<List<(SitePortal p, double score)>>();
            for (int i = 0; i <= n; i++)
            {
                var l = i == 0 ? FindPortals(-1, 0, wallDist, edge, blocked, (PlazaCU - PlazaRX - 30, PlazaCV + 6), -1)
                    : i == n ? FindPortals(-1, n - 1, wallDist, edge, blocked, (PlazaCU + PlazaRX + 30, PlazaCV + 6), 1)
                    : FindPortals(i - 1, i, wallDist, edge, blocked, null);
                if (l.Count == 0) { Problems.Add($"no room for the way between {(i == 0 ? "the plaza" : Zones[i - 1].Name)} and {(i == n ? "the plaza" : Zones[i].Name)}"); return; }
                rows.Add(l);
            }
            var sum = rows[0].Select(c => c.score).ToArray(); var from = new List<int[]> { null };
            for (int i = 1; i <= n; i++)
            {
                var ns = new double[rows[i].Count]; var fr = new int[rows[i].Count];
                for (int b = 0; b < ns.Length; b++)
                {
                    ns[b] = double.NegativeInfinity;
                    for (int a = 0; a < sum.Length; a++) { double x = sum[a] + rows[i][b].score + Across(i - 1, rows[i - 1][a].p, rows[i][b].p); if (x > ns[b]) { ns[b] = x; fr[b] = a; } }
                }
                sum = ns; from.Add(fr);
            }
            int pick = Array.IndexOf(sum, sum.Max());
            for (int i = n; i >= 0; i--) { stops.Insert(0, rows[i][pick].p); if (i > 0) pick = from[i][pick]; }
            Portals.AddRange(stops);
            var home = stops[n]; stops.RemoveAt(n);

            List<(int u, int v)> Way((int u, int v) from, Func<int, int, bool> goal, int zone, int salt)
            {
                var r = Route(W, D, from, goal, (u, v) =>
                {
                    if (!body[u, v] || ZoneOf[u, v] != zone) return double.PositiveInfinity;
                    double e = Math.Min(edge[u, v], 60) / 60.0;
                    double bend = Noise.Fbm(u, v, 52, salt, 2);
                    return 1 + 6 * (1 - e) * (1 - e) + 22 * Math.Max(0, bend - 0.42);
                });
                return Trace(SmoothLine(r, 7, 3));
            }
            void Add(List<(int u, int v)> to, IEnumerable<(int u, int v)> cells) { foreach (var c in cells) { if (to.Count == 0 || to[^1] != c) to.Add(c); if (In(c.u, c.v)) main[c.u, c.v] = true; } }
            List<(int u, int v)> Walk((int u, int v) from, (int u, int v) to, int salt) =>
                Trace(SmoothLine(Route(W, D, from, (u, v) => u == to.u && v == to.v,
                    (u, v) => !Inside[u, v] || blocked[u, v] || wallDist[u, v] < 8 ? double.PositiveInfinity : 1 + Noise.Smooth(u, v, 14, salt) * 1.5), 5, 2));

            // from the plaza's west edge; home to its east edge
            (int u, int v) Plz(double deg) { double r = deg * Math.PI / 180; return ((int)Math.Round(PlazaCU + Math.Cos(r) * (PlazaRX - 2)), (int)Math.Round(PlazaCV + Math.Sin(r) * (PlazaRY - 2))); }
            Add(Loop, Walk(Plz(172), stops[0].EndA, 31));
            for (int i = 0; i < n; i++)
            {
                Add(Loop, Trace(Round(stops[i].Line())));
                // through area i, to the next bend's near end (the last area: to the way home, its bend walked from B to A)
                var goal = i + 1 < n ? stops[i + 1].EndA : home.EndB;
                Add(Loop, Way(stops[i].EndB, (u, v) => u == goal.u && v == goal.v, i, 37 + i));
            }
            { var l = home.Line(); l.Reverse(); Add(Loop, Trace(Round(l))); }
            Add(Loop, Walk(home.EndA, Plz(8), 33));

            // the short cut: from the area halfway round (or the next) into the core area, to the main path there
            if (core >= 0)
                foreach (int z in Enumerable.Range(0, n).Where(i => i != core && i != 0 && i != core - 1).OrderBy(i => Math.Abs(i - (n - 1) / 2.0)))
                {
                    var p = FindPortals(z, core, wallDist, edge, blocked, null).Where(c => !Portals.Any(q => Math.Abs(q.U - c.p.U) + Math.Abs(q.V - c.p.V) < 65)).OrderByDescending(c => c.score).FirstOrDefault().p;
                    if (p == null) continue;
                    var lz = new HashSet<(int, int)>(Loop.Where(c => !Portals.Any(q => Math.Abs(q.U - c.u) + Math.Abs(q.V - c.v) < 50)));
                    var w1 = Way(p.EndA, (u, v) => lz.Contains((u, v)), z, 51); var w2 = Way(p.EndB, (u, v) => lz.Contains((u, v)), core, 52);
                    if (w1.Count == 0 || w2.Count == 0) continue;
                    Portals.Add(p);
                    w1.Reverse();
                    Add(ShortCut, w1); Add(ShortCut, Trace(Round(p.Line()))); Add(ShortCut, w2);
                    Junctions.Add(w1[0]); Junctions.Add(w2[^1]);
                    break;
                }
        }

        /// <summary>What could not be planned (the layout warns with these).</summary>
        public readonly List<string> Problems = new();

        /// <summary>Marks the borders: banks along every line between two areas and along the entry band, wider round the
        /// S-bends; the planting along the wall. Two cells beside every path stay open.</summary>
        void PlanBorders(bool[,] body, int[,] wallDist)
        {
            Border = new byte[W, D]; BankH = new int[W, D];
            var line = DistanceFrom(W, D, (u, v) => body[u, v] && (Other(u, v, u + 1, v) || Other(u, v, u - 1, v) || Other(u, v, u, v + 1) || Other(u, v, u, v - 1)));
            var front = DistanceFrom(W, D, (u, v) => Front[u, v]);
            var path = PathField();
            bool Other(int u, int v, int a, int b) => In(a, b) && body[a, b] && ZoneOf[a, b] != ZoneOf[u, v];
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (!body[u, v] || path[u, v] < 3) continue;
                    bool near = u > 0 && v > 0 && u < W - 1 && v < D - 1;
                    if (near && (line[u, v] < BankHalf || front[u, v] <= BankFront || Portals.Any(p => p.Has(u, v)))) Border[u, v] = BorderBank;
                    else if (wallDist[u, v] <= BeltDepth) Border[u, v] = BorderBelt;
                }
        }

        int[,] PathField() => DistanceFrom(W, D, (u, v) => PathKind[u, v] != 0);

        /// <summary>The banks' shape, once the water and the signs are placed: no bank on the water's edge or a sign's ground;
        /// rising from the border's edge to the area's own height (<see cref="ZooBorder"/>), a rock border steeply.</summary>
        void ShapeBanks(IEnumerable<(int u, int v)> keep)
        {
            var off = new HashSet<(int, int)>(keep);
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                    if (Border[u, v] != 0 && (off.Contains((u, v)) || PathKind[u, v] != 0 || PathDist[u, v] < 3 && Border[u, v] == BorderBank)) Border[u, v] = 0;
            for (int u = 1; u < W - 1; u++)
                for (int v = 1; v < D - 1; v++)
                    if (Stream[u, v]) for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++) Border[u + du, v + dv] = 0;
            var d = DistanceFrom(W, D, (u, v) => Border[u, v] != BorderBank);
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (Border[u, v] != BorderBank) continue;
                    var b = Zones[ZoneOf[u, v]].Border;
                    double top = b.Height + (Noise.Fbm(u, v, 9, 141, 2) - 0.5) * 2.4;
                    double rise = b.Steep ? d[u, v] * 2 - 0.4 + Noise.Hash01(u, v, 142) * 0.8 : d[u, v] + 0.2;
                    BankH[u, v] = Math.Max(1, (int)Math.Round(Math.Min(top, rise)));
                }
        }

        /// <summary>The side trails: from the cell of each area farthest from any path, two ways back to the paths, their ends
        /// well apart, so a trail leaves the main path and comes back to it; until no part of the area lies far from a path.
        /// </summary>
        void PlanTrails(bool[,] body, List<(int u, int v)> bodyCells, Action<List<(int u, int v)>> stamp)
        {
            var bank = DistanceFrom(W, D, (u, v) => !body[u, v] || Border[u, v] != 0);
            for (int z = 0; z < Zones.Count; z++)
            {
                var tried = new List<(int u, int v)>();
                for (int it = 0; it < 9; it++)
                {
                    var dp = PathField();
                    (int u, int v)? far = null; double fd = TrailReach;
                    foreach (var (u, v) in bodyCells)
                    {
                        if (ZoneOf[u, v] != z || bank[u, v] < 14 || NearKnoll(u, v, 8) || tried.Any(t => Math.Abs(t.u - u) + Math.Abs(t.v - v) < 24)) continue;
                        double s = dp[u, v] + Noise.Hash01(u, v, 61) * 0.5;
                        if (s > fd) { fd = s; far = (u, v); }
                    }
                    if (far is not { } f) break;
                    tried.Add(f);
                    double Cost(int u, int v) => PathKind[u, v] != 0 ? 1 : ZoneOf[u, v] != z || !body[u, v] || bank[u, v] < 4 || NearKnoll(u, v, 4) ? double.PositiveInfinity
                        : 1 + Noise.Fbm(u, v, 26, 63 + it, 2) * 3 + (bank[u, v] < 12 ? 1.5 : 0);
                    bool Goal(int u, int v) => PathKind[u, v] is PathMain or PathTrail or PathOverlook;
                    var r1 = Route(W, D, f, Goal, Cost);
                    if (r1.Count == 0) continue;
                    var e1 = r1[^1];
                    var by = new bool[W, D]; foreach (var (u, v) in r1) if (Math.Abs(u - f.u) + Math.Abs(v - f.v) > 8) by[u, v] = true;
                    var bd = DistanceFrom(W, D, (u, v) => by[u, v]);
                    List<(int u, int v)> r2 = null;
                    foreach (int apart in new[] { 55, 38, 24 })
                    {
                        r2 = Route(W, D, f, (u, v) => Goal(u, v) && Math.Abs(u - e1.u) + Math.Abs(v - e1.v) >= apart, (u, v) => PathKind[u, v] != 0 && Math.Abs(u - e1.u) + Math.Abs(v - e1.v) < apart ? double.PositiveInfinity : Cost(u, v) + (bd[u, v] < 14 ? 5 : 0));
                        if (r2.Count > 0) break;
                    }
                    var whole = r1.AsEnumerable().Reverse().Concat((r2 ?? new()).Skip(1)).ToList();
                    stamp(Trace(SmoothLine(whole, 5, 3)));
                }
            }
        }

        /// <summary>No part of an area lies farther than this from a path.</summary>
        const int TrailReach = 34;
    }
}
