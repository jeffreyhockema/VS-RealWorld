using System;
using System.Collections.Generic;
using System.Linq;

namespace RealWorldAssets.Zoo
{
    /// <summary>A row of displays: its first cell at the edge, the step along it, the step from its edge to its back, its length, the
    /// cells behind the edge; an island has an edge on both sides and no back.</summary>
    public sealed record StageRow(int U, int V, (int du, int dv) Along, (int du, int dv) Back, int Len, int Depth, bool Island = false)
    {
        public (int u, int v) At(int a, int e) => (U + Along.du * a + Back.du * e, V + Along.dv * a + Back.dv * e);
        /// <summary>The cells it stands on.</summary>
        public IEnumerable<(int u, int v)> Cells()
        {
            for (int a = 0; a < Len; a++) for (int e = 0; e <= Depth + (Island ? 1 : 0); e++) yield return At(a, e);
        }
        /// <summary>The cells a reader of its labels stands on.</summary>
        public IEnumerable<(int u, int v)> Aisle()
        {
            for (int a = 0; a < Len; a++) { yield return At(a, -1); if (Island) yield return At(a, Depth + 2); }
        }
    }

    /// <summary>A room of the museum: its walls (shared with its neighbours), the height of its plates, and its roofs.</summary>
    public sealed class MuseumRoom
    {
        public int Number;
        public string Code, Name, Note, Board;
        public SiteRect R;
        public int WallH;
        public bool Glass;
        public string Floor;
        /// <summary>The lines its displays stand back to back on, under the valleys between its roofs or their ridges.</summary>
        public readonly List<MuseumRoof> Roofs = new();
        public bool Inner(int u, int v) => u > R.U0 && u < R.U1 && v > R.V0 && v < R.V1;
    }

    /// <summary>A gable roof of half pitch over a rectangle (its walls' or valleys' lines included), a cell of eaves outside it.
    /// Gate: a cross gable over the front half, its middle and half width.</summary>
    public sealed class MuseumRoof
    {
        public SiteRect R;
        public bool AlongU, Glass;
        public int Base;
        public (int mid, int half)? Gable;
        /// <summary>How far the roof runs out over the portico (cells north of the front wall).</summary>
        public int Porch;

        /// <summary>The roof's height over a cell in half blocks above the plates: odd a whole block, even a slab.</summary>
        public int Half(int u, int v)
        {
            int k = AlongU ? Math.Min(v - (R.V0 - 1), R.V1 + 1 - v) : Math.Min(u - (R.U0 - 1), R.U1 + 1 - u);
            if (Gable is { } g && v <= R.CV) k = Math.Max(k, Math.Min(g.half + 1 - Math.Abs(u - g.mid), g.half + 1));
            return k;
        }
        public int Level(int u, int v) => Base + 1 + Half(u, v) / 2;
        public bool Over(int u, int v, int eave) => u >= R.U0 - eave && u <= R.U1 + eave && v >= R.V0 - Math.Max(eave, eave > 0 ? Porch : 0) && v <= R.V1 + eave;
    }

    /// <summary>A doorway: its open cells in a wall, its height, the rooms on its low and its high side (null: outdoors).</summary>
    public sealed class MuseumDoor
    {
        public SiteRect R;
        public int H;
        public string Low, High;
        /// <summary>In a wall that runs along u (the way through it is along v).</summary>
        public bool AlongU => R.D == 1;
        public bool Has(int u, int v) => R.Has(u, v);
        /// <summary>Its jambs.</summary>
        public bool Jamb(int u, int v) => AlongU ? v == R.V0 && (u == R.U0 - 1 || u == R.U1 + 1) : u == R.U0 && (v == R.V0 - 1 || v == R.V1 + 1);
    }

    /// <summary>A row with what stands in it: "stage" (scenes), "tank", "star", "bed" (plants), "wood", "stone" or "tree" (a planter in the hall).</summary>
    public sealed record MuseumRow(string Room, string Kind, StageRow Row);

