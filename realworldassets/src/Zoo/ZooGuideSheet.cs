using System;
using System.Collections.Generic;
using System.Linq;
using Cairo;

namespace RealWorldAssets.Zoo
{
    /// <summary>The paper map's sheet: the paper, the frame and title, the numbers and names, the compass, the folds; and the marks
    /// the dialog lays over it.</summary>
    public sealed partial class GuideDrawing
    {
        /// <summary>The scale bar's text for a number of blocks, and the compass's letter for north (the language file's, set by the
        /// client).</summary>
        public static Func<int, string> ScaleText;
        public static string North;

        // ------------------------------------------------------------------ numbers and names

        static void Font(Context c, string face, double size, bool bold = false, bool italic = false)
        {
            c.SelectFontFace(face, italic ? FontSlant.Italic : FontSlant.Normal, bold ? FontWeight.Bold : FontWeight.Normal); c.SetFontSize(size);
        }

        /// <summary>Text with a paper-coloured rim, so it reads over the drawing.</summary>
        void Text(Context c, string t, double x, double y, double[] rgb, double rim = 3)
        {
            c.NewPath(); c.MoveTo(x, y); c.TextPath(t);
            Set(c, Light, 0.88); c.LineWidth = rim * ui; c.LineJoin = LineJoin.Round; c.StrokePreserve();
            Set(c, rgb); c.Fill();
        }

        bool Free(double x0, double y0, double x1, double y1, double m = 0)
        {
            double e = 16 * ui;
            if (x0 < e || y0 < e || x1 > W - e || y1 > H - e) return false;
            foreach (var t in taken) if (x0 - m < t.x1 && x1 + m > t.x0 && y0 - m < t.y1 && y1 + m > t.y0) return false;
            return true;
        }

        void Labels(Context c)
        {
            var places = Map.Places;
            // the marks keep their ground, then the names stand where they find room: areas before spots before aviaries before rooms
            for (int i = 0; i < places.Count; i++)
            {
                var (x, y) = At(places[i]); double r = Radius(places[i]);
                taken.Add((x - r, y - r, x + r, y + r)); hits.Add((i, x - r - 2 * ui, y - r - 2 * ui, x + r + 2 * ui, y + r + 2 * ui));
            }
            foreach (var b in roofs) taken.Add(b);
            foreach (int i in Enumerable.Range(0, places.Count).OrderBy(i => places[i].Type switch { "area" => 0, "spot" => 1, "aviary" => 2, _ => 3 })) Name(c, i);
            for (int i = 0; i < places.Count; i++) { var (x, y) = At(places[i]); Mark(c, places[i], x, y, ui); }
        }

        double Radius(GuidePlace p) => (p.Number <= 0 ? p.Type == "aviary" ? 7 : 4 : p.Type == "area" ? 11 : 9) * ui;

        void Name(Context c, int i)
        {
            var p = Map.Places[i]; if (string.IsNullOrEmpty(p.Name)) return;
            var (x, y) = At(p); double r = Radius(p) + 2.5 * ui, ry = r; bool area = p.Type == "area", room = p.Type == "room";
            foreach (var b in roofs) if (x > b.x0 && x < b.x1 && y > b.y0 && y < b.y1) { x = (b.x0 + b.x1) / 2; y = (b.y0 + b.y1) / 2; r = (b.x1 - b.x0) / 2 + 3 * ui; ry = (b.y1 - b.y0) / 2 + 2.5 * ui; }
            double size = (area ? 19 : room ? 13.5 : 12.5) * ui;
            foreach (double s in room ? new[] { 1, 0.88 } : new[] { 1, 0.9 })
                foreach (var lines in Wraps(p.Name))
                {
                    Font(c, area || room ? TitleFont : TextFont, size * s, area || room, !area && !room);
                    var fe = c.FontExtents; double lh = fe.Height * 0.86, w = lines.Max(l => c.TextExtents(l).XAdvance), h = lh * lines.Length;
                    foreach (var (ax, ay) in new[] { (0.0, 1.0), (0.0, -1.0), (1.0, 0.0), (-1.0, 0.0), (0.8, 0.8), (-0.8, 0.8), (0.8, -0.8), (-0.8, -0.8) })
                    {
                        double bx = x + ax * (r + w / 2 + (ay == 0 ? ui : 0)) - w / 2, by = y + ay * (ry + h / 2) - h / 2;
                        if (!Free(bx, by, bx + w, by + h, 1.5 * ui)) continue;
                        if (room && p.Area >= 0 && !Fits(p.Area, bx, by, bx + w, by + h)) continue;
                        for (int k = 0; k < lines.Length; k++)
                        {
                            double lw = c.TextExtents(lines[k]).XAdvance, lx = ax > 0.5 ? bx : ax < -0.5 ? bx + w - lw : bx + (w - lw) / 2;
                            Text(c, lines[k], lx, by + lh * k + fe.Ascent * 0.93, area || room ? Ink : Dark, area ? 3.6 : 3.2);
                        }
                        taken.Add((bx, by, bx + w, by + h)); hits.Add((i, bx, by, bx + w, by + h));
                        return;
                    }
                }
        }

