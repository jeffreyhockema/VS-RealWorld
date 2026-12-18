using System;
using System.Reflection;
using RealWorld.ClimateRules;

/// <summary>The lower-ranked review fixes: a climate sample with nodata in any layer it reads is skipped; the overlay's
/// temperature offset reaches summit climates.</summary>
static class LowFixTests
{
    const BindingFlags Any = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;

    public static void Run(Action<bool, string> check)
    {
        var t = typeof(ClimateMap);
        var cellType = t.GetNestedType("Cell", Any);
        var complete = t.GetMethod("Complete", Any);
        object Cell(float tmean, float ppt, float tcold)
        {
            var c = Activator.CreateInstance(cellType);
            void Set(string f, float v) => cellType.GetField(f).SetValue(c, new[] { v });
            Set("TMean", tmean); Set("Ppt", ppt); Set("TCold", tcold);
            return c;
        }
        bool Ok(object c) => (bool)complete.Invoke(null, new[] { c, 0 });
        check(Ok(Cell(8f, 1200f, 2f)), "a sample with every layer is used");
        check(!Ok(Cell(8f, float.NaN, 2f)), "nodata rain skips the sample, not 'wettest'");
        check(!Ok(Cell(8f, 1200f, float.NaN)), "nodata in the cold month's layer skips the sample");
        check(!Ok(Cell(float.NaN, 1200f, 2f)), "nodata temperature skips the sample");
        // the overlay stores tenths of °C above the offset in a ushort: Rainier's summit (about -20 °C) and the coldest ground still fit
        int off = ClimateOverlayServer.TempOffset;
        check(off + (int)Math.Round(-25.0 * 10) >= 0 && off + 400 < ushort.MaxValue, "the overlay keeps -25 °C unclamped");
    }
}
