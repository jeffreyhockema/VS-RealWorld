using Vintagestory.API.Common;

namespace RealWorldAssets.Birds.Brain
{
    /// <summary>
    /// The online players, refreshed at most every 250 ms: the birds ask for them several times a second each, and the engine
    /// builds a new array on every call. Server main thread only. It holds the players of one world and lets go of them when
    /// that world is not the one asking, so a closed world is not kept alive by it.
    /// </summary>
    public static class PlayerCache
    {
        const long MaxAgeMs = 250;
        static IWorldAccessor world;
        static IPlayer[] players = System.Array.Empty<IPlayer>();
        static long at = long.MinValue;

        public static IPlayer[] Get(IWorldAccessor w)
        {
            long now = w.ElapsedMilliseconds;
            if (!ReferenceEquals(w, world) || now < at || now - at >= MaxAgeMs)
            {
                world = w; at = now;
                players = w.AllOnlinePlayers;
            }
            return players;
        }

        /// <summary>Drops the world and the players (a world closing).</summary>
        public static void Clear()
        {
            world = null; players = System.Array.Empty<IPlayer>(); at = long.MinValue;
        }
    }
}