    /// <summary>The museum's building (docs/zoo/MUSEUM.md).</summary>
    public sealed class MuseumPlan
    {
        public readonly List<MuseumRoom> Rooms = new();
        public readonly List<MuseumDoor> Doors = new();
        public readonly List<MuseumRow> Rows = new();
        /// <summary>The walls pairs of rows stand back to back against (cells, with the height).</summary>
        public readonly List<(string room, int u, int v, int du, int dv, int len)> Backs = new();
        /// <summary>The glass lantern over the conservatory's middle, its walls' line.</summary>
        public SiteRect Drum;
        public const int DrumBase = 17;
        public int CU, Front;
        /// <summary>The floor plan, the directory and the mod key stand in a line across the hall, either side of the way in.</summary>
        public int BoardV;
        public int MapU, DirU, KeyU;
        public int RailU, RailV0, RailV1;
        /// <summary>The step between the tie beams along a wing, counted from each wing's middle.</summary>
        public const int Bay = 12;
        public readonly List<int> WingMid = new();

        public MuseumRoom Room(string code) => Rooms.First(r => r.Code == code);
        public bool Building(int u, int v) => Rooms.Any(r => r.R.Has(u, v));
        public bool Wall(int u, int v) => Building(u, v) && !Rooms.Any(r => r.Inner(u, v));
        public MuseumRoom At(int u, int v) => Rooms.FirstOrDefault(r => r.Inner(u, v));
        public MuseumDoor Door(int u, int v) => Doors.FirstOrDefault(d => d.Has(u, v));
        /// <summary>The boards' cells in the entrance (posts included).</summary>
        public IEnumerable<(int u, int v)> Boards()
        {
            for (int s = -1; s <= 1; s += 2) for (int k = 5; k <= 16; k++) yield return (CU + s * k, BoardV);
        }
        /// <summary>Where a visitor can walk: the floor between the displays, and the doorways.</summary>
        public bool[,] Walk(int W, int D)
        {
            var w = new bool[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) w[u, v] = At(u, v) != null || Door(u, v) != null;
            foreach (var r in Rows) foreach (var (u, v) in r.Row.Cells()) w[u, v] = false;
            foreach (var b in Backs) for (int a = 0; a < b.len; a++) w[b.u + b.du * a, b.v + b.dv * a] = false;
            foreach (var (u, v) in Boards()) w[u, v] = false;
            return w;
        }
    }

    /// <summary>
    /// The museum's site plan (docs/zoo/MUSEUM.md): one building on a lawn of its own. From the caller a paved walk leads to the
    /// great hall's portico; on either side of the hall lie two wings, one behind the other: the Plant Conservatory and the Bird
    /// House to the west, the Wood &amp; Earth hall and the animals' rooms to the east, and behind the hall the reptiles. Every
    /// doorway opens on a walk, and the doorways at the wings' far ends join them, so the museum is walked in a loop.
    /// </summary>
    public sealed partial class ZooSite
    {
        /// <summary>The museum's building; null for the zoo.</summary>
        public MuseumPlan Mus;

        /// <summary>Half the great hall's width and the length of a wing between its walls.</summary>
        public const int HallHalf = 17, WingLen = 91;

