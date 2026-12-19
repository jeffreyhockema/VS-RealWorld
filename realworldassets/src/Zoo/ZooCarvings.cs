using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The zoo's carved pieces (docs/zoo/DESIGN.md section 15): the gate's name sign and its medallions, the halls' name boards,
    /// the zones' monument signs, the kiosks' boards and the fountain. A carving is a picture with a depth
    /// (config/zoo/carvings.json, drawn by tools/assets/make_zoo_signs.py), chiselled here out of vanilla's chiselled block from
    /// our painted wood (zoopaint-*); the zoo map is carved from the plan itself, the fountain is turned round its axis.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        sealed class Carving
        {
            public int W, H, Back;
            public string[,] Paint;
            public byte[,] Depth;
            public Carving Copy() => new() { W = W, H = H, Back = Back, Paint = (string[,])Paint.Clone(), Depth = (byte[,])Depth.Clone() };
        }

        Dictionary<string, Carving> carvings;

        Carving GetCarving(string code)
        {
            if (carvings == null)
            {
                carvings = new();
                try
                {
                    var j = JObject.Parse(api.Assets.TryGet(new AssetLocation("realworldassets", "config/zoo/carvings.json")).ToText());
                    var paint = ((JObject)j["paint"]).Properties().ToDictionary(p => p.Name[0], p => (string)p.Value);
                    foreach (var c in (JArray)j["carvings"])
                    {
                        var k = new Carving { W = (int)c["size"][0], H = (int)c["size"][1], Back = (int?)c["back"] ?? 0 };
                        k.Paint = new string[k.W * 16, k.H * 16]; k.Depth = new byte[k.W * 16, k.H * 16];
                        for (int y = 0; y < k.H * 16; y++)
                        {
                            string pr = (string)c["paint"][y], dr = (string)c["depth"][y];
                            for (int x = 0; x < k.W * 16; x++)
                            {
                                k.Paint[x, y] = pr[x] == '.' ? null : paint[pr[x]];
                                k.Depth[x, y] = Convert.ToByte(dr[x].ToString(), 16);
                            }
                        }
                        carvings[(string)c["code"]] = k;
                    }
                }
                catch (Exception e) { Warn("config/zoo/carvings.json could not be read: " + e.Message); }
            }
            if (carvings.TryGetValue(code, out var found)) return found;
            Warn($"no carving \"{code}\"");
            return null;
        }

        /// <summary>One block chiselled from a voxel test (world voxels x, y, z in 0..15: the material's block code, or null).</summary>
        void Chisel(BlockPos p, string name, System.Func<int, int, int, string> at)
        {
            var block = B("game:chiseledblock");
            if (block == null) return;
            var ids = new List<int>(); var index = new Dictionary<string, byte>();
            var vox = new BoolArray16x16x16(); var mat = new byte[16, 16, 16];
            for (int x = 0; x < 16; x++)
                for (int y = 0; y < 16; y++)
                    for (int z = 0; z < 16; z++)
                    {
                        string code = at(x, y, z);
                        if (code == null) continue;
                        if (!index.TryGetValue(code, out byte m))
                        {
                            var b = B(code);
                            if (b == null) continue;
                            index[code] = m = (byte)ids.Count; ids.Add(b.Id);
                        }
                        vox[x, y, z] = true; mat[x, y, z] = m;
                    }
            if (ids.Count == 0) return;
            Read.SetBlock(0, p);
            Read.SetBlock(block.Id, p);
            if (Read.GetBlockEntity(p) is not BlockEntityMicroBlock be) { Warn($"{name}: the chiselled block at {p} has no block entity"); return; }
            be.WasPlaced(api.World.Blocks[ids[0]], name);
            be.BlockIds = ids.ToArray();
            be.SetData(vox, mat);
        }

        /// <summary>A carving hung with its middle column at plan cell (u, v), its bottom at world height y, its face toward the
        /// reader (the step (du, dv)). What stands behind the picture is dark wood.</summary>
        void Carve(string code, int u, int y, int v, int du, int dv, string name = "Zoo sign")
        {
            if (GetCarving(code) is { } c) Carve(c, u, y, v, du, dv, name);
        }

        void Carve(Carving c, int u, int y, int v, int du, int dv, string name)
        {
            const string backing = "realworldassets:zoopaint-bark";
            // the reader's right hand in the plan, and both directions in the world
            int ru = dv, rv = -du;
            var (rx, rz) = frame.Dir(ru, rv); var (fx, fz) = frame.Dir(du, dv);
            for (int bx = 0; bx < c.W; bx++)
                for (int by = 0; by < c.H; by++)
                {
                    int k = bx - c.W / 2, col = bx * 16, row = by * 16;
                    Chisel(P(u + ru * k, y + c.H - 1 - by, v + rv * k), name, (x, yy, z) =>
                    {
                        int along = rx != 0 ? (rx > 0 ? x : 15 - x) : (rz > 0 ? z : 15 - z);
                        int depth = fx != 0 ? (fx > 0 ? 15 - x : x) : (fz > 0 ? 15 - z : z);
                        int px = col + along, py = row + 15 - yy;
                        string paint = c.Paint[px, py];
                        if (paint == null || depth < c.Depth[px, py] + c.Back) return null;
                        return depth > 7 + c.Back ? backing : paint;
                    });
                }
            counts.Signs++;
        }

        /// <summary>A turned piece, n x n blocks wide (n odd) and h high, its axis through the middle of plan cell (u, v): the
        /// material at a distance from the axis, at each voxel height.</summary>
        void Lathe(int u, int y, int v, int n, int h, string name, System.Func<double, int, string> at)
        {
            int half = n / 2;
            for (int du = -half; du <= half; du++)
                for (int dv = -half; dv <= half; dv++)
                    for (int dy = 0; dy < h; dy++)
                    {
                        int oy = dy * 16;
                        var (ox, oz) = frame.Dir(du, dv);
                        Chisel(P(u + du, y + dy, v + dv), name, (x, yy, z) =>
                        {
                            double a = ox * 16 + x - 7.5, b = oz * 16 + z - 7.5;
                            return at(Math.Sqrt(a * a + b * b), oy + yy);
                        });
                    }
        }

        // ------------------------------------------------------------------ the entrance

        /// <summary>On the gate template: the carved name sign across the drive under the eaves, the pylons' medallions, and on
        /// the way out a thank-you over the drive.</summary>
        void BuildGateSigns()
        {
            int v0 = site.GateV, y = siteY0;
            Carve("gate", site.GateU, y + 7, v0 + 2, 0, -1, "Real World Zoo");
            Carve("medallion-bear", site.GateU + 6, y + 3, v0 + 2, 0, -1);
            Carve("medallion-elk", site.GateU - 6, y + 3, v0 + 2, 0, -1);
            Carve("goodbye", site.GateU, y + 10, v0 + 7, 0, 1);
        }

        /// <summary>The border at the wall's foot, both sides of the gate (the strip between the lot and the wall): two rows of the
        /// northwest's shrubs, ferns and flowers, the taller against the wall.</summary>
        void BuildGateBorder()
        {
            var plants = site.Habs.SelectMany(h => h.Plants).Select(p => p.block).Distinct().Where(c => !IsAquaticPlant(c)).ToList();
            var back = plants.Where(c => c.Contains("shrub") || c.Contains("fern-swordfern")).ToList();
            var front = plants.Where(c => c.Contains("flower") || c.Contains("bunchgrass") || c.Contains("oxalis")).ToList();
            if (back.Count == 0 || front.Count == 0) { Warn("no plants for the border at the gate"); return; }
            var lcg = new LCGRandom(api.World.Seed + 47);
            var soil = B("game:soil-medium-normal"); var edge = B("game:cobblestone-granite");
            foreach (var (u, v) in site.WallCells)
            {
                int off = Math.Abs(u - site.GateU);
                if (v != site.WallV || off < 21 || off > 62) continue;
                foreach (var (row, list, odds) in new[] { (1, back, 0.8), (2, front, 0.85) })
                {
                    if (soil != null) Read.SetBlock(soil.Id, P(u, siteY0, v - row));
                    if (Hash01(u, row, 53) > odds) continue;
                    // drifts of one kind, four cells long
                    var pb = QB(list[(int)(Hash01((u + row * 2) / 4, row, 59) * list.Count) % list.Count]);
                    if (pb == null) continue;
                    PlacePlant(pb, P(u, siteY0 + 1, v - row), soil, lcg, "gate border");
                    counts.Plants++;
                }
                if (edge != null) Read.SetBlock(edge.Id, P(u, siteY0, v - 3));
            }
        }

        /// <summary>The zoo map, carved from the plan: the zones in their colours with their numbers, the main paths and the water
        /// (the museum's halls too); what lies ahead of the reader (the south) at the top, "you are here" in red.</summary>
        Carving MapCarving()
        {
            var m = GetCarving("map")?.Copy();
            if (m == null) return null;
            string Z(string c) => "realworldassets:zoopaint-" + c;
            var zoneCol = new Dictionary<string, string> { ["nwforests"] = "leaf", ["coast"] = "sand", ["california"] = "gold", ["deserts"] = "rust", ["greatbasin"] = "sage", ["sierra"] = "stone" };
            int u0 = int.MaxValue, u1 = 0, v0 = site.GateV, v1 = 0;
            for (int u = 0; u < site.W; u++) for (int v = 0; v < site.D; v++) if (site.Inside[u, v]) { u0 = Math.Min(u0, u); u1 = Math.Max(u1, u); v1 = Math.Max(v1, v); }
            const int X0 = 5, X1 = 74, Y0 = 15, Y1 = 75;
            double sc = Math.Max((u1 - u0 + 1) / (double)(X1 - X0 + 1), (v1 - v0 + 1) / (double)(Y1 - Y0 + 1));
            double ox = (X0 + X1 + 1) / 2.0 - (u1 - u0 + 1) / sc / 2, oy = (Y0 + Y1 + 1) / 2.0 - (v1 - v0 + 1) / sc / 2;
            (int x, int y) Px(double u, double v) => ((int)Math.Floor(ox + (u1 - u) / sc), (int)Math.Floor(oy + (v1 - v) / sc));
            var pond = new HashSet<(int, int)>(site.Ponds.SelectMany(p => p.Cells));
            var halls = new[] { site.HallAnimals, site.HallPlants, site.HallWood, site.HallBirds }.Where(r => r != null).ToArray();   // none in the zoo
            for (int x = X0; x <= X1; x++)
                for (int y = Y0; y <= Y1; y++)
                {
                    int n = 0, path = 0, water = 0, hall = 0, front = 0; var zones = new Dictionary<int, int>();
                    for (double a = 0.5; a < sc; a++)
                        for (double b = 0.5; b < sc; b++)
                        {
                            int u = (int)Math.Round(u1 - (x - ox) * sc - a), v = (int)Math.Round(v1 - (y - oy) * sc - b);
                            if (!InSite(u, v) || !site.Inside[u, v]) continue;
                            n++;
                            if (site.PathKind[u, v] is ZooSite.PathMain or ZooSite.PathDrive || site.InPlaza(u, v)) path++;
                            if (site.Stream[u, v] || pond.Contains((u, v))) water++;
                            if (halls.Any(r => r.Has(u, v))) hall++;
                            int z = site.ZoneOf[u, v];
                            if (z >= 0) zones[z] = zones.GetValueOrDefault(z) + 1; else if (site.Front[u, v]) front++;
                        }
                    if (n < sc * sc * 0.4) continue;
                    string col; byte depth = 5;
                    if (hall * 2 > n) { col = "brown"; depth = 4; }
                    else if (path > n * 0.34) { col = "cream"; depth = 6; }
                    else if (water > n * 0.3) { col = "water"; depth = 6; }
                    else if (zones.Count > 0 && zones.Values.Max() >= front) col = zoneCol.GetValueOrDefault(site.Zones[zones.OrderByDescending(k => k.Value).First().Key].Code, "sage");
                    else col = "pine";
                    m.Paint[x, y] = Z(col); m.Depth[x, y] = depth;
                }
            void Put(int x, int y, string col, byte depth) { if (x >= X0 && x <= X1 && y >= Y0 && y <= Y1) { m.Paint[x, y] = Z(col); m.Depth[x, y] = depth; } }
            // the zones' numbers on small boards
            string[] digits = { "010110010010111", "110001010100111", "110001010001110", "101101111001001", "111100110001110", "011100110101010" };
            for (int zi = 0; zi < site.Zones.Count && zi < digits.Length; zi++)
            {
                double su = 0, sv = 0; int n = 0;
                for (int u = 0; u < site.W; u += 3) for (int v = 0; v < site.D; v += 3) if (site.ZoneOf[u, v] == zi) { su += u; sv += v; n++; }
                if (n == 0) continue;
                var (cx, cy) = Px(su / n, sv / n);
                for (int dx = -3; dx <= 3; dx++) for (int dy = -4; dy <= 4; dy++) if (Math.Abs(dx) < 3 || Math.Abs(dy) < 4) Put(cx + dx, cy + dy, "cream", 3);
                for (int i = 0; i < 15; i++) if (digits[zi][i] == '1') Put(cx - 1 + i % 3, cy - 2 + i / 3, "bark", 2);
            }
            var (hx, hy) = Px(site.MapU, site.MapV);
            for (int dx = -1; dx <= 1; dx++) for (int dy = -1; dy <= 1; dy++) if (dx == 0 || dy == 0) Put(hx + dx, hy + dy, "red", 2);
            return m;
        }

        /// <summary>The two kiosks inside the gate, log posts under a shake roof: the carved map at the reader's left, the
        /// directory at the right, the way between them open to the fountain.</summary>
        void BuildKiosks()
        {
            int y = siteY0, v = site.MapV;
            var post = B("realworldassets:log-placed-douglasfir-ud"); var board = B("realworldassets:zoopaint-brown");
            var eave = B("realworldassets:plankslab-redcedar-down-free"); var ridge = B("realworldassets:planks-redcedar-ud"); var foot = B("game:cobblestone-granite");
            foreach (int cu in new[] { site.MapU, site.DirU })
            {
                foreach (int s in new[] { -3, 3 })
                    for (int dy = 1; dy <= 5; dy++)
                    {
                        var b = dy == 1 ? foot : post;
                        if (b != null) Read.SetBlock(b.Id, P(cu + s, y + dy, v));
                    }
                for (int du = -4; du <= 4; du++)
                {
                    foreach (int dv in new[] { -1, 1 }) if (eave != null) Read.SetBlock(eave.Id, P(cu + du, y + 6, v + dv));
                    if (ridge != null) Read.SetBlock(ridge.Id, P(cu + du, y + 6, v));
                }
            }
            if (MapCarving() is { } map) Carve(map, site.MapU, y + 1, v, 0, -1, "Zoo map");
            Carve("directory", site.DirU, y + 5, v, 0, -1, "Directory");
            for (int du = -2; du <= 2; du++) for (int dy = 1; dy <= 4; dy++) if (board != null) Read.SetBlock(board.Id, P(site.DirU + du, y + dy, v));
            // the zones by their numbers on the map, two to a row (the reader faces plan south: the first at the east); then,
            // at the end, the museum's halls to the left and right if the site has any, else what else the zoo has to show
            var texts = site.Zones.Take(6).Select((z, i) => $"{i + 1}  {z.Name.ToUpperInvariant()}\n"
                + string.Join("\n", Enumerable.Range(0, site.Habs.Count).Where(k => site.HabZone[k] == i).Select(k => site.Habs[k].SignName ?? site.Habs[k].Name))).ToList();
            while (texts.Count < 6) texts.Add("");
            if (site.HallAnimals != null)
            {
                texts.Add("TO YOUR LEFT\nPlant Conservatory\nButterfly house\nBird House");
                texts.Add("TO YOUR RIGHT\nHall of Animals\nHall of Wood & Earth");
            }
            else
            {
                var also = new List<string> { "ALSO TO SEE" };
                if (site.BermR > 0) also.Add("Sierra Overlook");
                also.Add("Walk-through aviaries");
                if (site.Habs.Any(h => h.Animals.Any(a => a.entity.Contains("sealion")))) also.Add("Sea Lion Cove");
                if (site.Ponds.Any(p => p.Boardwalk.Count > 0)) also.Add("The marsh boardwalk");
                texts.Add(string.Join("\n", also));
                texts.Add("THE WAY ROUND\nThe main path runs through\nthe areas 1 to 6 in turn and\nback to the plaza. Side\ntrails lead to the enclosures.");
            }
            for (int i = 0; i < texts.Count; i++)
                if (texts[i].Length > 0) OnWall("realworldassets:zoopanel-list-wall", site.DirU + (i % 2 == 0 ? 1 : -1), y + 4 - i / 2, v - 1, "south", texts[i], ListBox);
        }

        /// <summary>The fountain's middle: a turned marble pedestal from the basin's floor, a wide bowl, a small one over it and a
        /// finial.</summary>
        void BuildFountainBowls(int u, int v)
        {
            const string marble = "game:rockpolished-whitemarble", water = "realworldassets:zoopaint-water";
            static double Bowl(int yy, int y0, int y1, double r0, double r1) => r0 + (r1 - r0) * Math.Sqrt(Math.Clamp((yy - y0) / (double)(y1 - y0), 0, 1));
            // heights in voxels from the basin's floor; the basin's water stands at 30
            string Piece(double d, int yy)
            {
                if (yy < 34) return d < (yy < 28 ? 11 : 11 - (yy - 27) * 0.8) ? marble : null;             // the foot, out of the water
                if (yy < 47) return d < 4.2 + Math.Pow(Math.Abs(yy - 41) / 6.0, 2) * 2 ? marble : null;   // the stem
                if (yy < 57)                                                                                // the wide bowl
                {
                    double r = Bowl(yy, 46, 56, 6, 22.5);
                    if (d >= r) return null;
                    if (yy < 54 || d >= r - 2 && yy >= 54) return marble;
                    if (yy == 54) return d < 3.6 ? marble : water;
                }
                if (yy < 71) return d < 2.8 + Math.Pow(Math.Abs(yy - 63) / 8.0, 2) * 1.6 ? marble : null;
                if (yy < 78)                                                                                // the small bowl
                {
                    double r = Bowl(yy, 70, 77, 3.5, 10.5);
                    if (d >= r) return null;
                    return yy < 76 || d >= r - 1.6 ? marble : yy == 76 ? water : d < 2 ? marble : null;
                }
                if (yy < 83) return d < 1.8 ? marble : null;
                return d * d + (yy - 86) * (yy - 86) < 12 ? marble : null;                                   // the finial
            }
            Lathe(u, siteY0 - 1, v, 3, 6, "Fountain", Piece);
        }

        // ------------------------------------------------------------------ the zones

        /// <summary>A zone's monument: the carved board on a stone base between log posts, the zone's own low plants before it.</summary>
        void BuildMonument(SiteMonument m)
        {
            int y = siteY0;
            var stone = B("game:cobblestone-granite"); var post = B("realworldassets:log-placed-douglasfir-ud"); var cap = B("game:cobblestoneslab-granite-down-free");
            void Set(Block b, int k, int dy) { var (u, v) = m.At(k, 0); if (b != null) Read.SetBlock(b.Id, P(u, y + dy, v)); }
            for (int k = -3; k <= 2; k++) Set(stone, k, 1);
            foreach (int k in new[] { -4, 3 }) { Set(stone, k, 1); Set(post, k, 2); Set(post, k, 3); Set(cap, k, 4); }
            Carve("zone-" + m.Z.Code, m.U, y + 2, m.V, m.DU, m.DV, m.Z.Name);
            var plants = site.Habs.Where(x => m.Z.Habitats.Contains(x.Code)).SelectMany(x => x.Plants).Select(p => p.block)
                .Where(c => c.Contains("flower") || c.Contains("fern") || c.Contains("grass")).Distinct().ToList();
            if (plants.Count == 0) return;
            var lcg = new LCGRandom(api.World.Seed + 41); var soil = B("game:soil-medium-normal");
            for (int k = -4; k <= 3; k++)
            {
                var (u, v) = m.At(k, 1);
                var pb = QB(plants[(int)(Hash01(k >> 1, m.U, m.V) * plants.Count) % plants.Count]);
                if (pb == null || Hash01(u, v, 43) < 0.25) continue;
                PlacePlant(pb, P(u, y + 1, v), soil, lcg, "zone sign");
                counts.Plants++;
            }
        }
    }
}