        /// <summary>Whether a room's name stands on that room's floor.</summary>
        bool Fits(int a, double x0, double y0, double x1, double y1)
        {
            for (int k = 0; k <= 6; k++)
                foreach (double y in new[] { y0 + 2 * ui, (y0 + y1) / 2, y1 - 2 * ui })
                    if (AreaAt(x0 + (x1 - x0) * k / 6, y) != a) return false;
            return true;
        }

        /// <summary>A name on one line, then on two as even as they come, then a word a line.</summary>
        static IEnumerable<string[]> Wraps(string name)
        {
            yield return new[] { name };
            var w = name.Split(' ');
            if (w.Length < 2) yield break;
            int best = 1, len = int.MaxValue;
            for (int k = 1; k < w.Length; k++) { int m = Math.Max(string.Join(" ", w.Take(k)).Length, string.Join(" ", w.Skip(k)).Length); if (m < len) { len = m; best = k; } }
            yield return new[] { string.Join(" ", w.Take(best)), string.Join(" ", w.Skip(best)) };
            if (w.Length == 3) yield return w;
            if (w.Length == 4) yield return new[] { w[0], w[1] + " " + w[2], w[3] };
        }

        /// <summary>A place's mark: its number in a ring, a bird for an aviary, a dot for a spot.</summary>
        public static void Mark(Context c, GuidePlace p, double x, double y, double ui)
        {
            c.NewPath();
            if (p.Number > 0)
            {
                double r = (p.Type == "area" ? 11 : 9) * ui;
                c.Arc(x, y, r, 0, Math.PI * 2); Set(c, Light); c.FillPreserve(); Set(c, Ink); c.LineWidth = 1.6 * ui; c.Stroke();
                c.Arc(x, y, r - 2.4 * ui, 0, Math.PI * 2); Set(c, Mix(Light, Pigment(Math.Max(0, p.Area)), p.Area < 0 ? 0.2 : 0.55)); c.Fill();
                string t = p.Number.ToString(); Font(c, TextFont, (p.Type == "area" ? 14 : t.Length > 1 ? 10.5 : 12) * ui, true);
                var e = c.TextExtents(t); Set(c, Dark); c.MoveTo(x - e.Width / 2 - e.XBearing, y - e.Height / 2 - e.YBearing); c.ShowText(t); c.NewPath();
            }
            else if (p.Type == "aviary")
            {
                c.Arc(x, y, 7 * ui, 0, Math.PI * 2); Set(c, Light); c.FillPreserve(); Set(c, Ink); c.LineWidth = 1.2 * ui; c.Stroke();
                c.MoveTo(x - 4.6 * ui, y - 1.6 * ui); c.CurveTo(x - 2.6 * ui, y - 3.4 * ui, x - 0.8 * ui, y - 1.6 * ui, x, y + 1.6 * ui);
                c.CurveTo(x + 0.8 * ui, y - 1.6 * ui, x + 2.6 * ui, y - 3.4 * ui, x + 4.6 * ui, y - 1.6 * ui);
                c.LineWidth = 1.5 * ui; c.LineCap = LineCap.Round; c.Stroke();
            }
            else
            {
                c.Arc(x, y, 3.4 * ui, 0, Math.PI * 2); Set(c, Light); c.FillPreserve(); Set(c, Ink); c.LineWidth = 1.5 * ui; c.Stroke();
                c.Arc(x, y, 1.2 * ui, 0, Math.PI * 2); c.Fill();
            }
        }

        // ------------------------------------------------------------------ the sheet

