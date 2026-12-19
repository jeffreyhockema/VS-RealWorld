using System;
using System.Collections.Generic;
using System.Linq;
using RealWorldAssets.Birds;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The museum's scenes (docs/zoo/MUSEUM.md): still displays in small habitat scenes, as in a natural history museum. The scenes
    /// stand in rows along the walls and back to back between the walks, each a low stone-edged stage with the species' own ground,
    /// plants, rocks or water, its name and its mod on the edge; male and female where they look different. The great hall holds the
    /// elk and the moose in one great scene at its far end and the fish and sea turtles in tanks along its walls; the Bird House every
    /// species of the bird system: the water birds on water, the waders on the shore, the woodpeckers on trunks and the perching birds
    /// on branches at eye height.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        // ------------------------------------------------------------------ what is shown

        /// <summary>A scene: a species' one or two figures and the set they stand in.</summary>
        sealed class Show
        {
            public string Name, Code, Set;
            public List<string> Codes = new();
            public ZooHabitat H;
            public double Foot, Height;
            /// <summary>The cells inside the stage's edge, along the row.</summary>
            public int W;
            public SpeciesDef Bird;
        }

        static readonly string[] ReptileWords = { "lizard", "snake", "tortoise", "turtle", "gecko", "coleonyx", "frog", "rana", "toad", "salamander", "newt", "taricha", "ensatina", "skink", "iguana", "chuckwalla", "chelonioidea" };
        static readonly HashSet<string> ReptileDomains = new() { "hieronymusreptiles", "bandedgeckos", "ensatinas", "pacificnewts", "pondfrogsiii", "chelonioidea" };

        static bool IsReptile(string code) { var l = new AssetLocation(code); return ReptileDomains.Contains(l.Domain) || ReptileWords.Any(w => l.Path.Contains(w)); }

        /// <summary>What an entity type looks like: its shape, its size and its textures.</summary>
        string Look(string code)
        {
            var c = api.World.GetEntityType(new AssetLocation(code))?.Client;
            if (c == null) return "";
            string tex = c.Textures == null ? "" : string.Join(",", c.Textures.OrderBy(t => t.Key).Select(t => t.Key + "=" + t.Value?.Base));
            return c.Shape?.Base + "|" + c.Size + "|" + tex;
        }

        /// <summary>The land animals of the zoo, a species each, with a male and a female where they look different.</summary>
        List<Show> AnimalShows(ZooCatalogue cat)
        {
            var shows = new List<Show>(); var seen = new HashSet<string>();
            void Add(ZooHabitat h, IEnumerable<string> group)
            {
                var list = group.Where(c => api.World.GetEntityType(new AssetLocation(c)) != null).ToList();
                if (list.Count == 0) { Warn($"hall of animals: unknown entity {group.First()}"); return; }
                string key = ZooPlan.SpeciesKey(list[0]);
                if (key.Contains("horse-") || key.Contains("burro-")) key = key.Split('-')[0];   // the coat colours are one species
                if (key.Contains("snowshoehare")) { if (shows.FirstOrDefault(x => x.Code.Contains("snowshoehare")) is { } hare) { hare.Codes = hare.Codes.Take(1).Append(list[0]).ToList(); return; } }   // brown and white in one scene
                if (!seen.Add(key)) return;
                bool Young(string c) => c.Contains("baby") || c.Contains("juvenile") || c.Contains("-pup");
                var adult = list.Where(c => !Young(c)).DefaultIfEmpty(list[0]).ToList();
                string male = adult.FirstOrDefault(c => c.EndsWith("-male") || c.Contains("-male-")), female = adult.FirstOrDefault(c => c.Contains("female"));
                var s = new Show { H = h, Code = male ?? adult[0], Name = AnimalName(male ?? adult[0]) };
                s.Codes.Add(s.Code);
                if (male != null && female != null) { string a = Look(male), b = Look(female); if (a == "" || a != b) s.Codes.Add(female); }
                foreach (var c in s.Codes) { var (f, ht) = EntitySize(c); s.Foot = Math.Max(s.Foot, f); s.Height = Math.Max(s.Height, ht); }
                s.Set = StageSet(s.Code, h);
                // fish in a small school
                if (s.Set == "tank" && s.Codes.Count == 1) s.Codes = new List<string> { s.Code, s.Code, s.Code };
                shows.Add(s);
            }
            var habs = cat.Zones.SelectMany(z => z.Habitats).Select(cat.Habitat).Where(h => h != null).ToList();
            foreach (var h in habs) foreach (var g in h.Animals.Select(a => a.entity).GroupBy(ZooPlan.SpeciesKey)) if (!IsFowl(g.Key)) Add(h, g);
            foreach (var h in habs) foreach (var g in h.VanillaContext.GroupBy(ZooPlan.SpeciesKey)) if (!IsFowl(g.Key)) Add(h, g);
            // the water animals: turtles, frogs and fish, the fish and the sea turtles in the lobby's tanks
            foreach (var h in habs) foreach (var g in h.Aquatic.Select(a => a.entity).GroupBy(ZooPlan.SpeciesKey)) Add(h, g);
            // without the live spawn conditions (zoo.json has no climates) the region's other two vanilla animals by hand
            if (!cat.Habitats.Any(h => h.HasClim)) foreach (var c in new[] { "game:deer-moose-adult-male", "game:pig-eurasian-adult-male" }) Add(habs[0], new[] { c });
            return shows;
        }

        /// <summary>Vanilla's fowl, shown with the birds.</summary>
        static bool IsFowl(string code) => new AssetLocation(code).Path.StartsWith("chicken");

        static string StageSet(string code, ZooHabitat h)
        {
            string p = new AssetLocation(code).Path;
            if (code.Contains("chelonioidea") || p.StartsWith("fish-")) return "tank";
            if (new[] { "pinniped", "seaotter", "crab" }.Any(code.Contains)) return "shore";
            if (new[] { "rana", "frog", "newt", "taricha" }.Any(p.Contains)) return "stream";
            if (new[] { "ensatina", "salamander", "snail", "isopod", "fieldmus", "chipmunk" }.Any(p.Contains)) return "den";
            if (p.Contains("gecko") || p.Contains("coleonyx")) return "desert";
            foreach (var (word, set) in PenSets) if (p.Contains(word)) return set;
            return h.Zone == "deserts" ? "desert" : "den";
        }

        /// <summary>The room an animal is shown in.</summary>
        static string RoomOf(Show s) =>
            s.Set == "tank" ? "lobby" : IsReptile(s.Code) ? "reptiles" : s.Foot >= 0.95 || s.Height >= 1.05 ? "large" : s.Foot >= 0.55 || s.Height >= 0.7 ? "medium" : "small";

        // ------------------------------------------------------------------ the rooms

        const int StageEdge = 1;

        static int StageWidth(string room, Show s)
        {
            int per = Math.Clamp((int)Math.Ceiling(s.Foot * (room == "large" ? 1.9 : 2.2) + 0.6), 1, 5), n = s.Codes.Count;
            return Math.Max(room switch { "large" => 5, "medium" or "lobby" => 4, _ => 2 }, n * per);
        }

        /// <summary>Shares the species out over the rooms' rows and queues a step a scene.</summary>
        void QueueScenes(ZooCatalogue cat)
        {
            var shows = AnimalShows(cat);
            foreach (var s in shows) s.W = StageWidth(RoomOf(s), s);
            api.Logger.Notification("[museum] scenes: {0}", string.Join("; ", shows.GroupBy(RoomOf).Select(g => $"{g.Count()} {g.Key}: "
                + string.Join(", ", g.Select(s => $"{s.Name} {s.Foot:0.0}x{s.Height:0.0}{(s.Codes.Count > 1 ? " m+f" : "")}")))));
            List<StageRow> Rows(string room, string kind) => Mus.Rows.Where(r => r.Room == room && r.Kind == kind).Select(r => r.Row).ToList();
            // the great scene: the elk and the moose, else the two tallest
            var star = new[] { "elk", "moose" }.Select(w => shows.FirstOrDefault(s => RoomOf(s) == "large" && s.Name.Equals(w, StringComparison.OrdinalIgnoreCase))).Where(s => s != null).ToList();
            if (star.Count < 2) star = shows.Where(s => RoomOf(s) == "large").OrderByDescending(s => s.Height).Take(2).ToList();
            if (star.Count > 0 && Rows("hall", "star").FirstOrDefault() is { } sr)
            { var (u0, v0) = sr.At(0, 0); var (u1, v1) = sr.At(sr.Len - 1, sr.Depth); QueuePlan("great scene", u0, v0, u1, v1, () => BuildGreatScene(sr, star)); }
            FillRows(Rows("hall", "tank"), shows.Where(s => RoomOf(s) == "lobby").ToList(), "hall", "lobby");
            foreach (var room in new[] { "large", "medium", "small", "reptiles" })
                FillRows(Rows(room, "stage"), shows.Where(s => !star.Contains(s) && RoomOf(s) == room).ToList(), room, room);
            FillRows(Rows("birds", "stage"), BirdShows(cat), "birds", "birds");
        }

        /// <summary>The wall two rows stand back to back against: boards between log posts, a log along the top.</summary>
        void BackWall(int u0, int v0, int du, int dv, int len, int height)
        {
            var post = B("realworldassets:log-placed-douglasfir-ud"); var plank = B("realworldassets:planks-aspen-ud"); var cap = TB("realworldassets:log-placed-douglasfir-" + (du != 0 ? "we" : "ns"));
            for (int a = 0; a < len; a++)
                for (int dy = 1; dy <= height; dy++)
                {
                    var p = P(u0 + du * a, siteY0 + dy, v0 + dv * a);
                    if (Read.GetBlock(p).Id != 0) continue;   // a post of the roof
                    var b = dy == height ? cap : a % 6 == 0 || a == len - 1 ? post : plank;
                    if (b != null) Read.SetBlock(b.Id, p);
                }
        }

        /// <summary>Puts the scenes in the rows, evenly; a row's spare cells go to its scenes.</summary>
        void FillRows(IReadOnlyList<StageRow> rows, List<Show> shows, string place, string room)
        {
            int total = shows.Sum(s => s.W + 1), cells = rows.Sum(r => r.Len - 1), i = 0;
            // too many for the rows (a tenth of them goes to odd ends): the widest scenes closer
            for (bool any = true; total > cells * 0.92 && any;)
            {
                any = false;
                foreach (var s in shows.OrderByDescending(s => s.W)) if (total > cells * 0.92 && s.W > 2) { s.W--; total--; any = true; }
            }
            // how many go to each row, in their order
            List<int> Share()
            {
                var l = new List<int>(); int k = 0; double left = shows.Sum(s => s.W + 1), cellsLeft = cells;
                foreach (var r in rows)
                {
                    double share = l.Count == rows.Count - 1 ? r.Len - 1 : left * (r.Len - 1) / cellsLeft;
                    int used = 0, k0 = k;
                    while (k < shows.Count && used + shows[k].W + 1 <= r.Len - 1 && (used == 0 || used + (shows[k].W + 1) * 0.5 <= share)) used += shows[k++].W + 1;
                    left -= used; cellsLeft -= r.Len - 1;
                    l.Add(k - k0);
                }
                return l;
            }
            var per = Share();
            while (per.Sum() < shows.Count && shows.OrderByDescending(s => s.W).First() is { W: > 2 } widest) { widest.W--; per = Share(); }
            for (int ri = 0; ri < rows.Count && i < shows.Count; ri++)
            {
                var r = rows[ri];
                var mine = shows.GetRange(i, per[ri]); int used = mine.Sum(s => s.W + 1);
                i += mine.Count;
                // the spare cells: to the scenes, each at most half as wide again
                var wide = mine.ToDictionary(s => s, s => s.W);
                int spare = r.Len - 1 - used;
                for (bool any = true; spare > 0 && any;)
                {
                    any = false;
                    foreach (var s in mine) if (spare > 0 && wide[s] < s.W * 1.5 + 1) { wide[s]++; spare--; any = true; }
                }
                int a = spare / 2;
                foreach (var s in mine)
                {
                    int at = a, w = wide[s]; var show = s;
                    var (u0, v0) = r.At(at, -1); var (u1, v1) = r.At(at + w + 1, r.Depth + (r.Island ? 2 : 0));
                    QueuePlan("scenes", u0, v0, u1, v1, () => BuildStage(r, at, w, show, place, room));
                    a += w + 1;
                }
            }
            if (i < shows.Count) Warn($"museum ({place}): no room for {string.Join(", ", shows.Skip(i).Select(s => s.Name))}");
        }

        // ------------------------------------------------------------------ a scene

        /// <summary>The cells of one scene in its row: a across from its first inside cell, e back from the edge (1 the front), dy over
        /// the floor (1 the stage's own ground).</summary>
        sealed class Stage
        {
            public StageRow Row; public int A0, W, Depth; public bool Desert; public ZooBuilder B;
            public (int u, int v) Cell(int a, int e) => Row.At(A0 + 1 + a, e);
            public BlockPos Pos(int a, int e, int dy) { var (u, v) = Cell(a, e); return B.P(u, B.siteY0 + dy, v); }
            public void Set(Block b, int a, int e, int dy) { if (b != null && a >= 0 && a < W && e >= 1 && e <= Depth) B.Read.SetBlock(b.Id, Pos(a, e, dy)); }
            public double R(int a, int e, int s) { var (u, v) = Cell(a, e); return Hash01(u, v, s); }
            /// <summary>A world point: a and e may lie between cells (their middles are whole numbers).</summary>
            public Vec3d At(double a, double e, double dy)
            {
                var (u0, v0) = Row.At(A0 + 1, 0); var (x, z) = B.frame.W(u0, v0);
                var (ax, az) = B.frame.Dir(Row.Along.du, Row.Along.dv); var (bx, bz) = B.frame.Dir(Row.Back.du, Row.Back.dv);
                return new Vec3d(x + 0.5 + ax * a + bx * e, B.siteY0 + dy, z + 0.5 + az * a + bz * e);
            }
            /// <summary>The yaw of a figure that looks at the visitor, turned along the row by an angle (radians).</summary>
            public float Yaw(double turn)
            {
                var (bx, bz) = B.frame.Dir(Row.Back.du, Row.Back.dv); var (ax, az) = B.frame.Dir(Row.Along.du, Row.Along.dv);
                double c = Math.Cos(turn), s = Math.Sin(turn);
                return (float)Math.Atan2(-bx * c + ax * s, -bz * c + az * s);
            }
        }

        void BuildStage(StageRow row, int a0, int w, Show s, string place, string room)
        {
            var g = new Stage { Row = row, A0 = a0, W = w, Depth = row.Depth, B = this, Desert = s.Set == "desert" || s.H.Zone == "deserts" };
            int y = siteY0;
            var edge = B("game:rockpolished-granite") ?? B("game:cobblestone-granite");
            int last = row.Island ? row.Depth + 1 : row.Depth;
            for (int a = -1; a <= w; a++)
                for (int e = 0; e <= last; e++)
                    if (a < 0 || a == w || e == 0 || row.Island && e == last) { var (u, v) = row.At(a0 + 1 + a, e); if (edge != null) Read.SetBlock(edge.Id, P(u, y + 1, v)); }
            int high = room == "lobby" ? 4 : 3;   // the panes' top
            if (s.Set == "tank") FillTank(g, s, high); else DressStage(g, s, room);
            // the reptiles', the amphibians' and the water animals' scenes stand behind glass
            if (room is "reptiles" or "lobby" && QB("game:glass-plain") is { } glass)
                for (int a = -1; a <= w; a++)
                    for (int e = 0; e <= row.Depth; e++)
                        if (a < 0 || a == w || e == 0) { var (u, v) = row.At(a0 + 1 + a, e); for (int dy = 2; dy <= high; dy++) Read.SetBlock(glass.Id, P(u, y + dy, v)); }
            if (s.Bird != null) PutBirds(g, s); else PutFigures(g, s);
            // the name and the mod on the edge, at both sides of an island
            string text = WithSource(s.Name, s.Code);
            var (lu, lv) = row.At(a0 + 1 + (w - 1) / 2, -1);
            OnWall("realworldassets:zoolabel-wall", lu, y + 1, lv, PlanSide(row.Back.du, row.Back.dv), text, PlaqueBox);
            GuideNote(place == "birds" ? "birds" : "animals", s.Name, RoomPlace(place), lu, lv);
            if (!row.Island) return;
            (lu, lv) = row.At(a0 + 1 + (w - 1) / 2, last + 1);
            OnWall("realworldassets:zoolabel-wall", lu, y + 1, lv, PlanSide(-row.Back.du, -row.Back.dv), text, PlaqueBox);
        }

        readonly LCGRandom stageRnd = new(4711);

        /// <summary>The scene's ground, its back (a bank of leaves, rocks or reeds) and what lies in it; the front stays open.</summary>
        void DressStage(Stage g, Show s, string room)
        {
            int w = g.W, d = g.Depth; bool back = !g.Row.Island;
            var granite = QB(g.Desert ? "game:rock-sandstone" : "game:rock-granite"); var mossy = QB(g.Desert ? "game:rock-sandstone" : "game:mossycobblestone-granite") ?? granite;
            var loose = QB(g.Desert ? "game:looseboulders-sandstone-free" : "game:looseboulders-granite-free");
            var soil = QB("game:soil-medium-normal"); var sand = QB("game:sand-granite"); var gravel = QB("game:gravel-granite"); var forest = QB("game:forestfloor-5") ?? soil;
            var fresh = QB("game:water-still-7"); var salt = QB("game:saltwater-still-7") ?? fresh; var reed = QB("game:tallplant-coopersreed-land-normal-free");
            string wood = s.H.Trees.Select(t => t.species).FirstOrDefault(x => !x.Contains("palm") && QB("realworldassets:log-placed-" + x + "-ns") != null && QB("realworldassets:leaves-placed-" + x) != null) ?? "douglasfir";
            var leaves = QB("realworldassets:leaves-placed-" + wood) ?? granite;
            var logA = QB(Turn("realworldassets:log-placed-" + wood + "-" + (g.Row.Along.du != 0 ? "we" : "ns"))); var logY = QB("realworldassets:log-placed-" + wood + "-ud");
            var low = LowPlants(s.H);
            int tall = room switch { "large" => 4, "medium" => 3, _ => 2 };
            bool sea = s.Set is "shore" or "beach", river = s.Set is "stream" or "marsh", wet = sea || river, swim = s.Set == "water", stony = s.Set is "rock" or "desert" || sea;

            // ---- the ground; behind the front half water in a wet scene, everywhere in a swimmer's
            int bank = Math.Max(1, (int)Math.Ceiling(d * 0.5));
            for (int a = 0; a < w; a++)
                for (int e = 1; e <= d; e++)
                {
                    double n = g.R(a, e, 201);
                    if (!(back && e == d) && (swim || wet && d > 2 && e > bank))
                    {
                        g.Set(sea ? sand : gravel, a, e, 0);
                        var p = g.Pos(a, e, 1); Read.SetBlock(0, p);
                        var wb = sea || s.H.WaterKind == "salt" ? salt : fresh;
                        if (wb != null) Read.SetBlock(wb.Id, p);
                        continue;
                    }
                    g.Set((sea || s.Set == "desert" ? sand : s.Set == "rock" ? (n < 0.45 ? granite : gravel) : river || swim ? (n < 0.5 ? gravel : soil) : s.Set == "den" ? forest : soil) ?? soil, a, e, 1);
                }

            // ---- the back: a bank of leaves with trunks in it, rocks, or reeds before leaves
            if (back)
                for (int a = 0; a < w; a++)
                {
                    var (u, v) = g.Cell(a, d);
                    bool side = a == 0 || a == w - 1, trunk = s.Set == "den" && a % 5 == 2;
                    // rocks rise to one summit, off the middle, with broken shoulders; leaves stand in a loose hedge
                    double peak = Math.Abs(a - w * (0.25 + 0.5 * g.R(0, d, 211))) / Math.Max(2.0, w * 0.5);
                    int up = stony ? (int)Math.Round((g.Desert ? tall - 1 : tall) * (1.05 - peak) + (ZooSite.Noise.Smooth(u, v, 1.7, 202) - 0.5) * 1.6)
                        : (int)Math.Round((tall - 1) * (0.35 + ZooSite.Noise.Smooth(u, v, 2.6, 202) * 0.8)) + (side ? 1 : 0);
                    up = trunk ? tall + 1 : Math.Clamp(up, stony ? 0 : 1, g.Desert ? Math.Max(1, tall - 1) : tall);
                    for (int dy = 2; dy <= 1 + up; dy++) g.Set(trunk ? logY : stony ? (ZooSite.Noise.Smooth(u + v, dy * 2, 2.4, 203) < 0.4 ? mossy : granite) : leaves, a, d, dy);
                    if (stony && up < tall && g.R(a, d, 212) < 0.4) g.Set(loose, a, d, 2 + up);
                }

            // ---- before the back: a lying log, boulders, reeds in the water's corner, and the habitat's plants
            if (d > 2)
            {
                int e = back ? d - 1 : 1;
                for (int a = 0; a < w; a++)
                {
                    bool corner = a == 0 || a == w - 1;
                    if (wet || swim)
                    {
                        if (back && (river || swim) && g.R(a, e, 204) < (corner ? 0.8 : 0.25)) { Read.SetBlock(0, g.Pos(a, e, 1)); g.Set(soil, a, e, 1); g.Set(reed, a, e, 2); }
                        else if (back && sea && corner) { g.Set(granite, a, e, 1); g.Set(loose, a, e, 2); }
                        continue;
                    }
                    if (!corner && !back) continue;
                    if (s.Set == "den" && back && w >= 5 && a is >= 1 and <= 3) { g.Set(logA, a, e, 2); continue; }
                    if (s.Set == "rock" && corner) { g.Set(granite, a, e, 2); if (tall > 3) g.Set(granite, a, e, 3); continue; }
                    if (g.R(a, e, 205) < (stony ? 0.35 : 0.7)) StagePlant(g, low, a, e, s.Set, soil);
                    else if (corner) g.Set(loose, a, e, 2);
                }
            }
            // a low plant or a stone in the front corners of a wide scene
            if (w >= 5 && !swim)
                foreach (int a in new[] { 0, w - 1 })
                    if (g.R(a, 1, 206) < 0.6) { if (g.R(a, 1, 207) < 0.5) StagePlant(g, low, a, 1, s.Set, soil); else if (Read.GetBlock(g.Pos(a, 1, 2)).Id == 0) g.Set(loose, a, 1, 2); }
        }

        /// <summary>An aquarium: water behind the glass over a sand floor, stones and weed at its back.</summary>
        void FillTank(Stage g, Show s, int high)
        {
            bool salt = s.H.WaterKind == "salt" || s.Code.Contains("chelonioidea") || s.Code.Contains("saltwater");
            var water = QB(salt ? "game:saltwater-still-7" : "game:water-still-7"); var sand = QB(salt ? "game:sand-granite" : "game:gravel-granite"); var stone = QB("game:rock-granite");
            if (water == null) return;
            for (int a = 0; a < g.W; a++)
                for (int e = 1; e <= g.Depth; e++)
                {
                    g.Set(sand, a, e, 1);
                    bool rock = e == g.Depth && g.R(a, e, 213) < 0.3;
                    for (int dy = 2; dy <= high; dy++)
                    {
                        if (rock && dy == 2) { g.Set(stone, a, e, 2); continue; }
                        var p = g.Pos(a, e, dy);
                        Read.SetBlock(0, p); Read.SetBlock(water.Id, p);
                    }
                }
        }

        void StagePlant(Stage g, List<string> low, int a, int e, string set, Block soil)
        {
            var p = g.Pos(a, e, 2);
            if (a < 0 || a >= g.W || Read.GetBlock(p).Id != 0) return;
            var pb = set is "meadow" or "burrow" or "ground" && g.R(a, e, 208) < 0.6 ? QB("game:tallgrass-medium-free") : low.Count == 0 ? null : QB(low[(int)(g.R(a, e, 209) * 0.999 * low.Count)]);
            if (pb == null) return;
            PlacePlant(pb, p, set is "desert" or "shore" ? null : soil, stageRnd, "scene");
            counts.Plants++;
        }

        void PutFigures(Stage g, Show s)
        {
            int n = s.Codes.Count;
            double e = g.Row.Island ? (g.Depth + 1) / 2.0 : g.Depth <= 2 ? 1 : s.Set is "shore" or "stream" ? Math.Max(1, g.Depth * 0.4) : g.Depth * 0.5;
            // long animals stand more side on
            double turn = s.Set == "tank" ? 1.25 : s.Foot > 0.9 ? 0.95 : 0.6;
            for (int i = 0; i < n; i++)
            {
                double a = (i + 0.5) * g.W / n - 0.5;
                var p = g.At(a, e + (n > 1 && g.Depth > 2 ? (i == 0 ? -0.35 : 0.35) : 0), s.Set == "tank" ? 3.4 - s.Height / 2 + (i % 2 == 0 ? 0.25 : -0.45) : 2.02);
                var f = SpawnEntity(s.Codes[i], p.X, p.Y, p.Z);
                if (f == null) continue;
                f.Pos.Yaw = g.Yaw(i == 0 || n > 2 ? turn : -turn);
                Freeze(f);
                counts.Animals++;
            }
        }

        /// <summary>The great scene: a granite ledge with firs on it, a pool at its foot, the moose at the water and the elk on the
        /// meadow before the trees.</summary>
        void BuildGreatScene(StageRow row, List<Show> shows)
        {
            int w = row.Len - 2, d = row.Depth, y = siteY0;
            var elk = shows[0]; var moose = shows.Count > 1 ? shows[1] : null;
            var g = new Stage { Row = row, A0 = 0, W = w, Depth = d, B = this };
            var edge = B("game:rockpolished-granite"); var granite = QB("game:rock-granite"); var mossy = QB("game:mossycobblestone-granite") ?? granite;
            var soil = QB("game:soil-medium-normal"); var gravel = QB("game:gravel-granite"); var forest = QB("game:forestfloor-5") ?? soil; var water = QB("game:water-still-7");
            var log = QB("realworldassets:log-placed-douglasfir-ud"); var leaves = QB("realworldassets:leaves-placed-douglasfir"); var reed = QB("game:tallplant-coopersreed-land-normal-free"); var loose = QB("game:looseboulders-granite-free");
            var lying = QB(Turn("realworldassets:log-placed-douglasfir-" + (row.Along.du != 0 ? "we" : "ns")));
            for (int a = -1; a <= w; a++)
                for (int e = 0; e <= d; e++)
                    if (a < 0 || a == w || e == 0) { var (u, v) = row.At(a + 1, e); if (edge != null) Read.SetBlock(edge.Id, P(u, y + 1, v)); }
            bool Pool(int a, int e) => water != null && a >= 0 && a < w && e > 1 && Math.Pow((a - (w - 4.5)) / 4.2, 2) + Math.Pow((e - 3.2) / 2.1, 2) < 1;
            int Rise(int a, int e)
            {
                // the ledge: highest at the back, a saddle in the middle
                double h = (e - 4.6) * 1.35 + (ZooSite.Noise.Smooth(a, e, 3, 301) - 0.5) * 2.2 - (Math.Abs(a - w / 2.0) < 2.2 ? 1.2 : 0);
                return e < 5 ? 0 : Math.Clamp((int)Math.Round(h), 0, 5);
            }
            for (int a = 0; a < w; a++)
                for (int e = 1; e <= d; e++)
                {
                    if (Pool(a, e)) { g.Set(gravel, a, e, 0); var p = g.Pos(a, e, 1); Read.SetBlock(0, p); Read.SetBlock(water.Id, p); continue; }
                    int h = Rise(a, e);
                    for (int dy = 1; dy <= h; dy++) g.Set(g.R(a * 7 + e, dy, 302) < 0.3 ? mossy : granite, a, e, dy);
                    bool bank = Pool(a + 1, e) || Pool(a - 1, e) || Pool(a, e + 1) || Pool(a, e - 1);
                    g.Set(h > 0 && g.R(a, e, 303) < 0.35 ? granite : bank ? gravel : h > 0 || g.R(a, e, 304) < 0.3 ? forest : soil, a, e, 1 + h);
                }
            // the firs: a whorl of branches every other layer, wider toward the foot
            foreach (var (a, e, tall) in new[] { (1, 7, 12), (4, 8, 10), (w - 5, 8, 11), (w - 2, 7, 13) })
            {
                int h = Rise(a, e);
                for (int dy = h + 2; dy <= tall; dy++)
                {
                    int left = tall - dy, r = left == 0 || dy <= h + 3 ? 0 : left <= 2 ? 1 : left % 2 == 0 ? 2 : 1;
                    for (int da = -r; da <= r; da++)
                        for (int de = -r; de <= r; de++)
                            if ((da != 0 || de != 0) && Math.Abs(da) + Math.Abs(de) <= r && a + da >= 0 && a + da < w && e + de >= 1 && e + de <= d && Read.GetBlock(g.Pos(a + da, e + de, dy)).Id == 0) g.Set(leaves, a + da, e + de, dy);
                    g.Set(left <= 1 ? leaves : log, a, e, dy);
                }
            }
            for (int a = 5; a <= 7; a++) if (Rise(a, 5) == 0 && !Pool(a, 5)) g.Set(lying, a, 5, 2);
            foreach (var (a, e) in new[] { (w - 1, 5), (w - 2, 5), (w - 8, 5) }) if (!Pool(a, e) && Rise(a, e) == 0) g.Set(reed, a, e, 2);
            if (!Pool(w - 9, 2)) g.Set(loose, w - 9, 2, 2);
            var low = LowPlants(elk.H);
            for (int a = 0; a < w; a++)
                for (int e = 1; e <= d; e++)
                {
                    int h = Rise(a, e);
                    if (Pool(a, e) || e is > 1 and < 5 && a is > 0 and < 6 || g.R(a, e, 305) > (e < 5 ? 0.45 : 0.6)) continue;
                    var p = g.Pos(a, e, 2 + h);
                    if (Read.GetBlock(p).Id != 0 || Read.GetBlock(p.DownCopy()).BlockMaterial != EnumBlockMaterial.Soil) continue;
                    var pb = e < 5 && g.R(a, e, 306) < 0.6 || low.Count == 0 ? QB("game:tallgrass-medium-free") : QB(low[(int)(g.R(a, e, 307) * 0.999 * low.Count)]);
                    if (pb != null) { PlacePlant(pb, p, soil, stageRnd, "great scene"); counts.Plants++; }
                }
            void Stand(Show s, int i, double a, double e, double dy, double turn)
            {
                if (s == null || i >= s.Codes.Count) return;
                var p = g.At(a, e, dy); var f = SpawnEntity(s.Codes[i], p.X, p.Y, p.Z);
                if (f == null) return;
                f.Pos.Yaw = g.Yaw(turn); Freeze(f); counts.Animals++;
            }
            // two lanterns on the edge, for the night
            if (QB("game:lantern-large-up") is { } lamp) foreach (int a in new[] { -1, w }) { var (u, v) = row.At(a + 1, 0); Read.SetBlock(lamp.Id, P(u, y + 2, v)); }
            Stand(elk, 0, 1.8, 2.6, 2.02, 0.7); Stand(elk, 1, 4.6, 3.9, 2.02, -0.9);
            Stand(moose, 0, w - 5.4, 3.4, 1.3, 0.8); Stand(moose, 1, w - 1.8, 1.5, 2.02, 0.5);
            foreach (var (s, a) in new[] { (elk, 4), (moose, w - 2) })
            {
                if (s == null) continue;
                var (lu, lv) = row.At(a, -1);
                OnWall("realworldassets:zoolabel-wall", lu, y + 1, lv, PlanSide(row.Back.du, row.Back.dv), WithSource(s.Name, s.Code), PlaqueBox);
                GuideNote("animals", s.Name, RoomPlace("hall"), lu, lv);
            }
        }

        // ------------------------------------------------------------------ the Bird House

        /// <summary>The order of the house: on the water, in the marsh, on the shore, on the ground, birds of prey, on trunks, on
        /// branches.</summary>
        static readonly string[] BirdSets = { "water", "marsh", "beach", "ground", "snag", "trunk", "branch" };

        List<Show> BirdShows(ZooCatalogue cat)
        {
            var shows = new List<Show>();
            if (BirdsMod.Species == null || BirdsMod.Population == null) { Warn("the bird system is off; the Bird House stands empty"); return shows; }
            var habs = cat.Zones.SelectMany(z => z.Habitats).Select(cat.Habitat).Where(h => h != null).ToList();
            var home = new Dictionary<string, ZooHabitat>();
            foreach (var h in habs) foreach (var b in h.Birds) if (BirdsMod.Species.ForEntityCode(new AssetLocation(b.entity)) is { } sp) home.TryAdd(sp.Id, h);
            foreach (var sp in BirdsMod.Species.All)
            {
                var forms = sp.Forms.Select(f => f.Code).Where(f => api.World.GetEntityType(new AssetLocation(BirdsMod.Domain, sp.Id + "-" + f)) != null).ToList();
                if (forms.Count == 0) continue;
                // every dress of the grown birds: male and female, breeding and winter
                var pick = forms.Where(f => !f.Contains("juv") && !f.Contains("imm")).Take(3).ToList();
                if (pick.Count == 0) pick.Add(forms[0]);
                var kinds = sp.Perch.Kinds.Select(Terrain.ParseKind).ToList();
                bool ground = kinds.All(k => k is PerchKind.Ground or PerchKind.Shallows or PerchKind.Rock or PerchKind.Water);
                string set = sp.Rig switch
                {
                    "duck" or "cormorant" => "water",
                    "heron" => "marsh",
                    "shorebird" or "gull" or "pelican" => "beach",
                    "quail" or "roadrunner" => "ground",
                    "raptor" or "owl" or "vulture" or "kestrel" => "snag",
                    "woodpecker" => "trunk",
                    _ => ground ? "ground" : "branch",
                };
                var s = new Show { Bird = sp, Code = BirdsMod.Domain + ":" + sp.Id + "-" + pick[0], H = home.GetValueOrDefault(sp.Id) ?? habs[0], Set = set };
                s.Codes = pick.Select(f => BirdsMod.Domain + ":" + sp.Id + "-" + f).ToList();
                s.Name = AnimalName(s.Code);
                int per = sp.LengthM > 1.0 ? 3 : sp.LengthM > 0.35 ? 2 : 1;
                s.W = Math.Max(2, per * pick.Count + (per == 1 && pick.Count > 1 ? 1 : 0));
                shows.Add(s);
            }
            // the birds that are not of our bird system (the mods' swan and waxwing, vanilla's fowl), one scene a kind
            static string Kind(string c) { string k = ZooPlan.SpeciesKey(c); return k.Contains("chicken") ? "game:chicken" : k.Replace("_f", "").Replace("_m", ""); }
            foreach (var g in habs.SelectMany(h => h.AviaryGuests.Select(a => a.entity).Concat(h.VanillaContext.Where(IsFowl)).Concat(h.Animals.Select(a => a.entity).Where(IsFowl)).Select(c => (c, h)))
                .Where(x => api.World.GetEntityType(new AssetLocation(x.c)) != null).GroupBy(x => Kind(x.c)))
                shows.Add(new Show { H = g.First().h, Code = g.First().c, Codes = g.Select(x => x.c).Distinct().Take(2).ToList(), Name = AnimalName(g.First().c), W = 3, Foot = 0.5, Set = g.Key.Contains("swan") ? "marsh" : "ground" });
            return shows.OrderBy(s => Array.IndexOf(BirdSets, s.Set)).ThenBy(s => s.Bird == null).ThenByDescending(s => s.Bird?.LengthM ?? 0).ToList();
        }

        /// <summary>The birds of a scene, held still: swimming, standing, on a snag, clinging to a trunk or on a branch at eye height.</summary>
        void PutBirds(Stage g, Show s)
        {
            int n = s.Codes.Count;
            string wood = QB("realworldassets:log-placed-douglasfir-ud") != null ? "realworldassets:log-placed-douglasfir-ud" : "game:log-placed-oak-ud";
            var trunk = B(wood);
            double[] cage = StageCage(g);
            if (s.Set == "branch") Branch(g, 1, wood);
            for (int i = 0; i < n; i++)
            {
                double a = (i + 0.5) * g.W / n - 0.5;
                int ca = (int)Math.Round(a);
                string anim = "idle"; Vec3d p; float yaw = g.Yaw(i == 0 ? 0.75 : i == n - 1 ? -0.75 : 0.2); var kind = PerchKind.Ground;
                switch (s.Set)
                {
                    case "water": p = g.At(a, 1.4, 1.88); anim = "swim"; kind = PerchKind.Water; break;
                    case "snag": g.Set(trunk, ca, 1, 2); p = g.At(ca, 1, 3); kind = PerchKind.Snag; break;
                    case "trunk":
                        for (int dy = 2; dy <= 5; dy++) g.Set(trunk, ca, 2, dy);
                        p = g.At(ca, 2 - 0.65, 2.9); anim = "cling"; kind = PerchKind.Trunk; yaw = g.Yaw(Math.PI); break;
                    case "branch": p = g.At(a, 1, 2.625); kind = PerchKind.Branch; break;
                    default: p = g.At(a, 1, 2); break;
                }
                var perch = new Perch { Kind = kind, Pos = p, FaceYaw = yaw, Height = p.Y - siteY0 };
                var bird = SpawnCaptive(new AssetLocation(s.Codes[i]), perch, cage);
                if (bird == null) { Warn($"{s.Codes[i]} could not be shown"); continue; }
                bird.Brain?.Pose(p, yaw, anim, 1, 0, 0);
                Recorded(cage, siteY0, s.Codes[i], perch, bird, anim);
                counts.Birds++;
            }
        }

        /// <summary>The columns of a whole row: its birds are put back together when they load.</summary>
        double[] StageCage(Stage g)
        {
            var (x0, z0) = frame.W(g.Row.U, g.Row.V); var c1 = g.Row.At(g.Row.Len - 1, g.Depth); var (x1, z1) = frame.W(c1.u, c1.v);
            return new[] { Math.Min(x0, x1) + 0.0, Math.Min(z0, z1) + 0.0, Math.Max(x0, x1) + 1.0, Math.Max(z0, z1) + 1.0 };
        }

        /// <summary>A branch across the scene at eye height, as thick as an arm, with a stem down to the ground and twigs: chiselled
        /// from the tree's wood.</summary>
        void Branch(Stage g, int e, string wood)
        {
            var (rx, rz) = frame.Dir(g.Row.Along.du, g.Row.Along.dv);
            int stem = g.R(0, 1, 211) < 0.5 ? 0 : g.W - 1;
            for (int a = 0; a < g.W; a++)
            {
                int cell = a; bool twig = g.R(a, 2, 212) < 0.5;
                Chisel(g.Pos(a, e, 2), "Branch", (x, yy, z) =>
                {
                    int along = rx != 0 ? (rx > 0 ? x : 15 - x) : (rz > 0 ? z : 15 - z), cross = rx != 0 ? z : x;
                    bool bough = cross is >= 7 and <= 9 && yy is >= 7 and <= 9;
                    if (cell == stem)
                    {
                        int at = stem == 0 ? 4 : 11;
                        if (Math.Abs(along - at) <= 2 && cross is >= 6 and <= 10) return wood;   // the stem, up past the bough
                        return bough && (stem == 0 ? along >= at : along <= at) ? wood : null;
                    }
                    if (cell == g.W - 1 - stem && (stem == 0 ? along > 12 : along < 3)) return null;
                    if (twig && cross == 8 && yy is >= 4 and < 7 && along == 15 - yy) return wood;
                    return bough ? wood : null;
                });
            }
        }
    }
}
