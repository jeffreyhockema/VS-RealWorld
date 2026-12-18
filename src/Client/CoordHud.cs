using System;
using System.Globalization;
using System.Linq;
using RealWorld.Net;
using Vintagestory.API.Client;
using Vintagestory.API.Config;

namespace RealWorld.Client
{
    /// <summary>
    /// The coordinate box, top left: "44.5646° N, 123.2620° W · 72 m" (latitude and longitude worked out here, four times a
    /// second; the real ground elevation from the server), then the nearest named place and the vegetation class (from the
    /// server about once a second). Vanilla puts nothing in the top left in play except the debug screen (Ctrl+F3), which
    /// has its own coordinates: the box steps aside while it is open.
    /// </summary>
    public class HudRealWorldCoords : HudElement
    {
        readonly RealWorldUi ui;
        long listener;
        string text = "";
        double width;
        int lines;
        /// <summary>The coloured state lines under the box ("no map data", "open sea", "N km to the edge"), and their colour.</summary>
        string stateText = "";
        int stateLines;
        double[] stateColor = NoDataColor;
        static readonly double[] NoDataColor = { 1.0, 0.78, 0.35, 1 };
        static readonly double[] OpenSeaColor = { 0.55, 0.82, 1.0, 1 };
        static readonly double[] EdgeColor = { 1.0, 0.55, 0.4, 1 };
        /// <summary>A world's edge this near (km) is announced.</summary>
        const double EdgeWarnKm = 5;
        bool hiddenForDebug;
        /// <summary>The debug screen's type, once seen (compared by type afterwards, not by name every tick).</summary>
        Type debugScreen;
        /// <summary>Per line: its length and the width measured for it, so a line is measured again only when its length changes.</summary>
        int[] measuredLen = Array.Empty<int>();
        double[] measuredWidth = Array.Empty<double>();

        public HudRealWorldCoords(ICoreClientAPI capi, RealWorldUi ui) : base(capi)
        {
            this.ui = ui;
        }

        // a read-only overlay: never takes clicks, hovers or keys
        public override bool ShouldReceiveMouseEvents() => false;
        public override bool Focusable => false;
        public override string ToggleKeyCombinationCode => null;

        static CairoFont Font() => CairoFont.WhiteDetailText();

        void Compose()
        {
            var font = Font();
            double lineHeight = capi.Gui.Text.GetLineHeight(font) / RuntimeEnv.GUIScale;
            ElementBounds textBounds = ElementBounds.Fixed(0, 0, width, lineHeight * lines + 2);
            ElementBounds stateBounds = ElementBounds.Fixed(0, lineHeight * lines + 2, width, lineHeight * Math.Max(1, stateLines) + 2);
            ElementBounds inner = ElementBounds.Fixed(0, 0, width, lineHeight * (lines + stateLines) + 2 + (stateLines > 0 ? 2 : 0));
            inner.WithChildren(textBounds, stateBounds);
            ElementBounds bgBounds = inner.ForkBoundingParent(7, 4, 7, 3);
            var stateFont = Font().WithColor(stateColor);
            ElementBounds dialogBounds = bgBounds.ForkBoundingParent().WithAlignment(EnumDialogArea.LeftTop)
                .WithFixedAlignmentOffset(GuiStyle.DialogToScreenPadding, GuiStyle.DialogToScreenPadding);
            SingleComposer?.Dispose();
            SingleComposer = capi.Gui.CreateCompo("realworld-coordhud", dialogBounds)
                .AddGameOverlay(bgBounds)
                .AddDynamicText(text, font, textBounds, "text")
                .AddDynamicText(stateText, stateFont, stateBounds, "state")
                .Compose();
        }

        public override void OnGuiOpened()
        {
            base.OnGuiOpened();
            Update(0);
            listener = capi.Event.RegisterGameTickListener(Update, 250);
        }

        public override void OnGuiClosed()
        {
            base.OnGuiClosed();
            capi.Event.UnregisterGameTickListener(listener);
        }

        public override void OnRenderGUI(float deltaTime)
        {
            if (hiddenForDebug) return;
            base.OnRenderGUI(deltaTime);
        }

