using System;
using System.Collections.Generic;
using System.Linq;

namespace RealWorldAssets.Zoo
{
    /// <summary>A rectangle of site cells, both corners inclusive (u east, v south).</summary>
    public sealed class SiteRect
    {
        public int U0, V0, U1, V1;
        public SiteRect(int u0, int v0, int u1, int v1) { U0 = Math.Min(u0, u1); V0 = Math.Min(v0, v1); U1 = Math.Max(u0, u1); V1 = Math.Max(v0, v1); }
        public bool Has(int u, int v) => u >= U0 && u <= U1 && v >= V0 && v <= V1;
        public int W => U1 - U0 + 1;
        public int D => V1 - V0 + 1;
        public int CU => (U0 + U1) / 2;
        public int CV => (V0 + V1) / 2;
    }

    /// <summary>An interpretive panel of the plan itself: a habitat's (H) or the overlook's (H null); its cell, title and where
    /// its reader stands (north, east, south, west).</summary>
    public sealed class SiteSign
    {
        public int U, V;
        public string Text, Reader;
        public ZooHabitat H;
        public SiteSign(int u, int v, string text, string reader, ZooHabitat h = null) { U = u; V = v; Text = text; Reader = reader; H = h; }
    }

    /// <summary>A zone's monument sign: a carved board six wide on a stone base between log posts, set back from the main path
    /// where the visitor first meets the zone. (U, V) is its middle, (DU, DV) the step toward the reader; the board's cells run
    /// from three on the reader's left to two on the right, the posts one further.</summary>
    public sealed class SiteMonument
    {
        public ZooZone Z;
        public int U, V, DU, DV;
        /// <summary>The cell k to the reader's right and e toward the reader.</summary>
        public (int u, int v) At(int k, int e) => (U + DV * k + DU * e, V - DU * k + DV * e);
        /// <summary>How far before the sign nothing taller than grass stands, so it is read from the path.</summary>
        public const int Open = 10;
        public bool InView(int u, int v) { int e = (u - U) * DU + (v - V) * DV, k = (u - U) * DV - (v - V) * DU; return e >= 0 && e <= Open && Math.Abs(k) <= 6; }
    }

    /// <summary>A fingerpost at a junction of the main paths: an arm per direction (a step in u and v) with what lies that way.</summary>
    public sealed class SitePost { public int U, V; public readonly List<(int du, int dv, string text)> Arms = new(); }

    /// <summary>A habitat's water: its cells (surface at the build level, two deep), salt or fresh, and the boardwalk across
    /// it if it has one (path cells, kind <see cref="ZooSite.PathBoardwalk"/>).</summary>
    public sealed class SitePond
    {
        public ZooHabitat H;
        public bool Salt;
        public readonly List<(int u, int v)> Cells = new();
        public readonly List<(int u, int v)> Boardwalk = new();
        public int CU, CV;
    }

    /// <summary>
    /// The zoo's site plan (docs/zoo/DESIGN.md sections 13 and 20): pure arithmetic over the catalogue, deterministic. North is
    /// up; the caller stands at the north edge's middle. From north to south: the forecourt (Reclaimed Lands, outside the wall)
    /// with the entry drive, the grand gate and its neck, the entry band (an oval plaza with a fountain on a lawn, in a bay of the
    /// body), then the body: a rounded blob holding the zones as organic areas, each zone's habitats as sub-areas, wrapped round the
    /// plaza's sides and south. The paths are one loop: the main path (asphalt, seven wide) leaves the plaza by its west edge,
    /// runs through every area in turn and comes back by its east edge; the trails (the zone's surface, three wide) run between a
    /// zone's habitats. The Sierra overlook stands on a granite knoll in the core zone; a stream runs from a spring at the
    /// knoll's foot to the wetland pond; the habitats with water get a pond (the wetland's with a boardwalk across). The perimeter
    /// wall follows the body's outline. The areas are sized from what the habitats hold, so a habitat added to zoo.json makes
    /// room for itself. The halls and the rail spur belong to the museum's plan (their fields stay, unset here).
    /// </summary>
    public sealed partial class ZooSite
    {
        /// <summary>The main paths' half width (seven wide); the trails are three wide.</summary>
        public const int Band = 3;
        public const int Margin = 12, RingIn = 12;
        public const byte PathMain = 1, PathTrail = 2, PathWalk = 3, PathBoardwalk = 4, PathOverlook = 5, PathDrive = 6;

        public int W, D;
        /// <summary>The forecourt and the plaza; the halls' lots, which only the museum's plan sets (null in the zoo).</summary>
        public SiteRect Forecourt, Plaza, HallAnimals, HallPlants, HallWood, HallBirds;
        public int PlazaCU, PlazaCV, PlazaRX, PlazaRY, FountainR = 5;
        public int GateU, GateV, WallV;
        /// <summary>A rail spur (the museum's): its track's column and rows; none in the zoo.</summary>
        public int RailU, RailV0 = 1, RailV1;
        public bool HasRail => RailV1 > RailV0;
        public readonly List<SiteRect> Islands = new();
        /// <summary>The two kiosks inside the gate, either side of the way to the fountain: the carved map (MapU, the reader's
        /// left) and the directory (DirU).</summary>
        public int MapU, MapV, DirU;
        /// <summary>The Sierra overlook (user-approved): a granite knoll in the core zone, its top plateau radius, its height,
        /// and the stair straight up one side: from the foot (StairDU, StairDV are the unit step from the knoll's middle toward
        /// the foot) to the plateau.</summary>
        public int BermU, BermV, BermR = 18, BermTop = 5, BermH = 8, StairDU, StairDV = -1;

