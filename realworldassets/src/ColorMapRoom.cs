using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Vintagestory.API.Client;
using Vintagestory.API.Common;

namespace RealWorldAssets
{
    /// <summary>
    /// The game has room for 40 colour maps in all (colorMapRects[40] in its colormap.vsh, and as many in the client), and does not
    /// check: with one more every client crashes while it joins (IndexOutOfRangeException in ClientWorldMap.PopulateColorMaps). Vanilla
    /// has 26 and we have 14, so any mod that adds one (Wildcraft: Fruits and Nuts adds four) is too many. Then ours make room: as many
    /// as are over give up their own place and share another's, the least noticeable first (<see cref="Shares"/>).
    /// A map that shares stays registered under its code, so every block and shape that names it still finds it, but it is not laid out
    /// in the atlas and its rectangle index is the other's. With 40 maps or fewer nothing changes.
    /// </summary>
    public class ColorMapRoom : ModSystem
    {
        public const int Room = 40;

        /// <summary>Which of ours gives up its place, in this order, and whose it takes. Chosen by the mean colour difference over the
        /// year (docs/VEGETATION.md, "Custom colour maps"); a map of a tree that drops its leaves shares only with another such map. The
        /// dogwood's white bracts are not in it: no other map is white.</summary>
        public static readonly (string Code, string With)[] Shares =
        {
            ("realworldSeasonalNeedlesCool", "realworldSeasonalNeedlesBlue"),
            ("realworldSeasonalChinquapinGold", "realworldSeasonalJuniperDusty"),
            ("realworldSeasonalBlackoakFlush", "realworldSeasonalWhiteoakAutumn"),
            ("realworldSeasonalDogwood", "realworldSeasonalWhiteoakAutumn"),
            ("realworldSeasonalYuccaGreen", "realworldSeasonalJuniperDusty"),
            ("realworldSeasonalAlderDrab", "realworldSeasonalWhiteoakAutumn"),
            ("realworldSeasonalLarchGold", "realworldSeasonalWhiteoakAutumn"),
            ("realworldSeasonalEucalyptusBlue", "realworldSeasonalNeedlesBlue"),
            ("realworldSeasonalJuniperDusty", "realworldSeasonalNeedlesBlue"),
            ("realworldSeasonalBlueoakDrought", "realworldSeasonalWillowSilver"),
            ("realworldSeasonalWillowSilver", "realworldSeasonalWhiteoakAutumn"),
            ("realworldSeasonalNeedlesBlue", "seasonalNeedles"),
            ("realworldSeasonalWhiteoakAutumn", "seasonalOak"),
        };

        ICoreClientAPI capi;

        public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Client;

        // after every mod that registers maps: vanilla's LoadColorMaps (0.3), and Real World's RealClimate (0.71), which registers the
        // deciduous ones again. The client lays them out after all mods' AssetsLoaded
        public override double ExecuteOrder() => 10;

        public override void AssetsLoaded(ICoreAPI api)
        {
            capi = (ICoreClientAPI)api;
            var maps = Maps();
            if (maps == null) { Mod.Logger.Warning("Flora & Fauna: the client's colour maps were not found; with more than {0} the game crashes.", Room); return; }
            int all = maps.Count(m => m.LoadIntoBlockTextureAtlas);
            var given = MakeRoom(maps);
            if (given.Count > 0)
                Mod.Logger.Notification("Flora & Fauna: {0} colour maps with the other mods', and the game has room for {1}: {2} of ours share a similar one ({3}).", all, Room, given.Count, string.Join(", ", given));
            if (all - given.Count > Room)
                Mod.Logger.Error("Flora & Fauna: the installed mods register {0} colour maps, more than the game's {1} even with ours sharing. The game will crash: take out a mod that adds season or climate colour maps.", all - given.Count, Room);
        }

        /// <summary>The client's colour maps in their order (a field of the game's own client class), or null.</summary>
        List<ColorMap> Maps()
        {
            try
            {
                return (AccessTools.Field(capi.World.GetType(), "ColorMaps")?.GetValue(capi.World) as IEnumerable<KeyValuePair<string, ColorMap>>)
                    ?.Select(kv => kv.Value).Where(m => m != null).ToList();
            }
            catch (Exception) { return null; }
        }

        /// <summary>Takes as many of ours out of the atlas as are over <paramref name="room"/> and points each at the map it shares.
        /// Returns the codes.</summary>
        public static List<string> MakeRoom(IList<ColorMap> maps, int room = Room)
        {
            var byCode = new Dictionary<string, ColorMap>(StringComparer.Ordinal);
            foreach (var m in maps) if (m.Code != null) byCode[m.Code] = m;
            int over = maps.Count(m => m.LoadIntoBlockTextureAtlas) - room;
            var given = new List<(ColorMap Map, ColorMap With)>();
            foreach (var (code, with) in Shares)
            {
                if (given.Count >= over) break;
                if (!byCode.TryGetValue(code, out var map) || !map.LoadIntoBlockTextureAtlas || !byCode.TryGetValue(with, out var other)) continue;
                map.LoadIntoBlockTextureAtlas = false;
                given.Add((map, other));
            }
            // the index the client will give each map that is laid out (ClientWorldMap.LoadColorMaps: its place among them, and its flags)
            int at = 0;
            var index = new Dictionary<ColorMap, int>();
            foreach (var m in maps) if (m.LoadIntoBlockTextureAtlas) index[m] = at++ + (m.ExtraFlags << 6);
            // (last first: a map may share one that shares in its turn)
            for (int i = given.Count - 1; i >= 0; i--)
            {
                var (map, other) = given[i];
                // the same picture too, for the colours the client works out itself (particles, the map)
                map.Texture = other.Texture; map.Padding = other.Padding; map.ExtraFlags = other.ExtraFlags;
                map.RectIndex = index[map] = index.TryGetValue(other, out int r) ? r : other.RectIndex;
            }
            return given.Select(g => g.Map.Code).ToList();
        }
    }
}
