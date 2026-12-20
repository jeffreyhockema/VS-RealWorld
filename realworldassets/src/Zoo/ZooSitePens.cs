using System;
using System.Collections.Generic;
using System.Linq;
using RealWorldAssets.Trees;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// What an enclosure looks like (docs/zoo/DESIGN.md section 18): its edge, a broken line of rocks, logs and low plants with the
    /// hidden barrier on it (no fence), and its inside, dressed for the animal: a forest den, a meadow, a rock face, a stream
    /// bank, burrow ground or desert, each with shelter, water, shade and something to lie or climb on. The front stays low,
    /// so the animal is seen from the path.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>How high the hidden barrier stands: an animal on the highest ledge (three up) cannot jump over it.</summary>
        const int BarrierH = 7;

        // which set an animal gets: the first word found in its code
        static readonly (string word, string set)[] PenSets =
        {
            ("mountainbeaver", "burrow"), ("beaver", "stream"), ("otter", "stream"), ("raccoon", "stream"), ("mink", "stream"), ("muskrat", "stream"), ("pondturtle", "stream"), ("moose", "stream"),
            ("tortoise", "desert"), ("lizard", "desert"), ("rattlesnake", "desert"), ("kitfox", "desert"), ("chuckwalla", "desert"), ("gila", "desert"),
            ("bighorn", "rock"), ("goat", "rock"), ("marmot", "rock"), ("pika", "rock"), ("mouflon", "rock"),
            ("squirrel", "burrow"), ("cottontail", "burrow"), ("hare", "burrow"), ("rabbit", "burrow"), ("skunk", "burrow"), ("badger", "burrow"), ("opossum", "burrow"), ("porcupine", "burrow"),
            ("elk", "meadow"), ("deer", "meadow"), ("horse", "meadow"), ("burro", "meadow"), ("pronghorn", "meadow"), ("bison", "meadow"), ("caribou", "meadow"), ("pig", "meadow"), ("sheep", "meadow"), ("capreol", "meadow"),
            ("bear", "den"), ("wolf", "den"), ("fox", "den"), ("cougar", "den"), ("lynx", "den"), ("bobcat", "den"), ("felinae", "den"), ("canis", "den"), ("coyote", "den"), ("fisher", "den"), ("marten", "den"), ("wolverine", "den"),
        };

        static string PenSet(ZooZone zone, PenSlot pen)
        {
            bool desert = zone.Code == "deserts";
            if (pen.Label == "small") return desert ? "desert" : "burrow";
            string code = pen.Entities[0].entity;
            foreach (var (word, set) in PenSets) if (code.Contains(word)) return set;
            return desert ? "desert" : "den";
        }

        /// <summary>An enclosure's own cells: a across (0 the door's column), e back from the front, d the steps to its edge.</summary>
        sealed class PenFrame
        {
            public SiteEncl En;
            public int MaxE, MaxA;
            public readonly Dictionary<(int a, int e), int> Edge = new();
            public readonly HashSet<(int a, int e)> Used = new();
            readonly (int du, int dv) ac, bk;
            public (int u, int v) At(int a, int e) => (En.Door.u + ac.du * a + bk.du * e, En.Door.v + ac.dv * a + bk.dv * e);
            public (int a, int e) Local(int u, int v) => ((u - En.Door.u) * ac.du + (v - En.Door.v) * ac.dv, (u - En.Door.u) * bk.du + (v - En.Door.v) * bk.dv);
            public (int du, int dv) Across => ac;
            public (int du, int dv) Back => bk;

            public PenFrame(SiteEncl en)
            {
                En = en; var f = en.Front;
                ac = (-f.dv, f.du); bk = (-f.du, -f.dv);
                var q = new Queue<(int a, int e)>();
                foreach (var (u, v) in en.Ring) { var c = Local(u, v); Edge[c] = 0; q.Enqueue(c); }
                var inner = en.Inner.Select(c => Local(c.u, c.v)).ToHashSet();
                while (q.Count > 0)
                {
                    var (a, e) = q.Dequeue();
                    for (int da = -1; da <= 1; da++)
                        for (int de = -1; de <= 1; de++)
                        {
                            var n = (a: a + da, e: e + de);
                            if (!inner.Contains(n) || Edge.ContainsKey(n)) continue;
                            Edge[n] = Edge[(a, e)] + 1; q.Enqueue(n);
                        }
                }
                MaxE = Edge.Count == 0 ? 0 : Edge.Keys.Max(c => c.e); MaxA = Edge.Count == 0 ? 0 : Edge.Keys.Max(c => Math.Abs(c.a));
            }
            public int D(int a, int e) => Edge.TryGetValue((a, e), out int d) ? d : -1;
            public bool Open(int a, int e, int min) => D(a, e) >= min && !Used.Contains((a, e));

            /// <summary>A free box w across and l deep, every cell at least min from the edge, the best by score; its near
            /// left cell. Its cells (grown by one) are taken.</summary>
            public (int a, int e)? Place(int w, int l, int min, System.Func<double, double, double> score)
            {
                (int a, int e)? best = null; double bs = double.NegativeInfinity;
                foreach (var (a, e) in Edge.Keys)
                {
                    bool ok = true;
                    for (int i = 0; i < w && ok; i++) for (int j = 0; j < l && ok; j++) ok = Open(a + i, e + j, min);
                    if (!ok) continue;
                    double s = score(a + (w - 1) / 2.0, e + (l - 1) / 2.0) + Hash01(a, e, En.Door.u) * 0.8;
                    if (s > bs) { bs = s; best = (a, e); }
                }
                if (best is { } b) for (int i = -1; i <= w; i++) for (int j = -1; j <= l; j++) Used.Add((b.a + i, b.e + j));
                return best;
            }
        }

        /// <summary>The ground of the enclosures, before the ground is built: meadows and dens on the area's own soil, the rest on
        /// what their set asks for.</summary>
        void PlanPenGround(ZooZone zone, SiteEncl en)
        {
            string set = en.Aviary || en.Pool ? null : PenSet(zone, en.Pen);
            (string a, string b) g = set switch
            {
                "meadow" => ("game:soil-medium-normal", "game:soil-medium-sparse"),
                "rock" => ("game:soil-low-sparse", "game:gravel-granite"),
                "stream" => ("game:soil-medium-sparse", "game:gravel-granite"),
                "burrow" => ("game:soil-medium-sparse", "game:soil-medium-normal"),
                "desert" => ("game:sand-granite", "game:gravel-sandstone"),
                _ => ("game:soil-medium-sparse", "game:forestfloor-5"),
            };
            if (set == null) return;
            var a = B(g.a, "enclosure ground"); var b = B(g.b, "enclosure ground");
            foreach (var (u, v) in en.Ring.Concat(en.Inner))
            {
                var t = ZooSite.Noise.Fbm(u, v, 6, 171, 2) > 0.55 ? b : a;
                if (t != null) gTop[u, v] = t;
            }
        }

        /// <summary>The hidden barrier on the edge, and what is seen of the edge: rocks, logs and low plants in runs, gaps between
        /// them; nothing but low stones along the front, where the visitors stand.</summary>
        void BuildPenEdge(ZooHabitat h, SiteEncl en, PenFrame f, bool desert)
        {
            var ba = Read; int y = siteY0;
            var collider = B("game:meta-collider");
            var rock = QB(desert ? "game:rock-sandstone" : "game:rock-granite"); var mossy = QB(desert ? "game:rock-sandstone" : "game:mossycobblestone-granite") ?? rock;
            var loose = QB(desert ? "game:looseboulders-sandstone-free" : "game:looseboulders-granite-free");
            string wood = h.Trees.Select(t => t.species).FirstOrDefault(s => QB("realworldassets:log-placed-" + s + "-ns") != null) ?? "douglasfir";
            var ring = en.Ring.ToHashSet();
            var plants = LowPlants(h);
            var lcg = new LCGRandom(api.World.Seed + 91);
            var soil = B("game:soil-medium-normal");
            foreach (var (u, v) in en.Ring)
            {
                var (a, e) = f.Local(u, v);
                bool front = e <= 3 && Math.Abs(a) <= f.MaxA - 2;
                double n = ZooSite.Noise.Smooth(u, v, 3.2, 173 + en.Door.u % 7);
                Block low = null;
                if (!front)
                {
                    if (n > 0.60) low = Hash01(u, v, 174) < 0.4 ? mossy : rock;
                    else if (n < 0.30)
                    {
                        bool alongU = ring.Contains((u - 1, v)) || ring.Contains((u + 1, v));
                        low = QB("realworldassets:log-placed-" + wood + "-" + (alongU ^ frame.Quarter % 2 == 1 ? "we" : "ns"));
                    }
                }
                if (low != null) ba.SetBlock(low.Id, P(u, y + 1, v));
                else if (collider != null) ba.SetBlock(collider.Id, P(u, y + 1, v));
                if (collider != null) for (int dy = 2; dy <= BarrierH; dy++) ba.SetBlock(collider.Id, P(u, y + dy, v));
                // outside it: low plants and loose rocks, where nothing else is planned
                foreach (var (du, dv) in new[] { (0, -1), (0, 1), (-1, 0), (1, 0) })
                {
                    int x = u + du, z = v + dv;
                    if (front || !InSite(x, z) || ring.Contains((x, z)) || f.Edge.ContainsKey(f.Local(x, z)) || site.PathKind[x, z] != 0 || gH[x, z] != 0) continue;
                    var p = P(x, y + 1, z);
                    if (Read.GetBlock(p).Id != 0 || en.Walk.Contains((x, z)) || en.Pad.Contains((x, z)) || en.Panels.Contains((x, z))) continue;
                    double r = Hash01(x, z, 175);
                    if (r < 0.12 && loose != null) ba.SetBlock(loose.Id, p);
                    else if (r < 0.5 && plants.Count > 0 && QB(plants[(int)(ZooSite.Noise.Smooth(x, z, 4, 176) * 0.999 * plants.Count)]) is { } pb) PlacePlant(pb, p, soil, lcg, "edge planting");
                }
            }
            if (collider != null) foreach (var (u, v) in en.Overhang) ba.SetBlock(collider.Id, P(u, y + BarrierH, v));
        }

        /// <summary>A habitat's low plants (shrubs, ferns, grasses, flowers on land).</summary>
        static List<string> LowPlants(ZooHabitat h) =>
            h.Plants.Where(p => p.onBlock == null && !IsAquaticPlant(p.block) && (p.block.Contains("shrub-") || p.block.Contains("fern-") || p.block.Contains("grass") || p.block.Contains("flower"))).Select(p => p.block).ToList();

        void DressPen(ZooHabitat h, SiteEncl en)
        {
            var zone = site.Zones[site.HabZone[site.Habs.IndexOf(h)]];
            bool desert = zone.Code == "deserts" || zone.Code == "greatbasin" && h.Code == "playa";
            string set = PenSet(zone, en.Pen);
            var f = new PenFrame(en);
            BuildPenEdge(h, en, f, set == "desert" || desert);
            if (en.Inner.Count < 12) return;
            bool big = f.MaxE >= 14, tiny = f.MaxE <= 10;
            var k = new Dresser(this, h, en, f, set == "desert" || desert);
            double mid = f.MaxE / 2.0;
            switch (set)
            {
                case "den":
                    k.Den(big ? 5 : 4, (a, e) => e * 1.2 + Math.Abs(a) * 0.3);
                    k.Pool(big ? 3 : 2, (a, e) => -Math.Abs(e - mid) + Math.Abs(a) * 0.4, true);
                    k.Trunk(big ? 5 : 3);
                    k.Trees(big ? 3 : 1);
                    k.Rocks(big ? 3 : 2);
                    k.Cover(0.16, false);
                    break;
                case "meadow":
                    k.Pool(big ? 3 : 2, (a, e) => e * 0.4 + Math.Abs(a) * 0.6, true);
                    k.Trees(big ? 3 : 2);
                    k.Shelter((a, e) => e * 1.2 + Math.Abs(a) * 0.2);
                    k.Post();
                    k.Rocks(1);
                    k.Cover(0.30, true);
                    break;
                case "rock":
                    k.Ledges();
                    k.Pool(2, (a, e) => -e * 0.5 + Math.Abs(a) * 0.5, true);
                    k.Trees(1);
                    k.Rocks(big ? 4 : 2);
                    k.Cover(0.14, false);
                    break;
                case "stream":
                    k.Pool(big ? 5 : 4, (a, e) => -Math.Abs(e - mid + 1), true);
                    k.Lodge((a, e) => e * 1.2);
                    k.Trunk(3);
                    k.Trees(big ? 2 : 1);
                    k.Rocks(1);
                    k.Cover(0.18, true);
                    break;
                case "burrow":
                    k.Mound((a, e) => e * 0.8 - Math.Abs(a) * 0.2);
                    if (!tiny) k.Mound((a, e) => Math.Abs(a) - Math.Abs(e - mid));
                    k.Pool(tiny ? 1 : 2, (a, e) => -Math.Abs(e - mid) + Math.Abs(a) * 0.5, true);
                    k.Trunk(3);
                    if (!tiny) k.Trees(1);
                    k.Rocks(2);
                    k.Cover(0.20, true);
                    break;
                default: // desert
                    k.Overhang((a, e) => e * 1.1);
                    k.Pool(tiny ? 1 : 2, (a, e) => Math.Abs(a) - Math.Abs(e - mid) * 0.4, false);
                    k.Flats(tiny ? 2 : 4);
                    k.Trunk(2);
                    k.Rocks(2);
                    k.Cover(0.10, false);
                    break;
            }
            en.Taken.UnionWith(k.Filled);
        }

        /// <summary>The pieces an enclosure is dressed with; each finds its own place (PenFrame.Place) and leaves it out when there is none.</summary>
        sealed class Dresser
        {
            readonly ZooBuilder b; readonly ZooHabitat h; readonly SiteEncl en; readonly PenFrame f; readonly bool desert;
            readonly int y; readonly Block rock, loose, soil, sand; readonly string wood;
            /// <summary>The plan cells where no animal is put.</summary>
            public readonly HashSet<(int u, int v)> Filled = new();

            public Dresser(ZooBuilder b, ZooHabitat h, SiteEncl en, PenFrame f, bool desert)
            {
                this.b = b; this.h = h; this.en = en; this.f = f; this.desert = desert;
                y = b.siteY0;
                rock = b.QB(desert ? "game:rock-sandstone" : h.Code is "steppe" or "playa" or "eastpine" ? "game:rock-basalt" : "game:rock-granite");
                loose = b.QB(desert ? "game:looseboulders-sandstone-free" : "game:looseboulders-granite-free");
                soil = b.QB(desert ? "game:sand-granite" : "game:soil-medium-normal"); sand = b.QB("game:sand-granite");
                wood = h.Trees.Select(t => t.species).FirstOrDefault(s => b.QB("realworldassets:log-placed-" + s + "-ns") != null) ?? "douglasfir";
            }

            void Set(Block block, int a, int e, int dy) { if (block == null) return; var (u, v) = f.At(a, e); b.Read.SetBlock(block.Id, b.P(u, y + dy, v)); Filled.Add((u, v)); }
            void Clear(int a, int e, int dy) { var (u, v) = f.At(a, e); b.Read.SetBlock(0, b.P(u, y + dy, v)); }
            /// <summary>A log lying across the enclosure, or along its depth, or standing.</summary>
            Block Log(char axis)
            {
                if (axis == 'y') return b.QB("realworldassets:log-placed-" + wood + "-ud");
                bool planU = axis == 'a' ? f.Across.du != 0 : f.Back.du != 0;
                return b.QB(b.Turn("realworldassets:log-placed-" + wood + "-" + (planU ? "we" : "ns")));
            }
            double H(int a, int e, int s) => Hash01(a + 50, e + 50, s + en.Door.u * 7 + en.Door.v);

            /// <summary>An earth den: rock walls, a log roof under soil and plants, open to the front; w inside, two high.</summary>
            public void Den(int w, System.Func<double, double, double> score)
            {
                if (f.Place(w + 2, 4, 2, score) is not { } p) return;
                for (int i = 0; i < w + 2; i++)
                    for (int j = 0; j < 4; j++)
                    {
                        bool side = i == 0 || i == w + 1, back = j == 3;
                        if (side || back)
                        {
                            Set(rock, p.a + i, p.e + j, 1);
                            if (j > 0 || H(i, j, 1) < 0.5) Set(rock, p.a + i, p.e + j, 2);
                        }
                        // the roof: a log lintel in front, earth behind
                        if (j == 0) Set(Log('a'), p.a + i, p.e + j, 3);
                        else if (!(side && back)) { Set(soil, p.a + i, p.e + j, 3); if (H(i, j, 2) < 0.45) Plant(p.a + i, p.e + j, 4); }
                        Filled.Add(f.At(p.a + i, p.e + j));
                    }
                if (loose != null) { Set(loose, p.a - 1, p.e, 1); }
            }

            /// <summary>A shade roof on four posts, boards on top (the meadow animals' shelter).</summary>
            public void Shelter(System.Func<double, double, double> score)
            {
                if (f.MaxE < 11 || f.Place(6, 4, 2, score) is not { } p) return;
                var roof = b.QB("realworldassets:planks-redcedar-ud");
                for (int i = 0; i < 6; i++)
                    for (int j = 0; j < 4; j++)
                    {
                        if ((i == 0 || i == 5) && (j == 0 || j == 3)) for (int dy = 1; dy <= 3; dy++) Set(Log('y'), p.a + i, p.e + j, dy);
                        else if (j == 3) Set(Log('a'), p.a + i, p.e + j, 1);
                        Set(roof, p.a + i, p.e + j, 4);
                        Filled.Add(f.At(p.a + i, p.e + j));
                    }
            }

            /// <summary>A water hole: round, one deep, a gravel shore, reeds at its back.</summary>
            public void Pool(int r, System.Func<double, double, double> score, bool reeds)
            {
                if (f.Place(2 * r + 1, 2 * r + 1, 2, score) is not { } p) { if (r > 1) Pool(r - 1, score, reeds); return; }
                var water = b.B("game:water-still-7"); var gravel = b.QB("game:gravel-granite"); var reed = b.QB("game:tallplant-coopersreed-land-normal-free");
                int ca = p.a + r, ce = p.e + r;
                for (int i = -r; i <= r; i++)
                    for (int j = -r; j <= r; j++)
                    {
                        double d = Math.Sqrt(i * i + j * j) + (H(i, j, 3) - 0.5) * 0.7;
                        var (u, v) = f.At(ca + i, ce + j);
                        if (d <= r - 0.3 && water != null)
                        {
                            var w = b.P(u, y, v); b.Read.SetBlock(0, w); b.Read.SetBlock(water.Id, w);
                            if (sand != null) b.Read.SetBlock(sand.Id, b.P(u, y - 1, v));
                            Filled.Add((u, v));
                        }
                        else if (d <= r + 1)
                        {
                            if ((desert ? sand : gravel) is { } g) b.Read.SetBlock(g.Id, b.P(u, y, v));
                            if (reeds && reed != null && j > 0 && H(i, j, 4) < 0.5) { b.Read.SetBlock(b.QB("game:soil-medium-none").Id, b.P(u, y, v)); Set(reed, ca + i, ce + j, 1); }
                        }
                    }
            }

            /// <summary>A fallen trunk, its stump at one end.</summary>
            public void Trunk(int len)
            {
                bool across = H(1, 1, 5) < 0.6;
                if (f.Place(across ? len + 2 : 1, across ? 1 : len + 2, 2, (a, e) => -Math.Abs(e - f.MaxE * 0.45)) is not { } p) return;
                for (int i = 0; i < len; i++) Set(Log(across ? 'a' : 'e'), p.a + (across ? i : 0), p.e + (across ? 0 : i), 1);
                Set(Log('y'), p.a + (across ? len + 1 : 0), p.e + (across ? 0 : len + 1), 1);
            }

            public void Post()
            {
                if (f.Place(1, 1, 3, (a, e) => -Math.Abs(e - f.MaxE * 0.4)) is not { } p) return;
                Set(Log('y'), p.a, p.e, 1); Set(Log('y'), p.a, p.e, 2);
            }

            public void Rocks(int n)
            {
                for (int i = 0; i < n; i++)
                {
                    if (f.Place(2, 2, 2, (a, e) => H((int)a, (int)e, 6 + i) * 6 + e * 0.15) is not { } p) return;
                    Set(rock, p.a, p.e, 1); Set(rock, p.a + 1, p.e, 1); Set(rock, p.a + 1, p.e + 1, 1);
                    if (H(p.a, p.e, 7) < 0.5) Set(rock, p.a + 1, p.e + 1, 2);
                    Set(loose, p.a, p.e + 1, 1);
                }
            }

            /// <summary>Flat stones to bask on.</summary>
            public void Flats(int n)
            {
                var slab = b.QSlab("realworld:rockslab-sandstone");
                for (int i = 0; i < n; i++)
                {
                    if (f.Place(3, 2, 2, (a, e) => H((int)a, (int)e, 8 + i) * 6 - e * 0.1) is not { } p) return;
                    for (int x = 0; x < 3; x++) for (int z = 0; z < 2; z++) if (H(p.a + x, p.e + z, 9) < 0.8) { var (u, v) = f.At(p.a + x, p.e + z); b.Read.SetBlock((slab ?? rock).Id, b.P(u, y + (slab != null ? 1 : 0), v)); }
                }
            }

            /// <summary>Young trees of the habitat for shade, well in from the edge.</summary>
            public void Trees(int n)
            {
                var sp = h.Trees.Where(t => t.sizes.Contains("young") && TreeRoster.All.ContainsKey(t.species)).Select(t => t.species).ToList();
                if (sp.Count == 0) return;
                for (int i = 0; i < n; i++)
                {
                    if (f.Place(1, 1, 3, (a, e) => e * 0.35 + Math.Abs(a) * 0.5 + H((int)a, (int)e, 10 + i) * 4) is not { } p) return;
                    var (u, v) = f.At(p.a, p.e);
                    for (int x = -1; x <= 1; x++) for (int z = -1; z <= 1; z++) f.Used.Add((p.a + x, p.e + z));
                    if (b.gTop[u, v] != null && !desert) b.Read.SetBlock(b.QB("game:soil-medium-normal").Id, b.P(u, y, v));
                    string why = TreeRoster.GrowAt(sp[(i + en.Door.u) % sp.Count], "young", b.P(u, y, v), en.Door.u * 31 + i, out _);
                    if (why != null) { b.Warn($"{h.Code}: shade tree: {why}"); continue; }
                    b.counts.Trees++;
                    Filled.Add((u, v));
                }
            }

            /// <summary>A rock face at the back, climbing in steps to three up, broken by clefts.</summary>
            public void Ledges()
            {
                foreach (var ((a, e), d) in f.Edge.OrderBy(c => c.Key.e).ThenBy(c => c.Key.a))
                {
                    if (d < 1 || f.Used.Contains((a, e))) continue;
                    double t = (e - f.MaxE * 0.45) / 2.2 + (ZooSite.Noise.Smooth(a + 80, e + 80, 3, en.Door.u) - 0.5) * 1.6;
                    int up = Math.Clamp((int)Math.Round(t), 0, 3);
                    if (up == 0) continue;
                    if (H(a, e, 11) < 0.05) up--;
                    for (int dy = 1; dy <= up; dy++) Set(rock, a, e, dy);
                    f.Used.Add((a, e));
                    if (up > 0 && H(a, e, 12) < 0.10) Plant(a, e, up + 1);
                    else if (up > 0 && loose != null && H(a, e, 13) < 0.06) Set(loose, a, e, up + 1);
                }
            }

            /// <summary>The beaver's lodge: a dome of sticks and mud at the water's back, a way in at its foot.</summary>
            public void Lodge(System.Func<double, double, double> score)
            {
                if (f.Place(5, 4, 1, score) is not { } p) return;
                for (int i = 0; i < 5; i++)
                    for (int j = 0; j < 4; j++)
                    {
                        double d = Math.Sqrt((i - 2) * (i - 2) + (j - 1.5) * (j - 1.5) * 1.4);
                        int up = d < 1.2 ? 3 : d < 2 ? 2 : d < 2.9 ? 1 : 0;
                        bool hole = i == 2 && j <= 1;
                        for (int dy = 1; dy <= up; dy++)
                            if (!(hole && dy == 1)) Set(H(i * 3 + dy, j, 14) < 0.7 ? Log(H(i, j + dy, 15) < 0.5 ? 'a' : 'e') : soil, p.a + i, p.e + j, dy);
                        Filled.Add(f.At(p.a + i, p.e + j));
                    }
            }

            /// <summary>A grassy mound two high with a burrow into it from the front.</summary>
            public void Mound(System.Func<double, double, double> score)
            {
                if (f.Place(5, 4, 1, score) is not { } p) return;
                for (int i = 0; i < 5; i++)
                    for (int j = 0; j < 4; j++)
                    {
                        bool corner = (i == 0 || i == 4) && (j == 0 || j == 3), top = i >= 1 && i <= 3 && j <= 2, hole = i == 2 && j <= 1;
                        if (corner) continue;
                        if (!hole) Set(soil, p.a + i, p.e + j, 1);
                        if (top) { Set(soil, p.a + i, p.e + j, 2); if (H(i, j, 16) < 0.4) Plant(p.a + i, p.e + j, 3); }
                        Filled.Add(f.At(p.a + i, p.e + j));
                    }
            }

            /// <summary>A rock overhang with a shaded hollow under it.</summary>
            public void Overhang(System.Func<double, double, double> score)
            {
                if (f.Place(6, 4, 1, score) is not { } p) return;
                for (int i = 0; i < 6; i++)
                    for (int j = 0; j < 4; j++)
                    {
                        bool wall = i == 0 || i == 5 || j == 3;
                        if (wall) Set(rock, p.a + i, p.e + j, 1);
                        if (j > 0 || i is > 0 and < 5) Set(rock, p.a + i, p.e + j, 2);
                        if (j >= 2 && i is > 0 and < 5) Set(rock, p.a + i, p.e + j, 3);
                        Filled.Add(f.At(p.a + i, p.e + j));
                    }
            }

            /// <summary>The habitat's plants over the share of the open ground given, in drifts, lower toward the front.</summary>
            public void Cover(double share, bool grassy)
            {
                string[] grass = { "game:tallgrass-mediumshort-free", "game:tallgrass-medium-free", "game:tallgrass-tall-free" };
                foreach (var ((a, e), d) in f.Edge)
                {
                    if (d < 1 || !f.Open(a, e, 1)) continue;
                    var (u, v) = f.At(a, e);
                    double n = ZooSite.Noise.Fbm(u, v, 5, 177, 2);
                    if (n < 0.5 || H(a, e, 17) > share * 2.6) continue;
                    if (e <= 3 && H(a, e, 18) < 0.6) continue;
                    if (grassy || H(a, e, 19) < 0.4 && !desert) { var g = b.QB(grass[e <= 4 ? 0 : 1 + (int)(H(a, e, 20) * 1.99)]); if (g != null) Set2(g, a, e, 1); }
                    else Plant(a, e, 1);
                }
            }
            void Set2(Block g, int a, int e, int dy) { var (u, v) = f.At(a, e); if (b.Read.GetBlock(b.P(u, y + dy, v)).Id == 0) b.Read.SetBlock(g.Id, b.P(u, y + dy, v)); }

            readonly LCGRandom lcg = new(1234);
            void Plant(int a, int e, int dy)
            {
                var l = LowPlants(h);
                if (l.Count == 0) return;
                var (u, v) = f.At(a, e);
                var pb = b.QB(l[(int)(ZooSite.Noise.Smooth(u, v, 4, 178) * 0.999 * l.Count)]);
                var p = b.P(u, y + dy, v);
                if (pb == null || b.Read.GetBlock(p).Id != 0) return;
                b.PlacePlant(pb, p, soil, lcg, h.Code + " enclosure");   // in a pocket of soil where it stands on rock
                b.counts.Plants++;
            }
        }
    }
}
