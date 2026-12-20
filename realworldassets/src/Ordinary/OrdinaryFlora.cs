using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using RealWorldAssets.Trees;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.API.Util;
using Vintagestory.ServerMods;
using Vintagestory.ServerMods.NoObf;

namespace RealWorldAssets.Ordinary
{
    /// <summary>
    /// Our trees and plants in an ordinary world. They join vanilla's own lists, each with its climate, as other flora mods'
    /// do (the trees in treeGenProps.TreeGens, the plants in the block patches), and nothing of those lists is taken out or
    /// changed, so whatever filters them (the Biomes mod, by our files in config/biomes) has ours too. It happens here and not
    /// by patching vanilla's files, as a Real World world must not have them: there Real World itself places our plants.
    /// <list type="bullet">
    /// <item>Trees: worldgen/rw-trees/&lt;species&gt;.json, its "ordinary" climate (<see cref="TreeRoster.OrdinaryVariants"/>), each grown
    /// through <see cref="WildTree"/>.</item>
    /// <item>Plants: worldgen/rw-ordinarypatches/*.json, vanilla's block patch format.</item>
    /// </list>
    /// </summary>
    static class OrdinaryFlora
    {
        /// <summary>The generators' folder: a name of their own beside the plain ones, which saplings, the zoo and /rwtree grow with.</summary>
        const string Folder = "wild/";

        public static void Start(ICoreServerAPI api)
        {
            // after vanilla's own (GenVegetationAndPatches, execute order 0.5), which reads its lists afresh each time
            api.Event.InitWorldGenerator(() =>
            {
                try { Join(api); }
                catch (Exception e) { api.Logger.Error("Flora & Fauna: our trees and plants could not join this world's: {0}", e); }
            }, "standard");
        }

        public static void Release() => TreeShape.Clear();

        static void Join(ICoreServerAPI api)
        {
            var veg = api.ModLoader.GetModSystem<GenVegetationAndPatches>();
            var supplier = AccessTools.Field(typeof(GenVegetationAndPatches), "treeSupplier")?.GetValue(veg) as WgenTreeSupplier;
            var props = supplier == null ? null : AccessTools.Field(typeof(WgenTreeSupplier), "treeGenProps")?.GetValue(supplier) as TreeGenProperties;
            if (props?.TreeGens == null || veg.bpc?.Patches == null)
            {
                api.Logger.Error("Flora & Fauna: this version of the game places its trees and plants in a way this mod does not know; ours will not grow in this world.");
                return;
            }
            int trees = Trees(api, props, out int species);
            int plants = Plants(api, veg, AccessTools.Field(typeof(WgenTreeSupplier), "treeGenerators")?.GetValue(supplier) as TreeGeneratorsUtil);
            api.Logger.Notification("Flora & Fauna: {0} of our tree species ({1} kinds beside {2} of the world's own) and {3} plant patches grow in this world.", species, trees, props.TreeGens.Length - trees, plants);
        }

        static int Trees(ICoreServerAPI api, TreeGenProperties props, out int species)
        {
            GiveVines(api);
            var list = new List<TreeVariant>();
            var seen = new HashSet<string>();
            foreach (var (sp, size, v) in TreeRoster.OrdinaryVariants())
            {
                var gen = TreeRoster.Generator(v.Generator);
                if (gen == null) { api.Logger.Warning("Flora & Fauna: {0} {1}: no tree generator {2}.", sp.Id, size, v.Generator); continue; }
                SetTreeType(gen, sp.Id);
                var code = new AssetLocation(v.Generator.Domain, Folder + v.Generator.Path);
                api.World.TreeGenerators[code] = new WildTree(gen, sp.Id, v.MinSize * 0.6f);
                v.Generator = code;
                list.Add(v);
                seen.Add(sp.Id);
            }
            props.TreeGens = props.TreeGens.Append(list.ToArray());
            species = seen.Count;
            return list.Count;
        }

        static int Plants(ICoreServerAPI api, GenVegetationAndPatches veg, TreeGeneratorsUtil gens)
        {
            var rock = api.Assets.Get("worldgen/rockstrata.json").ToObject<RockStrataConfig>();
            var rnd = new LCGRandom(api.WorldManager.Seed + 7411);
            var ours = new List<BlockPatch>();
            foreach (var file in api.Assets.GetMany<BlockPatch[]>(api.Logger, "worldgen/rw-ordinarypatches/").OrderBy(f => f.Key.ToString(), StringComparer.Ordinal))
                foreach (var p in file.Value)
                {
                    // after vanilla's, so that each of those keeps its place in the list, which its random is seeded by
                    p.Init(api, rock, rnd, veg.bpc.Patches.Length + ours.Count);
                    if (p.Blocks.Length > 0 || p.BlocksByRockType?.Count > 0) ours.Add(p);
                }
            veg.bpc.Patches = veg.bpc.Patches.Append(ours.ToArray());
            veg.bpc.PatchesNonTree = veg.bpc.PatchesNonTree.Append(ours.Where(p => p.Placement != EnumBlockPatchPlacement.OnTrees && p.Placement != EnumBlockPatchPlacement.UnderTrees).ToArray());
            if (gens != null && AccessTools.Field(typeof(TreeGeneratorsUtil), "forestFloorSystem")?.GetValue(gens) is ForestFloorSystem floor) floor.SetBlockPatches(veg.bpc);
            return ours.Count;
        }

        /// <summary>
        /// Vanilla's temperate trees carry wild vines where it is warm and wet (WgenTreeSupplier gives each tree its chance); our
        /// generators name no vine block, so they are given vanilla's (as Real World does in its worlds, SurfaceResources.GiveVines).
        /// </summary>
        static void GiveVines(ICoreServerAPI api)
        {
            var vine = api.World.GetBlock(new AssetLocation("game:wildvine-section-north"));
            var end = api.World.GetBlock(new AssetLocation("game:wildvine-end-north"));
            if (vine == null) return;
            foreach (var kv in api.World.TreeGenerators)
                if (kv.Key.Domain == "realworldassets" && Config(kv.Value)?.treeBlocks is { vinesBlock: null } blocks) { blocks.vinesBlock = vine; blocks.vinesEndBlock = end; }
        }

        /// <summary>Conifer or broadleaf, which vanilla's plants under trees (mushrooms, ferns) ask for and takes from its own list of woods.</summary>
        static void SetTreeType(ITreeGenerator gen, string species)
        {
            if (Config(gen) is { Treetype: EnumTreeType.Any } cfg && species is not ("fanpalm" or "joshuatree"))
                cfg.Treetype = DeadWood.IsBroadleaf(species) ? EnumTreeType.Decidious : EnumTreeType.Conifer;
        }

        static TreeGenConfig Config(ITreeGenerator gen) => gen is TreeGen tg ? AccessTools.Field(typeof(TreeGen), "config")?.GetValue(tg) as TreeGenConfig : null;
    }
}