        /// <summary>Inside the perimeter wall (the wall's own cells included).</summary>
        public bool[,] Inside;
        /// <summary>The entry band: the gate's neck, the plaza and the lawn round it.</summary>
        public bool[,] Front;
        /// <summary>Each body cell's zone and habitat (indexes into <see cref="Zones"/> and <see cref="Habs"/>), else -1.</summary>
        public int[,] ZoneOf, HabOf;
        public readonly List<ZooZone> Zones = new();
        public readonly List<ZooHabitat> Habs = new();
        public readonly List<int> HabZone = new();
        /// <summary>The path at a cell (0 none, else a Path* kind) and its surface block.</summary>
        public byte[,] PathKind;
        public string[,] PathBlock;
        /// <summary>Each cell's distance to the nearest path cell (0 on a path; 8-neighbour steps).</summary>
        public int[,] PathDist;
        /// <summary>The stream (water at the build level, two deep) and the path cells that bridge it.</summary>
        public bool[,] Stream, Bridge;
        public readonly List<SitePond> Ponds = new();
        /// <summary>The perimeter wall's cells, in order round the site.</summary>
        public readonly List<(int u, int v)> WallCells = new();
        public readonly List<SiteSign> Signs = new();
        public readonly List<SiteMonument> Monuments = new();
        public readonly List<SitePost> Fingerposts = new();
        /// <summary>Where a visitor first meets each zone (a main-path cell beside it) and each habitat, and the step from
        /// there into the area.</summary>
        public readonly List<(ZooZone zone, int u, int v, int du, int dv)> ZoneSpots = new();
        public readonly List<(ZooHabitat h, int u, int v, int du, int dv)> HabSpots = new();
        public (int u, int v, int du, int dv) Avenue;

        public bool In(int u, int v) => u >= 0 && v >= 0 && u < W && v < D;
        public bool InPlaza(int u, int v)
        {
            double a = (u - PlazaCU) / (double)PlazaRX, b = (v - PlazaCV) / (double)PlazaRY;
            return a * a + b * b <= 1;
        }
        public bool Body(int u, int v) => In(u, v) && ZoneOf[u, v] >= 0;

        /// <summary>The knoll's ground height (blocks above the build level) at a cell: a cone with a flat top, in whole steps
        /// (terraces), its rim softened by the noise so it reads as a granite dome, not a cone.</summary>
        public int BermHeight(int u, int v)
        {
            double d = Math.Sqrt((u - BermU) * (double)(u - BermU) + (v - BermV) * (double)(v - BermV));
            d += (Noise.Smooth(u, v, 6, 71) - 0.5) * 3;
            if (d >= BermR) return 0;
            if (d <= BermTop) return BermH;
            return Math.Max(0, (int)Math.Round(BermH * (BermR - d) / (BermR - BermTop)));
        }

        /// <summary>Every cell a path covers, with its block and kind name.</summary>
        public IEnumerable<(int u, int v, string block, string name)> PathCells()
        {
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                    if (PathKind[u, v] != 0) yield return (u, v, PathBlock[u, v], KindName(PathKind[u, v]));
        }

        static string KindName(byte k) => k switch { PathMain => "main", PathTrail => "trail", PathWalk => "walk", PathBoardwalk => "boardwalk", PathOverlook => "overlook", PathDrive => "drive", _ => "path" };

        // ------------------------------------------------------------------ noise

        /// <summary>Hashed value noise (deterministic, no state).</summary>
        public static class Noise
        {
            public static double Hash01(int a, int b, int c = 0)
            {
                uint h = (uint)(a * 73856093) ^ (uint)(b * 19349663) ^ (uint)(c * 83492791);
                h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
                return (h & 0xffffff) / (double)0x1000000;
            }

            public static double Smooth(double u, double v, double scale, int salt)
            {
                double x = u / scale, y = v / scale;
                int iu = (int)Math.Floor(x), iv = (int)Math.Floor(y);
                double fu = x - iu, fv = y - iv;
                fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv);
                double a = Hash01(iu, iv, salt), b = Hash01(iu + 1, iv, salt), c = Hash01(iu, iv + 1, salt), d = Hash01(iu + 1, iv + 1, salt);
                return (a + (b - a) * fu) * (1 - fv) + (c + (d - c) * fu) * fv;
            }

            public static double Fbm(double u, double v, double scale, int salt, int oct = 3)
            {
                double t = 0, amp = 1, tot = 0;
                for (int o = 0; o < oct; o++) { t += amp * Smooth(u, v, Math.Max(2, scale / (1 << o)), salt + o * 101); tot += amp; amp *= 0.5; }
                return t / tot;
            }
        }

        // ------------------------------------------------------------------ sizing

        /// <summary>The room a habitat needs (cells): its enclosures, aviary, water, plant beds and trees, and the lawn and
        /// planting round them.</summary>
        public static double Need(ZooHabitat h)
        {
            int species = h.Animals.Select(a => ZooPlan.SpeciesKey(a.entity)).Distinct().Count();
            int trees = h.Trees.Sum(t => Math.Min(2, t.sizes.Length)) + Math.Min(1, h.Snags.Count);
            return 2600 + 640 * species + (h.Birds.Count + h.AviaryGuests.Count > 0 ? 800 : 0) + (h.HasWater ? 900 : 0) + 22 * h.Plants.Count + 130 * trees;
        }

        // ------------------------------------------------------------------ the plan