        /// <summary>The paper itself, pixel by pixel: blocky grain, stains, darker toward the edges.</summary>
        void PaintPaper()
        {
            Surface.Flush();
            int stride = Surface.Stride, px = Math.Max(1, (int)Math.Round(1.6 * ui)); var line = new int[W];
            for (int y = 0; y < H; y++)
            {
                if (y % px == 0)
                    for (int x = 0; x < W; x++)
                    {
                        if (x % px != 0) { line[x] = line[x - 1]; continue; }
                        double u = x / ui, v = y / ui, e = Math.Min(Math.Min(u, W / ui - u), Math.Min(v, H / ui - v));
                        double k = 1 + (Hash(x / px, y / px, 11) - 0.5) * 0.045 + (Noise(u, v, 5, 12) - 0.5) * 0.05 + (Noise(u, v, 70, 13) - 0.5) * 0.11;
                        double stain = Math.Max(0, Noise(u, v, 130, 14) - 0.62) * 0.5 + Math.Max(0, 1 - e / 46) * (0.11 + 0.12 * Noise(u, v, 24, 15));
                        line[x] = unchecked((int)0xff000000) | By(Paper[0] * k * (1 - stain * 0.75)) << 16 | By(Paper[1] * k * (1 - stain)) << 8 | By(Paper[2] * k * (1 - stain * 1.35));
                    }
                System.Runtime.InteropServices.Marshal.Copy(line, 0, Surface.DataPtr + y * stride, W);
            }
            Surface.MarkDirty();
        }

        static int By(double v) => Math.Clamp((int)(v * 255 + 0.5), 0, 255);

        /// <summary>The inked frame and the title.</summary>
        void Frame(Context c)
        {
            double a = 11 * ui, b = 15 * ui;
            c.NewPath(); c.Rectangle(a, a, W - 2 * a, H - 2 * a); Pen(c, 1.8, 0.85);
            c.Rectangle(b, b, W - 2 * b, H - 2 * b); Pen(c, 0.7, 0.7);
            string title = Map.Title ?? ""; Font(c, TitleFont, 32 * ui, true);
            var e = c.TextExtents(title); double w = e.Width, x = (W - w) / 2, y = 46 * ui;
            taken.Add((x - 60 * ui, 16 * ui, x + w + 60 * ui, 58 * ui));
            Text(c, title, x - e.XBearing, y, Ink, 4);
            foreach (int s in new[] { -1, 1 })
            {
                // a ruled line with a lozenge either side of the title
                double sx = W / 2.0 + s * (w / 2 + 14 * ui), ly = y - 8 * ui;
                c.NewPath(); c.MoveTo(sx + s * 9 * ui, ly); c.LineTo(sx + s * 44 * ui, ly); Pen(c, 1.1, 0.85);
                c.MoveTo(sx, ly); c.LineTo(sx + s * 4 * ui, ly - 3.4 * ui); c.LineTo(sx + s * 8 * ui, ly); c.LineTo(sx + s * 4 * ui, ly + 3.4 * ui); c.ClosePath(); Set(c, Red); c.FillPreserve(); Pen(c, 0.8);
            }
        }

        /// <summary>The compass and the scale, each in the corner with the most free paper.</summary>
        void Corners(Context c)
        {
            double r = 27 * ui, m = 24 * ui, bar = Nice(); double len = bar * Scale;
            var at = new[] { (W - m - r, H - m - r - 4 * ui), (m + r, H - m - r - 4 * ui), (W - m - r, 76 * ui + r), (m + r, 76 * ui + r) }
                .Select(p => (used: Used(p.Item1 - r, p.Item2 - r - 8 * ui, p.Item1 + r, p.Item2 + r), x: p.Item1, y: p.Item2)).OrderBy(s => s.used).First();
            if (at.used < 0.55) { Compass(c, at.x, at.y, r); taken.Add((at.x - r, at.y - r - 10 * ui, at.x + r, at.y + r)); }

            double w = len + 8 * ui, h = 20 * ui, by = H - m - h;
            var b = new[] { m, W - m - w, (W - w) / 2 }.Select(x => (used: Used(x, by, x + w, H - m + 2 * ui), x)).OrderBy(s => s.used).First();
            if (b.used > 0.6) return;
            by += h - 3 * ui; double bx = b.x + 4 * ui;
            for (int k = 0; k < 4; k++) { c.NewPath(); c.Rectangle(bx + len * k / 4, by - 3.5 * ui, len / 4, 3.5 * ui); Set(c, k % 2 == 0 ? Ink : Light); c.FillPreserve(); Pen(c, 0.8); }
            Font(c, TextFont, 11 * ui, false, true);
            string t = ScaleText?.Invoke((int)bar) ?? bar + " blocks"; var e = c.TextExtents(t);
            Text(c, t, bx + (len - e.XAdvance) / 2, by - 7 * ui, Ink);
        }

