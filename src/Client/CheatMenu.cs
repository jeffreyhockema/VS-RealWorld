using System;
using System.Collections.Generic;
using System.Globalization;
using System.Linq;
using RealWorld.Data;
using RealWorld.Net;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;

namespace RealWorld.Client
{
    /// <summary>
    /// The Real World cheat menu (F8 or /rw menu, for players in creative mode or with server admin rights). Every button
    /// sends a <see cref="UiAction"/>; the server checks the player again and carries it out (src/Net/UiActions.cs), and
    /// the replies show in chat. Only night vision acts on this client alone. The Extras tab holds
    /// the add-on mods' buttons (RealWorldUi.AddMenuButton, e.g. the Real World Asset Pack's zoo) and shows only when there are some.
    /// </summary>
    public class CheatMenu : GuiDialog
    {
        const double Width = 620, ButtonHeight = 26, Gap = 6, RowGap = 10, LineHeight = 18;
        const int PlaceColumns = 3, MaxPlaceRows = 8, MaxInfoLines = 16;
        // what the other rows, the title bar, the tabs, the footer and the screen margins take, in unscaled pixels (measured, with room to spare)
        const double TeleportFixed = 330, InfoFixed = 120, ChromeAllowance = 140;

        static readonly string[] TabKeys = { "teleport", "time", "player", "info", "extras" };
        static readonly string[] Months = { "jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec" };
        /// <summary>The teleport list's filters: a name and the place types it shows.</summary>
        static readonly (string Key, string[] Types)[] Filters =
        {
            ("all", null),
            ("towns", new[] { "city", "town" }),
            ("landmarks", new[] { "landmark", "park" }),
            ("peaks", new[] { "peak" }),
            ("water", new[] { "bay", "lake" }),
        };

        readonly RealWorldUi ui;
        // (the dialog lives for the session, so the tab and choices are still there when it opens again)
        int tab;
        int filter;
        int page;
        string location = "";
        long ticker;

        public CheatMenu(ICoreClientAPI capi, RealWorldUi ui) : base(capi)
        {
            this.ui = ui;
        }

        public override string ToggleKeyCombinationCode => null;

        static string L(string key, params object[] args) => Lang.Get("realworld:ui-" + key, args);

        public override void OnGuiOpened()
        {
            Compose();
            base.OnGuiOpened();
            if (tab == 3) RequestInfo();
            ticker = capi.Event.RegisterGameTickListener(_ => OnTick(), 2000);
        }

        public override void OnGuiClosed()
        {
            base.OnGuiClosed();
            capi.Event.UnregisterGameTickListener(ticker);
        }

        void OnTick()
        {
            // the game mode or role can change while the menu is open
            if (!RealWorldUi.MayCheat(capi.World.Player)) { TryClose(); return; }
            if (tab == 3) RequestInfo();
        }

        /// <summary>The server sent the World info tab's text.</summary>
        public void OnInfo()
        {
            if (!IsOpened() || tab != 3) return;
            SingleComposer?.GetDynamicText("info")?.SetNewText(ui.InfoText ?? "");
        }

        /// <summary>The height the menu may use, in unscaled pixels: at a large GUI scale on a small screen the menu is shorter
        /// (fewer places per page, fewer info lines) instead of running off the screen.</summary>
        double Room(double fixedRows) => capi.Render.FrameHeight / Math.Max(0.5, RuntimeEnv.GUIScale) - fixedRows - ChromeAllowance;

        /// <summary>The places shown per page column: as many rows as the screen has room for, within limits.</summary>
        int PlaceRows() => Math.Clamp((int)(Room(TeleportFixed) / (ButtonHeight + Gap)), 2, MaxPlaceRows);

        /// <summary>The Teleport tab's content height the last time it was composed (it is the tallest tab), in unscaled pixels.
        /// The other tabs are centred as if they were that tall, so every tab's top (and the tab row) stays in one place instead
        /// of jumping as the heights change. Anchored right-middle like before: a right-top anchor makes the game push its own
        /// coordinates box out of the way.</summary>
        double teleportHeight = -1;

