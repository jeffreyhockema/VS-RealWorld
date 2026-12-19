using System;
using System.Collections.Generic;
using System.Linq;

namespace RealWorldAssets.Zoo
{
    /// <summary>A place of the zoo's guide map in plan cells (the builder turns it into a <see cref="GuidePlace"/>).</summary>
    public sealed class GuideSpot
    {
        public int Number, Area = -1, U, V;
        public string Name, Note, Type;
    }

    /// <summary>
    /// The zoo's guide map from its plans (ZooSite, ZooLayout): pure arithmetic, no world access, so the offline plan render and
    /// the tests can draw the picture. The builder (ZooGuideZoo.cs) puts it in a <see cref="GuideMap"/>.
    /// </summary>
    public static class ZooGuideData
    {
        /// <summary>The picture: a <see cref="GuideCell"/> code for every plan cell.</summary>
        public static byte[,] Picture(ZooSite s, ZooLayout L)
        {
            int W = s.W, D = s.D;
            var c = new byte[W, D];
            void Disc(int cu, int cv, int r, byte v) { for (int u = cu - r; u <= cu + r; u++) for (int w = cv - r; w <= cv + r; w++) if (s.In(u, w) && (u - cu) * (u - cu) + (w - cv) * (w - cv) <= r * r + r / 2 && s.Inside[u, w]) c[u, w] = v; }
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (s.Forecourt.Has(u, v)) c[u, v] = GuideCell.Path;
                    else if (!s.Inside[u, v]) c[u, v] = GuideCell.Outside;
                    else if (s.ZoneOf[u, v] >= 0) c[u, v] = (byte)(GuideCell.Area0 + s.ZoneOf[u, v]);
                    else c[u, v] = GuideCell.Lawn;
                    if (s.BankH != null && s.BankH[u, v] > 0) c[u, v] = GuideCell.Bank;
                }
            // the overlook's knoll and its deck; the trees
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (L.H[u, v] > 0 && s.Inside[u, v] && s.NearKnoll(u, v, 1)) c[u, v] = GuideCell.Bank;
            if (s.BermR > 0) Disc(s.BermU, s.BermV, s.BermTop, GuideCell.Paving);
            foreach (var hl in L.Habs) foreach (var t in hl.Trees) if (!t.Snag) Disc(t.U, t.V, Math.Max(2, t.R * 3 / 4), GuideCell.Trees);
            // water
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) if (s.Stream[u, v] && !s.Bridge[u, v]) c[u, v] = GuideCell.Water;
            foreach (var p in s.Ponds) foreach (var (u, v) in p.Cells) c[u, v] = GuideCell.Water;
            // enclosures and aviaries: the walks to them first
            foreach (var hl in L.Habs)
                foreach (var en in hl.Encls)
                {
                    foreach (var (u, v) in en.Walk.Concat(en.Pad)) if (s.In(u, v)) c[u, v] = GuideCell.Trail;
                    byte code = en.Aviary ? GuideCell.Aviary : GuideCell.Enclosure;
                    foreach (var (u, v) in en.Ring.Concat(en.Inner)) if (s.In(u, v)) c[u, v] = code;
                    if (en.Aviary) foreach (var (u, v) in en.Frame.Concat(en.Posts)) if (s.In(u, v)) c[u, v] = code;
                    foreach (var (u, v) in en.Rail) if (s.In(u, v)) c[u, v] = GuideCell.Paving;
                }
            // the paths
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                    switch (s.PathKind[u, v])
                    {
                        case ZooSite.PathMain: case ZooSite.PathDrive: c[u, v] = GuideCell.Path; break;
                        case ZooSite.PathTrail: case ZooSite.PathOverlook: case ZooSite.PathBoardwalk: c[u, v] = GuideCell.Trail; break;
                        case ZooSite.PathWalk: c[u, v] = GuideCell.Paving; break;
                    }
            // the stair up the knoll
            foreach (var (u, v, _) in L.Stair) for (int w = -1; w <= 1; w++) { int a = u + L.StairPU * w, b = v + L.StairPV * w; if (s.In(a, b)) c[a, b] = GuideCell.Trail; }
            // the plaza: paving, its islands lawn, the fountain water
            for (int u = s.Plaza.U0; u <= s.Plaza.U1; u++)
                for (int v = s.Plaza.V0; v <= s.Plaza.V1; v++)
                {
                    if (!s.InPlaza(u, v)) continue;
                    c[u, v] = s.Islands.Any(r => r.Has(u, v)) ? GuideCell.Lawn : GuideCell.Paving;
                    if ((u - s.PlazaCU) * (u - s.PlazaCU) + (v - s.PlazaCV) * (v - s.PlazaCV) <= s.FountainR * s.FountainR) c[u, v] = GuideCell.Water;
                }
            // the wall, and the gate across it: a building with doorways where the drive and the two walk-throughs go
            foreach (var (u, v) in s.WallCells) c[u, v] = GuideCell.Wall;
            for (int u = s.GateU - 20; u <= s.GateU + 20; u++)
                for (int v = s.GateV; v <= s.WallV + 1; v++)
                    if (s.In(u, v)) c[u, v] = s.PathKind[u, v] is ZooSite.PathDrive or ZooSite.PathWalk ? GuideCell.Doorway : GuideCell.Building;
            return c;
        }

        /// <summary>The places: the areas (numbered as on the carved map and the signs), the gate, the plaza, the overlook, the
        /// aviaries and the notable water. The areas come first, so an area's place index is its zone's index.</summary>
        public static List<GuideSpot> Places(ZooSite s, ZooLayout L, out int[] aviaryOf)
        {
            var o = new List<GuideSpot>();
            for (int z = 0; z < s.Zones.Count; z++)
            {
                var names = Enumerable.Range(0, s.Habs.Count).Where(k => s.HabZone[k] == z).Select(k => s.Habs[k].SignName ?? s.Habs[k].Name).ToList();
                var cells = new List<(int u, int v)>();
                for (int u = 0; u < s.W; u += 2) for (int v = 0; v < s.D; v += 2) if (s.ZoneOf[u, v] == z) cells.Add((u, v));
                var (cu, cv) = Centre(s, cells, z);
                o.Add(new GuideSpot { Number = z + 1, Name = s.Zones[z].Name, Note = Join(names), Type = "area", Area = z, U = cu, V = cv });
            }
            o.Add(new GuideSpot { Name = "Gate", Note = "The way in and out", Type = "spot", U = s.GateU, V = s.GateV + 3 });
            o.Add(new GuideSpot { Name = "Plaza", Note = "Fountain, map and directory", Type = "spot", U = s.PlazaCU, V = s.PlazaCV + s.FountainR + 3 });
            if (s.BermR > 0) o.Add(new GuideSpot { Name = "Sierra Overlook", Note = "A granite knoll with a view over the zoo", Type = "spot", Area = ZoneAt(s, s.BermU, s.BermV), U = s.BermU, V = s.BermV });
            aviaryOf = Enumerable.Repeat(-1, s.Zones.Count).ToArray();
            foreach (var hl in L.Habs)
                foreach (var en in hl.Encls)
                {
                    int z = s.HabZone[hl.K];
                    if (en.Aviary && en.Inner.Count > 0)
                    {
                        var (u, v) = en.Inner[en.Inner.Count / 2];
                        aviaryOf[z] = o.Count;
                        o.Add(new GuideSpot { Name = s.Zones[z].Name.Split('&')[0].Trim() + " aviary", Note = "Walk-through aviary with the area's birds", Type = "aviary", Area = z, U = u, V = v });
                    }
                    else if (en.Pool && en.Inner.Count > 0)
                    {
                        var (u, v) = en.Inner[en.Inner.Count / 2];
                        o.Add(new GuideSpot { Name = en.Label, Note = s.Zones[z].Name, Type = "spot", Area = z, U = u, V = v });
                    }
                }
            foreach (var p in s.Ponds)
                if (p.Boardwalk.Count > 0)
                {
                    var (u, v) = p.Boardwalk[p.Boardwalk.Count / 2];
                    o.Add(new GuideSpot { Name = "Boardwalk", Note = "Across the " + (p.H.SignName ?? p.H.Name).ToLowerInvariant(), Type = "spot", Area = s.HabZone[s.Habs.IndexOf(p.H)], U = u, V = v });
                }
            return o;
        }

        /// <summary>Where a visitor stands to see an enclosure: at its first panel, else before its door.</summary>
        public static (int u, int v) Viewing(SiteEncl en) => en.Panels.Count > 0 ? en.Panels[0] : (en.Door.u + en.Front.du * 3, en.Door.v + en.Front.dv * 3);

        static int ZoneAt(ZooSite s, int u, int v) => s.In(u, v) ? s.ZoneOf[u, v] : -1;

        /// <summary>The cell of the area nearest its middle.</summary>
        static (int u, int v) Centre(ZooSite s, List<(int u, int v)> cells, int z)
        {
            if (cells.Count == 0) return (s.W / 2, s.D / 2);
            double mu = cells.Average(c => c.u), mv = cells.Average(c => c.v);
            return cells.OrderBy(c => (c.u - mu) * (c.u - mu) + (c.v - mv) * (c.v - mv)).First();
        }

        static string Join(List<string> l) => string.Join(", ", l);
    }
}