        /// <summary>The scale bar's blocks: the longest round number that stays a handsome length.</summary>
        double Nice() { double most = 115 * ui / Scale; foreach (int n in new[] { 200, 100, 50, 20, 10 }) if (n <= most) return n; return 5; }

        /// <summary>How much of a pixel box is drawn on already (1 where a label stands).</summary>
        double Used(double x0, double y0, double x1, double y1)
        {
            if (!Free(x0, y0, x1, y1)) return 1;
            int n = 0, all = 0;
            for (double y = y0; y <= y1; y += 4 * ui)
                for (double x = x0; x <= x1; x += 4 * ui)
                {
                    all++; int cx = (int)Math.Floor((x - Ox) / Scale), cy = (int)Math.Floor((y - Oy) / Scale);
                    if (cx < 0 || cy < 0 || cx >= cw || cy >= ch) continue;
                    byte k = cells[cy * cw + cx]; n += k == GuideCell.Outside ? 0 : k == GuideCell.Lawn ? 1 : 3;
                }
            return n / 3.0 / all;
        }

        void Compass(Context c, double x, double y, double r)
        {
            c.NewPath(); c.Arc(x, y, r * 0.62, 0, Math.PI * 2); Pen(c, 0.8, 0.8);
            c.Arc(x, y, r * 0.54, 0, Math.PI * 2); Pen(c, 0.5, 0.6);
            foreach (int k in new[] { 1, 3, 5, 7, 0, 2, 4, 6 })
            {
                bool main = k % 2 == 0; double a = k * Math.PI / 4, l = (main ? k == 0 ? 0.98 : 0.86 : 0.52) * r, w = (main ? 0.24 : 0.17) * r;
                foreach (int s in new[] { -1, 1 })
                {
                    double b = a + s * Math.PI / 4;
                    c.NewPath(); c.MoveTo(x + Math.Sin(a) * l, y - Math.Cos(a) * l); c.LineTo(x + Math.Sin(b) * w, y - Math.Cos(b) * w); c.LineTo(x, y); c.ClosePath();
                    Set(c, s < 0 ? Light : k == 0 ? Red : Ink); c.FillPreserve(); Pen(c, 0.7);
                }
            }
            Font(c, TitleFont, 14 * ui, true); string n = North ?? "N"; var e = c.TextExtents(n);
            Text(c, n, x - e.Width / 2 - e.XBearing, y - r - 1.5 * ui, Ink);
        }

        /// <summary>The creases of a folded sheet: each panel catches the light a little differently, the folds are worn.</summary>
        void Folds(Context c)
        {
            for (int i = 0; i < 4; i++)
            {
                double x0 = i * W / 4.0, x1 = (i + 1) * W / 4.0; bool down = i % 2 == 0;
                using var g = new LinearGradient(x0, 0, x1, 0);
                g.AddColorStop(down ? 0 : 1, new Color(1, 0.98, 0.88, 0.07)); g.AddColorStop(0.5, new Color(0.5, 0.4, 0.2, 0)); g.AddColorStop(down ? 1 : 0, new Color(0.2, 0.12, 0.04, 0.13));
                c.SetSource(g); c.Rectangle(x0, 0, x1 - x0, H); c.Fill();
            }
            double hy = H / 2.0, f = 40 * ui;
            using (var g = new LinearGradient(0, hy - f, 0, hy + f))
            {
                g.AddColorStop(0, new Color(0.2, 0.12, 0.04, 0)); g.AddColorStop(0.5, new Color(0.2, 0.12, 0.04, 0.12)); g.AddColorStop(0.501, new Color(1, 0.98, 0.88, 0.12)); g.AddColorStop(1, new Color(1, 0.98, 0.88, 0));
                c.SetSource(g); c.Rectangle(0, hy - f, W, 2 * f); c.Fill();
            }
            void Crease(double x0, double y0, double len, bool up, int salt)
            {
                double step = 5 * ui, o = 1.2 * ui;
                for (double t = 0; t < len; t += step)
                {
                    double k = Noise(t / ui, salt * 37, 14, 21), j = (Noise(t / ui, salt * 11, 6, 22) - 0.5) * 1.2 * ui;
                    double ax = up ? x0 + j : x0 + t, ay = up ? y0 + t : y0 + j, bx = up ? ax : ax + step, by = up ? ay + step : ay;
                    c.NewPath(); c.MoveTo(ax, ay); c.LineTo(bx, by); Pen(c, 1, 0.16 + 0.12 * k);
                    if (up) { ax += o; bx += o; } else { ay += o; by += o; }
                    c.MoveTo(ax, ay); c.LineTo(bx, by); Pen(c, 1.1 + k, 0.10 + 0.32 * k, Light);
                }
            }
            for (int i = 1; i < 4; i++) Crease(i * W / 4.0, 0, H, true, i);
            Crease(0, hy, W, false, 5);
        }