        void RequestInfo() => ui.Send(new UiAction { Action = "info" });

        void Compose()
        {
            ElementBounds dialogBounds = ElementStdBounds.AutosizedMainDialog.WithAlignment(EnumDialogArea.RightMiddle)
                .WithFixedAlignmentOffset(-GuiStyle.DialogToScreenPadding, 0);
            ElementBounds bgBounds = ElementBounds.Fill.WithFixedPadding(GuiStyle.ElementToDialogPadding);
            bgBounds.BothSizing = ElementSizing.FitToChildren;
            ElementBounds tabBounds = ElementBounds.Fixed(0, -24, Width, 24);
            // the Extras tab only when an add-on has buttons
            int tabCount = HasExtras ? TabKeys.Length : TabKeys.Length - 1;
            if (tab >= tabCount) tab = 0;
            GuiTab[] tabs = TabKeys.Take(tabCount).Select((k, i) => new GuiTab { Name = L("tab-" + k), DataInt = i, Active = i == tab }).ToArray();

            var c = capi.Gui.CreateCompo("realworld-cheatmenu", dialogBounds)
                .AddShadedDialogBG(bgBounds)
                .AddDialogTitleBar(L("menu-title"), () => TryClose())
                .AddHorizontalTabs(tabs, tabBounds, OnTabClicked, CairoFont.WhiteSmallText(), CairoFont.WhiteSmallText().WithColor(GuiStyle.ActiveButtonTextColor), "tabs")
                .BeginChildElements(bgBounds);

            double y = GuiStyle.TitleBarHeight + 6;
            switch (tab)
            {
                case 0: y = ComposeTeleport(c, y); break;
                case 1: y = ComposeTime(c, y); break;
                case 2: y = ComposePlayer(c, y); break;
                case 3: y = ComposeInfo(c, y); break;
                default: y = ComposeExtras(c, y); break;
            }
            if (tab == 0) teleportHeight = y;
            else if (teleportHeight > 0) dialogBounds.fixedOffsetY = (y - teleportHeight) / 2;
            c.EndChildElements();
            c.GetHorizontalTabs("tabs").activeElement = tab;
            SingleComposer?.Dispose();
            SingleComposer = c.Compose();
            if (tab == 0)
            {
                var box = SingleComposer.GetTextInput("location");
                box?.SetPlaceHolderText(L("tp-location-placeholder"));
                box?.SetValue(location);
                SingleComposer.GetToggleButton("filter-" + filter)?.SetValue(true);
            }
        }

        /// <summary>Composes the menu again after the element whose handler asks for it has finished (not inside its event).</summary>
        void Recompose(Action after = null) => capi.Event.RegisterCallback(_ =>
        {
            if (!IsOpened()) return;
            Compose();
            after?.Invoke();
        }, 1);

        // ================= Tabs =================