        public static ZooSite MakeMuseum(ZooCatalogue cat)
        {
            const int side = 12, frontV = 32;
            int half = HallHalf + WingLen + 1;
            var s = new ZooSite { W = 2 * (half + side) + 1, D = frontV + 94 + 1 + 10, PlazaCU = -1000, PlazaCV = -1000, PlazaRX = 1, PlazaRY = 1, BermR = 0 };
            int W = s.W, D = s.D, cu = W / 2, F = frontV;
            s.Inside = new bool[W, D]; s.Front = new bool[W, D]; s.ZoneOf = new int[W, D]; s.HabOf = new int[W, D];
            s.PathKind = new byte[W, D]; s.PathBlock = new string[W, D]; s.Stream = new bool[W, D]; s.Bridge = new bool[W, D]; s.Border = new byte[W, D]; s.BankH = new int[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) { s.Inside[u, v] = s.Front[u, v] = true; s.ZoneOf[u, v] = s.HabOf[u, v] = -1; }
            s.Forecourt = new SiteRect(-2, -2, -1, -1); s.Plaza = s.Forecourt;
            s.GateU = cu; s.GateV = F - 6; s.WallV = F;
            var m = s.Mus = new MuseumPlan { CU = cu, Front = F };

            // ---- the rooms; i counts the cells of a wing outward from the hall's wall, j the cells south from the front wall
            int U(int sd, int i) => cu + sd * (HallHalf + i);
            const string pine = "realworldassets:planks-ponderosapine-ud", pale = "realworldassets:planks-aspen-ud", stone = "game:rockpolished-granite";
            MuseumRoom Room(int n, string code, string name, string note, string board, int u0, int j0, int u1, int j1, int wallH, string floor, bool glass = false)
            {
                var r = new MuseumRoom { Number = n, Code = code, Name = name, Note = note, Board = board, R = new SiteRect(u0, F + j0, u1, F + j1), WallH = wallH, Floor = floor, Glass = glass };
                m.Rooms.Add(r);
                return r;
            }
            void Roof(MuseumRoom r, int j0, int j1, (int, int)? gable = null) =>
                r.Roofs.Add(new MuseumRoof { R = new SiteRect(r.R.U0, F + j0, r.R.U1, F + j1), AlongU = true, Base = r.WallH, Glass = r.Glass, Gable = gable });
            const int wall = 8;
            var hall = Room(1, "hall", "Great Hall", "Elk and moose, fish and sea turtles", "room-hall", cu - HallHalf, -6, cu + HallHalf, 60, 15, stone);
            hall.Roofs.Add(new MuseumRoof { R = hall.R, Base = hall.WallH, Porch = 6 });
            var plants = Room(2, "plants", "Plant Conservatory", "Every plant, and the butterflies", "room-plants", U(-1, WingLen + 1), 0, U(-1, 0), 46, wall, "game:gravel-granite", true);
            var birds = Room(3, "birds", "Bird House", "Every bird of the region", "room-birds", U(-1, WingLen + 1), 46, U(-1, 0), 94, wall, pale);
            var rept = Room(4, "reptiles", "Reptiles & Amphibians", "Snakes, lizards, turtles, frogs and salamanders", "room-reptiles", cu - HallHalf, 60, cu + HallHalf, 94, 10, pine);
            rept.Roofs.Add(new MuseumRoof { R = rept.R, Base = rept.WallH });
            const int small = 28;
            var sm = Room(5, "small", "Small Animals", "Squirrels, rabbits, mice and snails", "room-small", U(1, 0), 67, U(1, small + 1), 94, wall, pale);
            var md = Room(6, "medium", "Medium Animals", "Foxes, cats, otters, goats and raccoons", "room-medium", U(1, small + 1), 67, U(1, WingLen + 1), 94, wall, pine);
            var lg = Room(7, "large", "Large Animals", "Bears, deer, wolves, seals and horses", "room-large", U(1, 0), 46, U(1, WingLen + 1), 67, wall, pine);
            var wood = Room(8, "wood", "Wood & Earth", "Every wood, rock, sand and soil", "room-wood", U(1, 0), 0, U(1, WingLen + 1), 46, wall, "game:cobblestone-granite");
            int midW = U(-1, 46), midE = U(1, 46);
            m.WingMid.Add(midW); m.WingMid.Add(midE);
            Roof(plants, 0, 23, (midW, 12)); Roof(plants, 23, 46); Roof(wood, 0, 23, (midE, 12)); Roof(wood, 23, 46);
            Roof(birds, 46, 62); Roof(birds, 62, 78); Roof(birds, 78, 94);
            Roof(lg, 46, 67); Roof(sm, 67, 94); Roof(md, 67, 94);
            m.Drum = new SiteRect(midW - 12, F + 11, midW + 12, F + 35);

            // ---- the doorways: the ways in under the portico, the hall's four, and those that join the wings
            void DoorU(int cuD, int v, int hw, int h, string low, string high) => m.Doors.Add(new MuseumDoor { R = new SiteRect(cuD - hw, v, cuD + hw, v), H = h, Low = low, High = high });
            void DoorV(int u, int cv, int hw, int h, string low, string high) => m.Doors.Add(new MuseumDoor { R = new SiteRect(u, cv - hw, u, cv + hw), H = h, Low = low, High = high });
            DoorU(cu, hall.R.V0, 2, 5, null, "hall"); DoorU(cu - 8, hall.R.V0, 1, 4, null, "hall"); DoorU(cu + 8, hall.R.V0, 1, 4, null, "hall");
            DoorV(U(-1, 0), F + 17, 2, 5, "plants", "hall"); DoorV(U(1, 0), F + 17, 2, 5, "hall", "wood");
            DoorV(U(-1, 0), F + 56, 2, 5, "birds", "hall"); DoorV(U(1, 0), F + 56, 2, 5, "hall", "large");
            DoorU(cu - 12, F + 60, 1, 5, "hall", "reptiles"); DoorU(cu + 12, F + 60, 1, 5, "hall", "reptiles");
            const int end = WingLen - 4;   // the middle of the walk at a wing's far end
            DoorU(U(-1, end), F + 46, 2, 5, "plants", "birds"); DoorU(U(1, end), F + 46, 2, 5, "wood", "large"); DoorU(U(1, end), F + 67, 2, 5, "large", "medium");
            DoorV(U(-1, 0), F + 86, 2, 5, "birds", "reptiles"); DoorV(U(1, 0), F + 86, 2, 5, "reptiles", "small"); DoorV(U(1, small + 1), F + 86, 2, 5, "small", "medium");

            // ---- the rows. Along a wing: from cell i0 to i1, the edge at j, the back toward the north (-1) or the south
            void Row(string room, string kind, int sd, int i0, int i1, int j, int back, int depth, bool island = false)
            {
                int u0 = Math.Min(U(sd, i0), U(sd, i1));
                m.Rows.Add(new MuseumRow(room, kind, new StageRow(u0, F + j, (1, 0), (0, back), i1 - i0 + 1, depth, island)));
            }
            // a pair of rows back to back on line j, a wall between them
            void Pair(string room, string kind, int sd, int i0, int i1, int j, int depth)
            {
                Row(room, kind, sd, i0, i1, j - depth - 1, 1, depth); Row(room, kind, sd, i0, i1, j + depth + 1, -1, depth);
                m.Backs.Add((room, Math.Min(U(sd, i0), U(sd, i1)), F + j, 1, 0, i1 - i0 + 1));
            }
            const int near = 8, far = WingLen - 7, byDoor = WingLen - 9;   // a pair's ends (a walk seven wide round them), and a wall row's beside a doorway
            // the conservatory: beds two deep; Wood & Earth: the woods in three pairs, the rocks and soils along the walls
            Row("plants", "bed", -1, 1, WingLen, 3, -1, 2);
            foreach (int j in new[] { 11, 23, 35 }) Pair("plants", "bed", -1, near, far, j, 2);
            Row("plants", "bed", -1, 1, byDoor, 43, 1, 2);
            foreach (int j in new[] { 11, 23, 35 }) Pair("wood", "wood", 1, near, far, j, 1);
            Row("wood", "stone", 1, 1, WingLen, 2, -1, 1);
            m.Rows.Add(new MuseumRow("wood", "stone", new StageRow(U(1, WingLen - 1), F + 6, (0, 1), (1, 0), 34, 1)));
            Row("wood", "stone", 1, 1, byDoor, 44, 1, 1);
            // the birds, three deep
            Row("birds", "stage", -1, 1, byDoor, 50, -1, 3);
            Pair("birds", "stage", -1, near, far, 62, 3); Pair("birds", "stage", -1, near, far, 78, 3);
            Row("birds", "stage", -1, 1, WingLen, 90, 1, 3);
            // the large animals: one long gallery between two rows six deep
            Row("large", "stage", 1, 1, byDoor, 53, -1, 6); Row("large", "stage", 1, 1, byDoor, 60, 1, 6);
            // the medium ones round an island, the small round a pair
            Row("medium", "stage", 1, small + 2, byDoor, 72, -1, 4); Row("medium", "stage", 1, small + 9, far, 78, 1, 4, true); Row("medium", "stage", 1, small + 2, WingLen, 89, 1, 4);
            Row("small", "stage", 1, 1, small, 70, -1, 2); Pair("small", "stage", 1, 7, small - 6, 80, 2); Row("small", "stage", 1, 1, small, 91, 1, 2);
            // the reptiles: rows along the hall's line, a row across the far wall
            void RowV(string room, string kind, int u, int back, int j0, int j1, int depth) => m.Rows.Add(new MuseumRow(room, kind, new StageRow(cu + u, F + j0, (0, 1), (back, 0), j1 - j0 + 1, depth)));
            RowV("reptiles", "stage", -14, -1, 61, 81, 2);
            foreach (int c in new[] { -6, 6 }) { RowV("reptiles", "stage", c - 3, 1, 67, 83, 2); RowV("reptiles", "stage", c + 3, -1, 67, 83, 2); m.Backs.Add(("reptiles", cu + c, F + 67, 0, 1, 17)); }
            RowV("reptiles", "stage", 14, 1, 61, 81, 2);
            m.Rows.Add(new MuseumRow("reptiles", "stage", new StageRow(cu - 16, F + 91, (1, 0), (0, 1), 33, 2)));
            // the hall: the great scene at its far end, the tanks along its walls
            m.Rows.Add(new MuseumRow("hall", "star", new StageRow(cu - 8, F + 51, (1, 0), (0, 1), 17, 8)));
            foreach (int sd in new[] { 1, -1 })
                foreach (var (j0, j1) in new[] { (3, 11), (23, 50) }) RowV("hall", "tank", sd * 13, sd, j0, j1, 3);
            // and four planters with a tree each, either side of the long view
            foreach (int sd in new[] { 1, -1 })
                foreach (int j in new[] { 28, 40 }) m.Rows.Add(new MuseumRow("hall", "tree", new StageRow(cu + sd * 6, F + j, (0, 1), (sd, 0), 7, 1, true)));
            m.BoardV = F + 1; m.MapU = cu - 11; m.DirU = cu + 14; m.KeyU = cu + 8;

            // ---- outside: the walk from the caller to the portico, its apron, and the rail spur beside Wood & Earth
            const string brick = "game:brickcourse-four-running-brown";
            for (int v = 0; v < hall.R.V0; v++)
                for (int du = -19; du <= 19; du++)
                {
                    bool apron = v >= hall.R.V0 - 9;
                    if (!apron && Math.Abs(du) > 4) continue;
                    bool rim = apron ? Math.Abs(du) == 19 || v == hall.R.V0 - 9 && Math.Abs(du) > 4 : Math.Abs(du) == 4;
                    s.PathKind[cu + du, v] = PathDrive; s.PathBlock[cu + du, v] = rim ? stone : brick;
                }
            m.RailU = wood.R.U1 + 4; m.RailV0 = F + 8; m.RailV1 = F + 38;
            for (int v = m.RailV0 - 1; v <= m.RailV1 + 1; v++)
                for (int du = -1; du <= 1; du++) { s.PathKind[m.RailU + du, v] = PathWalk; s.PathBlock[m.RailU + du, v] = "realworld:roadsurface-ballast"; }
            s.PathDist = DistanceFrom(W, D, (u, v) => s.PathKind[u, v] != 0);
            return s;
        }
    }
}
