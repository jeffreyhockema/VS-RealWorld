using System;
using System.Collections.Generic;
using System.Linq;
using RealWorld.ClimateRules;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The zoo's grounds (docs/zoo/DESIGN.md sections 2 and 13): what lies between the exhibits.
    /// <list type="bullet">
    /// <item><b>The perimeter wall</b> along the site's rounded outline: a river-stone base two high under a Douglas-fir log
    /// palisade, six high in all, with stone piers every eight cells capped by a slab. It leaves the gate's wing walls at both
    /// ends and rings the site; the gate is the only way in. The forecourt, a plain paved lot, lies outside it.</item>
    /// <item><b>The main paths' verge</b> (ZooLayout.PlanVerge): lawn, young trees of the nearest habitat's own species spaced
    /// like an informal avenue, clumps of its shrubs and flowers, a boulder here and there.</item>
    /// </list>
    /// Planned in site cells after the exhibits (the layout's occupancy grid keeps it clear of them), built in steps.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        HashSet<(int u, int v)> pathCells;
        const int WallH = 6;

        /// <summary>The perimeter wall's cells, in runs (the outline in order, cut where it jumps: at the gate).</summary>
        List<List<(int u, int v)>> WallRuns()
        {
            var runs = new List<List<(int u, int v)>>();
            List<(int u, int v)> cur = null;
            (int u, int v)? last = null;
            foreach (var c in site.WallCells)
            {
                if (cur == null || last is { } l && Math.Max(Math.Abs(l.u - c.u), Math.Abs(l.v - c.v)) > 2) { cur = new(); runs.Add(cur); }
                cur.Add(c); last = c;
            }
            // the outline closes on itself: the last run joins the first when they meet
            if (runs.Count > 1 && Math.Max(Math.Abs(runs[^1][^1].u - runs[0][0].u), Math.Abs(runs[^1][^1].v - runs[0][0].v)) <= 2)
            {
                runs[^1].AddRange(runs[0]); runs.RemoveAt(0);
            }
            return runs;
        }

        /// <summary>Queues the grounds (after the exhibits and halls, before the signs).</summary>
        void QueueGrounds(ZooCatalogue cat)
        {
            // the wall, a 32-cell piece a step
            foreach (var run in WallRuns())
                for (int i = 0; i < run.Count; i += 32)
                {
                    var piece = run.Skip(i).Take(32).ToList();
                    if (piece.Count == 0) continue;
                    int start = i;
                    QueuePlan("wall", piece.Min(c => c.u), piece.Min(c => c.v), piece.Max(c => c.u), piece.Max(c => c.v), () => BuildWall(piece, start));
                }
            // the lamps along the main paths
            layout.PlanLamps();
            var lamps = layout.Lamps.OrderBy(l => l.u / 64).ThenBy(l => l.v).ToList();
            for (int i = 0; i < lamps.Count; i += 10)
            {
                var part = lamps.Skip(i).Take(10).ToList();
                QueuePlan("lamps", part.Min(l => l.u), part.Min(l => l.v), part.Max(l => l.u), part.Max(l => l.v), () => { foreach (var (u, v) in part) LampPost(u, v); });
            }
            // the verge, in groups of twelve nearby spots
            layout.PlanVerge();
            var spots = layout.Verge.OrderBy(s => s.U / 48).ThenBy(s => s.V).ToList();
            for (int i = 0; i < spots.Count; i += 12)
            {
                var part = spots.Skip(i).Take(12).ToList();
                QueuePlan("verge", part.Min(s => s.U) - 6, part.Min(s => s.V) - 6, part.Max(s => s.U) + 6, part.Max(s => s.V) + 6, () => BuildVerge(part));
            }
            // the banks between the areas and the planting along the wall, a tile a step
            layout.PlanBorder();
            foreach (var g in layout.Banks.GroupBy(b => (b.U / 32, b.V / 32)))
            {
                var part = g.OrderBy(b => b.Kind == "tree" ? 0 : 1).ToList();
                QueuePlan("border", part.Min(s => s.U) - 6, part.Min(s => s.V) - 6, part.Max(s => s.U) + 6, part.Max(s => s.V) + 6, () => BuildVerge(part));
            }
            // the meadows and the shores' reeds, a tile a step (after the trees and the verge: only what is still open)
            for (int tu = 0; tu < site.W; tu += 32)
                for (int tv = 0; tv < site.D; tv += 32)
                {
                    int u0 = tu, v0 = tv, u1 = Math.Min(site.W, tu + 32) - 1, v1 = Math.Min(site.D, tv + 32) - 1;
                    QueuePlan("meadow", u0, v0, u1, v1, () => BuildMeadow(u0, v0, u1, v1));
                }
        }

        // ------------------------------------------------------------------ the wall

        void BuildWall(List<(int u, int v)> piece, int start)
        {
            var ba = Read; int y0 = siteY0;
            var stone = B("game:cobblestone-granite"); var mossy = B("game:mossycobblestone-granite");
            var log = B("realworldassets:log-placed-douglasfir-ud") ?? B("game:log-placed-pine-ud");
            var cap = B("game:cobblestoneslab-granite-down-free");
            for (int i = 0; i < piece.Count; i++)
            {
                var (u, v) = piece[i];
                if (!InSite(u, v)) continue;
                int y = y0 + gH[u, v];
                bool pier = (start + i) % 8 == 0;
                for (int dy = 1; dy <= WallH; dy++)
                {
                    Block b;
                    if (pier || dy <= 2) b = Hash01(u, v, dy) < 0.22 && mossy != null ? mossy : stone;
                    else b = log;
                    if (b != null) ba.SetBlock(b.Id, P(u, y + dy, v));
                }
                if (pier && cap != null) ba.SetBlock(cap.Id, P(u, y + WallH + 1, v));
                // the foot: stone at the ground's level (a cut site edge)
                if (stone != null) ba.SetBlock(stone.Id, P(u, y, v));
            }
        }

        // ------------------------------------------------------------------ the verge

        void BuildVerge(List<SiteVerge> part)
        {
            var lcg = new LCGRandom(api.World.Seed + 23);
            pathCells ??= new HashSet<(int, int)>(site.PathCells().Select(c => (c.u, c.v)));
            var soil = B("game:soil-medium-normal");
            var boulder = B("game:looseboulders-granite-free");
            foreach (var s in part)
            {
                int y = siteY0 + gH[s.U, s.V];
                switch (s.Kind)
                {
                    case "tree":
                        string why = TreeRoster.GrowAt(s.Code, "young", P(s.U, y, s.V), s.Seed, out _);
                        if (why != null) { Warn($"verge tree {s.Code}: {why}"); break; }
                        counts.Trees++;
                        // headroom over the paths: leaves hanging over a path below 5 blocks are cut back
                        for (int du = -7; du <= 7; du++)
                            for (int dv = -7; dv <= 7; dv++)
                            {
                                int u = s.U + du, v = s.V + dv;
                                if (!InSite(u, v) || !pathCells.Contains((u, v))) continue;
                                for (int dy = 1; dy <= 4; dy++)
                                {
                                    var lp = P(u, siteY0 + gH[u, v] + dy, v);
                                    if (Read.GetBlock(lp).BlockMaterial == EnumBlockMaterial.Leaves) Read.SetBlock(0, lp);
                                }
                            }
                        break;
                    case "plant":
                        var pb = B(s.Code, "verge plant");
                        if (pb == null) break;
                        // a clump: the spot and up to two neighbours that are free
                        foreach (var (du, dv) in new[] { (0, 0), (1, 0), (0, 1) })
                        {
                            int u = s.U + du, v = s.V + dv;
                            if (du + dv > 0 && (!InSite(u, v) || layout.Occ[u, v] || gH[u, v] != gH[s.U, s.V])) continue;
                            var wp = P(u, y + 1, v);
                            if (Read.GetBlock(wp).Id != 0) continue;
                            PlacePlant(pb, wp, soil, lcg, "verge");
                            counts.Plants++;
                        }
                        break;
                    case "shrub":
                        var sb = B(s.Code, "border plant");
                        var sp = P(s.U, y + 1, s.V);
                        if (sb == null || Read.GetBlock(sp).Id != 0) break;
                        PlacePlant(sb, sp, soil, lcg, "border");
                        counts.Plants++;
                        break;
                    case "rock":
                        var rb = B(s.Code, "border rock");
                        for (int dy = 1; dy <= s.Seed && rb != null; dy++) if (Read.GetBlock(P(s.U, y + dy, s.V)).Id == 0) Read.SetBlock(rb.Id, P(s.U, y + dy, s.V));
                        break;
                    case "boulder":
                        if (boulder != null) Read.SetBlock(boulder.Id, P(s.U, y + 1, s.V));
                        break;
                }
            }
        }

        // ------------------------------------------------------------------ the meadows

        /// <summary>The open ground between the planned things: tall grass in drifts on the habitats' soil (not on the main
        /// paths' mown verge, the plaza, the forest floor or the sand), taller where the drift is thickest; cattails here and
        /// there on the fresh water's shores.</summary>
        void BuildMeadow(int u0, int v0, int u1, int v1)
        {
            string[] heights = { "mediumshort", "medium", "tall" };
            var grass = heights.Select(hgt => QB("game:tallgrass-" + hgt + "-free")).ToArray();
            var reed = QB("game:tallplant-coopersreed-land-normal-free");
            var shoreAt = new Dictionary<(int, int), bool>();
            foreach (var (u, v, salt) in shore) if (u >= u0 && u <= u1 && v >= v0 && v <= v1) shoreAt[(u, v)] = salt;
            for (int u = u0; u <= u1; u++)
                for (int v = v0; v <= v1; v++)
                {
                    var p = P(u, siteY0 + gH[u, v] + 1, v);
                    if (shoreAt.TryGetValue((u, v), out bool salt))
                    {
                        if (!salt && reed != null && Hash01(u, v, 541) < 0.28 && Read.GetBlock(p).Id == 0) { Read.SetBlock(reed.Id, p); counts.Plants++; }
                        continue;
                    }
                    if (!site.Body(u, v) || layout.Occ[u, v] || site.PathKind[u, v] != 0 || site.Front[u, v] || site.InPlaza(u, v)) continue;
                    if (gSlab?[u, v] != null || site.PathDist[u, v] <= 1) continue;
                    var top = gTop[u, v];
                    if (top == null || top.Code.Domain != "game" || !top.Code.Path.StartsWith("soil-")) continue;
                    double n = ZooSite.Noise.Fbm(u, v, 9, 511, 2);
                    if (n < 0.52 || Hash01(u, v, 512) > 0.25 + (n - 0.52) * 2) continue;
                    var g = grass[Math.Clamp((int)((n - 0.52) / 0.06), 0, grass.Length - 1)];
                    if (g == null || Read.GetBlock(p).Id != 0) continue;
                    Read.SetBlock(g.Id, p);
                }
        }
    }
}