        double ComposeTeleport(GuiComposer c, double y)
        {
            var info = ui.Info;
            var all = ui.ClientPlaces.All;
            // the Location box, as on the world form: coordinates or a place name; typing also narrows the list below
            y = Heading(c, L("tp-location"), y);
            c.AddTextInput(ElementBounds.Fixed(0, y, Width - 100, ButtonHeight), OnLocationChanged, CairoFont.WhiteSmallText(), "location")
                .AddSmallButton(L("tp-go"), () => { Go(); return true; }, ElementBounds.Fixed(Width - 90, y, 90, ButtonHeight));
            y += ButtonHeight + Gap;
            y = Note(c, L("tp-location-hint"), y);

            // the place types as one row of toggles, the chosen one pressed
            y = Heading(c, L("tp-places"), y + RowGap);
            // each as wide as its label needs, the row's spare width shared out evenly; the same font as the other buttons
            var filterFont = CairoFont.SmallButtonText();
            string[] filterLabels = Filters.Select(f => L("tp-filter-" + f.Key)).ToArray();
            double[] natural = filterLabels.Select(t => filterFont.GetTextExtents(t).Width / Math.Max(0.5, RuntimeEnv.GUIScale) + 24).ToArray();
            double room = Width - Gap * (Filters.Length - 1), spare = (room - natural.Sum()) / Filters.Length;
            var filterBounds = new ElementBounds[Filters.Length];
            double fx = 0;
            for (int k = 0; k < Filters.Length; k++)
            {
                double fw = spare >= 0 ? natural[k] + spare : natural[k] * room / natural.Sum();
                filterBounds[k] = ElementBounds.Fixed(fx, y, fw, ButtonHeight);
                fx += fw + Gap;
            }
            c.AddTextToggleButtons(filterLabels, filterFont, i => { filter = i; page = 0; Recompose(); }, filterBounds, "filter");
            y += ButtonHeight + Gap;

            // the places in this world (the whole curated list for the states it reaches), narrowed by the type and the Location box
            bool coords = WorldParams.TryParseLatLon(location, out _, out _);
            bool sameList = SameList(info, all.Select(p => p.Name));
            var types = Filters[filter].Types;
            var shown = Enumerable.Range(0, all.Count)
                .Where(i => Available(info, sameList, i))
                .Where(i => types == null || types.Contains(all[i].Type))
                .Where(i => coords || location.Trim().Length == 0 || all[i].Name.IndexOf(location.Trim(), StringComparison.OrdinalIgnoreCase) >= 0)
                .OrderBy(i => all[i].Name, StringComparer.OrdinalIgnoreCase)
                .ToList();
            // the state after the name, as the world form's Start at list shows it, when the list reaches more than one state
            bool states = shown.Select(i => all[i].State).Distinct().Count() > 1;
            int placeRows = PlaceRows();
            int perPage = PlaceColumns * placeRows;
            int pages = Math.Max(1, (shown.Count + perPage - 1) / perPage);
            page = Math.Clamp(page, 0, pages - 1);
            var buttons = shown.Skip(page * perPage).Take(perPage).Select(i =>
            {
                var pl = all[i];
                string label = states && pl.State != null ? pl.Name + " (" + pl.State + ")" : pl.Name;
                string hover = string.Format(CultureInfo.InvariantCulture, "{0} ({1}): {2:0.0000}, {3:0.0000}", pl.Name, L("type-" + pl.Type), pl.Lat, pl.Lon)
                    + (string.IsNullOrEmpty(pl.ArriveNote) ? "" : "\n" + L("tp-arrive", pl.ArriveNote));
                return new Button(label, () => Act("tp", null, null, pl.ArriveLat, pl.ArriveLon), hover);
            }).ToArray();
            double listTop = y;
            if (buttons.Length == 0) Note(c, L(coords ? "tp-coords-ready" : location.Trim().Length > 0 ? "tp-none-go" : "tp-none"), y);
            ButtonGrid(c, y, buttons, PlaceColumns);
            y = listTop + placeRows * (ButtonHeight + Gap);
            if (pages > 1)
                c.AddSmallButton("<", () => { page--; Recompose(); return true; }, ElementBounds.Fixed(0, y, 40, ButtonHeight))
                    .AddStaticText(L("tp-page", page + 1, pages, shown.Count), CairoFont.WhiteSmallText(), EnumTextOrientation.Center, ElementBounds.Fixed(46, y + 4, 200, ButtonHeight))
                    .AddSmallButton(">", () => { page++; Recompose(); return true; }, ElementBounds.Fixed(252, y, 40, ButtonHeight));
            else c.AddStaticText(L(shown.Count == 1 ? "tp-count-one" : "tp-count", shown.Count), CairoFont.WhiteSmallText(), ElementBounds.Fixed(0, y + 4, 300, ButtonHeight));
            y += ButtonHeight + Gap;

            return ButtonGrid(c, y + RowGap, new[]
            {
                B("tp-spawn-button", "spawn", hover: L("tp-spawn-hover")),
                B("tp-random-button", "random", hover: L("tp-random-hover")),
            }, 2);
        }

        /// <summary>Whether the server's place flags go by this client's own list (the same names in the same order). When not (another
        /// version, another mod's places file), the flags cannot be matched by index and every place counts as available.</summary>
        internal static bool SameList(UiWorldInfo info, IEnumerable<string> names) => info == null || info.PlacesHash == 0 || info.PlacesHash == Places.ListHash(names);

