using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// Room for a site: it stands straight ahead of the player when it can. Where claimed land (a trader, a player's house) or the
    /// other site reaches into that place, it slides sideways or farther ahead until it is clear, as little as it takes.
    /// </summary>
    public static class SiteRoom
    {
        /// <summary>How far a site may slide to the sides and ahead, and in what steps, in blocks.</summary>
        public const int MaxSide = 320, MaxAhead = 240, Step = 8;

        /// <summary>The least slide (side: along the plan's u; ahead: along its v) at which the area is inside the map and clear of
        /// everything taken; (0, 0) when nothing is in the way, null when there is no such place in reach.</summary>
        /// <param name="area">The area (both corners in it) with no slide.</param>
        /// <param name="left">The world direction of u.</param>
        /// <param name="fwd">The world direction of v.</param>
        public static (int side, int ahead)? Find((int x1, int z1, int x2, int z2) area, (int x, int z) left, (int x, int z) fwd,
            IEnumerable<(int x1, int z1, int x2, int z2)> taken, int mapX, int mapZ)
        {
            // only what can be reached by a slide
            int reach = Math.Max(MaxSide, MaxAhead);
            var near = taken.Where(t => t.x1 <= area.x2 + reach && t.x2 >= area.x1 - reach && t.z1 <= area.z2 + reach && t.z2 >= area.z1 - reach).ToList();
            (int side, int ahead)? best = null; int cost = int.MaxValue;
            for (int ahead = 0; ahead <= MaxAhead; ahead += Step)
                for (int k = 0; k <= MaxSide / Step * 2; k++)
                {
                    int side = (k + 1) / 2 * Step * (k % 2 == 0 ? 1 : -1), c = ahead + Math.Abs(side);
                    if (c >= cost) continue;
                    int dx = side * left.x + ahead * fwd.x, dz = side * left.z + ahead * fwd.z;
                    int x1 = area.x1 + dx, z1 = area.z1 + dz, x2 = area.x2 + dx, z2 = area.z2 + dz;
                    if (x1 < 0 || z1 < 0 || x2 >= mapX || z2 >= mapZ) continue;
                    if (near.Any(t => t.x1 <= x2 && t.x2 >= x1 && t.z1 <= z2 && t.z2 >= z1)) continue;
                    best = (side, ahead); cost = c;
                }
            return best;
        }

        /// <summary>The compass word of a way (x east, z south): one of north, northeast, ... northwest.</summary>
        public static string Compass(int dx, int dz)
        {
            string[] names = { "north", "northeast", "east", "southeast", "south", "southwest", "west", "northwest" };
            double deg = Math.Atan2(dx, -dz) * GameMath.RAD2DEG;
            return names[(int)Math.Round((deg + 360) % 360 / 45) % 8];
        }
    }

    public sealed partial class ZooBuilder
    {
        /// <summary>The land a site must stay clear of: the land claims and the other site, with the margin round a site. Read on the
        /// main thread when the player asks, for the plan thread.</summary>
        List<(int x1, int z1, int x2, int z2)> TakenLand()
        {
            var taken = api.World.Claims.All.Where(c => c?.Areas != null).SelectMany(c => c.Areas)
                .Select(q => (Math.Min(q.X1, q.X2), Math.Min(q.Z1, q.Z2), Math.Max(q.X1, q.X2), Math.Max(q.Z1, q.Z2))).ToList();
            foreach (var b in all.Where(b => b != this))
                for (var r = b.record; r != null; r = r.Previous) taken.Add((r.X1, r.Z1, r.X2, r.Z2));
            const int m = SiteMargin + 1;
            return taken.Select(t => (t.Item1 - m, t.Item2 - m, t.Item3 + m, t.Item4 + m)).ToList();
        }

        /// <summary>Where a plan's player would stand for the site to be clear: where they are when nothing is in the way (or when there
        /// is no such place: the refusal says what stands there).</summary>
        static BlockPos ClearPlace(PlanJob j)
        {
            var f = SiteFrame(j.Site, j.Pos, j.Yaw);
            var slide = SiteRoom.Find(SiteArea(f, j.Site), (f.Lx, f.Lz), (f.Fx, f.Fz), j.Taken, j.MapX, j.MapZ);
            return slide is { } s ? j.Pos.AddCopy(s.side * f.Lx + s.ahead * f.Fx, 0, s.side * f.Lz + s.ahead * f.Fz) : j.Pos;
        }
    }
}
