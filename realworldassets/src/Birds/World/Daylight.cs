using System;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Birds.World
{
    /// <summary>
    /// The light the birds live by: the sun's alone, 0 (night) to 1. The game's GetDayLightStrength also counts the moon (up to
    /// 0.33 when full), so on bright nights the day birds took it for dawn and sang until morning.
    /// </summary>
    public static class Daylight
    {
        // the sine of the sun's height -> light. 0.25 is where the day birds go to roost and wake (4 degrees under the horizon),
        // 0.45 sunrise and sunset, 0.85 the end of the dawn chorus (about an hour and a half after sunrise at 45 degrees north in May)
        static readonly double[] Sun = { -0.25, -0.07, 0.0, 0.12, 0.25, 0.5 };
        static readonly double[] Light = { 0.0, 0.25, 0.45, 0.7, 0.85, 1.0 };

        public static double At(IWorldAccessor world, double x, double z)
        {
            var cal = world.Calendar;
            return FromSun(cal.GetSunPosition(new Vec3d(x, 0, z), cal.TotalDays).Y);
        }

        public static double FromSun(double sunY)
        {
            if (sunY <= Sun[0]) return Light[0];
            for (int i = 1; i < Sun.Length; i++)
                if (sunY < Sun[i]) return Light[i - 1] + (Light[i] - Light[i - 1]) * (sunY - Sun[i - 1]) / (Sun[i] - Sun[i - 1]);
            return Light[Light.Length - 1];
        }
    }
}