        public static ZooSite Make(ZooCatalogue cat)
        {
            var s = new ZooSite();
            var areaZones = cat.Zones.Where(z => z.Kind is "loop" or "core").ToList();
            var coreZone = cat.Zones.FirstOrDefault(z => z.Kind == "core");
            foreach (var z in areaZones)
                foreach (var hc in z.Habitats)
                {
                    var h = cat.Habitat(hc);
                    if (h == null) continue;
                    if (!s.Zones.Contains(z)) s.Zones.Add(z);
                    s.Habs.Add(h); s.HabZone.Add(s.Zones.IndexOf(z));
                }

            // ---- the size: the body's area from the habitats' needs (and the knoll), a rounded blob
            double need = s.Habs.Sum(Need) + (coreZone != null ? 2000 : 0);
            double bodyArea = need * 1.52;                   // the paths and the borders
            double ratio = 0.9;
            int rx = (int)Math.Ceiling(Math.Sqrt(bodyArea / (3.6 * ratio))), ry = (int)Math.Ceiling(rx * ratio);

            // ---- the entry band: the gate's neck, the plaza with its fountain, and the body round its sides and south, so the
            // visitor sees lawn and planting either side of the way, the loop leaving the plaza left and right, and the areas'
            // banks behind it
            const int foreD = 28, neckA = 30, plazaTop = 16;
            s.PlazaRX = 36; s.PlazaRY = 22;
            s.W = 2 * rx + 2 * Margin;
            int cu = s.W / 2;
            s.GateU = cu; s.GateV = foreD; s.WallV = s.GateV + 5;
            s.Forecourt = new SiteRect(cu - 75, 0, cu + 75, foreD - 1);
            s.PlazaCU = cu; s.PlazaCV = s.WallV + plazaTop + s.PlazaRY;
            s.Plaza = new SiteRect(cu - s.PlazaRX, s.PlazaCV - s.PlazaRY, cu + s.PlazaRX, s.PlazaCV + s.PlazaRY);
            foreach (int du in new[] { -22, 22 })
                foreach (int dv in new[] { -10, 10 })
                    s.Islands.Add(new SiteRect(cu + du - 5, s.PlazaCV + dv - 3, cu + du + 5, s.PlazaCV + dv + 3));
            s.MapU = cu + 12; s.DirU = cu - 12; s.MapV = s.Plaza.V0 + 7;
            int bodyTop = s.Plaza.V0 + 2;
            s.D = bodyTop + 2 * ry + Margin;
            int W = s.W, D = s.D;
            s.Inside = new bool[W, D]; s.Front = new bool[W, D];
            s.ZoneOf = new int[W, D]; s.HabOf = new int[W, D];
            s.PathKind = new byte[W, D]; s.PathBlock = new string[W, D];
            s.Stream = new bool[W, D]; s.Bridge = new bool[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) { s.ZoneOf[u, v] = -1; s.HabOf[u, v] = -1; }

            // ---- the outline: the body blob and the entry band, smoothed into one rounded shape
            var frontRects = new[] { s.Plaza, new SiteRect(cu - neckA, s.WallV, cu + neckA, s.Plaza.V0) };
            bool NearFront(int u, int v, int m) => frontRects.Any(r => u >= r.U0 - m && u <= r.U1 + m && v >= r.V0 - m && v <= r.V1 + m);
            double ecv = bodyTop + ry, n = 3.2;
            var raw = new bool[W, D];
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    double a = Math.Abs((u - cu) / (double)rx), b = Math.Abs((v - ecv) / (double)ry);
                    double sq = Math.Pow(Math.Pow(a, n) + Math.Pow(b, n), 1 / n);
                    double warp = (Noise.Fbm(u, v, 120, 1) - 0.5) * 0.30 + (Noise.Fbm(u, v, 40, 5) - 0.5) * 0.10;
                    raw[u, v] = (sq + warp < 1.0 && v >= bodyTop - 50) || NearFront(u, v, 12);
                }
            var smooth = Blur(raw, 9);
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    bool inside = smooth[u, v] > 0.5 && v >= s.WallV && u >= 2 && u < W - 2 && v < D - 2;
                    if (Math.Abs(u - cu) <= 24 && v >= s.WallV && v <= s.WallV + 12) inside = true;   // the gate's run is straight
                    s.Inside[u, v] = inside;
                }
            // the entry band: the gate's neck and the plaza, with a lawn round them; its edge rounded the same way
            var fr = new bool[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) fr[u, v] = s.Inside[u, v] && NearFront(u, v, 10);
            var fs = Blur(fr, 8);
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) s.Front[u, v] = s.Inside[u, v] && (fs[u, v] > 0.45 || NearFront(u, v, 4) || v < s.Plaza.V0 && Math.Abs(u - cu) < neckA + 8);
            var wallDist = DistanceFrom(W, D, (u, v) => !s.Inside[u, v]);
            var body = new bool[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) body[u, v] = s.Inside[u, v] && !s.Front[u, v] && wallDist[u, v] >= 2;

            // ---- the zones: a warped power diagram over the body, each zone's area balanced to its habitats' needs; laid out
            // like the map of the West (the coast west, the basin east, the deserts south-east, California south-west, the
            // forests north-west, the Sierra in the middle)
            var bodyCells = new List<(int u, int v)>();
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (body[u, v]) bodyCells.Add((u, v));
            int bu0 = bodyCells.Min(c => c.u), bu1 = bodyCells.Max(c => c.u), bv0 = bodyCells.Min(c => c.v), bv1 = bodyCells.Max(c => c.v);
            var geo = new Dictionary<string, (double, double)>
            {
                ["nwforests"] = (0.20, 0.14), ["coast"] = (0.07, 0.55), ["california"] = (0.28, 0.88), ["deserts"] = (0.78, 0.88),
                ["greatbasin"] = (0.99, 0.42), ["sierra"] = (0.62, 0.28),
            };
            var zseeds = new List<(double u, double v)>();
            for (int i = 0; i < s.Zones.Count; i++)
            {
                var z = s.Zones[i];
                (double fu, double fv) = geo.TryGetValue(z.Code, out var g) ? g
                    : z.Kind == "core" ? (0.5, 0.5) : (0.5 + 0.4 * Math.Cos(i * 2 * Math.PI / s.Zones.Count), 0.5 + 0.4 * Math.Sin(i * 2 * Math.PI / s.Zones.Count));
                zseeds.Add((bu0 + fu * (bu1 - bu0), bv0 + fv * (bv1 - bv0)));
            }
            var zneed = s.Zones.Select((z, i) => Enumerable.Range(0, s.Habs.Count).Where(k => s.HabZone[k] == i).Sum(k => Need(s.Habs[k])) + (z == coreZone ? 2000 : 0)).ToList();
            var zl = Partition(bodyCells, zseeds, zneed, 110, 30, 2);
            foreach (var ((u, v), k) in bodyCells.Zip(zl)) s.ZoneOf[u, v] = k;
            Tidy(s.ZoneOf, bodyCells, s.Zones.Count);
            // a scrap of ground that touches no zone is not part of the body
            foreach (var (u, v) in bodyCells) if (s.ZoneOf[u, v] < 0) { s.ZoneOf[u, v] = -1; body[u, v] = false; }
            bodyCells.RemoveAll(c => !body[c.u, c.v]);

            // ---- the habitats: the same inside each zone, seeds along the zone's long axis
            for (int zi = 0; zi < s.Zones.Count; zi++)
            {
                var cells = bodyCells.Where(c => s.ZoneOf[c.u, c.v] == zi).ToList();
                var hk = Enumerable.Range(0, s.Habs.Count).Where(k => s.HabZone[k] == zi).ToList();
                if (cells.Count == 0 || hk.Count == 0) continue;
                if (hk.Count == 1) { foreach (var (u, v) in cells) s.HabOf[u, v] = hk[0]; continue; }
                double mu = cells.Average(c => c.u), mv = cells.Average(c => c.v);
                double suu = cells.Average(c => (c.u - mu) * (c.u - mu)), svv = cells.Average(c => (c.v - mv) * (c.v - mv)), suv = cells.Average(c => (c.u - mu) * (c.v - mv));
                double ang = 0.5 * Math.Atan2(2 * suv, suu - svv), span = Math.Sqrt(Math.Max(suu, svv)) * 1.2;
                var hseeds = new List<(double u, double v)>();
                for (int j = 0; j < hk.Count; j++)
                {
                    double t = hk.Count == 1 ? 0 : -span + 2 * span * j / (hk.Count - 1);
                    hseeds.Add((mu + Math.Cos(ang) * t, mv + Math.Sin(ang) * t));
                }
                var hl = Partition(cells, hseeds, hk.Select(k => Need(s.Habs[k])).ToList(), 45, 0, 11 + zi * 7);
                foreach (var ((u, v), j) in cells.Zip(hl)) s.HabOf[u, v] = hk[j];
            }
            Tidy(s.HabOf, bodyCells, s.Habs.Count, s.ZoneOf);

            // ---- the main path: from the plaza through the middle of every area in turn and back (ZooSiteRoute.cs)
            var block = new bool[W, D];
            var mainLine = new bool[W, D];
            s.PlanLoop(body, block, wallDist, mainLine, coreZone == null ? -1 : s.Zones.IndexOf(coreZone));

            // ---- stamp the paths: the main paths seven wide, the ways, the trails three wide (the zone's surface)
            void Stamp(bool[,] line, int r, byte kind, Func<int, int, string> blockAt, bool over)
            {
                for (int u = 0; u < W; u++)
                    for (int v = 0; v < D; v++)
                    {
                        if (!line[u, v]) continue;
                        for (int du = -r; du <= r; du++)
                            for (int dv = -r; dv <= r; dv++)
                            {
                                if (du * du + dv * dv > r * r + r) continue;
                                int a = u + du, b = v + dv;
                                if (!s.In(a, b) || !s.Inside[a, b] || wallDist[a, b] < 3) continue;
                                if (s.PathKind[a, b] != 0 && !over) continue;
                                if (s.InPlaza(a, b) || block[a, b] && kind != PathMain) continue;
                                s.PathKind[a, b] = kind; s.PathBlock[a, b] = blockAt(a, b);
                            }
                    }
            }
            const string asphalt = "realworld:roadsurface-asphalt";
            // through the gate the asphalt gives way to brick with a stone edge
            const string GatePaving = "game:brickcourse-four-running-brown", GatePavingEdge = "game:rockpolished-granite";
            Stamp(mainLine, Band, PathMain, (_, _) => asphalt, true);
            // the drive from the caller to the plaza, and the gate's walk-throughs (x 8..11 and 29..32 of the 41-wide gate)
            for (int v = 0; v <= s.Plaza.V0 + 2; v++)
                for (int du = -Band; du <= Band; du++)
                    if (!s.InPlaza(cu + du, v) || v < s.Plaza.V0) { s.PathKind[cu + du, v] = PathDrive; s.PathBlock[cu + du, v] = v < foreD ? asphalt : Math.Abs(du) == Band ? GatePavingEdge : GatePaving; }
            foreach (int du in new[] { -11, 11 })
                for (int v = foreD; v < s.Plaza.V0 + 4; v++)
                    for (int w = -1; w <= 1; w++)
                        if (!s.InPlaza(cu + du + w, v) && s.PathKind[cu + du + w, v] == 0) { s.PathKind[cu + du + w, v] = PathWalk; s.PathBlock[cu + du + w, v] = GatePaving; }

            // ---- the knoll: in the core zone, as far from the main paths as the zone allows; a trail rings its foot (the
            // core's trails stop there), the stair goes up the side toward the nearest main path
            var mainDist = DistanceFrom(W, D, (u, v) => s.PathKind[u, v] != 0 || s.ZoneOf[u, v] != (coreZone == null ? -1 : s.Zones.IndexOf(coreZone)));
            if (coreZone != null && s.Zones.Contains(coreZone))
            {
                int ci = s.Zones.IndexOf(coreZone);
                var cells = bodyCells.Where(c => s.ZoneOf[c.u, c.v] == ci).ToList();
                double mu = cells.Average(c => c.u), mv = cells.Average(c => c.v);
                var best = cells.OrderByDescending(c => mainDist[c.u, c.v] * 10 - Math.Sqrt((c.u - mu) * (c.u - mu) + (c.v - mv) * (c.v - mv))).First();
                s.BermU = best.u; s.BermV = best.v;
                s.BermR = Math.Clamp(mainDist[best.u, best.v] - 8, 10, 22);
                s.BermH = Math.Clamp(s.BermR / 2, 6, 10);
                s.BermTop = 5;
                int bestLen = int.MaxValue;
                foreach (var (du, dv) in new[] { (0, -1), (0, 1), (-1, 0), (1, 0) })
                {
                    int k = 1;
                    while (k < 300 && s.In(s.BermU + du * k, s.BermV + dv * k) && s.PathKind[s.BermU + du * k, s.BermV + dv * k] == 0) k++;
                    if (s.In(s.BermU + du * k, s.BermV + dv * k) && s.PathKind[s.BermU + du * k, s.BermV + dv * k] != 0 && k < bestLen) { bestLen = k; s.StairDU = du; s.StairDV = dv; }
                }
                // the ring trail round the foot, and the trail from it out to the main path past the stair
                var ringLine = new bool[W, D];
                for (int u = s.BermU - s.BermR - 6; u <= s.BermU + s.BermR + 6; u++)
                    for (int v = s.BermV - s.BermR - 6; v <= s.BermV + s.BermR + 6; v++)
                    {
                        if (!s.In(u, v)) continue;
                        double d = Math.Sqrt((u - s.BermU) * (double)(u - s.BermU) + (v - s.BermV) * (double)(v - s.BermV));
                        if (Math.Abs(d - (s.BermR + 3)) < 0.6) ringLine[u, v] = true;
                    }
                for (int k = s.BermR + 3; k < bestLen && bestLen != int.MaxValue; k++) ringLine[s.BermU + s.StairDU * k, s.BermV + s.StairDV * k] = true;
                Stamp(ringLine, 1, PathOverlook, (_, _) => coreZone.Trail, false);
                int fu = s.BermU + s.StairDU * (s.BermR + 3), fv = s.BermV + s.StairDV * (s.BermR + 3);
                s.Signs.Add(new SiteSign(fu + s.StairDU * 3 + (s.StairDU == 0 ? 3 : 0), fv + s.StairDV * 3 + (s.StairDV == 0 ? 3 : 0), "Sierra Overlook", Side(s.StairDU, s.StairDV)));
            }
            // ---- the borders, then the side trails between them
            s.PlanBorders(body, wallDist);
            s.PlanTrails(body, bodyCells, line =>
            {
                var tl = new bool[W, D];
                foreach (var (u, v) in line) if (s.In(u, v)) tl[u, v] = true;
                Stamp(tl, 1, PathTrail, (u, v) => s.ZoneOf[u, v] >= 0 ? s.Zones[s.ZoneOf[u, v]].Trail : "realworld:roadsurface-gravel", false);
            });
            s.PathDist = DistanceFrom(W, D, (u, v) => s.PathKind[u, v] != 0);

            // ---- the ponds: each habitat with water; the wetland's with a
            // boardwalk across from the nearest path
            var bankDist = DistanceFrom(W, D, (u, v) => !body[u, v] || s.Border[u, v] != 0);
            var mainNow = DistanceFrom(W, D, (u, v) => s.PathKind[u, v] == PathMain);
            for (int k = 0; k < s.Habs.Count; k++)
            {
                var h = s.Habs[k];
                if (!h.HasWater) continue;
                var cells = bodyCells.Where(c => s.HabOf[c.u, c.v] == k && s.Border[c.u, c.v] == 0 && !s.NearKnoll(c.u, c.v, 4)).ToList();
                if (cells.Count == 0) continue;
                // near a path, where a pond of its full size has room between the path and the banks
                bool wet = h.Code == "wetland";
                int full = wet ? 11 : h.WaterShape == "strip" ? 9 : 7;
                int Room(int u, int v) => Math.Min(s.PathDist[u, v], bankDist[u, v] + 2);
                var best = cells.OrderByDescending(c => Math.Min(Room(c.u, c.v), full + 6) * 3 - mainNow[c.u, c.v] * 0.15 + Noise.Hash01(c.u, c.v, 91)).First();
                int r = Math.Clamp(Room(best.u, best.v) - 6, 4, full);
                double stretch = h.WaterShape == "strip" ? 1.8 : 1.25;
                var pond = new SitePond { H = h, Salt = h.WaterKind == "salt", CU = best.u, CV = best.v };
                double ang = Noise.Hash01(best.u, best.v, 92) * Math.PI;
                for (int u = best.u - r * 2; u <= best.u + r * 2; u++)
                    for (int v = best.v - r * 2; v <= best.v + r * 2; v++)
                    {
                        if (!s.Body(u, v) || s.HabOf[u, v] != k || s.PathDist[u, v] < 3 || s.Border[u, v] == BorderBank) continue;
                        double x = (u - best.u) * Math.Cos(ang) + (v - best.v) * Math.Sin(ang), y = -(u - best.u) * Math.Sin(ang) + (v - best.v) * Math.Cos(ang);
                        double d = Math.Sqrt(x * x / (stretch * stretch) + y * y) + (Noise.Smooth(u, v, 5, 93 + k) - 0.5) * 3.5;
                        if (d < r) pond.Cells.Add((u, v));
                    }
                if (wet && pond.Cells.Count > 0)
                {
                    // the boardwalk: from the path nearest the pond's middle, straight across and out the far side
                    (int du, int dv) dir = (0, 1); int near = int.MaxValue;
                    foreach (var (du, dv) in new[] { (0, -1), (0, 1), (-1, 0), (1, 0) })
                    {
                        int j = 1;
                        while (j < 60 && s.In(best.u + du * j, best.v + dv * j) && s.PathKind[best.u + du * j, best.v + dv * j] == 0 && s.Border[best.u + du * j, best.v + dv * j] != BorderBank) j++;
                        if (s.In(best.u + du * j, best.v + dv * j) && s.PathKind[best.u + du * j, best.v + dv * j] != 0 && j < near) { near = j; dir = (du, dv); }
                    }
                    var set = new HashSet<(int, int)>(pond.Cells);
                    int far = 1;
                    while (far < 40 && set.Contains((best.u - dir.du * far, best.v - dir.dv * far))) far++;
                    if (near < 60)
                    for (int j = -(far + 1); j < near; j++)
                        for (int w = -1; w <= 1; w++)
                        {
                            int u = best.u + dir.du * j + (dir.du == 0 ? w : 0), v = best.v + dir.dv * j + (dir.dv == 0 ? w : 0);
                            if (!s.In(u, v) || s.PathKind[u, v] != 0) continue;
                            s.PathKind[u, v] = PathBoardwalk; s.PathBlock[u, v] = "realworldassets:planks-redcedar-ud";
                            pond.Boardwalk.Add((u, v));
                        }
                    pond.Cells.RemoveAll(c => s.PathKind[c.u, c.v] != 0);
                }
                s.Ponds.Add(pond);
            }

            // ---- the stream: from a spring at the knoll's foot to the wetland pond, meandering, under bridges where it
            // crosses a path
            var wetPond = s.Ponds.FirstOrDefault(p => p.H.Code == "wetland");
            if (coreZone != null && wetPond != null && wetPond.Cells.Count > 0)
            {
                var pondSet = new HashSet<(int, int)>(wetPond.Cells);
                double ang = Math.Atan2(wetPond.CV - s.BermV, wetPond.CU - s.BermU);
                int su = (int)Math.Round(s.BermU + Math.Cos(ang) * (s.BermR + 7)), sv = (int)Math.Round(s.BermV + Math.Sin(ang) * (s.BermR + 7));
                var others = new HashSet<(int, int)>(s.Ponds.Where(p => p != wetPond).SelectMany(p => p.Cells));
                var route = Route(W, D, (su, sv), (u, v) => pondSet.Contains((u, v)),
                    (u, v) => !body[u, v] || s.NearKnoll(u, v, 2) || others.Contains((u, v)) || wallDist[u, v] < 6 ? double.PositiveInfinity
                        : 1 + Noise.Smooth(u, v, 9, 41) * 4 + (s.PathKind[u, v] == PathMain ? 6 : s.PathKind[u, v] != 0 ? 4 : 0));
                foreach (var (u, v) in route)
                    for (int du = -1; du <= 1; du++)
                        for (int dv = -1; dv <= 1; dv++)
                        {
                            int a = u + du, b = v + dv;
                            if (!s.In(a, b) || !body[a, b] || pondSet.Contains((a, b))) continue;
                            if (s.PathKind[a, b] != 0) { if (s.PathKind[a, b] is PathMain or PathTrail) s.Bridge[a, b] = true; continue; }
                            s.Stream[a, b] = true;
                        }
                // the spring: a small round pool at the knoll's foot
                for (int du = -2; du <= 2; du++) for (int dv = -2; dv <= 2; dv++) if (du * du + dv * dv <= 5 && s.Body(su + du, sv + dv) && s.PathKind[su + du, sv + dv] == 0) s.Stream[su + du, sv + dv] = true;
            }
            s.PathDist = DistanceFrom(W, D, (u, v) => s.PathKind[u, v] != 0);

            // ---- the perimeter wall: the outline's cells (the gate's 41 cells left to the gate), in order round the site
            var wall = new List<(int u, int v)>();
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (!s.Inside[u, v]) continue;
                    bool edge = !s.In(u - 1, v) || !s.In(u + 1, v) || !s.In(u, v - 1) || !s.In(u, v + 1) || !s.Inside[u - 1, v] || !s.Inside[u + 1, v] || !s.Inside[u, v - 1] || !s.Inside[u, v + 1];
                    if (!edge || Math.Abs(u - cu) <= 20 && v <= s.WallV + 1) continue;
                    wall.Add((u, v));
                }
            // traced round: from the gate's east end, each next cell a neighbour (the side ones first), else the nearest left
            var left = new HashSet<(int u, int v)>(wall);
            var at = wall.OrderBy(c => Math.Abs(c.u - (cu + 21)) + Math.Abs(c.v - s.WallV)).First();
            while (left.Count > 0)
            {
                left.Remove(at); s.WallCells.Add(at);
                (int u, int v)? next = null;
                foreach (var (du, dv) in new[] { (1, 0), (0, 1), (-1, 0), (0, -1), (1, 1), (-1, 1), (-1, -1), (1, -1) })
                    if (left.Contains((at.u + du, at.v + dv))) { next = (at.u + du, at.v + dv); break; }
                if (next == null && left.Count > 0) { var a0 = at; next = left.OrderBy(c => Math.Max(Math.Abs(c.u - a0.u), Math.Abs(c.v - a0.v))).First(); }
                if (next is { } nx) at = nx;
            }

            // ---- the signs and spots: each zone where the visitor first meets it (the main-path cell beside it nearest the
            // plaza), each habitat beside the main path nearest its middle (its name and its trail's surface), the front's
            // surface signs
            var taken = new HashSet<(int, int)>();
            var pondCells = new HashSet<(int, int)>(s.Ponds.SelectMany(p => p.Cells));
            bool Clear(int u, int v) => !taken.Contains((u, v)) && !s.Stream[u, v] && !pondCells.Contains((u, v));
            void Take(int u, int v) { for (int du = -2; du <= 2; du++) for (int dv = -2; dv <= 2; dv++) taken.Add((u + du, v + dv)); }
            (int u, int v, int du, int dv)? Beside(IEnumerable<(int u, int v)> cells, Func<int, int, double> score, bool mainOnly)
            {
                foreach (var (u, v) in cells.Where(c => s.PathDist[c.u, c.v] == 1 && Clear(c.u, c.v)).OrderBy(c => score(c.u, c.v)))
                    foreach (var (du, dv) in new[] { (0, -1), (0, 1), (-1, 0), (1, 0) })
                        if (s.In(u + du, v + dv) && (s.PathKind[u + du, v + dv] == PathMain || !mainOnly && s.PathKind[u + du, v + dv] != 0))
                            return (u, v, du, dv);
                return null;
            }
            // a zone's monument sign: at the inner end of the bend that leads into it, straight ahead of the visitor walking
            // through the bend, the bank behind it
            for (int zi = 0; zi < s.Zones.Count && zi < s.Portals.Count; zi++)
            {
                var p = s.Portals.FirstOrDefault(q => q.B == zi && q.A == zi - 1);
                if (p == null) continue;
                var (mu, mv) = p.At(-SitePortal.LegT - Band - 4, 3);
                var m = new SiteMonument { Z = s.Zones[zi], U = mu, V = mv, DU = p.TU, DV = p.TV };
                s.Monuments.Add(m);
                for (int k = -6; k <= 5; k++) for (int e = -2; e <= SiteMonument.Open; e++) taken.Add(m.At(k, e));
                s.ZoneSpots.Add((m.Z, m.U + m.DU * 12, m.V + m.DV * 12, -m.DU, -m.DV));
            }
            s.ShapeBanks(taken);
            for (int k = 0; k < s.Habs.Count; k++)
            {
                var h = s.Habs[k];
                var cells = bodyCells.Where(c => s.HabOf[c.u, c.v] == k && s.Border[c.u, c.v] == 0 && !s.NearKnoll(c.u, c.v, 2) && !s.Monuments.Any(m => Math.Abs(m.U - c.u) + Math.Abs(m.V - c.v) < 14)).ToList();
                if (cells.Count == 0) continue;
                double mu = cells.Average(c => c.u), mv = cells.Average(c => c.v);
                var b = Beside(cells, (u, v) => Math.Abs(u - mu) + Math.Abs(v - mv), true) ?? Beside(cells, (u, v) => Math.Abs(u - mu) + Math.Abs(v - mv), false);
                if (b is not { } bh) continue;
                Take(bh.u, bh.v);
                s.Signs.Add(new SiteSign(bh.u, bh.v, h.SignName ?? h.Name, Side(bh.du, bh.dv), h));
                s.HabSpots.Add((h, bh.u + bh.du * 3, bh.v + bh.dv * 3, -bh.du, -bh.dv));
            }
            s.PlanFingerposts((u, v) => Clear(u, v));
            // the avenue spot: on the main path a third of the way round, looking along it
            {
                int i = s.Loop.Count / 3;
                while (i + 12 < s.Loop.Count && s.Portals.Any(p => Math.Abs(p.U - s.Loop[i].u) + Math.Abs(p.V - s.Loop[i].v) < 50)) i++;
                if (i + 12 < s.Loop.Count)
                {
                    var (a, b) = (s.Loop[i], s.Loop[i + 12]);
                    s.Avenue = Math.Abs(b.u - a.u) > Math.Abs(b.v - a.v) ? (a.u, a.v, Math.Sign(b.u - a.u), 0) : (a.u, a.v, 0, Math.Sign(b.v - a.v));
                }
            }
            return s;
        }

        /// <summary>A fingerpost where the main path branches, its arms pointing along the paths to the zones' signs and the
        /// plaza.</summary>
        void PlanFingerposts(Func<int, int, bool> clear)
        {
            bool Walk(int u, int v) => In(u, v) && (PathKind[u, v] != 0 || InPlaza(u, v));
            var dests = Monuments.Select(m => (name: m.Z.Name.Split(" & ")[0], at: (u: m.U + m.DU * 6, v: m.V + m.DV * 6))).ToList();
            dests.Add(("Plaza & Exit", (PlazaCU, PlazaCV + FountainR + 3)));
            var dist = dests.Select(d => Steps(d.at, Walk)).ToList();
            // where the main path branches: the short cut's two ends, and the plaza's two ways
            var cand = Junctions.Select(j => (j.u, j.v, n: 1)).ToList();
            foreach (var end in new[] { Loop.FirstOrDefault(c => !InPlaza(c.u, c.v) && PathKind[c.u, c.v] == PathMain), Loop.LastOrDefault(c => !InPlaza(c.u, c.v) && PathKind[c.u, c.v] == PathMain) })
                if (end != default) cand.Add((end.u, end.v, 0));
            foreach (var (ju, jv, _) in cand.OrderByDescending(c => c.n).ThenBy(c => c.v).ThenBy(c => c.u))
            {
                if (Fingerposts.Any(p => Math.Abs(p.U - ju) + Math.Abs(p.V - jv) < 45)) continue;
                (int u, int v)? at = null; int bd = int.MaxValue;
                for (int du = -14; du <= 14; du++)
                    for (int dv = -14; dv <= 14; dv++)
                    {
                        int a = ju + du, b = jv + dv, d = du * du + dv * dv;
                        if (d >= bd || !In(a, b) || PathDist[a, b] != 1 || !Inside[a, b] || InPlaza(a, b) || !clear(a, b) || !Walk(ju, jv)) continue;
                        bd = d; at = (a, b);
                    }
                if (at is not { } pc) continue;
                var post = new SitePost { U = pc.u, V = pc.v };
                foreach (var i in Enumerable.Range(0, dests.Count).OrderBy(i => dist[i][ju, jv]))
                {
                    var d = dist[i];
                    if (d[ju, jv] == int.MaxValue || d[ju, jv] < 10) continue;
                    int cu = ju, cv = jv;
                    for (int step = 0; step < 18; step++)
                    {
                        (int u, int v) next = (cu, cv);
                        foreach (var (du, dv) in Dirs8) if (Walk(cu + du, cv + dv) && d[cu + du, cv + dv] < d[next.u, next.v]) next = (cu + du, cv + dv);
                        if (next == (cu, cv)) break;
                        (cu, cv) = next;
                    }
                    int oct = (int)Math.Round(Math.Atan2(cv - jv, cu - ju) / (Math.PI / 4));
                    var dir = (du: (int)Math.Round(Math.Cos(oct * Math.PI / 4)), dv: (int)Math.Round(Math.Sin(oct * Math.PI / 4)));
                    if (!post.Arms.Any(a => a.du == dir.du && a.dv == dir.dv)) post.Arms.Add((dir.du, dir.dv, dests[i].name));
                }
                if (post.Arms.Count >= 2) Fingerposts.Add(post);
            }
        }

        static readonly (int du, int dv)[] Dirs8 = { (0, -1), (1, 0), (0, 1), (-1, 0), (1, -1), (1, 1), (-1, 1), (-1, -1) };

        /// <summary>The walking distance (8-neighbour steps over walkable cells) from a cell; MaxValue where there is no way.</summary>
        int[,] Steps((int u, int v) from, Func<int, int, bool> walk)
        {
            var d = new int[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) d[u, v] = int.MaxValue;
            if (!In(from.u, from.v)) return d;
            var q = new Queue<(int, int)>();
            d[from.u, from.v] = 0; q.Enqueue(from);
            while (q.Count > 0)
            {
                var (u, v) = q.Dequeue();
                foreach (var (du, dv) in Dirs8)
                {
                    int a = u + du, b = v + dv;
                    if (!walk(a, b) || d[a, b] != int.MaxValue) continue;
                    d[a, b] = d[u, v] + 1; q.Enqueue((a, b));
                }
            }
            return d;
        }

        public bool NearKnoll(int u, int v, int m) => (u - BermU) * (u - BermU) + (v - BermV) * (v - BermV) <= (BermR + m) * (BermR + m) && BermR > 0 && (BermU != 0 || BermV != 0);

        public static string Side(int du, int dv) => dv < 0 ? "north" : dv > 0 ? "south" : du > 0 ? "east" : "west";

        // ------------------------------------------------------------------ grid tools

        /// <summary>A box blur of a mask (radius r), by a summed-area table.</summary>
        static double[,] Blur(bool[,] m, int r)
        {
            int W = m.GetLength(0), D = m.GetLength(1);
            var sat = new int[W + 1, D + 1];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) sat[u + 1, v + 1] = (m[u, v] ? 1 : 0) + sat[u, v + 1] + sat[u + 1, v] - sat[u, v];
            var o = new double[W, D];
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    int a = Math.Max(0, u - r), b = Math.Max(0, v - r), c = Math.Min(W, u + r + 1), d = Math.Min(D, v + r + 1);
                    o[u, v] = (sat[c, d] - sat[a, d] - sat[c, b] + sat[a, b]) / (double)((2 * r + 1) * (2 * r + 1));
                }
            return o;
        }

        /// <summary>Each cell's distance (8-neighbour steps) to the nearest cell the test picks; off the grid counts as picked
        /// one step out.</summary>
        public static int[,] DistanceFrom(int W, int D, Func<int, int, bool> src)
        {
            var d = new int[W, D];
            var q = new Queue<(int, int)>();
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (src(u, v)) { d[u, v] = 0; q.Enqueue((u, v)); }
                    else d[u, v] = int.MaxValue;
                }
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                    if ((u == 0 || v == 0 || u == W - 1 || v == D - 1) && d[u, v] > 1) { d[u, v] = 1; q.Enqueue((u, v)); }
            while (q.Count > 0)
            {
                var (u, v) = q.Dequeue();
                for (int du = -1; du <= 1; du++)
                    for (int dv = -1; dv <= 1; dv++)
                    {
                        int a = u + du, b = v + dv;
                        if (a < 0 || b < 0 || a >= W || b >= D || d[a, b] <= d[u, v] + 1) continue;
                        d[a, b] = d[u, v] + 1; q.Enqueue((a, b));
                    }
            }
            return d;
        }

        /// <summary>The cheapest 8-neighbour route from a start to the nearest goal cell (Dijkstra; an infinite cost bars a
        /// cell). Empty when none is reachable.</summary>
        public static List<(int u, int v)> Route(int W, int D, (int u, int v) start, Func<int, int, bool> goal, Func<int, int, double> cost)
        {
            var dist = new double[W, D];
            var prev = new int[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) { dist[u, v] = double.PositiveInfinity; prev[u, v] = -1; }
            if (start.u < 0 || start.v < 0 || start.u >= W || start.v >= D) return new();
            var pq = new PriorityQueue<(int u, int v), double>();
            dist[start.u, start.v] = 0; pq.Enqueue(start, 0);
            (int u, int v)? end = null;
            while (pq.TryDequeue(out var c, out double dc))
            {
                if (dc > dist[c.u, c.v]) continue;
                if (goal(c.u, c.v) && (c.u != start.u || c.v != start.v)) { end = c; break; }
                for (int du = -1; du <= 1; du++)
                    for (int dv = -1; dv <= 1; dv++)
                    {
                        if (du == 0 && dv == 0) continue;
                        int a = c.u + du, b = c.v + dv;
                        if (a < 0 || b < 0 || a >= W || b >= D) continue;
                        double k = cost(a, b);
                        if (double.IsInfinity(k)) continue;
                        double nd = dc + k * (du != 0 && dv != 0 ? 1.414 : 1);
                        if (nd >= dist[a, b]) continue;
                        dist[a, b] = nd; prev[a, b] = c.u * D + c.v; pq.Enqueue((a, b), nd);
                    }
            }
            var path = new List<(int u, int v)>();
            if (end == null) return path;
            var p = end.Value;
            while (true)
            {
                path.Add(p);
                int pv = prev[p.u, p.v];
                if (pv < 0) break;
                p = (pv / D, pv % D);
            }
            path.Reverse();
            return path;
        }

        /// <summary>The cells split among the seeds: a power diagram on noise-warped coordinates (curved, organic borders),
        /// each part's weight tuned until its area matches its share of the need.</summary>
        static int[] Partition(List<(int u, int v)> cells, List<(double u, double v)> seeds, List<double> need, double warpScale, double fineScale, int salt)
        {
            int n = seeds.Count, N = cells.Count;
            var lab = new int[N];
            if (n <= 1) return lab;
            var wu = new double[N]; var wv = new double[N];
            for (int i = 0; i < N; i++)
            {
                var (u, v) = cells[i];
                wu[i] = u + (Noise.Fbm(u, v, warpScale, salt) - 0.5) * warpScale + (fineScale > 0 ? (Noise.Fbm(u, v, fineScale, salt + 3) - 0.5) * fineScale : 0);
                wv[i] = v + (Noise.Fbm(u, v, warpScale, salt + 1) - 0.5) * warpScale + (fineScale > 0 ? (Noise.Fbm(u, v, fineScale, salt + 4) - 0.5) * fineScale : 0);
            }
            double tot = need.Sum();
            var target = need.Select(x => x / tot * N).ToArray();
            var wts = new double[n];
            var area = new int[n];
            for (int it = 0; it < 80; it++)
            {
                Array.Clear(area);
                for (int i = 0; i < N; i++)
                {
                    int best = 0; double bd = double.MaxValue;
                    for (int k = 0; k < n; k++)
                    {
                        double du = wu[i] - seeds[k].u, dv = wv[i] - seeds[k].v, d = du * du + dv * dv - wts[k];
                        if (d < bd) { bd = d; best = k; }
                    }
                    lab[i] = best; area[best]++;
                }
                for (int k = 0; k < n; k++) wts[k] += Math.Clamp((target[k] - area[k]) * 0.25, -1200, 1200);
            }
            return lab;
        }

        /// <summary>Each label kept to its largest connected piece; the stray pieces join the label round them.</summary>
        static void Tidy(int[,] lab, List<(int u, int v)> cells, int n, int[,] within = null)
        {
            int W = lab.GetLength(0), D = lab.GetLength(1);
            var comp = new int[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) comp[u, v] = -1;
            var sizes = new List<int>(); var compLab = new List<int>();
            foreach (var (u0, v0) in cells)
            {
                if (comp[u0, v0] >= 0 || lab[u0, v0] < 0) continue;
                int id = sizes.Count, l = lab[u0, v0], size = 0;
                var q = new Queue<(int, int)>(); q.Enqueue((u0, v0)); comp[u0, v0] = id;
                while (q.Count > 0)
                {
                    var (u, v) = q.Dequeue(); size++;
                    foreach (var (du, dv) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                    {
                        int a = u + du, b = v + dv;
                        if (a < 0 || b < 0 || a >= W || b >= D || comp[a, b] >= 0 || lab[a, b] != l) continue;
                        comp[a, b] = id; q.Enqueue((a, b));
                    }
                }
                sizes.Add(size); compLab.Add(l);
            }
            var keep = new HashSet<int>();
            for (int l = 0; l < n; l++)
            {
                int best = -1, bs = -1;
                for (int i = 0; i < sizes.Count; i++) if (compLab[i] == l && sizes[i] > bs) { bs = sizes[i]; best = i; }
                if (best >= 0) keep.Add(best);
            }
            // the strays: flood the kept labels into them
            var q2 = new Queue<(int, int)>();
            foreach (var (u, v) in cells) { if (comp[u, v] >= 0 && !keep.Contains(comp[u, v])) lab[u, v] = -2; }
            foreach (var (u, v) in cells) if (lab[u, v] >= 0) q2.Enqueue((u, v));
            while (q2.Count > 0)
            {
                var (u, v) = q2.Dequeue();
                foreach (var (du, dv) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) })
                {
                    int a = u + du, b = v + dv;
                    if (a < 0 || b < 0 || a >= W || b >= D || lab[a, b] != -2) continue;
                    if (within != null && within[a, b] != within[u, v]) continue;
                    lab[a, b] = lab[u, v]; q2.Enqueue((a, b));
                }
            }
        }
    }
}
