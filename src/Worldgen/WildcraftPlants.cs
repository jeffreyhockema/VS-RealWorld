using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Server;
using Vintagestory.GameContent;
using Vintagestory.ServerMods.NoObf;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Wildcraft: Fruits and Nuts (mod id wildcraftfruit) in a Real World world. It puts its own bushes, vines and cacti in the
    /// place of vanilla's berry and cactus patches and adds about a hundred more, from every continent, each by climate alone; under
    /// its own block codes, which <see cref="UnderstoryPass"/>'s lists of vanilla's plants do not know. The rule is the same as for
    /// vanilla's (docs/VEGETATION.md, "Wildcraft: Fruits and Nuts"): natives, their nearest stand-ins and the introduced plants that
    /// persist, so this is a list of what stays, and a plant a later version adds is left out until it is on it. Its fruit trees
    /// are one patch of many species, chosen by the block itself: there the species are cut down (<see cref="LimitTrees"/>).
    /// Ordinary worlds are not touched.
    /// </summary>
    public static class WildcraftPlants
    {
        public const string Domain = "wildcraftfruit";

        /// <summary>Its plants that stay, by the type in the block code (berrybush-huckleberry-ripe: huckleberry).</summary>
        public static readonly HashSet<string> Kept = new HashSet<string>(StringComparer.Ordinal)
        {
            // native here (its species or our form of it)
            "huckleberry", "snowberry", "blackelder", "juniper", "honeysuckle", "bearberry", "crowberry", "cranberry", "bilberry", "strawberry", "sumac",
            "topsaguaro", "youngsaguaro",
            // stand-ins: currants and gooseberry (our Ribes), hazel (beaked hazel), bunchberry, dewberry (trailing blackberry), baneberry (red
            // baneberry), woodbine (orange honeysuckle), barrel cactus (the Mojave's)
            "blackcurrant", "redcurrant", "whitecurrant", "gooseberry", "hazel", "bunchberry", "dewberry", "baneberry", "woodbine", "barrelcactus",
            // introduced, and persist without people
            "dogrose", "ivy", "bitternightshade", "blacknightshade", "pokeberry",
        };

        /// <summary>Its berries that our own thickets stand in for (<see cref="UnderstoryPass.ReplacedVanilla"/>): kept only without a content mod.</summary>
        public static readonly HashSet<string> Replaced = new HashSet<string>(StringComparer.Ordinal) { "blueberry", "brambleberry", "raspberry" };

        /// <summary>Plants kept only inside a box of latitude and longitude (as <see cref="UnderstoryPass.VanillaOnlyIn"/>): the
        /// saguaro along the Colorado River, and lemonade berry (its sumac, Rhus integrifolia) on the southern California coast. Only for
        /// plants of open ground: vanilla's forest floor, which hangs the vines and plants the shade, has one list for the whole world.</summary>
        public static readonly (string Type, double MinLat, double MaxLat, double MinLon, double MaxLon)[] OnlyIn = {
            ("saguaro", 32.4, 35.2, -114.9, -100.0),
            ("sumac", 32.4, 34.7, -120.7, -116.8) };

        /// <summary>The fruit tree species that stay: hazel, hawthorn, crabapple, rowan and hackberry for our natives, and the feral orchard
        /// trees (apple, cherry, plums, walnut, fig). Its oaks and yew are ours already (realworldassets).</summary>
        public static readonly HashSet<string> KeptTrees = new HashSet<string>(StringComparer.Ordinal)
        {
            "hazelnut", "hawthorn", "crabapple", "rowan", "commonhackberry", "wildapple", "mazzard", "cherryplum", "purpleplum", "damsonplum", "walnut", "fig",
        };

        public static bool Is(BlockPatch p) => p.blockCodes?.Length > 0 && p.blockCodes[0].Domain == Domain;

        /// <summary>The plant's type in a block's path (its second part).</summary>
        static string TypeOf(string path) { var s = path.Split('-'); return s.Length > 1 ? s[1] : path; }

        /// <summary>Whether a patch of its goes: any of its blocks is a plant that does not stay (its hybrids share a patch with a parent).
        /// Its crops stay as vanilla's do (wild crops are the only source of their seeds), and the fruit tree patch, whose species
        /// <see cref="LimitTrees"/> picks. Its juniper is the common juniper of the mountains; the second patch of it, for hot dry
        /// lands (20 C and more), stands for a Mediterranean one and goes.</summary>
        public static bool IsDropped(BlockPatch p, bool replacing) => Is(p)
            && (p.blockCodes.Any(c => c.Domain == Domain && !Stays(c.Path, replacing)) || p.MinTemp >= 15 && TypeOf(p.blockCodes[0].Path) == "juniper");

        public static bool Stays(string path, bool replacing)
        {
            if (path.StartsWith("crop-", StringComparison.Ordinal) || path.StartsWith("fruittree-", StringComparison.Ordinal)) return true;
            string type = TypeOf(path);
            return Kept.Contains(type) || !replacing && Replaced.Contains(type);
        }

        /// <summary>Whether a patch is one of an <see cref="OnlyIn"/> plant.</summary>
        public static bool IsOf(BlockPatch p, string type) => Is(p) && TypeOf(p.blockCodes[0].Path).EndsWith(type, StringComparison.Ordinal);

        /// <summary>Leaves only <see cref="KeptTrees"/> among the species its wild fruit trees are picked from. The block belongs to this
        /// server and this world, so an ordinary world loaded later has them all.</summary>
        public static void LimitTrees(ICoreServerAPI api, Action<string> log)
        {
            if (api.World.GetBlock(new AssetLocation(Domain, "fruittree-branch")) is not BlockFruitTreeBranch b || b.WorldGenConds == null) return;
            int all = b.WorldGenConds.Length;
            // (an empty list would throw in vanilla's TryPlaceBlockForWorldGen: a version that renames them all keeps its own)
            var kept = b.WorldGenConds.Where(c => KeptTrees.Contains(c.Type)).ToArray();
            if (kept.Length == 0 || kept.Length == all) return;
            b.WorldGenConds = kept;
            log?.Invoke($"Real World: Wildcraft: Fruits and Nuts: {kept.Length} of its {all} fruit tree species grow wild here (natives, stand-ins and feral orchard trees).");
        }
    }
}