        void Update(float dt)
        {
            var player = capi.World.Player?.Entity;
            if (player == null) return;
            hiddenForDebug = false;
            foreach (var g in capi.Gui.OpenedGuis)
            {
                var t = g.GetType();
                if (debugScreen != null ? t == debugScreen : t.Name == "HudDebugScreen")
                {
                    debugScreen = t;
                    hiddenForDebug = true;
                    break;
                }
            }
            string next = Text(player.Pos.X, player.Pos.Z);
            string nextState = State(player.Pos.X, player.Pos.Z, out double[] color);
            if (next == text && nextState == stateText && ReferenceEquals(color, stateColor) && SingleComposer != null) return;
            text = next;
            bool colorChanged = !ReferenceEquals(color, stateColor);
            stateText = nextState;
            stateColor = color;
            string[] parts = text.Split('\n');
            string[] stateParts = stateText.Length == 0 ? Array.Empty<string>() : stateText.Split('\n');
            int newStateLines = stateParts.Length;
            var font = Font();
            // (the state lines are measured with the rest)
            parts = parts.Concat(stateParts).ToArray();
            if (measuredLen.Length != parts.Length) { measuredLen = new int[parts.Length]; measuredWidth = new double[parts.Length]; Array.Fill(measuredLen, -1); }
            double w = 0;
            for (int i = 0; i < parts.Length; i++)
            {
                if (measuredLen[i] != parts[i].Length) { measuredWidth[i] = TextWidth(font, parts[i]); measuredLen[i] = parts[i].Length; }
                w = Math.Max(w, measuredWidth[i]);
            }
            w += 4;
            // composed again only when the box must grow, shrink a good deal, or gain or lose a line
            int mainLines = parts.Length - newStateLines;
            if (SingleComposer == null || mainLines != lines || newStateLines != stateLines || colorChanged || w > width || w < width - 40)
            {
                width = Math.Max(120, w);
                lines = mainLines;
                stateLines = newStateLines;
                Compose();
            }
            else
            {
                SingleComposer.GetDynamicText("text").SetNewText(text);
                SingleComposer.GetDynamicText("state").SetNewText(stateText);
            }
        }

        /// <summary>The width (unscaled) a line needs to stay on one line: the narrowest box it does not wrap in, to 2 px.</summary>
        double TextWidth(CairoFont font, string s)
        {
            if (string.IsNullOrEmpty(s)) return 0;
            double lo = 0, hi = 1200;
            while (hi - lo > 2)
            {
                double mid = (lo + hi) / 2;
                if (capi.Gui.Text.GetQuantityTextLines(font, s, GuiElement.scaled(mid)) > 1) lo = mid; else hi = mid;
            }
            return Math.Ceiling(hi);
        }

        /// <summary>
        /// The coloured lines under the box: "no map data" (inside the radius, but the data has nothing here: amber), "open
        /// sea" (beyond the radius: blue), and "N km to the edge" within <see cref="EdgeWarnKm"/> of the world's edge.
        /// </summary>
        string State(double x, double z, out double[] color)
        {
            color = NoDataColor;
            var info = ui.Info;
            var st = ui.Status;
            if (info == null) return "";
            var inv = CultureInfo.InvariantCulture;
            var sb = new System.Text.StringBuilder();
            double dx = x - info.MapSizeX / 2.0, dz = z - info.MapSizeZ / 2.0;
            bool beyond = Math.Sqrt(dx * dx + dz * dz) > info.RadiusKm * 1000;
            if (st != null && !st.InData)
            {
                sb.Append(Lang.Get(beyond ? "realworld:ui-hud-open-sea" : "realworld:ui-hud-no-data"));
                color = beyond ? OpenSeaColor : NoDataColor;
            }
            double edgeKm = Math.Min(Math.Min(x, info.MapSizeX - x), Math.Min(z, info.MapSizeZ - z)) / 1000;
            if (edgeKm < EdgeWarnKm)
            {
                if (sb.Length > 0) sb.Append('\n');
                sb.Append(edgeKm < 0.05 ? Lang.Get("realworld:ui-hud-at-edge") : Lang.Get("realworld:ui-hud-edge", edgeKm.ToString(edgeKm < 1 ? "0.0" : "0", inv)));
                if (sb.ToString().IndexOf('\n') < 0 && st != null && st.InData) color = EdgeColor;
            }
            return sb.ToString();
        }

        string Text(double x, double z)
        {
            if (!ui.ToGeo(x, z, out double lat, out double lon)) return "";
            var inv = CultureInfo.InvariantCulture;
            string line = string.Format(inv, "{0:0.0000}° {1}, {2:0.0000}° {3}", Math.Abs(lat), lat >= 0 ? "N" : "S", Math.Abs(lon), lon >= 0 ? "E" : "W");
            var st = ui.Status;
            if (st != null && st.InData) line += string.Format(inv, " · {0:0} m", st.ElevationM);
            if (st?.Place != null)
            {
                line += "\n" + (st.PlaceKm < 1.5
                    ? Lang.Get("realworld:ui-hud-near", st.Place)
                    : Lang.Get("realworld:ui-hud-near-km", st.Place, st.PlaceKm.ToString(st.PlaceKm < 10 ? "0.0" : "0", inv), st.PlaceDirection));
            }
            if (!string.IsNullOrEmpty(st?.Vegetation)) line += "\n" + st.Vegetation;
            return line;
        }
    }
}
