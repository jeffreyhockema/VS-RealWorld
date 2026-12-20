using System;
using System.Reflection;
using System.Runtime.CompilerServices;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets
{
    /// <summary>
    /// The land under the mod: a Real World world (the real West Coast, with latitudes, longitudes and heights in metres) or an
    /// ordinary one (vanilla's, or any other world generator's). The mod works in both, and Real World need not be installed, so
    /// this is the one place that touches it, by reflection: the mod's assembly names no type of realworld.dll. What it asks of
    /// Real World is small and old (RealWorldSystem's Active, Params and Model, RealClimate.HalfRangeAt, RealWorldUi.AddMenuButton);
    /// where a version lacks one, the world is treated as having none of it and the log says so.
    /// <para>Ask for it from StartServerSide (execute order 0.8, after Real World's 0.7) or later.</para>
    /// </summary>
    public sealed class Land
    {
        public const string RealWorldId = "realworld";

        /// <summary>A world of Real World's: its map, its classes and its climate are the real ones.</summary>
        public bool RealWorld { get; private set; }
        /// <summary>The real place of a block column; null in an ordinary world.</summary>
        public Geo Model { get; private set; }

        readonly ICoreServerAPI api;
        int paramSea, paramTop;
        string vertical; double compressAboveM, compressFactor = 1;
        System.Func<IBlockAccessor, int, int, double> halfRange;

        /// <summary>The sea's height in blocks.</summary>
        public int Sea => paramSea > 0 ? paramSea : api.World.SeaLevel;
        /// <summary>The world's height in blocks.</summary>
        public int Top => paramTop > 0 ? paramTop : api.WorldManager.MapSizeY;

        /// <summary>Block columns to latitude and longitude, as Real World's terrain model has them.</summary>
        public sealed class Geo
        {
            internal delegate void Fn(double x, double z, out double lat, out double lon);
            readonly Fn fn;
            internal Geo(Fn fn) { this.fn = fn; }
            public void ToGeo(double x, double z, out double lat, out double lon) => fn(x, z, out lat, out lon);
        }

        static readonly ConditionalWeakTable<ICoreAPI, Land> lands = new();

        /// <summary>This server's land.</summary>
        public static Land Of(ICoreServerAPI api) => lands.GetValue(api, a => new Land((ICoreServerAPI)a));

        /// <summary>Whether Real World is installed (its world or not): its blocks, commands and menu are there then.</summary>
        public static bool RealWorldInstalled(ICoreAPI api) => api.ModLoader.IsModEnabled(RealWorldId);

        Land(ICoreServerAPI api)
        {
            this.api = api;
            if (!RealWorldInstalled(api)) return;
            const BindingFlags any = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
            try
            {
                object sys = api.ModLoader.GetModSystem("RealWorld.RealWorldSystem");
                if (sys == null || sys.GetType().GetProperty("Active", any)?.GetValue(sys) is not true) return;
                RealWorld = true;
                if (sys.GetType().GetProperty("Params", any)?.GetValue(sys) is { } p)
                {
                    object Of(string name) => p.GetType().GetField(name, any)?.GetValue(p) ?? p.GetType().GetProperty(name, any)?.GetValue(p);
                    paramSea = Convert.ToInt32(Of("SeaLevel") ?? 0);
                    paramTop = Convert.ToInt32(Of("MapSizeY") ?? 0);
                    vertical = Of("Vertical") as string;
                    compressAboveM = Convert.ToDouble(Of("CompressAboveM") ?? 0);
                    compressFactor = Convert.ToDouble(Of("CompressFactor") ?? 1);
                }
                if (sys.GetType().GetProperty("Model", any)?.GetValue(sys) is { } model)
                    Model = new Geo((Geo.Fn)Delegate.CreateDelegate(typeof(Geo.Fn), model, model.GetType().GetMethod("ToGeo", any, null,
                        new[] { typeof(double), typeof(double), typeof(double).MakeByRefType(), typeof(double).MakeByRefType() }, null)));
                var hr = sys.GetType().Assembly.GetType("RealWorld.ClimateRules.RealClimate")?.GetMethod("HalfRangeAt", any, null, new[] { typeof(IBlockAccessor), typeof(int), typeof(int) }, null);
                if (hr != null) halfRange = (System.Func<IBlockAccessor, int, int, double>)Delegate.CreateDelegate(typeof(System.Func<IBlockAccessor, int, int, double>), hr);
                if (Model == null || halfRange == null || paramTop <= 0)
                    api.Logger.Warning("Flora & Fauna: this version of Real World does not tell all this mod asks of it; some animals may live outside their real range. Update both mods.");
            }
            catch (Exception e)
            {
                api.Logger.Error("Flora & Fauna: Real World could not be read ({0}); animals and birds go by climate alone. Update both mods.", e.Message);
            }
        }

        /// <summary>Half the swing of the year's temperature at a spot (Real World's climate); NaN where it is not known.</summary>
        public double HalfRangeAt(IBlockAccessor ba, int x, int z) => halfRange == null ? double.NaN : halfRange(ba, x, z);

        /// <summary>
        /// An ordinary world's mountains stand for real ones: it has some 146 blocks over its sea for what Real World gives
        /// thousands. Up to this many metres a block is a metre (beaches, banks); from there to <see cref="SummitM"/> real
        /// metres are spread evenly over the rest of the height. So an animal of the alpine lives on an ordinary world's peaks.
        /// </summary>
        public const double ShoreM = 8, SummitM = 4000;

        /// <summary>Blocks above the sea for a real elevation in metres.</summary>
        public double Blocks(double metres)
        {
            if (RealWorld) return vertical == "compressed" && metres > compressAboveM ? compressAboveM + (metres - compressAboveM) * compressFactor : metres;
            return metres <= ShoreM ? metres : ShoreM + (metres - ShoreM) * Squeeze;
        }

        /// <summary>Real metres for blocks above the sea.</summary>
        public double Metres(double blocks)
        {
            if (RealWorld) return vertical == "compressed" && blocks > compressAboveM && compressFactor > 0 ? compressAboveM + (blocks - compressAboveM) / compressFactor : blocks;
            return blocks <= ShoreM ? blocks : ShoreM + (blocks - ShoreM) / Squeeze;
        }

        double Squeeze => Math.Min(1, Math.Max(1, Top - Sea - ShoreM) / (SummitM - ShoreM));

        /// <summary>Spawn height as vanilla reads it (1 at the sea, then 1 + height above it / blocks to the sky) for a real elevation in metres above the sea.</summary>
        public float RelativeY(double metres) => (float)(1.0 + Blocks(metres) / Math.Max(1, Top - Sea));

        // ------------------------------------------------------------------ Real World's blocks and menu

        /// <summary>Whether a block is one of Real World's terrain slabs (half-height ground).</summary>
        public static bool IsTerrainSlab(Block b)
        {
            foreach (var i in b.GetType().GetInterfaces()) if (i.Name == "ITerrainSlab") return true;
            return false;
        }

        /// <summary>Adds a button to the Extras tab of Real World's own menu; false where there is no such menu (no Real World world).</summary>
        public bool AddMenuButton(string id, string sectionKey, string labelKey, string hoverKey, string command)
        {
            if (!RealWorld) return false;
            object ui = api.ModLoader.GetModSystem("RealWorld.Net.RealWorldUi");
            var m = ui?.GetType().GetMethod("AddMenuButton", new[] { typeof(string), typeof(string), typeof(string), typeof(string), typeof(string) });
            if (m == null) return false;
            m.Invoke(ui, new object[] { id, sectionKey, labelKey, hoverKey, command });
            return true;
        }

        /// <summary>
        /// The lift Real World's slabs give an animal that does not fit where it would stand (TerrainSlabs.TryLift there, the same
        /// steps): in quarter blocks, up to a block over the cell's floor. <paramref name="pos"/> is changed in place.
        /// </summary>
        public static bool TryLift(Vec3d pos, System.Func<bool> colliding)
        {
            if (!colliding()) return true;
            double y0 = pos.Y, fl = Math.Floor(y0 + 1e-6), cap = fl + 1.005;
            var tries = new System.Collections.Generic.List<double>();
            for (double y = y0 + 0.25; y < cap; y += 0.25) tries.Add(y);
            if (fl + 0.505 > y0 + 1e-6) tries.Add(fl + 0.505);
            tries.Add(cap);
            tries.Sort();
            foreach (double y in tries)
            {
                pos.Y = y;
                if (!colliding()) return true;
            }
            pos.Y = y0;
            return false;
        }
    }
}
