using System;
using System.IO;
using RealWorld;
using RealWorld.Terrain;

/// <summary>Streams that only run at times are dry washes in dry country, in new worlds (WorldParams.StreamRules).</summary>
static class DryWashTests
{
    public static void Run(Action<bool, string> check)
    {
        string dir = Path.Combine(Path.GetTempPath(), "rw-washtests-" + Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(dir);
        try
        {
            // 5 m down for every 100 m south
            double H(double s) => 500 - 0.05 * s;
            double AtLat(double lat) => H((StreamJoinTests.Lat - lat) / StreamJoinTests.PerLat);
            byte[] Creek(uint id, uint flags, double e) => StreamJoinTests.Line(id, flags, (e, -300, H(-300)), (e, 0, H(0)), (e, 300, H(300)));

            // what the column at a place is, and the ground beside the channel
            void Case(string what, int rules, double rain, uint flags, bool wash)
            {
                StreamJoinTests.WriteCell(dir, AtLat, Creek(1, flags, 0));
                var (m, w, cells) = StreamJoinTests.Open(dir, rules);
                using (cells)
                {
                    m.Lines = w; m.RainMm = (la, lo) => rain;
                    m.ToBlock(StreamJoinTests.Lat, StreamJoinTests.Lon, out double cx, out double cz);
                    var set = new WaterSet();
                    w.Candidates((int)cx - 20, (int)cz - 20, (int)cx + 20, (int)cz + 20, set);
                    var c = m.ColumnAt(Math.Floor(cx) + 0.5, Math.Floor(cz) + 0.5, set);
                    var beside = m.ColumnAt(Math.Floor(cx) + 12.5, Math.Floor(cz) + 0.5, set);
                    bool wet = c.WaterTop > c.Top;
                    check(set.Count > 0 && c.Wash == wash && wet == !wash && !beside.Wash && c.Top == beside.Top - 1, $"{what}: wash {c.Wash}, top {c.Top}, water {c.WaterTop}, beside {beside.Top}");
                    var near = new RealWorld.Worldgen.SiteCheck(m, null);
                    check(double.IsPositiveInfinity(near.FreshWaterDistance(cx, cz, 60)) == wash, what + ": the distance to fresh water");
                }
            }
            Case("a small creek in the desert, new world", 1, 200, 4, true);
            Case("an intermittent stream in the desert, new world", 1, 200, 1, true);
            Case("the same creek in an older world", 0, 200, 4, false);
            Case("the same creek where it rains", 1, 1100, 4, false);
            Case("a stream that runs all year in the desert", 1, 200, 0, false);
            Case("no climate data there", 1, double.PositiveInfinity, 4, false);

            // high country: a start on ground at 1,500 m is as good as any there (most of Nevada is over 1,200 m)
            foreach (double height in new[] { 100.0, 1500, 2500 })
            {
                StreamJoinTests.WriteCell(dir, _ => height, Creek(1, 0, 400));
                var (m, _, cells) = StreamJoinTests.Open(dir, 1);
                using (cells)
                {
                    var pick = Spawn.Find(m, 1);
                    check(pick != null && !pick.Fallback && Math.Abs(pick.Elevation - height) < 1, $"a start on open ground at {height:0} m: fallback {pick?.Fallback}, {pick?.Elevation:0} m");
                }
            }

            // washes into, across and beside a running stream: nothing may run out of it into them
            StreamJoinTests.WriteCell(dir, AtLat, Creek(1, 0, 0),
                StreamJoinTests.Line(2, 4, (-90, -120, H(-120)), (-40, -60, H(-60)), (0, -10, H(-10))),
                StreamJoinTests.Line(3, 4, (80, 40, H(40)), (0.5, 45, H(45) - 0.5)),
                StreamJoinTests.Line(4, 4, (2.5, 100, H(100)), (3, 200, H(200))),
                StreamJoinTests.Line(5, 1, (-60, 230, H(230)), (60, 235, H(235) - 0.3)),
                StreamJoinTests.Line(6, 4, (60, 235, H(235) - 0.3), (90, 290, H(290))));
            // the sides of the running water that stand lower than it, by more than the half block a sloping stream's steps come to
            (int Leaks, int Washes, int Wet) Sides(bool all)
            {
                var (m, w, cells) = StreamJoinTests.Open(dir, 1);
                using (cells)
                {
                    // without the washes: only the lines that run all year are looked at
                    m.Lines = w; m.RainMm = (la, lo) => 150;
                    m.ToBlock(StreamJoinTests.Lat, StreamJoinTests.Lon, out double fx, out double fz);
                    int cx = (int)fx, cz = (int)fz;
                    const int R = 290, S = 2 * R + 1;
                    var set = new WaterSet(); var use = set;
                    w.Candidates(cx - R - 3, cz - R - 3, cx + R + 3, cz + R + 3, set);
                    if (!all) { use = new WaterSet(); for (int i = 0; i < set.Count; i++) if (!set.Dry(i)) use.CopyFrom(set, i); }
                    var col = new TerrainModel.Column[S * S];
                    for (int j = 0; j < S; j++) for (int i = R - 95; i <= R + 95; i++) col[j * S + i] = m.ColumnAt(cx + i - R + 0.5, cz + j - R + 0.5, use);
                    int leaks = 0, washes = 0, wet = 0;
                    for (int j = 1; j < S - 1; j++)
                        for (int i = R - 94; i <= R + 94; i++)
                        {
                            var c = col[j * S + i];
                            if (c.Wash) washes++;
                            if (c.WaterTop <= c.Top) continue;
                            wet++;
                            foreach (int k in new[] { 1, -1, S, -S })
                            {
                                var d = col[j * S + i + k];
                                if (d.WaterTop <= d.Top && 2 * d.Top + (d.Half ? 1 : 0) < 2 * c.WaterTop - (c.WaterHalf ? 1 : 0) - 1) leaks++;
                            }
                        }
                    return (leaks, washes, wet);
                }
            }
            var with = Sides(true); var without = Sides(false);
            check(with.Washes > 500 && with.Wet > 500 && with.Wet == without.Wet && with.Leaks == without.Leaks && without.Washes == 0,
                $"no water runs out into a wash: {with.Leaks} low sides of {with.Wet} water columns with {with.Washes} wash columns, {without.Leaks} of {without.Wet} without them");
        }
        finally { try { Directory.Delete(dir, true); } catch (Exception) { } }
    }
}
