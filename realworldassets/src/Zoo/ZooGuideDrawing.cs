using System;
using System.Collections.Generic;
using System.Linq;
using Cairo;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The paper map's picture: the guide map's cells drawn as an inked, hand-coloured map on old paper, north up. The outlines
    /// are traced round the cells, smoothed and drawn with a slightly unsteady line; the areas are washes that pool at their
    /// edges. Pure Cairo, no game objects, so it is drawn off the main thread (and in a test program). The colours are the
    /// game's own parchment map's (ink #483018, land #AC8858, plant #808650).
    /// </summary>
    public sealed partial class GuideDrawing : IDisposable
    {
        public const string TitleFont = "Almendra", TextFont = "Lora";

        public readonly GuideMap Map;
        public readonly int W, H;
        /// <summary>The finished sheet (clear outside its torn edge), W x H pixels.</summary>
        public ImageSurface Surface { get; private set; }
        /// <summary>Pixels per block, and the pixel of the cells' top left corner.</summary>
        public double Scale { get; private set; }
        /// <summary>Pixels of one unit of the pens and letters: the GUI scale, less on a small sheet.</summary>
        public double Ui => ui;
        public double Ox { get; private set; }
        public double Oy { get; private set; }

        readonly double ui;          // pixels per dialog unit (the GUI scale)
        readonly byte[] cells;
        readonly int cw, ch;
        readonly bool plan;          // a floor plan (the museum): straight lines, rooms with walls
        readonly int[] area;         // each cell's area, the washes' ground (-1 none)
        readonly Dictionary<int, List<double[]>> outlines = new();
        readonly List<(double x0, double y0, double x1, double y1)> taken = new();
        /// <summary>The aviaries' roofs (pixels): names stand beside them.</summary>
        readonly List<(double x0, double y0, double x1, double y1)> roofs = new();
        /// <summary>Where each place's number and name stand (pixels), for the mouse.</summary>
        readonly List<(int place, double x0, double y0, double x1, double y1)> hits = new();

        static readonly double[] Ink = Rgb(0x48, 0x30, 0x18), Paper = Rgb(0xe2, 0xd4, 0xa6), Light = Rgb(0xf0, 0xe6, 0xc4),
            Red = Rgb(0x9c, 0x2f, 0x1e), White = Rgb(255, 255, 255), Deep = Rgb(0x2c, 0x50, 0x5c), Dark = Rgb(0x30, 0x20, 0x10);
        /// <summary>The areas' pigments, in the plan's order.</summary>
        static readonly double[][] Pigments =
        {
            Rgb(0x6c, 0x86, 0x4a), Rgb(0xd0, 0xa8, 0x55), Rgb(0xa3, 0xa1, 0x48), Rgb(0xc2, 0x77, 0x45), Rgb(0xa8, 0x8a, 0x62), Rgb(0x76, 0x96, 0x90),
            Rgb(0xb0, 0x6a, 0x62), Rgb(0x8a, 0x80, 0x9a), Rgb(0xc4, 0x96, 0x48), Rgb(0x8b, 0x9a, 0x78), Rgb(0x9a, 0x6a, 0x48), Rgb(0x6f, 0x8a, 0xa0),
        };

        static double[] Rgb(int r, int g, int b) => new[] { r / 255.0, g / 255.0, b / 255.0 };
        static double[] Mix(double[] a, double[] b, double t) => new[] { a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t };
        static double[] Pigment(int a) => Pigments[((a % Pigments.Length) + Pigments.Length) % Pigments.Length];

        public GuideDrawing(GuideMap map, int w, int h, double ui)
        {
            Map = map; W = w; H = h; this.ui = ui * Math.Clamp(Math.Min(w, h) / ui / 560, 0.62, 1);   // (a small sheet has finer pens and letters)
            cw = map.W; ch = map.H; cells = map.Unpack();
            plan = map.Kind == "museum";
            area = Areas();
            Fit();
            Surface = new ImageSurface(Format.Argb32, W, H);
            using var c = new Context(Surface);
            Draw(c);
        }

        public void Dispose() { Surface?.Dispose(); Surface = null; }

        // ------------------------------------------------------------------ where things are

        /// <summary>The picture's pixel of a world position.</summary>
        public (double x, double y) At(double x, double z) => (Ox + (x - Map.X1) * Scale, Oy + (z - Map.Z1) * Scale);
        (double x, double y) At(GuidePlace p) => At(p.X + 0.5, p.Z + 0.5);

        /// <summary>The place under a pixel: its number or name, else the area the pixel is in; -1 for none.</summary>
        public int PlaceAt(double px, double py)
        {
            foreach (var h in hits) if (px >= h.x0 && px <= h.x1 && py >= h.y0 && py <= h.y1) return h.place;
            return AreaPlace(px, py);
        }

        /// <summary>The place whose area a pixel is in, -1 for none.</summary>
        public int AreaPlace(double px, double py) { int a = AreaAt(px, py); return a < 0 ? -1 : Map.Places.FindIndex(p => p.Area == a); }

        int AreaAt(double px, double py)
        {
            int cx = (int)Math.Floor((px - Ox) / Scale), cy = (int)Math.Floor((py - Oy) / Scale);
            return cx < 0 || cy < 0 || cx >= cw || cy >= ch ? -1 : area[cy * cw + cx];
        }

        /// <summary>The cells scaled into the sheet, under the title and inside the frame.</summary>
        void Fit()
        {
            int x0 = cw, y0 = ch, x1 = -1, y1 = -1;
            for (int y = 0; y < ch; y++)
                for (int x = 0; x < cw; x++)
                    if (cells[y * cw + x] != GuideCell.Outside) { x0 = Math.Min(x0, x); x1 = Math.Max(x1, x); y0 = Math.Min(y0, y); y1 = Math.Max(y1, y); }
            if (x1 < 0) { x0 = y0 = 0; x1 = cw - 1; y1 = ch - 1; }
            double side = 28 * ui, top = 64 * ui, bottom = 28 * ui;
            Scale = Math.Min((W - 2 * side) / (x1 - x0 + 1), (H - top - bottom) / (y1 - y0 + 1));
            Ox = side + (W - 2 * side - (x1 - x0 + 1) * Scale) / 2 - x0 * Scale;
            Oy = top + (H - top - bottom - (y1 - y0 + 1) * Scale) / 2 - y0 * Scale;
        }

        /// <summary>The width of a sheet that its map fills, as a share of its height (turned sites stand upright).</summary>
        public static double Aspect(GuideMap map)
        {
            var cells = map.Unpack(); int x0 = map.W, y0 = map.H, x1 = -1, y1 = -1;
            for (int i = 0; i < cells.Length; i++)
                if (cells[i] != GuideCell.Outside) { int x = i % map.W, y = i / map.W; x0 = Math.Min(x0, x); x1 = Math.Max(x1, x); y0 = Math.Min(y0, y); y1 = Math.Max(y1, y); }
            return x1 < 0 ? 1 : (x1 - x0 + 1) / (double)(y1 - y0 + 1);
        }

        /// <summary>Gives the rooms of a floor plan that have none an area each: the floor round their place as far as the walls and
        /// doorways.</summary>
        public static void Rooms(GuideMap map)
        {
            if (map.Kind != "museum" || !map.Places.Exists(p => p.Type == "room" && p.Area < 0)) return;
            var cells = map.Unpack(); int next = 0;
            foreach (byte k in cells) if (k >= GuideCell.Area0) next = Math.Max(next, k - GuideCell.Area0 + 1);
            foreach (var p in map.Places) next = Math.Max(next, p.Area + 1);
            foreach (var p in map.Places)
            {
                if (p.Type != "room" || p.Area >= 0 || next > 255 - GuideCell.Area0) continue;
                var q = new Queue<(int x, int y)>(); var seen = new HashSet<(int, int)>(); int floor = 0;
                q.Enqueue((p.X - map.X1, p.Z - map.Z1));
                while (q.Count > 0)
                {
                    var (x, y) = q.Dequeue();
                    if (x < 0 || y < 0 || x >= map.W || y >= map.H || !seen.Add((x, y))) continue;
                    int i = y * map.W + x; if (cells[i] is not (GuideCell.Floor or GuideCell.Display or GuideCell.Water or GuideCell.Trees or GuideCell.Enclosure)) continue;
                    if (cells[i] == GuideCell.Floor) { cells[i] = (byte)(GuideCell.Area0 + next); floor++; }
                    q.Enqueue((x + 1, y)); q.Enqueue((x - 1, y)); q.Enqueue((x, y + 1)); q.Enqueue((x, y - 1));
                }
                if (floor > 0) p.Area = next++;
            }
            map.Packed = GuideMap.Pack(cells);
        }

        /// <summary>Each cell's area: its own, or the nearest one's for the paths, water, borders and enclosures in it (a floor
        /// plan's rooms end at their walls).</summary>
        int[] Areas()
        {
            var a = new int[cw * ch]; var q = new Queue<int>(); var far = new byte[cw * ch];
            for (int i = 0; i < a.Length; i++) { a[i] = cells[i] >= GuideCell.Area0 ? cells[i] - GuideCell.Area0 : -1; if (a[i] >= 0) q.Enqueue(i); }
            // the paving at a rail or on a lookout belongs to its area, the plaza to none
            var small = new bool[cw * ch]; var seen = new bool[cw * ch]; var piece = new List<int>();
            for (int s = 0; s < cells.Length; s++)
            {
                if (seen[s] || cells[s] != GuideCell.Paving) continue;
                piece.Clear(); piece.Add(s); seen[s] = true;
                for (int n = 0; n < piece.Count; n++)
                {
                    int x = piece[n] % cw, y = piece[n] / cw;
                    foreach (var (nx, ny) in new[] { (x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1) })
                        if (nx >= 0 && ny >= 0 && nx < cw && ny < ch && !seen[ny * cw + nx] && cells[ny * cw + nx] == GuideCell.Paving) { seen[ny * cw + nx] = true; piece.Add(ny * cw + nx); }
                }
                if (piece.Count < 250) foreach (int i in piece) small[i] = true;
            }
            bool Takes(byte k) => plan ? k is GuideCell.Display or GuideCell.Water or GuideCell.Trees or GuideCell.Enclosure
                : k is not (GuideCell.Outside or GuideCell.Wall or GuideCell.Lawn or GuideCell.Paving or GuideCell.Building or GuideCell.Floor);
            while (q.Count > 0)
            {
                int i = q.Dequeue(); if (far[i] >= 60) continue;
                int x = i % cw, y = i / cw;
                void Go(int nx, int ny)
                {
                    if (nx < 0 || ny < 0 || nx >= cw || ny >= ch) return;
                    int j = ny * cw + nx; if (a[j] >= 0 || !(Takes(cells[j]) || (!plan && small[j]))) return;
                    a[j] = a[i]; far[j] = (byte)(far[i] + 1); q.Enqueue(j);
                }
                Go(x + 1, y); Go(x - 1, y); Go(x, y + 1); Go(x, y - 1);
            }
            return a;
        }

        // ------------------------------------------------------------------ outlines

        /// <summary>The outlines round the cells that answer yes, as closed lines in pixels: smoothed for what grew or was trodden,
        /// straight for what was built.</summary>
        List<double[]> Trace(Func<int, bool> on, bool straight, int smooth = 4)
        {
            bool On(int x, int y) => x >= 0 && y >= 0 && x < cw && y < ch && on(y * cw + x);
            // the cells' sides as steps along grid corners, the inside on the right hand: 0 east, 1 south, 2 west, 3 north
            int gw = cw + 1; var order = new List<int>(); var left = new HashSet<int>();
            void Side(int x, int y, int d) { int e = (y * gw + x) * 4 + d; order.Add(e); left.Add(e); }
            for (int y = 0; y < ch; y++)
                for (int x = 0; x < cw; x++)
                {
                    if (!On(x, y)) continue;
                    if (!On(x, y - 1)) Side(x, y, 0);
                    if (!On(x + 1, y)) Side(x + 1, y, 1);
                    if (!On(x, y + 1)) Side(x + 1, y + 1, 2);
                    if (!On(x - 1, y)) Side(x, y + 1, 3);
                }
            var res = new List<double[]>(); var pts = new List<(double x, double y)>();
            foreach (int start in order)
            {
                if (!left.Contains(start)) continue;
                pts.Clear(); int e = start;
                while (left.Remove(e))
                {
                    int d = e & 3, p = e >> 2, x = p % gw, y = p / gw;
                    int nx = x + (d == 0 ? 1 : d == 2 ? -1 : 0), ny = y + (d == 1 ? 1 : d == 3 ? -1 : 0);
                    pts.Add(straight ? (x, y) : ((x + nx) / 2.0, (y + ny) / 2.0));
                    int q = (ny * gw + nx) * 4;
                    e = q + ((d + 1) & 3); if (left.Contains(e)) continue;   // the tight turn first: cells that touch at a corner stay apart
                    e = q + d; if (left.Contains(e)) continue;
                    e = q + ((d + 3) & 3);
                }
                if (pts.Count >= 4) res.Add(straight ? Straight(pts) : Smooth(pts, smooth));
            }
            return res;
        }

        double[] Smooth(List<(double x, double y)> p, int times)
        {
            int n = p.Count; var a = p.ToArray(); var b = new (double x, double y)[n];
            if (n > 12)
                for (int t = 0; t < times; t++)
                {
                    for (int i = 0; i < n; i++) { var l = a[(i + n - 1) % n]; var r = a[(i + 1) % n]; b[i] = ((l.x + 2 * a[i].x + r.x) / 4, (l.y + 2 * a[i].y + r.y) / 4); }
                    (a, b) = (b, a);
                }
            var o = new double[n * 2];
            for (int i = 0; i < n; i++) Put(o, i, a[i].x, a[i].y, 0.55);
            return o;
        }

        /// <summary>Straight sides, cut into short pieces so the pen's unsteadiness shows.</summary>
        double[] Straight(List<(double x, double y)> p)
        {
            var c = new List<(double x, double y)>(); int n = p.Count, piece = Math.Max(2, (int)(9 * ui / Scale));
            for (int i = 0; i < n; i++)
            {
                var l = p[(i + n - 1) % n]; var r = p[(i + 1) % n];
                if (((l.x == p[i].x && r.x == p[i].x) || (l.y == p[i].y && r.y == p[i].y)) && i % piece != 0) continue;
                c.Add(p[i]);
            }
            var o = new double[c.Count * 2];
            for (int i = 0; i < c.Count; i++) Put(o, i, c[i].x, c[i].y, 0.35);
            return o;
        }

        void Put(double[] o, int i, double x, double y, double shake)
        {
            double px = Ox + x * Scale, py = Oy + y * Scale;
            o[i * 2] = px + (Noise(px / ui, py / ui, 7, 3) - 0.5) * 2 * shake * ui;
            o[i * 2 + 1] = py + (Noise(px / ui, py / ui, 7, 4) - 0.5) * 2 * shake * ui;
        }

        List<double[]> Cells(params byte[] kinds) => Trace(i => Array.IndexOf(kinds, cells[i]) >= 0, false);
        List<double[]> Built(params byte[] kinds) => Trace(i => Array.IndexOf(kinds, cells[i]) >= 0, true);
        List<double[]> AreaLines(int a) => outlines.TryGetValue(a, out var l) ? l : outlines[a] = Trace(i => area[i] == a, plan, 6);

        static void Lines(Context c, List<double[]> l)
        {
            c.NewPath();
            foreach (var p in l)
            {
                c.MoveTo(p[0], p[1]);
                for (int i = 2; i < p.Length; i += 2) c.LineTo(p[i], p[i + 1]);
                c.ClosePath();
            }
        }

        static (double x0, double y0, double x1, double y1) Box(double[] p)
        {
            double x0 = 1e9, y0 = 1e9, x1 = -1e9, y1 = -1e9;
            for (int i = 0; i < p.Length; i += 2) { x0 = Math.Min(x0, p[i]); x1 = Math.Max(x1, p[i]); y0 = Math.Min(y0, p[i + 1]); y1 = Math.Max(y1, p[i + 1]); }
            return (x0, y0, x1, y1);
        }

        static void Set(Context c, double[] rgb, double a = 1) => c.SetSourceRGBA(rgb[0], rgb[1], rgb[2], a);
        void Pen(Context c, double width, double a = 1, double[] rgb = null) { Set(c, rgb ?? Ink, a); c.LineWidth = width * ui; c.Stroke(); }

        /// <summary>A watercolour wash: even in the middle, darker where it pooled along its edge.</summary>
        void Wash(Context c, List<double[]> l, double[] rgb, double a, double pool = 1)
        {
            if (l.Count == 0) return;
            c.Save();
            Lines(c, l); c.ClipPreserve();
            c.Operator = Operator.Multiply;
            Set(c, Mix(White, rgb, a)); c.FillPreserve();
            foreach (var (w, k) in new[] { (15.0, 0.10), (8.0, 0.12), (3.5, 0.18) }) if (pool >= 0.9 || w < 4) { Set(c, Mix(White, rgb, k * pool)); c.LineWidth = w * ui; c.StrokePreserve(); }
            c.NewPath();
            c.Restore();
        }

        // ------------------------------------------------------------------ the drawing

        void Draw(Context c)
        {
            c.LineJoin = LineJoin.Round; c.LineCap = LineCap.Round;
            PaintPaper();
            if (plan) Plan(c); else Grounds(c);
            Folds(c);
            Frame(c);
            Labels(c);
            Corners(c);
            Tear(c);
            Surface.Flush();
        }

        /// <summary>The zoo: washes for the areas, then water, paths, enclosures, trees.</summary>
        void Grounds(Context c)
        {
            Wash(c, Trace(i => cells[i] != GuideCell.Outside, false), Rgb(0xa9, 0xa8, 0x6a), 0.42);
            int n = area.Max() + 1;
            for (int a = 0; a < n; a++) Wash(c, AreaLines(a), Pigment(a), 0.62, 1.25);
            for (int a = 0; a < n; a++)
            {
                Lines(c, AreaLines(a));
                c.SetDash(new[] { 0.1 * ui, 3.2 * ui }, 0); Pen(c, 1.1, 0.55); c.SetDash(Array.Empty<double>(), 0);
            }
            Wash(c, Cells(GuideCell.Bank), Rgb(0x8a, 0x80, 0x50), 0.30, 0.8);
            Water(c);
            // the paths: pale, with an inked edge
            Lines(c, Cells(GuideCell.Trail, GuideCell.Path, GuideCell.Doorway)); Set(c, Light, 0.95); c.FillPreserve(); Pen(c, 0.7, 0.6);
            var path = Cells(GuideCell.Path, GuideCell.Doorway, GuideCell.Paving);
            Lines(c, path); Pen(c, 2.6, 0.95); Lines(c, path); Set(c, Light); c.Fill();
            Lines(c, Cells(GuideCell.Paving)); Set(c, Rgb(0xd8, 0xc0, 0x8c), 0.55); c.Fill();
            Enclosures(c);
            Houses(c);
            Lines(c, Cells(GuideCell.Wall)); Set(c, Ink, 0.95); c.FillPreserve(); Pen(c, 1.1, 0.95);
            TreeMarks(c);
        }

        void Water(Context c)
        {
            var water = Cells(GuideCell.Water);
            if (water.Count == 0) return;
            Lines(c, water); Set(c, Light); c.Fill();
            Wash(c, water, Rgb(0x5d, 0x8c, 0x9c), 0.75, 1.2);
            // lines along the shore, as engraved maps draw water
            var d = Depth(GuideCell.Water); double step = Math.Max(1, 3 * ui / Scale);
            for (int k = 1; k <= 3; k++) { double at = k * step; Lines(c, Trace(i => d[i] > at, false)); Pen(c, 0.6, 0.5 - k * 0.1, Deep); }
            Lines(c, water); Pen(c, 1.2, 0.95, Mix(Ink, Deep, 0.4));
        }

        /// <summary>How many cells each cell of a kind lies inside its edge.</summary>
        int[] Depth(byte kind)
        {
            var d = new int[cells.Length];
            for (int i = 0; i < d.Length; i++) d[i] = cells[i] == kind ? 9999 : 0;
            for (int y = 0; y < ch; y++) for (int x = 0; x < cw; x++) { int i = y * cw + x; if (d[i] > 0) d[i] = Math.Min(d[i], Math.Min(x > 0 ? d[i - 1] + 1 : 1, y > 0 ? d[i - cw] + 1 : 1)); }
            for (int y = ch - 1; y >= 0; y--) for (int x = cw - 1; x >= 0; x--) { int i = y * cw + x; if (d[i] > 0) d[i] = Math.Min(d[i], Math.Min(x < cw - 1 ? d[i + 1] + 1 : 1, y < ch - 1 ? d[i + cw] + 1 : 1)); }
            return d;
        }

        /// <summary>The animals' enclosures: a fenced ring with posts; the aviaries: a netted roof.</summary>
        void Enclosures(Context c)
        {
            var pens = Cells(GuideCell.Enclosure);
            Lines(c, pens); Set(c, Light, 0.62); c.FillPreserve(); Pen(c, 1.2, 0.95);
            Lines(c, pens); c.LineCap = LineCap.Butt; c.SetDash(new[] { 1.1 * ui, 4.4 * ui }, 0); Pen(c, 3.4, 0.9); c.SetDash(Array.Empty<double>(), 0); c.LineCap = LineCap.Round;

            foreach (var one in Built(GuideCell.Aviary))
            {
                var l = new List<double[]> { one };
                Lines(c, l); Set(c, Light, 0.9); c.Fill();
                Wash(c, l, Rgb(0x7f, 0x9f, 0xa4), 0.45);
                c.Save(); Lines(c, l); c.Clip();
                var (x0, y0, x1, y1) = Box(one); roofs.Add((x0, y0, x1, y1));
                c.NewPath();
                for (double t = x0 - (y1 - y0); t < x1 + (y1 - y0); t += 4.2 * ui) { c.MoveTo(t, y0); c.LineTo(t + y1 - y0, y1); c.MoveTo(t, y1); c.LineTo(t + y1 - y0, y0); }
                Pen(c, 0.5, 0.42);
                c.Restore();
                Lines(c, l); Pen(c, 1.5);
            }
        }

        void Houses(Context c)
        {
            foreach (var one in Built(GuideCell.Building, GuideCell.Glass))
            {
                var l = new List<double[]> { one };
                c.Save(); c.Translate(2 * ui, 2 * ui); Lines(c, l); Set(c, Ink, 0.28); c.Fill(); c.Restore();
                Lines(c, l); Set(c, Light); c.Fill();
                Wash(c, l, Rgb(0xa8, 0x62, 0x40), 0.75);
                var (x0, y0, x1, y1) = Box(one);
                c.Save(); Lines(c, l); c.Clip(); c.NewPath();
                for (double t = x0; t < x1; t += 3.4 * ui) { c.MoveTo(t, y0); c.LineTo(t, y1); }
                Pen(c, 0.5, 0.25); c.Restore();
                c.MoveTo(x0 + 2 * ui, (y0 + y1) / 2); c.LineTo(x1 - 2 * ui, (y0 + y1) / 2); Pen(c, 1, 0.7);
                Lines(c, l); Pen(c, 1.5);
            }
        }

        /// <summary>The museum: rooms with a wash each, dark walls, the displays in them.</summary>
        void Plan(Context c)
        {
            Wash(c, Trace(i => cells[i] != GuideCell.Outside, false), Rgb(0xa9, 0xa8, 0x6a), 0.5);
            var paths = Cells(GuideCell.Path, GuideCell.Trail, GuideCell.Paving);
            Lines(c, paths); Pen(c, 2, 0.8); Lines(c, paths); Set(c, Light); c.Fill();
            Lines(c, Cells(GuideCell.Paving)); Set(c, Rgb(0xd8, 0xc0, 0x8c), 0.5); c.Fill();

            bool In(int i) => area[i] >= 0 || cells[i] is GuideCell.Wall or GuideCell.Floor or GuideCell.Display or GuideCell.Building or GuideCell.Glass or GuideCell.Doorway;
            var house = Trace(In, true);
            c.Save(); c.Translate(3 * ui, 3 * ui); Lines(c, house); Set(c, Ink, 0.30); c.Fill(); c.Restore();
            Lines(c, house); Set(c, Light); c.Fill();
            Wash(c, house, Rgb(0xd8, 0xbc, 0x86), 0.35);
            int n = area.Max() + 1;
            for (int a = 0; a < n; a++) Wash(c, AreaLines(a), Pigment(a), 0.50, 0.9);
            Water(c);
            foreach (var one in Built(GuideCell.Display))
            {
                var l = new List<double[]> { one };
                c.Save(); c.Translate(0.8 * ui, 1.1 * ui); Lines(c, l); Set(c, Ink, 0.25); c.Fill(); c.Restore();
                Lines(c, l); Set(c, Rgb(0xd9, 0xc6, 0x96)); c.FillPreserve(); Pen(c, 0.8, 0.75);
            }
            Lines(c, Built(GuideCell.Glass)); Set(c, Rgb(0x9f, 0xbd, 0xbe)); c.FillPreserve(); Pen(c, 0.7, 0.8);
            Lines(c, Built(GuideCell.Wall, GuideCell.Building)); Set(c, Rgb(0x56, 0x3c, 0x24)); c.FillPreserve(); Pen(c, 0.9);
            TreeMarks(c);
        }

        /// <summary>Small drawn trees where trees stand, spaced so they never run together, the northern ones first.</summary>
        void TreeMarks(Context c)
        {
            double gap = (plan ? 11 : 8.5) * ui; int nx = (int)(W / gap) + 1, ny = (int)(H / gap) + 1, r = Math.Max(1, (int)Math.Round(gap / 2 / Scale));
            for (int j = 0; j < ny; j++)
                for (int i = 0; i < nx; i++)
                {
                    double px = (i + 0.5 + (Hash(i, j, 1) - 0.5) * 0.7 + (j & 1) * 0.5) * gap, py = (j + 0.5 + (Hash(i, j, 2) - 0.5) * 0.6) * gap;
                    int cx = (int)((px - Ox) / Scale), cy = (int)((py - Oy) / Scale);
                    if (cx < 2 || cy < 2 || cx >= cw - 2 || cy >= ch - 2) continue;
                    int trees = 0, open = 0, all = (2 * r + 1) * (2 * r + 1);
                    for (int y = Math.Max(0, cy - r); y <= Math.Min(ch - 1, cy + r); y++)
                        for (int x = Math.Max(0, cx - r); x <= Math.Min(cw - 1, cx + r); x++)
                        {
                            byte k = cells[y * cw + x];
                            if (k == GuideCell.Trees) trees += 3; else if (k == GuideCell.Bank) trees++;
                            else if (k is GuideCell.Path or GuideCell.Trail or GuideCell.Water or GuideCell.Enclosure or GuideCell.Aviary or GuideCell.Building or GuideCell.Wall or GuideCell.Outside or GuideCell.Paving) open++;
                        }
                    if (open * 5 > all || trees < 3 || (trees * 3 < all && Hash(i, j, 5) < 0.6)) continue;
                    TreeMark(c, px, py, (0.85 + Hash(i, j, 3) * 0.35) * ui, Noise(px / ui, py / ui, 60, 9) + (Hash(i, j, 4) - 0.5) * 0.35 > 0.5);
                }
        }

        void TreeMark(Context c, double x, double y, double s, bool conifer)
        {
            c.NewPath(); c.MoveTo(x, y + 3 * s); c.LineTo(x, y + 5 * s); Pen(c, 1, 0.9);
            if (conifer)
            {
                c.MoveTo(x, y - 5.5 * s); c.LineTo(x + 2.9 * s, y + 3 * s); c.LineTo(x - 2.9 * s, y + 3 * s); c.ClosePath();
                Set(c, Rgb(0x5f, 0x73, 0x42)); c.FillPreserve(); Pen(c, 0.8, 0.95);
                c.MoveTo(x + 0.3 * s, y - 2.5 * s); c.LineTo(x + 1.4 * s, y + 2 * s); Pen(c, 0.7, 0.55);
            }
            else
            {
                c.Arc(x, y, 3.2 * s, 0, Math.PI * 2);
                Set(c, Rgb(0x80, 0x86, 0x50)); c.FillPreserve(); Pen(c, 0.8, 0.95);
                c.Arc(x, y, 1.7 * s, -0.5, 1.4); Pen(c, 0.7, 0.55);
            }
        }

        // ------------------------------------------------------------------ noise

        static double Hash(int a, int b, int c)
        {
            uint h = (uint)(a * 73856093) ^ (uint)(b * 19349663) ^ (uint)(c * 83492791);
            h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
            return (h & 0xffffff) / (double)0x1000000;
        }

        static double Noise(double x, double y, double scale, int salt)
        {
            x /= scale; y /= scale; int ix = (int)Math.Floor(x), iy = (int)Math.Floor(y); double fx = x - ix, fy = y - iy;
            fx = fx * fx * (3 - 2 * fx); fy = fy * fy * (3 - 2 * fy);
            double a = Hash(ix, iy, salt), b = Hash(ix + 1, iy, salt), d = Hash(ix, iy + 1, salt), e = Hash(ix + 1, iy + 1, salt);
            return a + (b - a) * fx + (d - a) * fy + (a - b - d + e) * fx * fy;
        }
    }
}