        /// <summary>The sheet's uneven edge: what lies outside it is cut away, the rim darkened.</summary>
        void Tear(Context c)
        {
            var p = new List<double>(); double step = 4 * ui;
            double In(double t, int salt) => (1.2 + 2.6 * Noise(t / ui, salt * 50, 16, 31) + 1.3 * Hash((int)(t / step), salt, 32)) * ui;
            for (double t = 0; t < W; t += step) { p.Add(t); p.Add(In(t, 1)); }
            for (double t = 0; t < H; t += step) { p.Add(W - In(t, 2)); p.Add(t); }
            for (double t = W; t > 0; t -= step) { p.Add(t); p.Add(H - In(t, 3)); }
            for (double t = H; t > 0; t -= step) { p.Add(In(t, 4)); p.Add(t); }
            var l = new List<double[]> { p.ToArray() };
            Lines(c, l); Pen(c, 5, 0.14); Lines(c, l); Pen(c, 2, 0.35);
            c.Save(); c.PushGroup(); Lines(c, l); Set(c, White); c.Fill(); c.PopGroupToSource(); c.Operator = Operator.DestIn; c.Paint(); c.Restore();
        }

        // ------------------------------------------------------------------ what the dialog lays over it

        /// <summary>A place lit up in red ink, its area's outline and a ring round its mark, drawn into a context over the sheet.</summary>
        public void Highlight(Context c, int place)
        {
            var p = Map.Places[place]; c.LineJoin = LineJoin.Round;
            var l = p.Area < 0 ? null : AreaLines(p.Area);
            if (l != null && l.Count > 0)
            {
                c.Save(); Lines(c, l); c.Clip(); Lines(c, l); Pen(c, 10, 0.20, Red); c.Restore();
                Lines(c, l); Pen(c, 2.4, 0.95, Red);
            }
            var (x, y) = At(p);
            c.NewPath(); c.Arc(x, y, Radius(p) + 3.2 * ui, 0, Math.PI * 2); Pen(c, 2.2, 1, Red);
        }

        /// <summary>The marker of where the player stands and looks: a red arrowhead pointing up, in the middle of a square.</summary>
        public static void Arrow(Context c, double size)
        {
            double m = size / 2, s = size / 30;
            void Shape() { c.NewPath(); c.MoveTo(m, m - 11 * s); c.LineTo(m + 8 * s, m + 9 * s); c.LineTo(m, m + 4.6 * s); c.LineTo(m - 8 * s, m + 9 * s); c.ClosePath(); }
            c.LineJoin = LineJoin.Round;
            Shape(); Set(c, Ink, 0.35); c.LineWidth = 7.5 * s; c.Stroke();
            Shape(); Set(c, Light); c.LineWidth = 5 * s; c.StrokePreserve(); Set(c, Rgb(0xc0, 0x2c, 0x1a)); c.FillPreserve(); Set(c, Ink); c.LineWidth = 1.2 * s; c.Stroke();
        }

        /// <summary>The pin on what the player looked up: its point in the middle of the bottom edge.</summary>
        public static void Pin(Context c, double w, double h)
        {
            double s = w / 24, x = w / 2, y = 11 * s, r = 7.5 * s;
            void Shape() { c.NewPath(); c.MoveTo(x, h - 2 * s); c.CurveTo(x - 2 * s, h - 10 * s, x - r, y + 6 * s, x - r, y); c.Arc(x, y, r, Math.PI, Math.PI * 2); c.CurveTo(x + r, y + 6 * s, x + 2 * s, h - 10 * s, x, h - 2 * s); c.ClosePath(); }
            c.LineJoin = LineJoin.Round;
            Shape(); Set(c, Light, 0.9); c.LineWidth = 4 * s; c.Stroke();
            Shape(); Set(c, Rgb(0xb8, 0x34, 0x20)); c.FillPreserve(); Set(c, Ink); c.LineWidth = 1.5 * s; c.Stroke();
            c.NewPath(); c.Arc(x, y, 2.9 * s, 0, Math.PI * 2); Set(c, Light); c.FillPreserve(); Set(c, Ink); c.LineWidth = 1.1 * s; c.Stroke();
        }
    }
}
