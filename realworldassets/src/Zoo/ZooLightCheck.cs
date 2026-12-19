using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.Common;
using Vintagestory.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// Whether the sun reaches the ground of a chunk column, and putting it right where it does not. The server's light thread passes
    /// over blocks in chunks that are not loaded: a column let go while its light was still to be done was saved with ground at light 0
    /// where a hill had been cut away, and stayed black (2026-12-19). The build now keeps its columns until the light is done, and looks
    /// them all over at the end, which also heals a site built before that when it is built again.
    /// </summary>
    static class SunCheck
    {
        /// <summary>How much darker than by its own sum a place may be.</summary>
        const int Slack = 4;

        static IWorldChunk[] Column(ICoreServerAPI api, int cx, int cz)
        {
            const int cs = GlobalConstants.ChunkSize;
            var l = new IWorldChunk[api.WorldManager.MapSizeY / cs];
            for (int cy = 0; cy < l.Length; cy++) if ((l[cy] = api.WorldManager.GetChunk(cx, cy, cz)) == null) return null;
            return l[0].MapChunk?.RainHeightMap == null ? null : l;
        }

        /// <summary>The places of a column (of 1024, each above the highest block that stops rain) with less light than the sun sends
        /// straight down to them; -1 when the column is not loaded.</summary>
        public static int Dark(ICoreServerAPI api, int cx, int cz)
        {
            var l = Column(api, cx, cz);
            return l == null ? -1 : Dark(api, l, cx, cz);
        }

        static int Dark(ICoreServerAPI api, IWorldChunk[] l, int cx, int cz)
        {
            const int cs = GlobalConstants.ChunkSize;
            var rain = l[0].MapChunk.RainHeightMap;
            int full = api.World.SunBrightness, top = Top(l, rain), n = 0;
            var p = new BlockPos(0);
            foreach (int cy in rain.Select(h => (h + 1) / cs).Distinct()) if (cy < l.Length) l[cy].Unpack_ReadOnly();
            for (int i = 0; i < cs * cs; i++)
            {
                int y = rain[i] + 1;
                if (y >= l.Length * cs) continue;
                int sun = l[y / cs].Lighting.GetSunlight(y % cs * cs * cs + i);
                if (sun >= full - Slack) continue;
                int due = full;
                for (int yy = Math.Min(top * cs + cs, l.Length * cs) - 1; yy > y && due - Slack > sun; yy--)
                {
                    var ch = l[yy / cs];
                    ch.Unpack_ReadOnly();
                    due -= ch.GetLightAbsorptionAt(yy % cs * cs * cs + i, p.Set(cx * cs + i % cs, yy, cz * cs + i / cs), api.World.Blocks);
                }
                if (sun < due - Slack) n++;
            }
            return n;
        }

        static int Top(IWorldChunk[] l, ushort[] rain) => Math.Min(l.Length - 1, Math.Max(l[0].MapChunk.YMax, rain.Max()) / GlobalConstants.ChunkSize);

        /// <summary>Works out a column's sunlight from the open sky down, then lets it run on inside the column and across its edges both
        /// ways, as the world generator does. Lamps keep their light (the game's own FullRelight puts it back in the wrong places). Gives
        /// the height, in chunks, up to which the light may have changed.</summary>
        public static int Relight(ICoreServerAPI api, int cx, int cz)
        {
            var l = Column(api, cx, cz);
            if (l == null) return -1;
            int top = l.Length - 1, full = api.World.SunBrightness;
            // from the lowest chunk over all blocks that has open sky above it
            for (int cy = Top(l, l[0].MapChunk.RainHeightMap); cy < l.Length - 1; cy++)
            {
                l[cy + 1].Unpack_ReadOnly();
                bool sky = true;
                for (int i = 0; i < 1024 && sky; i++) sky = l[cy + 1].Lighting.GetSunlight(i) == full;
                if (sky) { top = cy; break; }
            }
            var by = ((ServerMain)api.World).WorldMap.chunkIlluminatorMainThread;
            by.Sunlight(l, cx, top, cz, 0);
            by.SunlightFlood(l, cx, top, cz);
            by.SunLightFloodNeighbourChunks(l, cx, top, cz, 0);
            for (int cy = 0; cy <= top; cy++) { l[cy].MarkModified(); SiteWrites.Hold(l[cy] as WorldChunk); }
            return top;
        }
    }

    public sealed partial class ZooBuilder
    {
        const int SunBudgetMs = 40;
        /// <summary>The longest the light of a finished site is waited for before its chunk columns are let go all the same.</summary>
        const int LightPatienceMs = 300000;

        /// <summary>The chunk columns of the runs whose light is not finished yet, and those still to be looked over (null: not begun).</summary>
        readonly HashSet<(int cx, int cz)> sunColumns = new();
        Queue<(int cx, int cz)> sunLeft;
        int sunSeen, sunDark, sunStill;

        /// <summary>Looks over the next columns of the finished site; true when all are through.</summary>
        bool CheckSun(SiteWrites w)
        {
            if (sunLeft == null) { sunLeft = new(sunColumns); sunSeen = sunDark = sunStill = 0; }
            var sw = Stopwatch.StartNew();
            while (sunLeft.Count > 0 && sw.ElapsedMilliseconds < SunBudgetMs)
            {
                var (cx, cz) = sunLeft.Dequeue();
                int dark = SunCheck.Dark(api, cx, cz);
                if (dark < 0) continue;
                sunSeen++;
                if (dark == 0) continue;
                sunDark++;
                int top = SunCheck.Relight(api, cx, cz);
                if (SunCheck.Dark(api, cx, cz) > 0) sunStill++;
                for (int cy = w.Floor; cy <= top; cy++)
                    foreach (var (dx, dz) in new[] { (0, 0), (-1, 0), (1, 0), (0, -1), (0, 1) })
                        if (api.WorldManager.GetChunk(cx + dx, cy, cz + dz) is WorldChunk ch) { SiteWrites.Hold(ch); w.SendLater(cx + dx, cy, cz + dz); }
            }
            return sunLeft.Count == 0;
        }

        /// <summary>For the check command: how many of the site's loaded chunk columns the sun does not reach.</summary>
        string SunReport()
        {
            const int cs = GlobalConstants.ChunkSize;
            var r = record;
            if (r == null || r.Kind != "site") return "";
            int all = 0, loaded = 0, dark = 0;
            var at = new List<string>();
            for (int cx = r.X1 / cs; cx <= r.X2 / cs; cx++)
                for (int cz = r.Z1 / cs; cz <= r.Z2 / cs; cz++)
                {
                    all++;
                    int n = SunCheck.Dark(api, cx, cz);
                    if (n < 0) continue;
                    loaded++;
                    if (n == 0) continue;
                    if (++dark <= 8) at.Add($"\n  dark: {n} places in the chunk column at {cx * cs + cs / 2} {cz * cs + cs / 2}");
                }
            return $"\nLight: {dark} dark chunk columns among the {loaded} loaded of {all}." + string.Concat(at);
        }
    }
}