        static bool Available(UiWorldInfo info, bool sameList, int i) => info?.PlaceAvailable == null || !sameList || i >= info.PlaceAvailable.Length || info.PlaceAvailable[i];

        void OnLocationChanged(string text)
        {
            text ??= "";
            if (text == location) return;
            location = text;
            page = 0;
            // composing again makes a new box: give it the focus back
            Recompose(() =>
            {
                var input = SingleComposer.GetTextInput("location");
                if (input != null) SingleComposer.FocusElement(input.TabIndex);
            });
        }

        /// <summary>Go: coordinates teleport there; a name goes to the server, which looks it up as the world form does (a
        /// curated place, else any GNIS name in the three states).</summary>
        void Go()
        {
            string text = location.Trim();
            if (text.Length == 0) { capi.ShowChatMessage(L("tp-empty")); return; }
            if (WorldParams.TryParseLatLon(text, out double lat, out double lon)) Act("tp", null, null, lat, lon);
            else Act("tpname", text);
        }

        /// <summary>The box's place name lags a teleport by up to a second: ask for a fresh status once the reply is in.</summary>
        void StatusSoon()
        {
            capi.Event.RegisterCallback(_ => ui.RequestStatus(), 700);
            capi.Event.RegisterCallback(_ => ui.RequestStatus(), 2500);
        }

        double ComposeTime(GuiComposer c, double y)
        {
            y = Heading(c, L("time-of-day"), y);
            y = ButtonGrid(c, y, new[]
            {
                B("time-dawn", "time", "dawn"), B("time-morning", "time", "morning"), B("time-noon", "time", "noon"),
                B("time-afternoon", "time", "afternoon"), B("time-dusk", "time", "dusk"), B("time-night", "time", "night"),
            }, 6);
            y = ButtonGrid(c, y, new[]
            {
                B("time-stop", "timestop", hover: L("time-stop-hover")),
                B("time-resume", "timeresume"),
            }, 2);
            y = Heading(c, L("time-month"), y + RowGap);
            y = ButtonGrid(c, y, Months.Select(m => new Button(L("month-" + m), () => Act("month", m))).ToArray(), 6);
            y = Heading(c, L("weather"), y + RowGap);
            y = ButtonGrid(c, y, new[]
            {
                B("weather-clear", "weather", "clear"), B("weather-cloudy", "weather", "cloudy"), B("weather-rain", "weather", "rain"),
                B("weather-fog", "weather", "fog"), B("weather-auto", "weather", "auto", hover: L("weather-auto-hover")),
            }, 5);
            return y;
        }

        double ComposePlayer(GuiComposer c, double y)
        {
            y = Heading(c, L("player-mode"), y);
            y = ButtonGrid(c, y, new[]
            {
                B("player-creative", "gamemode", "creative"),
                B("player-survival", "gamemode", "survival", hover: L("player-survival-hover")),
                B("player-spectator", "gamemode", "spectator"),
            }, 3);
            y = Heading(c, L("player-abilities"), y + RowGap);
            y = ButtonGrid(c, y, new[]
            {
                B("player-fly", "fly", hover: L("player-fly-hover")),
                B("player-heal", "heal"),
                new Button(L(ui.NightVisionOn ? "player-nightvision-off" : "player-nightvision-on"), () => { ui.NightVisionOn = !ui.NightVisionOn; Recompose(); }, L("player-nightvision-hover")),
            }, 3);
            return y;
        }

        double ComposeInfo(GuiComposer c, double y)
        {
            y = Heading(c, L("info-here"), y);
            double h = Math.Clamp((int)(Room(InfoFixed) / LineHeight), 6, MaxInfoLines) * LineHeight;
            c.AddDynamicText(ui.InfoText ?? L("info-wait"), CairoFont.WhiteDetailText(), ElementBounds.Fixed(0, y, Width, h), "info");
            y += h + Gap;
            return ButtonGrid(c, y, new[]
            {
                new Button(L("info-refresh"), RequestInfo),
                B("info-column", "column", hover: L("info-column-hover")),
            }, 3);
        }

