using System;
using System.Collections.Generic;
using System.Linq;
using Cairo;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The opened paper map: the drawn sheet on the left (<see cref="GuideDrawing"/>), on the right what there is to find, with a
    /// search box and a tab for each group. A place picked on the map or in the list shows what is in it; a thing picked gets a
    /// pin on the map, and its place, distance and direction below the list. The pin stays when the map is closed.
    /// </summary>
    public class GuideDialog : GuiDialog
    {
        const double Pad = 12, Gap = 10, Foot = 76, Search = 30;

        public readonly GuideMap Map;
        public override string ToggleKeyCombinationCode => null;
        public override bool PrefersUngrabbedMouse => true;

        internal GuideDrawing Drawing;
        internal LoadedTexture Sheet;
        bool drawing;
        (int w, int h, float scale) window, drawn;
        double sheetW, sheetH, listW;

        readonly List<IFlatListItem> rows = new();
        readonly List<string> groups;
        string text = "", group;                       // the search text and the picked tab's group (null: the places)
        internal int Place = -1, Entry = -1;           // the picked place and thing
        /// <summary>The place under the mouse, in the list or on the map (set while drawing a frame, -1 none).</summary>
        internal int Hover = -1, RowHover = -1;
        float since; string said;

        static string L(string key, params object[] args) => Lang.Get("realworldassets:guide-" + key, args);

        public GuideDialog(ICoreClientAPI capi, GuideMap map) : base(capi) { GuideDrawing.Rooms(map); Map = map; groups = GuideSearch.GroupsOf(map); }

        // ------------------------------------------------------------------ layout

        public override void OnGuiOpened() { Compose(); base.OnGuiOpened(); }

        public override void OnGuiClosed()
        {
            base.OnGuiClosed();
            foreach (GuideRow r in rows) r.Dispose();
        }

        /// <summary>Lays the dialog out for the window: the sheet as large as fits in the shape of its map, the list beside it.</summary>
        void Compose()
        {
            float scale = RuntimeEnv.GUIScale; window = (capi.Render.FrameWidth, capi.Render.FrameHeight, scale);
            double winW = window.w / scale, winH = window.h / scale;
            var names = new List<string> { L("tab-places") }; names.AddRange(groups.Select(g => L("tab-" + g)));
            var tabFont = CairoFont.WhiteDetailText().WithFontSize(17);
            double tabW = names.Max(n => Math.Floor(tabFont.GetTextExtents(n).Width + 1 + 2 * GuiElement.scaled(3))) / scale + 1 / scale;

            listW = Math.Clamp(winW * 0.25, 190, 320);
            double side = 2 * Pad + Gap + listW + 24 + tabW + 24, spare = Math.Clamp((winH - 640) * 0.45, 12, 110);
            double maxW = Math.Min(winW - side, 1150), maxH = Math.Min(winH - GuiStyle.TitleBarHeight - 2 * Pad - spare, 900), a = GuideDrawing.Aspect(Map);
            sheetH = maxH; sheetW = Math.Min(maxW, Math.Max(a * (sheetH - 92) + 56, sheetH * 0.8));
            sheetH = Math.Min(maxH, Math.Max((sheetW - 56) / a + 92, Math.Max(sheetW * 0.7, Math.Min(maxH, 440))));

            double y = GuiStyle.TitleBarHeight, x = sheetW + Gap, wide = x + listW + 24, listH = sheetH - Search - 8 - Foot - 6;
            var sheet = ElementBounds.Fixed(0, y, sheetW, sheetH);
            var search = ElementBounds.Fixed(x, y, listW + 24, Search);
            var list = ElementBounds.Fixed(x + 3, y + Search + 11, listW - 6, listH - 6);
            var clip = list.ForkBoundingParent();
            var inset = list.FlatCopy().FixedGrow(6).WithFixedOffset(-3, -3);
            var bar = ElementBounds.Fixed(x + listW + 4, y + Search + 8, 20, listH);
            var head = ElementBounds.Fixed(x, y + sheetH - Foot, listW + 24, 22);
            var foot = ElementBounds.Fixed(x, y + sheetH - Foot + 23, listW + 24, Foot - 23);
            var tabs = ElementBounds.Fixed(wide + 2 * Pad, y + Pad, tabW, names.Count * 30 + 10);

            var bg = ElementBounds.Fill.WithFixedPadding(Pad); bg.BothSizing = ElementSizing.FitToChildren;
            bg.WithChildren(sheet, search, inset, bar, head, foot);
            var dialog = ElementStdBounds.AutosizedMainDialog.WithAlignment(EnumDialogArea.CenterMiddle).WithFixedAlignmentOffset(0, -spare * 0.3);

            foreach (GuideRow r in rows) r.Dispose();
            SingleComposer?.Dispose();
            SingleComposer = capi.Gui.CreateCompo("realworldassets-guide-" + Map.Kind, dialog)
                .AddShadedDialogBG(bg).AddDialogTitleBar(L("title-" + Map.Kind), () => TryClose(), null, ElementBounds.Fixed(0, 0, wide + 2 * Pad, y))
                .AddInteractiveElement(new GuiElementVerticalTabs(capi, names.Select((n, i) => new GuiTab { Name = n, DataInt = i }).ToArray(), tabFont,
                    tabFont.Clone().WithColor(GuiStyle.ActiveButtonTextColor), tabs, (i, _) => OnTab(i)) { Right = true }, "tabs")
                .BeginChildElements(bg)
                    .AddInteractiveElement(new GuideSheet(capi, sheet, this), "sheet")
                    .AddTextInput(search, OnSearch, CairoFont.WhiteSmallText(), "search")
                    .AddInset(inset, 3, 0.85f)
                    .BeginClip(clip).AddInteractiveElement(new GuiElementFlatList(capi, list, OnRow, rows), "list").EndClip()
                    .AddVerticalScrollbar(OnScroll, bar, "bar")
                    .AddDynamicText("", CairoFont.WhiteSmallishText().WithFontSize(18).WithWeight(FontWeight.Bold), head, "head")
                    .AddDynamicText("", CairoFont.WhiteDetailText().WithFontSize(15), foot, "foot")
                    .AddHoverText("", CairoFont.WhiteDetailText(), 300, sheet.FlatCopy(), "hover")
                .EndChildElements()
                .Compose();

            SingleComposer.GetTextInput("search").SetPlaceHolderText(L("search"));
            if (text != "") SingleComposer.GetTextInput("search").SetValue(text);
            Tabs.SetValue(group == null ? 0 : groups.IndexOf(group) + 1, false);
            var hover = SingleComposer.GetHoverText("hover"); hover.SetAutoWidth(true); hover.SetAutoDisplay(false); hover.SetVisible(false);
            SingleComposer.UnfocusOwnElements();
            Fill(); DrawSheet(); said = null; Say();
        }

        GuiElementVerticalTabs Tabs => (GuiElementVerticalTabs)SingleComposer.GetElement("tabs");

        /// <summary>Draws the sheet off the main thread when the window's size asks for a new one; until it is ready the old one
        /// (or an empty frame) shows.</summary>
        void DrawSheet()
        {
            float scale = RuntimeEnv.GUIScale; int w = (int)(sheetW * scale), h = (int)(sheetH * scale);
            if (drawing || (Drawing != null && drawn == (w, h, scale))) return;
            drawing = true;
            TyronThreadPool.QueueTask(() =>
            {
                GuideDrawing made = null;
                try { made = new GuideDrawing(Map, w, h, scale); }
                catch (Exception e) { capi.Logger.Error("[guide map] the sheet could not be drawn: {0}", e); }
                capi.Event.EnqueueMainThreadTask(() =>
                {
                    drawing = false;
                    if (made == null) return;
                    if (gone) { made.Dispose(); return; }
                    Drawing?.Dispose(); Drawing = made; drawn = (w, h, scale);
                    Sheet ??= new LoadedTexture(capi);
                    capi.Gui.LoadOrUpdateCairoTexture(made.Surface, true, ref Sheet);
                    (SingleComposer?.GetElement("sheet") as GuideSheet)?.Renew();
                    if (IsOpened()) DrawSheet();      // the window changed meanwhile
                }, "realworldassets-guide");
            }, "realworldassets-guide");
        }

        bool gone;
        public override void Dispose()
        {
            gone = true; base.Dispose();
            foreach (GuideRow r in rows) r.Dispose();
            SingleComposer?.Dispose(); Drawing?.Dispose(); Drawing = null; Sheet?.Dispose(); Sheet = null;
        }

        // ------------------------------------------------------------------ the list

        void OnSearch(string t) { if (t == text) return; text = t; Fill(); }

        void OnTab(int i) { group = i == 0 ? null : groups[i - 1]; Place = -1; Fill(); }

        /// <summary>What the list shows: a group's things or the places, narrowed by the search; a picked place's things under a
        /// way back; on the first tab a search goes through everything.</summary>
        void Fill()
        {
            foreach (GuideRow r in rows) r.Dispose();
            rows.Clear();
            void Things(IEnumerable<int> l) { foreach (int i in l) rows.Add(new GuideRow(this) { Entry = i, Place = Map.Entries[i].Place }); }
            if (group != null) Things(GuideSearch.Find(Map, text, group));
            else if (Place >= 0 && text == "") { rows.Add(new GuideRow(this) { Back = true, Place = Place }); Things(GuideSearch.Find(Map, "", null, Place)); }
            else
            {
                foreach (int i in GuideSearch.FindPlaces(Map, text)) rows.Add(new GuideRow(this) { Place = i });
                if (text.Trim() != "") Things(GuideSearch.Find(Map, text));
            }
            if (rows.Count == 0) rows.Add(new GuideRow(this) { None = true });
            var list = (GuiElementFlatList)SingleComposer?.GetElement("list"); if (list == null) return;
            list.CalcTotalHeight();
            var bar = SingleComposer.GetScrollbar("bar");
            bar.SetHeights((float)list.Bounds.fixedHeight, (float)list.insideBounds.fixedHeight);
            bar.CurrentYPosition = 0; OnScroll(0);
        }

        void OnScroll(float y)
        {
            var list = (GuiElementFlatList)SingleComposer?.GetElement("list"); if (list == null) return;
            list.insideBounds.fixedY = 3 - y; list.insideBounds.CalcWorldBounds();
        }

        /// <summary>Whether a pixel is on the list's visible part.</summary>
        internal bool OverList(int x, int y) => SingleComposer?.GetElement("list")?.Bounds.ParentBounds.PointInside(x, y) == true;

        void OnRow(int i)
        {
            if (i < 0 || i >= rows.Count) return;
            var r = (GuideRow)rows[i];
            if (r.None) return;
            if (r.Back) { Place = -1; Fill(); }
            else if (r.Entry >= 0) { Entry = Entry == r.Entry ? -1 : r.Entry; }
            else PickPlace(r.Place);
            said = null; Say();
        }

        /// <summary>A place picked in the list or on the map: what is in it.</summary>
        internal void PickPlace(int place)
        {
            bool same = Place == place && group == null && text == "";
            Place = same ? -1 : place; group = null; text = "";
            SingleComposer.GetTextInput("search").SetValue("");
            Tabs.SetValue(0, false);
            Fill(); said = null; Say();
        }

        // ------------------------------------------------------------------ each frame

        public override void OnRenderGUI(float dt)
        {
            if (window != (capi.Render.FrameWidth, capi.Render.FrameHeight, RuntimeEnv.GUIScale)) Compose();
            RowHover = -1;
            base.OnRenderGUI(dt);
            Hover = RowHover;
            if ((since += dt) > 0.25f) { since = 0; Say(); }
        }

        /// <summary>The words under the list: where the picked thing (or place) is and how to get there, else where the player is.</summary>
        void Say()
        {
            if (SingleComposer == null) return;
            var pos = capi.World.Player.Entity.Pos; string head, foot;
            if (Entry >= 0)
            {
                var e = Map.Entries[Entry]; head = e.Name;
                foot = (e.Place >= 0 ? Title(Map.Places[e.Place]) + "\n" : "") + Way(e.X + 0.5 - pos.X, e.Z + 0.5 - pos.Z);
            }
            else if (Place >= 0)
            {
                var p = Map.Places[Place]; head = p.Name;
                foot = (string.IsNullOrEmpty(p.Note) ? "" : p.Note + "\n") + Way(p.X + 0.5 - pos.X, p.Z + 0.5 - pos.Z);
            }
            else
            {
                int at = Drawing == null ? -1 : Under(pos.X, pos.Z);
                head = L("here");
                if (at >= 0) foot = Title(Map.Places[at]);
                else
                {
                    var p = Map.Places.Count == 0 ? null : Map.Places.OrderBy(q => Math.Pow(q.X - pos.X, 2) + Math.Pow(q.Z - pos.Z, 2)).First();
                    foot = p == null ? "" : L("nearest", p.Name) + "\n" + Way(p.X + 0.5 - pos.X, p.Z + 0.5 - pos.Z);
                }
            }
            if (head + foot == said) return;
            said = head + foot;
            SingleComposer.GetDynamicText("head").SetNewText(head); SingleComposer.GetDynamicText("foot").SetNewText(foot);
        }

        int Under(double x, double z) { var (px, py) = Drawing.At(x, z); return Drawing.AreaPlace(px, py); }

        internal static string Title(GuidePlace p) => p.Number > 0 ? L("numbered", p.Number, p.Name) : p.Name;

        static string Way(double east, double south)
        {
            int d = GuideSearch.Blocks(east, south);
            return d < 5 ? L("way-near") : L("way", d, L("dir-" + GuideSearch.Direction(east, south)));
        }

        /// <summary>What the mouse is told over the sheet (null nothing).</summary>
        internal void Tell(string t)
        {
            var hover = SingleComposer.GetHoverText("hover");
            if (t == null) { hover.SetVisible(false); return; }
            if (t != told) { told = t; hover.SetNewText(t); }
            hover.SetVisible(true);
        }
        string told;

        internal string About(int place)
        {
            var p = Map.Places[place]; int n = Map.Entries.Count(e => e.Place == place);
            return Title(p) + (string.IsNullOrEmpty(p.Note) ? "" : "\n" + p.Note) + (n > 0 ? "\n" + L(n == 1 ? "count-one" : "count", n) : "");
        }

        /// <summary>The inventory key closes the map as Escape does, unless the search is being typed in.</summary>
        public override void OnKeyDown(KeyEvent args)
        {
            base.OnKeyDown(args);
            if (args.Handled || !IsOpened()) return;
            if (capi.Input.GetHotKeyByCode("inventorydialog") is { } key && key.DidPress(args, capi.World, capi.World.Player, true)) { TryClose(); args.Handled = true; }
        }
    }

    /// <summary>A line of the list: a place (its number, name and note), a thing (its place's number, its name and place), the way
    /// back to the places, or the word that nothing was found. Its picture is drawn when it first shows.</summary>
    sealed class GuideRow : IFlatListItem
    {
        readonly GuideDialog dlg;
        public int Place = -1, Entry = -1;
        public bool Back, None;
        LoadedTexture tex; bool lit;

        public GuideRow(GuideDialog dlg) => this.dlg = dlg;
        public bool Visible => true;
        public void Dispose() { tex?.Dispose(); tex = null; }

        public void RenderListEntryTo(ICoreClientAPI capi, float dt, double x, double y, double w, double h)
        {
            bool on = Entry >= 0 && dlg.Entry == Entry;
            if (tex == null || on != lit) { Dispose(); lit = on; Draw(capi, (int)w, (int)h); }
            y -= GuiElement.scaled(8);
            capi.Render.Render2DTexturePremultipliedAlpha(tex.TextureId, (int)x, (int)y, tex.Width, tex.Height);
            int mx = capi.Input.MouseX, my = capi.Input.MouseY;
            if (Place >= 0 && !Back && mx > x && mx <= x + w && my >= y && my < y + h && dlg.OverList(mx, my)) dlg.RowHover = Place;
        }

        void Draw(ICoreClientAPI capi, int w, int h)
        {
            double ui = RuntimeEnv.GUIScale;
            using var s = new ImageSurface(Format.Argb32, w, h); using var c = new Context(s);
            if (lit) { c.SetSourceRGBA(GuiStyle.DialogHighlightColor[0], GuiStyle.DialogHighlightColor[1], GuiStyle.DialogHighlightColor[2], 0.45); c.Paint(); }
            var p = Place < 0 ? null : dlg.Map.Places[Place]; double tx = 34 * ui;
            string name, note;
            if (None) { name = Lang.Get("realworldassets:guide-nothing"); note = Lang.Get("realworldassets:guide-nothing-note"); tx = 8 * ui; }
            else if (Back) { name = Lang.Get("realworldassets:guide-back"); note = GuideDialog.Title(p); Chevron(c, 17 * ui, h / 2.0, ui); }
            else if (Entry >= 0) { var e = dlg.Map.Entries[Entry]; name = e.Name; note = dlg.Place == Place || p == null ? Lang.Get("realworldassets:guide-tab-" + e.Group) : p.Name; }
            else { name = p.Name; note = p.Note; }
            if (p != null && !Back) GuideDrawing.Mark(c, p, 17 * ui, h / 2.0, ui);

            var big = CairoFont.WhiteSmallText().WithFontSize(16); var small = CairoFont.WhiteDetailText().WithFontSize(13);
            bool two = !string.IsNullOrEmpty(note);
            Line(c, big, name, tx, (two ? 16.5 : 25) * ui, w - tx - 4 * ui);
            small.Color = (double[])small.Color.Clone(); small.Color[3] = 0.62;
            if (two) Line(c, small, note, tx, 33 * ui, w - tx - 4 * ui);
            s.Flush(); tex = new LoadedTexture(capi); capi.Gui.LoadOrUpdateCairoTexture(s, true, ref tex);
        }

        static void Chevron(Context c, double x, double y, double ui)
        {
            c.MoveTo(x + 4 * ui, y - 7 * ui); c.LineTo(x - 4 * ui, y); c.LineTo(x + 4 * ui, y + 7 * ui);
            c.SetSourceRGBA(GuiStyle.DialogDefaultTextColor); c.LineWidth = 2.4 * ui; c.LineJoin = LineJoin.Round; c.LineCap = LineCap.Round; c.Stroke();
        }

        /// <summary>One line of text, cut with dots where it is too long.</summary>
        static void Line(Context c, CairoFont font, string t, double x, double y, double w)
        {
            font.SetupContext(c); c.SetSourceRGBA(font.Color);
            if (c.TextExtents(t).XAdvance > w) { while (t.Length > 1 && c.TextExtents(t + "...").XAdvance > w) t = t[..^1]; t = t.TrimEnd() + "..."; }
            c.MoveTo(x, y); c.ShowText(t);
        }
    }

    /// <summary>The sheet in the dialog, with what lives on it: the place lit up, the pin, the player.</summary>
    sealed class GuideSheet : GuiElement
    {
        readonly GuideDialog dlg;
        readonly Dictionary<int, LoadedTexture> lights = new();
        readonly LoadedTexture[] arrows = new LoadedTexture[48];
        LoadedTexture pin; double facing;

        public GuideSheet(ICoreClientAPI capi, ElementBounds bounds, GuideDialog dlg) : base(capi, bounds) => this.dlg = dlg;

        public override void ComposeElements(Context ctx, ImageSurface surface)
        {
            // the hollow the sheet lies in, seen round its torn edge and while it is drawn
            Bounds.CalcWorldBounds();
            ctx.SetSourceRGBA(0, 0, 0, 0.35); RoundRectangle(ctx, Bounds.drawX, Bounds.drawY, Bounds.InnerWidth, Bounds.InnerHeight, scaled(2)); ctx.Fill();
        }

        /// <summary>The sheet was drawn anew: what was cut to the old one goes.</summary>
        public void Renew() { Dim(); pin?.Dispose(); pin = null; for (int i = 0; i < arrows.Length; i++) { arrows[i]?.Dispose(); arrows[i] = null; } }

        void Dim() { foreach (var t in lights.Values) t.Dispose(); lights.Clear(); }

        LoadedTexture Make(int w, int h, Action<Context> draw)
        {
            using var s = new ImageSurface(Format.Argb32, w, h); using (var c = new Context(s)) draw(c);
            s.Flush(); var t = new LoadedTexture(api); api.Gui.LoadOrUpdateCairoTexture(s, true, ref t); return t;
        }

        void Put(LoadedTexture t, double x, double y, float z) => api.Render.Render2DTexturePremultipliedAlpha(t.TextureId, (int)Math.Round(Bounds.renderX + x), (int)Math.Round(Bounds.renderY + y), t.Width, t.Height, z);

        public override void RenderInteractiveElements(float dt)
        {
            var d = dlg.Drawing; if (d == null || dlg.Sheet == null) return;
            if (d.W != (int)Bounds.InnerWidth && Math.Abs(d.W - Bounds.InnerWidth) > 2) return;   // drawn for another size: the new one is on its way
            Put(dlg.Sheet, 0, 0, 50);
            double mx = api.Input.MouseX - Bounds.renderX, my = api.Input.MouseY - Bounds.renderY;
            bool over = IsPositionInside(api.Input.MouseX, api.Input.MouseY);
            int under = over ? d.PlaceAt(mx, my) : -1, light = under >= 0 ? under : dlg.Hover;
            if (light < 0) light = dlg.Entry >= 0 ? dlg.Map.Entries[dlg.Entry].Place : dlg.Place;
            if (light >= 0)
            {
                if (!lights.TryGetValue(light, out var t))
                {
                    if (lights.Count > 7) Dim();
                    lights[light] = t = Make(d.W, d.H, c => d.Highlight(c, light));
                }
                Put(t, 0, 0, 51);
            }

            double ui = Math.Max(d.Ui, scaled(0.75)); string tell = under >= 0 ? dlg.About(under) : null;
            if (dlg.Entry >= 0)
            {
                var e = dlg.Map.Entries[dlg.Entry]; var (x, y) = d.At(e.X + 0.5, e.Z + 0.5); double w = 26 * ui, h = 37 * ui;
                pin ??= Make((int)w, (int)h, c => GuideDrawing.Pin(c, w, h));
                Put(pin, x - w / 2, y - h + 2 * ui, 53);
                if (over && Math.Abs(mx - x) < w / 2 && my < y + 2 * ui && my > y - h) tell = e.Name;
            }
            {
                // the player: where they stand, or on the frame's edge on their side when they are off the sheet
                var pos = api.World.Player.Entity.Pos; var (x, y) = d.At(pos.X, pos.Z); double m = 19 * ui, s = 30 * ui;
                x = Math.Clamp(x, m, d.W - m); y = Math.Clamp(y, m, d.H - m);
                var look = pos.GetViewVector(); if (look.X * look.X + look.Z * look.Z > 1e-4) facing = Math.Atan2(look.X, -look.Z);
                int k = ((int)Math.Round(facing / (2 * Math.PI) * arrows.Length) % arrows.Length + arrows.Length) % arrows.Length;
                arrows[k] ??= Make((int)s, (int)s, c => { c.Translate(s / 2, s / 2); c.Rotate(k * 2 * Math.PI / arrows.Length); c.Translate(-s / 2, -s / 2); GuideDrawing.Arrow(c, s); });
                Put(arrows[k], x - s / 2, y - s / 2, 54);
                if (over && Math.Abs(mx - x) < s / 2 && Math.Abs(my - y) < s / 2) tell = Lang.Get("realworldassets:guide-here");
            }
            dlg.Tell(tell);
        }

        public override void OnMouseDownOnElement(ICoreClientAPI capi, MouseEvent args)
        {
            base.OnMouseDownOnElement(capi, args);
            if (dlg.Drawing == null) return;
            int p = dlg.Drawing.PlaceAt(args.X - Bounds.renderX, args.Y - Bounds.renderY); if (p < 0) return;
            capi.Gui.PlaySound("menubutton_press"); dlg.PickPlace(p);
        }

        public override void Dispose()
        {
            base.Dispose(); Renew();
        }
    }
}
