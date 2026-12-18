using System;
using System.Globalization;
using Newtonsoft.Json.Linq;

namespace RealWorld.ClimateRules
{
    /// <summary>
    /// The course of the year, fitted by the baker over the bake's area (tools/baker/climate.py <c>seasons</c>, docs/FORMAT.md
    /// "Climate"): a month's mean temperature is the annual mean plus h · (f(x) + (h − h₀) · g(x)), h half the warmest-to-
    /// coldest range of the place and x the months since 1 January; the day-night range is the place's yearly mean times
    /// 1 + d(x). f, g and d are short sums of harmonics. Over Oregon the coldest point falls near 1 January and the warmest
    /// in early August on the coast and late July inland, where vanilla's curve is symmetric (mid-January, mid-July) and
    /// was 1.8 °C off PRISM's monthly normals on average, up to 4 °C in single months; this fits them to 0.5 °C.
    /// The curve travels to the clients in the world configuration (<see cref="ConfigKey"/>), so both sides agree.
    /// </summary>
    public sealed class SeasonCurve
    {
        public const string ConfigKey = "realworldSeasons";
        const int Steps = 360;

        public readonly double HalfRef;
        /// <summary>The curve as the world configuration carries it: JSON in single quotes, which <see cref="Parse"/> reads as well.
        /// Never double quotes: the game writes configuration strings into JSON unescaped, and one crashed the world's Edit screen.</summary>
        public readonly string ConfigText;
        readonly float[] f = new float[Steps + 1], g = new float[Steps + 1], d = new float[Steps + 1];

        /// <summary>Oregon's fit (climate 1.1 over the state plus 15 km: 0.47 °C RMSE), for data baked before the fit was stored.</summary>
        public static readonly SeasonCurve Default = Parse(
            "{\"halfRefC\":10.0,\"temperature\":[[1,-0.904193,-0.368084],[2,-0.018754,0.188438],[3,-0.00178,-0.008754]]," +
            "\"temperaturePerHalfC\":[[1,-0.004878,0.026763],[2,0.001537,-0.003117],[3,-0.004365,-0.011359]]," +
            "\"dayRange\":[[1,-0.337662,-0.113563],[2,-0.061352,0.08073]]}");

        SeasonCurve(double halfRef, double[][] tf, double[][] tg, double[][] td, string configText)
        {
            HalfRef = halfRef;
            ConfigText = configText;
            for (int i = 0; i <= Steps; i++)
            {
                double x = 12.0 * i / Steps;
                f[i] = (float)Sum(tf, x);
                g[i] = (float)Sum(tg, x);
                d[i] = (float)Sum(td, x);
            }
        }

        static double Sum(double[][] h, double x)
        {
            double s = 0;
            if (h == null) return 0;
            foreach (var t in h)
            {
                if (t == null || t.Length < 3) continue;
                double w = 2 * Math.PI * t[0] * x / 12;
                s += t[1] * Math.Cos(w) + t[2] * Math.Sin(w);
            }
            return s;
        }

        /// <summary>The curve in a JSON object as the baker writes it, or null when it has none.</summary>
        public static SeasonCurve Parse(string json)
        {
            if (string.IsNullOrWhiteSpace(json)) return null;
            try
            {
                var o = JObject.Parse(json);
                double[][] H(string key) => (o[key] as JArray)?.ToObject<double[][]>();
                var tf = H("temperature");
                if (tf == null || tf.Length == 0) return null;
                double h0 = (double?)o["halfRefC"] ?? 10;
                // only what the curve is made of (numbers), so nothing in the text can need a quote of its own
                var kept = new JObject { ["halfRefC"] = h0 };
                foreach (string key in new[] { "temperature", "temperaturePerHalfC", "dayRange" })
                    if (o[key] is JArray a) kept[key] = a;
                return new SeasonCurve(h0, tf, H("temperaturePerHalfC"), H("dayRange"), kept.ToString(Newtonsoft.Json.Formatting.None).Replace('"', '\''));
            }
            catch (Exception) { return null; }
        }

        float At(float[] a, double month)
        {
            double p = (month % 12 + 12) % 12 / 12 * Steps;
            int i = Math.Min((int)p, Steps - 1);
            double t = p - i;
            return (float)(a[i] + (a[i + 1] - a[i]) * t);
        }

        /// <summary>The month's offset from the annual mean (°C) at a place whose half range is <paramref name="half"/>.</summary>
        public double Temperature(double half, double month) => half * (At(f, month) + (half - HalfRef) * At(g, month));

        /// <summary>The day-night range's factor on its yearly mean at this time of year.</summary>
        public double DayRangeFactor(double month) => Math.Max(0.2, 1 + At(d, month));

        public override string ToString() => string.Format(CultureInfo.InvariantCulture, "season curve (h0 {0:0.#} °C)", HalfRef);
    }
}