        bool HasExtras => ui.Info?.ButtonIds?.Length > 0;

        /// <summary>The add-on mods' buttons, under their headings in the order they were added.</summary>
        double ComposeExtras(GuiComposer c, double y)
        {
            var info = ui.Info;
            string[] ids = info?.ButtonIds ?? Array.Empty<string>();
            if (ids.Length == 0) return Note(c, L("extras-none"), y);
            static string At(string[] a, int i) => a != null && i < a.Length ? a[i] : null;
            bool first = true;
            foreach (var section in Enumerable.Range(0, ids.Length).GroupBy(i => At(info.ButtonSections, i) ?? ""))
            {
                if (section.Key.Length > 0) y = Heading(c, Lang.Get(section.Key), first ? y : y + RowGap);
                first = false;
                y = ButtonGrid(c, y, section.Select(i =>
                {
                    string id = ids[i], hover = At(info.ButtonHovers, i);
                    return new Button(Lang.Get(At(info.ButtonLabels, i) ?? id), () => Act("addon", id), string.IsNullOrEmpty(hover) ? null : Lang.Get(hover));
                }).ToArray(), 3);
            }
            return y;
        }

        // ================= Helpers =================

        readonly record struct Button(string Label, Action OnClick, string Hover = null);

        Button B(string labelKey, string action, string arg = null, string hover = null) => new(L(labelKey), () => Act(action, arg), hover);

        void Act(string action, string arg = null, string arg2 = null, double a = 0, double b = 0)
        {
            ui.Send(new UiAction { Action = action, Arg = arg, Arg2 = arg2, A = a, B = b });
            if (action is "tp" or "tpname" or "spawn" or "random") StatusSoon();
        }

        static double Heading(GuiComposer c, string text, double y)
        {
            c.AddStaticText(text, CairoFont.WhiteSmallishText(), ElementBounds.Fixed(0, y, Width, 24));
            return y + 26;
        }

        double Note(GuiComposer c, string text, double y)
        {
            var font = CairoFont.WhiteDetailText();
            int n = Math.Max(1, capi.Gui.Text.GetQuantityTextLines(font, text, GuiElement.scaled(Width)));
            c.AddStaticText(text, font, ElementBounds.Fixed(0, y, Width, LineHeight * n + 2));
            return y + LineHeight * n + Gap;
        }

        double ButtonGrid(GuiComposer c, double y, Button[] buttons, int columns)
        {
            double w = (Width - Gap * (columns - 1)) / columns;
            for (int i = 0; i < buttons.Length; i++)
            {
                var onClick = buttons[i].OnClick;
                double x = i % columns * (w + Gap), top = y + i / columns * (ButtonHeight + Gap);
                c.AddSmallButton(Fit(buttons[i].Label, w - 14), () => { onClick(); return true; }, ElementBounds.Fixed(x, top, w, ButtonHeight));
                if (buttons[i].Hover != null) c.AddAutoSizeHoverText(buttons[i].Hover, CairoFont.WhiteDetailText(), 360, ElementBounds.Fixed(x, top, w, ButtonHeight));
            }
            int rows = (buttons.Length + columns - 1) / columns;
            return y + rows * (ButtonHeight + Gap);
        }

        /// <summary>A button label cut to fit its button, with an ellipsis (the hover text keeps the full name).</summary>
        string Fit(string label, double width)
        {
            var font = CairoFont.SmallButtonText();
            double box = GuiElement.scaled(width);
            if (capi.Gui.Text.GetQuantityTextLines(font, label, box) <= 1) return label;
            int n = label.Length - 1;
            while (n > 1 && capi.Gui.Text.GetQuantityTextLines(font, label.Substring(0, n).TrimEnd() + "…", box) > 1) n--;
            return label.Substring(0, n).TrimEnd() + "…";
        }

        void OnTabClicked(int index)
        {
            tab = index;
            Compose();
            if (tab == 3) RequestInfo();
        }
    }
}
