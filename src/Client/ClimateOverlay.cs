using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Text;
using RealWorld.ClimateRules;
using RealWorld.Net;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorld.Client
{
    /// <summary>
    /// The client's half of the world map's climate overlay (the server's is src/Climate/ClimateOverlayServer.cs): two
    /// map layers, "Real climate: temperature" and "Real climate: precipitation", each a semi-transparent raster over the
    /// map, off until its tab is switched on in the map's list of layers (or with .rwclimate temp|precip|off). Hovering
    /// shows the climate under the mouse. Real World worlds only: in other worlds nothing is registered.
    /// Colours (dataviz skill): temperature is diverging, the palette's blues and reds around a neutral grey at 10 °C
    /// (−5 to 20 °C); precipitation is the palette's blue ramp, light (dry) to dark (wet), on a log scale (150 to 4,000 mm).
    /// </summary>
    public class ClimateOverlay : ModSystem
    {
        public const string TempCode = "realworld-climate-temp", PrecipCode = "realworld-climate-precip";

        // ---- the data, shared by both layers
        public static int Width, Height, CellBlocks;
        public static ushort[] Temp, Precip;
        public static int Version;

        public override bool ShouldLoad(EnumAppSide forSide) => true;

        public override void StartClientSide(ICoreClientAPI api)
        {
            if (api.World.Config?.GetBool(WorldParams.ActiveKey, false) != true) return;
            var maps = api.ModLoader.GetModSystem<WorldMapManager>();
            if (maps == null) return;
            maps.RegisterMapLayer<TempLayer>(TempCode, 0.91);
            maps.RegisterMapLayer<PrecipLayer>(PrecipCode, 0.92);
            DrawAfterChunks(maps.MapLayerRegistry);
            Width = Height = 0; Temp = Precip = null; Version++;
            api.Network.GetChannel(ClimateOverlayServer.Channel).SetMessageHandler<ClimateRaster>(r => OnRaster(r, Mod.Logger));
            // Real World: climate overlay (unbound by default; Settings, Controls): off, temperature, precipitation, off, ...
            api.Input.RegisterHotKey("realworldclimate", Lang.Get("realworld:climate-hotkey"), GlKeys.Unknown, HotkeyType.GUIOrOtherControls);
            api.Input.SetHotKeyHandler("realworldclimate", _ =>
            {
                var ls = maps.MapLayers.OfType<ClimateLayer>().ToList();
                bool t = ls.OfType<TempLayer>().Any(l => l.Active), p = ls.OfType<PrecipLayer>().Any(l => l.Active);
                foreach (var l in ls) l.Active = !t && !p ? l is TempLayer : t && l is PrecipLayer;
                maps.worldMapDlg?.Recompose();
                Mod.Logger.Notification("Real World: climate overlay {0}.", !t && !p ? "temperature" : t ? "precipitation" : "off");
                return true;
            });
            api.ChatCommands.Create("rwclimate")
                .WithDescription("Show the Real World climate overlay on the world map: temp, precip or off")
                .WithArgs(api.ChatCommands.Parsers.OptionalWord("which"))
                .HandleWith(a =>
                {
                    Mod.Logger.Notification("Real World: .rwclimate {0}, {1} layers.", a.Parsers[0].GetValue(), maps.MapLayers.OfType<ClimateLayer>().Count());
                    string which = (a.Parsers[0].GetValue() as string ?? "").ToLowerInvariant();
                    if (which.Length > 0 && !which.StartsWith("t") && !which.StartsWith("p") && which != "off")
                        return TextCommandResult.Error(".rwclimate temp, precip or off");
                    foreach (var l in maps.MapLayers.OfType<ClimateLayer>())
                        l.Active = which.StartsWith("t") ? l is TempLayer : which.StartsWith("p") ? l is PrecipLayer : false;
                    // the map's tab strip follows the layers when it is composed again
                    maps.worldMapDlg?.Recompose();
                    return TextCommandResult.Success(Lang.Get("realworld:climate-cmd", Temp == null ? "(data has not arrived)" : which));
                });
        }

        /// <summary>
        /// Puts our layers right after the chunk layer, so they draw under the waypoints and players: the game makes the layers in
        /// the registry's order when the level is ready, and draws them in that order. Only the registry may be reordered, and
        /// only before then: the map's own thread loops over the list of made layers all the time, and changing that list (as
        /// this did 300 ms after joining) crashed the game whenever the thread was in the loop.
        /// </summary>
        public static void DrawAfterChunks(Dictionary<string, Type> registry)
        {
            static bool Ours(KeyValuePair<string, Type> e) => e.Key == TempCode || e.Key == PrecipCode;
            var ours = registry.Where(Ours).ToList();
            var order = registry.Where(e => !Ours(e)).ToList();
            order.InsertRange(order.FindIndex(e => e.Value == typeof(ChunkMapLayer)) + 1, ours);
            registry.Clear();   // an emptied dictionary lists its entries in the order they are added
            foreach (var e in order) registry.Add(e.Key, e.Value);
        }

        static void OnRaster(ClimateRaster r, ILogger log)
        {
            try
            {
                int n = r.Width * r.Height;
                var t = new ushort[n];
                var p = new ushort[n];
                using (var z = new DeflateStream(new MemoryStream(r.Data), CompressionMode.Decompress))
                {
                    foreach (var plane in new[] { t, p })
                    {
                        var bytes = new byte[n * 2];
                        int got = 0;
                        while (got < bytes.Length) { int k = z.Read(bytes, got, bytes.Length - got); if (k <= 0) throw new EndOfStreamException(); got += k; }
                        for (int j = 0; j < r.Height; j++)
                        {
                            int prev = 0;
                            for (int i = 0; i < r.Width; i++)
                            {
                                int k = j * r.Width + i;
                                prev = (ushort)(prev + (bytes[2 * k] | bytes[2 * k + 1] << 8));
                                plane[k] = (ushort)prev;
                            }
                        }
                    }
                }
                Temp = t; Precip = p; Width = r.Width; Height = r.Height; CellBlocks = r.CellBlocks; Version++;
                log.Notification("Real World: climate overlay raster received, {0} × {1} pixels of {2} blocks.", r.Width, r.Height, r.CellBlocks);
            }
            catch (Exception e) { Temp = Precip = null; Width = Height = 0; log.Warning("Real World: climate overlay raster unreadable ({0}).", e.Message); }
        }

        // ---- colours

        static readonly (double at, int rgb)[] TempRamp =
        {
            // blue arm: the palette's blue ramp 700, 550, 300, 100; neutral grey at 10 °C; red arm: the red slot 8 (#ec4647) and its tints and shades
            (-5, 0x0e3d7e), (-2.5, 0x1b64be), (1, 0x338ced), (5, 0x84b9f3), (7.5, 0xcce3fd), (10, 0xefefef),
            (12, 0xfcd0cf), (14, 0xf79a9a), (17, 0xec4647), (20, 0xb82a2c),
        };
        static readonly int[] PrecipRamp = { 0xcce3fd, 0x9dc8f7, 0x6aabf1, 0x338ced, 0x2370cd, 0x1757ac, 0x0e3d7e };
        public const double PrecipMin = 150, PrecipMax = 4000;
        const int Opacity = 150; // of 255: subtle over the map

        static int Lerp(int a, int b, double f)
        {
            int r = (int)Math.Round(((a >> 16) & 255) * (1 - f) + ((b >> 16) & 255) * f);
            int g = (int)Math.Round(((a >> 8) & 255) * (1 - f) + ((b >> 8) & 255) * f);
            int bl = (int)Math.Round((a & 255) * (1 - f) + (b & 255) * f);
            return r << 16 | g << 8 | bl;
        }

        public static int TempColor(double c)
        {
            if (c <= TempRamp[0].at) return TempRamp[0].rgb;
            for (int i = 1; i < TempRamp.Length; i++)
                if (c <= TempRamp[i].at) return Lerp(TempRamp[i - 1].rgb, TempRamp[i].rgb, (c - TempRamp[i - 1].at) / (TempRamp[i].at - TempRamp[i - 1].at));
            return TempRamp[^1].rgb;
        }

        public static int PrecipColor(double mm)
        {
            double f = Math.Clamp(Math.Log(Math.Max(mm, 1) / PrecipMin) / Math.Log(PrecipMax / PrecipMin), 0, 1) * (PrecipRamp.Length - 1);
            int i = Math.Min((int)f, PrecipRamp.Length - 2);
            return Lerp(PrecipRamp[i], PrecipRamp[i + 1], f - i);
        }

        /// <summary>The pixel of the raster under a world position, or -1 outside the raster or where there is no data.</summary>
        public static int PixelAt(double x, double z)
        {
            if (Temp == null || x < 0 || z < 0) return -1;
            int i = (int)(x / CellBlocks), j = (int)(z / CellBlocks);
            if (i >= Width || j >= Height) return -1;
            int k = j * Width + i;
            return Temp[k] == ClimateOverlayServer.NoData || Precip[k] == ClimateOverlayServer.NoData ? -1 : k;
        }

        public abstract class ClimateLayer : MapLayer
        {
            LoadedTexture texture;
            int builtVersion = -1;
            readonly ICoreClientAPI capi;

            protected ClimateLayer(ICoreAPI api, IWorldMapManager sink) : base(api, sink)
            {
                capi = api as ICoreClientAPI;
                Active = false;
            }

            public override EnumMapAppSide DataSide => EnumMapAppSide.Client;
            public override bool RequireChunkLoaded => false;
            protected abstract int Color(int k);

            void Build()
            {
                var px = new int[Width * Height];
                for (int k = 0; k < px.Length; k++)
                {
                    if (Temp[k] == ClimateOverlayServer.NoData || Precip[k] == ClimateOverlayServer.NoData) { px[k] = 0; continue; }
                    int c = Color(k);
                    // bytes R, G, B, A in memory; straight alpha
                    px[k] = Opacity << 24 | (c & 255) << 16 | ((c >> 8) & 255) << 8 | (c >> 16) & 255;
                }
                texture ??= new LoadedTexture(capi, 0, Width, Height);
                capi.Render.LoadOrUpdateTextureFromRgba(px, true, 0, ref texture);
                builtVersion = Version;
            }

            public override void Render(GuiElementMap mapElem, float dt)
            {
                if (!Active || Temp == null || capi == null) return;
                if (builtVersion != Version) Build();
                var view = new Vec2f();
                mapElem.TranslateWorldPosToViewPos(new Vec3d(0, 0, 0), ref view);
                float zoom = mapElem.ZoomLevel;
                capi.Render.Render2DTexture(texture.TextureId, (float)(mapElem.Bounds.renderX + view.X), (float)(mapElem.Bounds.renderY + view.Y),
                    Width * CellBlocks * zoom, Height * CellBlocks * zoom, 51f, null);
            }

            protected bool Hover(MouseEvent args, GuiElementMap mapElem, StringBuilder hoverText, out int k)
            {
                k = -1;
                if (!Active || Temp == null) return false;
                var b = mapElem.CurrentBlockViewBounds;
                double x = (args.X - mapElem.Bounds.renderX) * (b.X2 - b.X1) / mapElem.Bounds.InnerWidth + b.X1;
                double z = (args.Y - mapElem.Bounds.renderY) * (b.Z2 - b.Z1) / mapElem.Bounds.InnerHeight + b.Z1;
                k = PixelAt(x, z);
                return k >= 0;
            }

            public static string Readout(int k)
            {
                double c = (Temp[k] - ClimateOverlayServer.TempOffset) / 10.0;
                return Lang.Get("realworld:climate-hover", c.ToString("0.0", CultureInfo.InvariantCulture), Precip[k].ToString("N0", CultureInfo.InvariantCulture));
            }

            public override void OnMouseMoveClient(MouseEvent args, GuiElementMap mapElem, StringBuilder hoverText)
            {
                if (!Hover(args, mapElem, hoverText, out int k)) return;
                // both layers on: one line
                if (this is PrecipLayer && Instances.Any(l => l is TempLayer && l.Active)) return;
                hoverText.AppendLine(Readout(k));
            }

            public static readonly System.Collections.Generic.List<ClimateLayer> Instances = new System.Collections.Generic.List<ClimateLayer>();

            public override void OnLoaded() { Instances.Add(this); }

            public override void Dispose()
            {
                Instances.Remove(this);
                texture?.Dispose();
                texture = null;
                builtVersion = -1;
            }
        }

        public class TempLayer : ClimateLayer
        {
            public TempLayer(ICoreAPI api, IWorldMapManager sink) : base(api, sink) { }
            public override string Title => Lang.Get("maplayer-" + TempCode);
            public override string LayerGroupCode => TempCode;
            protected override int Color(int k) => TempColor((Temp[k] - ClimateOverlayServer.TempOffset) / 10.0);
        }

        public class PrecipLayer : ClimateLayer
        {
            public PrecipLayer(ICoreAPI api, IWorldMapManager sink) : base(api, sink) { }
            public override string Title => Lang.Get("maplayer-" + PrecipCode);
            public override string LayerGroupCode => PrecipCode;
            protected override int Color(int k) => PrecipColor(Precip[k]);
        }
    }
}
