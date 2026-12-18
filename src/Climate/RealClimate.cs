using System;
using System.Globalization;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// Real climate in Real World worlds (milestone M4, docs/FORMAT.md "Climate"):
    /// <list type="bullet">
    /// <item>The climate map of every new map region takes PRISM's normals inside the baked area: the annual mean
    /// temperature brought down to sea level (vanilla cools it again with height, at the real lapse rate: ClimatePatches)
    /// and the annual precipitation in vanilla's rain units (<see cref="ClimateMap.RainUnits"/>). Outside the data the
    /// map is left as it is.</item>
    /// <item>The seasons swing by the real range, along the real course of the year. Vanilla's swing comes from the
    /// latitude alone (65 °C × latitude/90°, 32 °C at 44.5° N, so a January in the Willamette Valley would sit at −5 °C),
    /// symmetric around mid-January and mid-July; here half the real warmest-to-coldest range goes in the climate map's
    /// otherwise unused top byte (in 0.1 °C, 0 = none), and the year follows the baker's fitted curve
    /// (<see cref="SeasonCurve"/>: coldest near 1 January, warmest in late July to early August).</item>
    /// <item>Day and night swing by the real range (PRISM's mean daily maximum minus minimum, larger in summer, less under
    /// rain), where vanilla swings 18 °C on every dry day whatever the climate (5 °C in rain). The range rides in the map
    /// region's mod data (<see cref="ModDataKey"/>), which reaches the clients with the region, beside the summer drought
    /// that browns the grass (ShaderTint).</item>
    /// <item>The live temperature is set whole by the OnGetClimate handler on both sides (after vanilla's ModTemperature,
    /// whose own result it replaces): the place's annual mean at its height, the season, the day and night, and vanilla's
    /// two weather noises (the same seeds, so they match vanilla's). Map regions travel to the clients with their climate
    /// maps and mod data, so the client's tint, frost and precipitation use the same numbers.</item>
    /// <item>/rw climate: the data and the game's climate where you stand.</item>
    /// </list>
    /// Runs after RealWorldSystem (0.7), so its region handler runs after the one that sets the default climate.
    /// </summary>
    public class RealClimate : ModSystem
    {
        ICoreAPI api;
        ICoreServerAPI sapi;
        RealWorldSystem rw;
        public ClimateMap Map { get; private set; }
        bool serverActive;

        /// <summary>The climate's credit for /rw credits (PRISM's terms ask for its name, URL and the access date), or
        /// "" when this world has no climate data.</summary>
        public static string CreditSentence { get; private set; } = "";

        /// <summary>Region mod data: two bytes per climate map pixel, the mean day-night range (0.1 °C) and the summer
        /// drought (0–255, <see cref="Drought"/>).</summary>
        public const string ModDataKey = "realworld:climate";

        SimplexNoise yearlyNoise, dailyNoise;
        SeasonCurve curve;

        public override double ExecuteOrder() => 0.71;

        public override void Start(ICoreAPI api)
        {
            this.api = api;
            // vanilla's ModTemperature (execute order 0.1) subscribes first; this handler then sets the temperature whole
            api.Event.OnGetClimate += OnGetClimate;
            // vanilla's own weather noises (ModTemperature.Start), so the day-to-day and year-to-year swings stay vanilla's
            yearlyNoise = SimplexNoise.FromDefaultOctaves(3, 0.001, 0.95, api.World.Seed + 12109);
            dailyNoise = SimplexNoise.FromDefaultOctaves(3, 1.0, 0.95, api.World.Seed + 128109);
        }

        /// <summary>The course of the year: the server's from its data, the client's from the world configuration the
        /// server put it in, else Oregon's fit.</summary>
        SeasonCurve Curve
        {
            get
            {
                if (curve != null) return curve;
                var c = Map?.Seasons ?? SeasonCurve.Parse(api?.World?.Config?.GetString(SeasonCurve.ConfigKey, null)) ?? SeasonCurve.Default;
                if (api?.World?.Config != null) curve = c;      // until the world is known, ask again
                return c;
            }
        }

        /// <summary>
        /// Season maps of deciduous foliage. VS has no leaf drop, so vanilla's brown and grey winter tint is the only stand-in
        /// for bare crowns: ShaderTint's mild-winter fade leaves these alone (grass, ground plants and evergreen foliage fade).
        /// They are marked with bit 1 of vanilla's colour-map ExtraFlags (bit 0 is vanilla's tropical flag), which reaches the
        /// shader as bit 7 of the vertex colour-map data; vanilla's shader only tests the pair against 0x40, so it is unaffected.
        /// </summary>
        /// Our own maps say so themselves: tools/assets/make_colormap.py writes "realworldDeciduous": true into the patched entry
        /// of a map whose spec sets "deciduous": true.
        public static readonly string[] DeciduousSeasonMaps =
        {
            "seasonalOak", "seasonalLarch", "seasonalBirch", "seasonalMaple", "seasonalWalnut", "seasonalCrimsonKingMaple",
            "seasonalEaglefern", // bracken dies back brown in autumn; sword fern (seasonalFoliage) stays green
        };
        public const int DeciduousFlag = 2;

        /// <summary>After vanilla's LoadColorMaps (0.3) registered the maps, register the deciduous ones again with the flag.</summary>
        public override void AssetsLoaded(ICoreAPI api)
        {
            if (api is not ICoreClientAPI) return;
            // only for a Real World world, so a vanilla world keeps vanilla's colour maps as they are (the server's world
            // configuration is known by now; if it somehow is not, the flag goes on as it did before)
            var wc = api.World?.Config;
            if (wc != null && !wc.GetBool(WorldParams.ActiveKey, false)) return;
            try
            {
                var asset = api.Assets.TryGet("config/colormaps.json");
                var maps = asset?.ToObject<ColorMap[]>();
                var raw = asset?.ToObject<Newtonsoft.Json.Linq.JArray>();
                if (maps == null) return;
                int n = 0;
                for (int i = 0; i < maps.Length; i++)
                {
                    var m = maps[i];
                    var o = raw != null && i < raw.Count ? raw[i] as Newtonsoft.Json.Linq.JObject : null;
                    var flag = o?["realworldDeciduous"];
                    bool ours = flag != null && flag.Type == Newtonsoft.Json.Linq.JTokenType.Boolean && (bool)flag;
                    if (m?.Code == null || (!ours && Array.IndexOf(DeciduousSeasonMaps, m.Code) < 0)) continue;
                    m.ExtraFlags |= DeciduousFlag;
                    api.RegisterColorMap(m);
                    n++;
                }
                Mod.Logger.Notification("Real World: {0} deciduous season maps keep their winter tint.", n);
            }
            catch (Exception e)
            {
                Mod.Logger.Warning("Real World: could not mark the deciduous season maps ({0}); all foliage stays green in a mild winter.", e.Message);
            }
        }

        public override void StartClientSide(ICoreClientAPI capi)
        {
            // the grass's summer drought where the player is, for the shader (ShaderTint); once a second is plenty for a
            // value that changes over weeks and kilometres
            bool told = false;
            capi.Event.RegisterGameTickListener(_ =>
            {
                if (!ShaderTint.Active) { ShaderTint.Drought = 0; return; }
                if (!told)
                {
                    told = true;
                    bool fromServer = capi.World?.Config?.GetString(SeasonCurve.ConfigKey, null) != null;
                    Mod.Logger.Notification("Real World: the course of the year {0}; grass colour map {1}.",
                        fromServer ? "from the server" : "is Oregon's default (the server sent none)", ShaderTint.FindGrassMap(capi));
                }
                if (ShaderTint.GrassMap < 0) ShaderTint.GrassMap = ShaderTint.FindGrassMap(capi);
                var pos = capi.World?.Player?.Entity?.Pos;
                ShaderTint.Drought = pos == null ? 0 : (float)DroughtNow(capi.World, (int)pos.X, (int)pos.Z, capi.World.Calendar.TotalDays);
            }, 1000);
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            sapi = api;
            rw = api.ModLoader.GetModSystem<RealWorldSystem>();
            if (rw == null || !rw.Active || rw.Model == null) return;
            serverActive = true;
            Map = ClimateMap.Load(rw.Regions, s => Mod.Logger.Notification(s));
            if (Map == null)
                Mod.Logger.Warning("Real World: no climate files (.rwk) in the data folder; the climate stays the trial one. Bake it with tools/baker/bake.py --climate-only.");
            else
            {
                CreditSentence = $" Climate: PRISM 1991-2020 normals, {Map.Citation}.";
                api.Event.MapRegionGeneration(OnMapRegion, "standard");
                // regions made before the day-night range or the rain's season was stored get them when they load
                api.Event.MapRegionLoaded += OnMapRegionLoaded;
                // the clients get the course of the year with the world configuration (sent when they join)
                api.World.Config.SetString(SeasonCurve.ConfigKey, (Map.Seasons ?? SeasonCurve.Default).ConfigText);
            }
            RegisterCommand(api);
        }

        public override void Dispose()
        {
            if (api != null) api.Event.OnGetClimate -= OnGetClimate;
            if (sapi != null && serverActive && Map != null) sapi.Event.MapRegionLoaded -= OnMapRegionLoaded;
            curve = null;
            if (serverActive) CreditSentence = "";
        }

        // ------------------------------------------------------------ the climate map

        void OnMapRegion(IMapRegion region, int regionX, int regionZ, ITreeAttribute chunkGenParams)
        {
            var map = region.ClimateMap;
            if (map?.Data == null || map.Size == 0) return;
            int rs = sapi.WorldManager.RegionSize;
            int inner = map.InnerSize;
            if (inner <= 0) return;
            double step = rs / (double)inner;
            int pad = map.TopLeftPadding;
            var model = rw.Model;
            var data = map.Data;
            var extra = new byte[map.Size * map.Size * 2];
            var season = new byte[map.Size * map.Size];
            bool any = false;
            for (int pz = 0; pz < map.Size; pz++)
                for (int px = 0; px < map.Size; px++)
                {
                    // an unpadded pixel i is the climate at block offset i·step from the region's corner (vanilla lerps between)
                    double x = regionX * (double)rs + (px - pad) * step, z = regionZ * (double)rs + (pz - pad) * step;
                    model.ToGeo(x, z, out double lat, out double lon);
                    var v = Map.Sample(lat, lon);
                    if (!v.InData) continue;
                    int i = pz * map.Size + px;
                    data[i] = Pack(v, data[i] & 0xFF);
                    PackExtra(v, extra, i);
                    season[i] = RainSeason.PackShare(v.SummerShare);
                    any = true;
                }
            if (!any) return;
            region.SetModdata(ModDataKey, extra);
            region.SetModdata(RainSeason.ModDataKey, season);
        }

        void OnMapRegionLoaded(Vec2i coord, IMapRegion region)
        {
            var map = region?.ClimateMap;
            if (map?.Data == null || map.Size == 0) return;
            bool needExtra = region.GetModdata(ModDataKey) == null, needSeason = region.GetModdata(RainSeason.ModDataKey) == null;
            if (!needExtra && !needSeason) return;
            int rs = sapi.WorldManager.RegionSize, inner = map.InnerSize, pad = map.TopLeftPadding;
            if (inner <= 0) return;
            double step = rs / (double)inner;
            var extra = new byte[map.Size * map.Size * 2];
            var season = new byte[map.Size * map.Size];
            bool any = false;
            for (int pz = 0; pz < map.Size; pz++)
                for (int px = 0; px < map.Size; px++)
                {
                    int i = pz * map.Size + px;
                    if (((map.Data[i] >> 24) & 0xFF) == 0) continue;     // not our climate here
                    double x = coord.X * (double)rs + (px - pad) * step, z = coord.Y * (double)rs + (pz - pad) * step;
                    rw.Model.ToGeo(x, z, out double lat, out double lon);
                    var v = Map.Sample(lat, lon);
                    if (!v.InData) continue;
                    PackExtra(v, extra, i);
                    season[i] = RainSeason.PackShare(v.SummerShare);
                    any = true;
                }
            if (any && needExtra) region.SetModdata(ModDataKey, extra);
            if (any && needSeason) region.SetModdata(RainSeason.ModDataKey, season);
        }

        static void PackExtra(ClimateMap.Values v, byte[] extra, int i)
        {
            extra[2 * i] = (byte)(double.IsNaN(v.Dtr) ? 0 : Math.Clamp((int)Math.Round(v.Dtr * 10), 1, 255));
            extra[2 * i + 1] = (byte)Math.Clamp((int)Math.Round(Drought(v) * 255), 0, 255);
        }

        /// <summary>
        /// How dry the summer is for grass, 0 (stays green: the fog coast, the high mountains) to 1 (cures to straw: the
        /// Willamette Valley in August, the high desert from June). June–August rain against what a summer of that warmth
        /// dries out, about 6 mm per °C of the warmest month: the valley (45 mm, 20 °C) 0.6, the coast (80 mm, 15 °C) 0.1,
        /// the high desert (30 mm, 19 °C) 0.75, the Cascades' crest (75 mm, 12 °C) 0.
        /// </summary>
        public static double Drought(ClimateMap.Values v) => Math.Clamp(1 - v.PJja / (6 * Math.Max(v.TWarm, 5)), 0, 1);

        /// <summary>A climate map pixel: half range (0.1 °C, ≥ 1) in the top byte, then temperature, rain and vanilla's geologic activity.</summary>
        public static int Pack(ClimateMap.Values v, int geologic)
        {
            int half = Math.Clamp((int)Math.Round(v.HalfRange * 10), 1, 255);
            int temp = ClimateMap.TemperatureUnits(v.TSea);
            int rain = ClimateMap.RainUnits(v.Ppt);
            return (half << 24) | (temp << 16) | (rain << 8) | (geologic & 0xFF);
        }

        // ------------------------------------------------------------ the seasons

        /// <summary>Half the year's temperature swing (°C) at a block from its region's climate map, or NaN where the map has none.</summary>
        public static double HalfRangeAt(IWorldAccessor world, int x, int z) => HalfRangeAt(world.BlockAccessor, x, z);

        /// <summary>The same through a given block accessor: a worldgen thread passes its own, as the world's reads the map
        /// regions of the main thread.</summary>
        public static double HalfRangeAt(IBlockAccessor ba, int x, int z)
        {
            int rs = ba.RegionSize;
            if (rs <= 0 || x < 0 || z < 0) return double.NaN;
            var map = ba.GetMapRegion(x / rs, z / rs)?.ClimateMap;
            if (map?.Data == null || map.Size == 0) return double.NaN;
            int inner = map.InnerSize;
            float fx = (float)((x % rs) / (double)rs * inner), fz = (float)((z % rs) / (double)rs * inner);
            int x0 = (int)fx, z0 = (int)fz;
            float tx = fx - x0, tz = fz - z0;
            int pad = map.TopLeftPadding, size = map.Size;
            double sum = 0, wsum = 0;
            for (int k = 0; k < 4; k++)
            {
                int ix = x0 + (k & 1) + pad, iz = z0 + (k >> 1) + pad;
                if (ix >= size || iz >= size) continue;
                int b = (map.Data[iz * size + ix] >> 24) & 0xFF;
                double w = ((k & 1) == 1 ? tx : 1 - tx) * ((k >> 1) == 1 ? tz : 1 - tz);
                if (b == 0 || w <= 0) continue;
                sum += w * b;
                wsum += w;
            }
            return wsum < 1e-6 ? double.NaN : sum / wsum / 10.0;
        }

        /// <summary>The mean day-night range (°C) and the summer drought (0–1) at a block from its region's mod data;
        /// false where the region has none.</summary>
        public static bool ExtrasAt(IWorldAccessor world, int x, int z, out double dtr, out double drought)
        {
            dtr = drought = 0;
            var ba = world.BlockAccessor;
            int rs = ba.RegionSize;
            if (rs <= 0 || x < 0 || z < 0) return false;
            var region = ba.GetMapRegion(x / rs, z / rs);
            var map = region?.ClimateMap;
            var extra = region?.GetModdata(ModDataKey);
            if (map?.Data == null || map.Size == 0 || extra == null || extra.Length < map.Size * map.Size * 2) return false;
            int inner = map.InnerSize;
            float fx = (float)((x % rs) / (double)rs * inner), fz = (float)((z % rs) / (double)rs * inner);
            int x0 = (int)fx, z0 = (int)fz;
            float tx = fx - x0, tz = fz - z0;
            int pad = map.TopLeftPadding, size = map.Size;
            double wsum = 0;
            for (int k = 0; k < 4; k++)
            {
                int ix = x0 + (k & 1) + pad, iz = z0 + (k >> 1) + pad;
                if (ix >= size || iz >= size) continue;
                int i = iz * size + ix;
                double w = ((k & 1) == 1 ? tx : 1 - tx) * ((k >> 1) == 1 ? tz : 1 - tz);
                if (extra[2 * i] == 0 || w <= 0) continue;
                dtr += w * extra[2 * i];
                drought += w * extra[2 * i + 1];
                wsum += w;
            }
            if (wsum < 1e-6) return false;
            dtr = dtr / wsum / 10.0;
            drought = drought / wsum / 255.0;
            return true;
        }

        /// <summary>Months since 1 January (0–12) at a time, as vanilla's seasons count them: the season override if set,
        /// else the calendar, half a year on in the southern hemisphere.</summary>
        public static double Month(IGameCalendar cal, double lat, double totalDays)
        {
            float? ov = cal.SeasonOverride;
            if (ov.HasValue) return ov.Value * 12.0;
            double m = totalDays / cal.DaysPerYear % 1.0 * 12.0;
            return lat > 0 ? m : (m + 6) % 12;
        }

        void OnGetClimate(ref ClimateCondition climate, BlockPos pos, EnumGetClimateMode mode, double totalDays)
        {
            if (mode == EnumGetClimateMode.WorldGenValues || climate == null || pos == null || !ClimatePatches.Active) return;
            var world = api?.World;
            var cal = world?.Calendar;
            if (cal?.OnGetLatitude == null) return;
            double half = HalfRangeAt(world, pos.X, pos.Z);
            if (double.IsNaN(half)) return;
            double lat = cal.OnGetLatitude(pos.Z);
            double month = Month(cal, lat, totalDays);
            var c = Curve;
            // as vanilla's ModTemperature.updateTemperature, with the real season and day-night range
            double t = climate.WorldGenTemperature + c.Temperature(half, month);
            double hour = totalDays % 1.0 * cal.HoursPerDay;
            double day = GameMath.SmoothStep(Math.Abs(GameMath.CyclicValueDistance(4.0, hour, 24.0) / 12.0));   // coldest at 4:00, warmest at 16:00
            double range;
            if (ExtrasAt(world, pos.X, pos.Z, out double dtr, out _))
            {
                // the weather system has not run yet (it subscribes later), so the rain now is not known here: the range is the
                // place's monthly mean, which already averages in its wet days
                range = dtr * c.DayRangeFactor(month);
            }
            else range = 18f - climate.Rainfall * 13f;                     // vanilla's, where the region has no data
            t += (day - 0.5) * range;
            t += yearlyNoise.Noise(totalDays, 0.0) * 3.0;
            t += dailyNoise.Noise(totalDays, 0.0);
            climate.Temperature = (float)t;
        }

        /// <summary>The summer drought now at a block for the grass tint (ShaderTint): the place's drought times how far
        /// the dry season has come (from mid-June, full mid-August to mid-October, gone by mid-November with the autumn
        /// rains).</summary>
        public static double DroughtNow(IWorldAccessor world, int x, int z, double totalDays)
        {
            var cal = world?.Calendar;
            if (cal?.OnGetLatitude == null || !ExtrasAt(world, x, z, out _, out double drought) || drought <= 0) return 0;
            double m = Month(cal, cal.OnGetLatitude(z), totalDays);
            double w = m < 5.5 || m > 10.5 ? 0 : m < 7.5 ? GameMath.SmoothStep((m - 5.5) / 2) : m <= 9.5 ? 1 : 1 - GameMath.SmoothStep(m - 9.5);
            return drought * w;
        }

        // ------------------------------------------------------------ /rw climate

        void RegisterCommand(ICoreServerAPI api)
        {
            var rwCmd = api.ChatCommands.Get("rw");
            if (rwCmd == null) return;
            rwCmd.BeginSubCommand("climate")
                .WithDescription("The real climate (PRISM normals) and the game's climate where you stand")
                .HandleWith(args =>
                {
                    var p = args.Caller.Pos;
                    if (p == null) return TextCommandResult.Error("No position.");
                    string msg = Report((int)Math.Floor(p.X), (int)Math.Floor(p.Z));
                    api.Logger.Notification(msg);
                    return TextCommandResult.Success(msg);
                })
            .EndSubCommand();
        }

        string Report(int x, int z)
        {
            var ic = CultureInfo.InvariantCulture;
            var model = rw.Model;
            model.ToGeo(x + 0.5, z + 0.5, out double lat, out double lon);
            int y = model.TopY(x + 0.5, z + 0.5) + 1;
            double groundM = y - 1 - model.SeaLevel;
            var pos = new BlockPos(x, y, z);
            var ba = sapi.World.BlockAccessor;
            var wg = ba.GetClimateAt(pos, EnumGetClimateMode.WorldGenValues);
            var now = ba.GetClimateAt(pos, EnumGetClimateMode.NowValues);
            var cal = sapi.World.Calendar;
            double latFrac = cal.OnGetLatitude(z);
            double half = HalfRangeAt(sapi.World, x, z);
            double baseT = wg?.WorldGenTemperature ?? double.NaN;
            double lo = double.MaxValue, hi = double.MinValue, mLo = 0, mHi = 0;
            for (int k = 0; k < 120; k++)
            {
                double m = k / 10.0, d = double.IsNaN(half) ? Math.Abs(latFrac) * 65 * (GameMath.Smootherstep(Math.Abs(GameMath.CyclicValueDistance(0.5, m, 12.0) / 6.0)) - 0.5) : Curve.Temperature(half, m);
                if (d < lo) { lo = d; mLo = m; }
                if (d > hi) { hi = d; mHi = m; }
            }
            bool extras = ExtrasAt(sapi.World, x, z, out double dtr, out double drought);
            double month = Month(cal, latFrac, cal.TotalDays);
            string game = string.Format(ic, "Game at the ground (y {0}, {1:0} m): {2:0.0} °C mean, coldest {3:0.0} °C ({4}), warmest {5:0.0} °C ({6}){7}; day-night range {8}; summer drought {9}; now {10:0.0} °C, rain {11:0}/255, fertility {12:0}/255.",
                y, groundM, baseT, baseT + lo, DayOfYear(mLo), baseT + hi, DayOfYear(mHi), double.IsNaN(half) ? " (vanilla's seasons)" : "",
                extras ? string.Format(ic, "{0:0.0} °C now ({1:0.0} mean)", dtr * Curve.DayRangeFactor(month), dtr) : "vanilla's",
                extras ? string.Format(ic, "{0:0.00} ({1:0.00} now)", drought, DroughtNow(sapi.World, x, z, cal.TotalDays)) : "none",
                now?.Temperature ?? double.NaN, (wg?.WorldgenRainfall ?? 0) * 255, (wg?.Fertility ?? 0) * 255);
            if (RainSeason.YearAt(ba, x, z, out double mm, out double share))
            {
                game += " Wet hours by month:";
                for (int k = 0; k < 12; k++) game += string.Format(ic, " {0:0}", 100 * RainSeason.WetShare(mm * RainSeason.Factor(share, k + 0.5)));
                game += string.Format(ic, " % ({0:0} now).", 100 * RainSeason.WetShare(mm * RainSeason.Factor(share, month)));
                // what the weather really does in this world over the coming year, hour by hour
                var ws = sapi.ModLoader.GetModSystem<Vintagestory.GameContent.WeatherSystemServer>();
                if (ws?.OverridePrecipitation != null)
                    game += string.Format(ic, " The rain is set by hand here ({0:0.##}) and follows no season: /weather setprecipa, or Auto in the F8 menu, lets it go.", ws.OverridePrecipitation);
                else if (ws != null && cal.DaysPerYear > 0)
                {
                    var wet = new int[12]; var all = new int[12];
                    for (int h = 0; h < cal.DaysPerYear * 24; h += 2)
                    {
                        double day = cal.TotalDays + h / 24.0;
                        int m = Math.Clamp((int)Month(cal, latFrac, day), 0, 11);
                        all[m]++;
                        if (ws.GetPrecipitation(x + 0.5, y, z + 0.5, day) > 0) wet[m]++;
                    }
                    game += " This world's weather over the coming year:";
                    for (int k = 0; k < 12; k++) game += string.Format(ic, " {0:0}", all[k] == 0 ? 0 : 100.0 * wet[k] / all[k]);
                    game += " %.";
                }
            }
            if (Map == null) return string.Format(ic, "{0:0.00000}, {1:0.00000}: no climate data (bake it with --climate-only). ", lat, lon) + game;
            var v = Map.Sample(lat, lon);
            if (!v.InData) return string.Format(ic, "{0:0.00000}, {1:0.00000}: outside the climate data. ", lat, lon) + game;
            double dz = ClimateMap.LapseRate * (v.ZRef - groundM);
            return string.Format(ic,
                "{0:0.00000}, {1:0.00000} | PRISM 1991-2020 at {2:0} m: {3:0.0} °C mean, coldest month {4:0.0}, warmest {5:0.0} °C, day-night {14:0.0} °C, {6:0} mm a year ({7:0}% in Jun-Aug) | at this ground ({8:0} m): {9:0.0} °C, coldest month {10:0.0} / warmest {11:0.0} °C | sea-level {12:0.0} °C, rain {13} | ",
                lat, lon, v.ZRef, v.TMean, v.TCold, v.TWarm, v.Ppt, v.SummerShare * 100, groundM, v.TMean + dz, v.TCold + dz, v.TWarm + dz,
                v.TSea, ClimateMap.RainUnits(v.Ppt), v.Dtr) + game;
        }

        static string DayOfYear(double month)
        {
            string[] names = { "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec" };
            int m = Math.Clamp((int)month, 0, 11);
            return names[m] + " " + (1 + (int)((month - m) * 30));
        }
    }
}
