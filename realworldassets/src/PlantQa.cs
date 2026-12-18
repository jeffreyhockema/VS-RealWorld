using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets
{
    /// <summary>
    /// /rw plantqa: the survival uses of our plants, driven from the server as a player's tools would (the rig's bot cannot hold or
    /// use an item). Every check logs "[plantqa] name ok|FAIL detail".
    /// <list type="bullet">
    /// <item><c>/rw plantqa</c>: a knife cut on each of our grasses (leaves the eaten stubble with a Transient block entity, drops dry
    /// grass); the scythe's code prefixes against our mowable plants; planting a camas bulb and a wapato tuber (sneak-use on soil),
    /// picking them again; every one of our plants and bushes that carries <c>plantContainable</c> put into a flower pot and a
    /// planter; which cooking recipes accept our roots and acorns, and whether they have pie properties. It works on a stand of its
    /// own in free air near you, which it takes down again (<c>/rw plantqa keep</c> leaves it), and gives you back what you held.</item>
    /// <item><c>/rw plantqa bushes [radius]</c>: counts vanilla's wild berry bushes (game:fruitingbush-wild-*) on the ground around
    /// you, by fruit.</item>
    /// </list>
    /// </summary>
    public static class PlantQa
    {
        const string Dom = "realworldassets";

        public static string Run(ICoreServerAPI api, IServerPlayer plr, string mode, int radius)
        {
            var log = new List<string>();
            void Say(string name, bool ok, string detail = "")
            {
                string line = $"[plantqa] {name} {(ok ? "ok" : "FAIL")} {detail}".TrimEnd();
                api.Logger.Notification(line);
                log.Add(line);
            }
            if (mode == "bushes") { Bushes(api, plr, Math.Clamp(radius, 0, MaxBushRadius), Say); return string.Join(" | ", log); }
            var w = api.World;
            var ba = w.BlockAccessor;
            var soil = w.GetBlock(new AssetLocation("game:soil-medium-none"));
            var knife = w.GetItem(new AssetLocation("game:knife-generic-flint"));
            if (soil == null || knife == null) return $"plantqa: vanilla block or item not found (soil {soil?.Code}, knife {knife?.Code})";
            var slot = plr.InventoryManager.ActiveHotbarSlot;
            if (slot == null) return "plantqa: no hotbar slot is selected";
            var floor = FreeStand(api, plr.Entity.Pos.AsBlockPos);
            if (floor == null) return $"plantqa: no free air for the test stand ({StandX1 - StandX0 + 1} x {StandH + 1} x {StandZ + 1} blocks, up to {StandReach} blocks above you, outside land claims): stand in the open";
            var held = slot.Itemstack;
            var itemsBefore = new HashSet<long>(ItemsAt(api, floor).Select(e => e.EntityId));

            // a creative player's breaks drop nothing: test the drops as a survival player (restored at the end)
            var prevMode = plr.WorldData.CurrentGameMode;
            plr.WorldData.CurrentGameMode = EnumGameMode.Survival;
            try { RunChecks(api, plr, floor, soil, knife, slot, Say, log); }
            finally
            {
                plr.WorldData.CurrentGameMode = prevMode;
                slot.Itemstack = held;
                slot.MarkDirty();
                foreach (var e in ItemsAt(api, floor)) if (!itemsBefore.Contains(e.EntityId)) e.Die(EnumDespawnReason.Removed);
                if (mode != "keep") Stand(floor, p => ba.SetBlock(0, p));
            }
            return $"plantqa: {log.Count} checks, {log.Count(l => l.Contains(" FAIL"))} failed (see the server log)" + (mode == "keep" ? $"; the stand is left at {floor}" : "");
        }

        const int MaxBushRadius = 256;
        // the stand: a soil floor with three blocks of air above it, relative to its floor's corner
        const int StandX0 = -2, StandX1 = 14, StandZ = 3, StandH = 3, StandReach = 80;

        static void Stand(BlockPos floor, Action<BlockPos> each)
        {
            for (int dx = StandX0; dx <= StandX1; dx++)
                for (int dz = 0; dz <= StandZ; dz++)
                    for (int dy = StandH; dy >= 0; dy--)   // plants before the soil they stand on
                        each(floor.AddCopy(dx, dy, dz));
        }

        /// <summary>The lowest place for the stand, two blocks north of the player, at their height or above it, where every block of
        /// it is loaded air that nobody has claimed: the test never replaces anything. Null when there is none.</summary>
        static BlockPos FreeStand(ICoreServerAPI api, BlockPos at)
        {
            var ba = api.World.BlockAccessor;
            for (int up = 0; up <= StandReach; up++)
            {
                var floor = at.AddCopy(0, up, -3);
                bool free = true;
                Stand(floor, p =>
                {
                    if (!free) return;
                    free = p.X >= 0 && p.Z >= 0 && p.Y < api.WorldManager.MapSizeY - 1 && ba.GetChunkAtBlockPos(p) != null
                        && ba.GetBlock(p).Id == 0 && ba.GetBlock(p, BlockLayersAccess.Fluid).Id == 0 && !(api.World.Claims.Get(p)?.Length > 0);
                });
                if (free) return floor;
            }
            return null;
        }

        static Entity[] ItemsAt(ICoreServerAPI api, BlockPos floor) =>
            api.World.GetEntitiesAround(floor.ToVec3d().Add((StandX0 + StandX1) / 2.0, 1, StandZ / 2.0), 14, 14, e => e is EntityItem);

        static void RunChecks(ICoreServerAPI api, IServerPlayer plr, BlockPos floor, Block soil, Item knife, ItemSlot slot, Action<string, bool, string> Say, List<string> log)
        {
            var w = api.World;
            var ba = w.BlockAccessor;
            Stand(floor, p => { if (p.Y == floor.Y) ba.SetBlock(soil.Id, p); });

            // 1. a knife cut on each grass
            slot.Itemstack = new ItemStack(knife);
            Say("knife-is-active-tool", plr.InventoryManager.ActiveTool == EnumTool.Knife, plr.InventoryManager.ActiveTool?.ToString() ?? "none");
            int x = 0;
            foreach (var grass in w.Blocks.Where(b => b.Code?.Domain == Dom && b.Code.Path.StartsWith("grass-") && !b.Code.Path.EndsWith("-eaten")
                                                      && (b.Code.Path.EndsWith("-medium") || b.Code.Path == "grass-cheatgrass-short")))
            {
                var pos = floor.AddCopy(x++, 1, 0);
                ba.SetBlock(grass.Id, pos);
                ba.BreakBlock(pos, plr);
                var after = ba.GetBlock(pos);
                var be = ba.GetBlockEntity(pos);
                var drops = w.GetEntitiesAround(pos.ToVec3d().Add(0.5, 0.5, 0.5), 3, 3, e => e is EntityItem ei && ei.Itemstack?.Collectible?.Code?.Path == "drygrass").Length;
                Say("knife-cut " + grass.Code.Path, after.Code.Path.EndsWith("-eaten") && be != null && be.GetType().Name.Contains("Transient"),
                    $"-> {after.Code} entity {be?.GetType().Name ?? "none"}, {drops} dry grass dropped");
                // the cut again does not drop again (vanilla: an eaten tall grass gives nothing)
            }

            // 2. the scythe
            var scythe = w.GetItem(new AssetLocation("game:scythe-iron"));
            var prefixes = scythe?.Attributes?["codePrefixes"]?.AsArray<string>() ?? new string[0];
            foreach (var code in new[] { "grass-bunchgrass-medium", "grass-cheatgrass-short", "grass-wildoats-tall", "beargrass", "tallplant-sedge-land-normal", "tallplant-rush-land-normal", "tallplant-tule-land-normal" })
            {
                var b = w.GetBlock(new AssetLocation(Dom + ":" + code)) ?? w.Blocks.FirstOrDefault(bb => bb.Code?.Domain == Dom && bb.Code.Path.StartsWith(code + "-"));
                bool bExists = b != null && b.Id != 0;
                bool mow = bExists && prefixes.Any(pf => b.Code.Path.StartsWith(pf, StringComparison.Ordinal));
                if (!bExists && code.StartsWith("tallplant-tule")) { b = w.GetBlock(new AssetLocation("game:tallplant-tule-land-normal-free")); mow = b != null && prefixes.Any(pf => b.Code.Path.StartsWith(pf, StringComparison.Ordinal)); }
                Say("scythe-mows " + code, mow, bExists || b != null ? "" : "(block not found)");
            }

            // 3. planting a root, and picking it again
            foreach (var type in new[] { "camas", "wapato" })
            {
                var root = w.GetItem(new AssetLocation($"{Dom}:wildroot-{type}-raw"));
                if (root == null) { Say("plant-root " + type, false, "no such item"); continue; }
                var ground = floor.AddCopy(x++, 0, 2);
                var above = ground.UpCopy();
                slot.Itemstack = new ItemStack(root, 3);
                plr.Entity.Controls.ShiftKey = true;
                var sel = new BlockSelection { Position = ground.Copy(), Face = BlockFacing.UP, HitPosition = new Vec3d(0.5, 1, 0.5) };
                var handling = EnumHandHandling.NotHandled;
                root.OnHeldInteractStart(slot, plr.Entity, sel, null, true, ref handling);
                plr.Entity.Controls.ShiftKey = false;
                var planted = ba.GetBlock(above);
                Say("plant-root " + type, planted.Code?.Path == "flower-" + type && slot.StackSize == 2, $"-> {planted.Code}, {slot.StackSize} roots left in hand");
                slot.Itemstack = null;
                ba.BreakBlock(above, plr);
                int got = w.GetEntitiesAround(above.ToVec3d().Add(0.5, 0.5, 0.5), 3, 3, e => e is EntityItem ei && ei.Itemstack?.Collectible?.Code?.Path == $"wildroot-{type}-raw").Length;
                Say("pick-root " + type, got > 0, $"{got} root item entities dropped");
            }

            // 4. pots and planters: every plant of ours with plantContainable
            var smallPot = w.Blocks.FirstOrDefault(b => b.Code?.Domain == "game" && b.Code.Path.StartsWith("flowerpot-") && b.EntityClass == "PlantContainer" && b.Attributes?["plantContainerSize"].AsString() == "small");
            var largePot = w.Blocks.FirstOrDefault(b => b.Code?.Domain == "game" && b.Code.Path.Contains("planter-") && b.EntityClass == "PlantContainer" && b.Attributes?["plantContainerSize"].AsString() == "large");
            if (smallPot == null || largePot == null) { Say("pots", false, $"no flower pot or planter block found ({smallPot?.Code}, {largePot?.Code})"); return; }
            var potPos = floor.AddCopy(x++, 1, 1);
            var planterPos = floor.AddCopy(x++, 1, 1);
            ba.SetBlock(smallPot.Id, potPos);
            ba.SetBlock(largePot.Id, planterPos);
            var potBe = ba.GetBlockEntity(potPos) as BlockEntityPlantContainer;
            var planterBe = ba.GetBlockEntity(planterPos) as BlockEntityPlantContainer;
            var potted = new List<string>(); var notPotted = new List<string>();
            foreach (var b in w.Blocks.Where(b => b.Code?.Domain == Dom && b.Attributes != null && b.Attributes["plantContainable"].Exists))
            {
                var name = b.Code.Path;
                // only the containers the block declares (vanilla's saplings fit a planter, not a flower pot)
                bool wantS = b.Attributes["plantContainable"]["smallContainer"].Exists, wantL = b.Attributes["plantContainable"]["largeContainer"].Exists;
                bool s = !wantS || (potBe != null && potBe.TrySetContents(new ItemStack(b)));
                if (s && wantS) potBe.Inventory[0].Itemstack = null;
                bool l = !wantL || (planterBe != null && planterBe.TrySetContents(new ItemStack(b)));
                if (l && wantL) planterBe.Inventory[0].Itemstack = null;
                (s && l ? potted : notPotted).Add(name);
            }
            Say("pots", potBe != null && planterBe != null && notPotted.Count == 0 && potted.Count > 0, $"{potted.Count} blocks fit a flower pot and a planter; failed: {string.Join(",", notPotted.Take(8))}");
            foreach (var type in new[] { "camas-raw", "wapato-raw" })
            {
                var it = w.GetItem(new AssetLocation($"{Dom}:wildroot-{type}"));
                if (it != null) Say("pot-item " + type, it.Attributes == null || !it.Attributes["plantContainable"].Exists, "(by design the roots are food and are planted in the ground, not potted; vanilla potted only its cattail root, a plant)");
            }

            // 5. meals and pies
            var camas = new ItemStack(w.GetItem(new AssetLocation($"{Dom}:wildroot-camas-raw")));
            var wapato = new ItemStack(w.GetItem(new AssetLocation($"{Dom}:wildroot-wapato-raw")));
            var acorn = w.GetItem(new AssetLocation($"{Dom}:acorn-roasted")) ?? w.Items.FirstOrDefault(i => i.Code?.Domain == Dom && i.Code.Path.StartsWith("acorn") && i.Code.Path.Contains("roast"));
            var carrot = new ItemStack(w.GetItem(new AssetLocation("game:vegetable-carrot")));
            var meat = new ItemStack(w.GetItem(new AssetLocation("game:redmeat-raw"))); // stews take raw (or cured) meat, as in vanilla: cooked meat is no stew ingredient
            var recipes = api.GetCookingRecipes();
            foreach (var (name, stacks) in new (string, ItemStack[])[] {
                ("camas+wapato", new[] { camas, wapato, camas, wapato }), ("camas+meat", new[] { camas, camas, meat, meat }), ("wapato+carrot", new[] { wapato, wapato, carrot, carrot }),
                ("roasted acorn+meat", acorn == null ? new ItemStack[0] : new[] { new ItemStack(acorn), new ItemStack(acorn), meat, meat }) })
            {
                var hit = stacks.Length == 0 ? new List<string>() : recipes.Where(r => { try { return r.Matches(stacks); } catch { return false; } }).Select(r => r.Code).ToList();
                Say("meal " + name, hit.Count > 0, "recipes: " + string.Join(",", hit));
            }
            foreach (var path in new[] { "wildroot-camas-raw", "wildroot-wapato-raw", acorn?.Code?.Path })
            {
                if (path == null) continue;
                var it = w.GetItem(new AssetLocation($"{Dom}:{path}"));
                bool meal = it.Attributes["nutritionPropsWhenInMeal"].Exists, pie = it.Attributes["inPieProperties"].Exists;
                Say("props " + path, meal && pie, $"nutritionPropsWhenInMeal {meal}, inPieProperties {pie}");
            }
            slot.Itemstack = null;
        }

        /// <summary>/rw potfill: puts one plant block into the flower pot or planter at a position, the way the pots check does.</summary>
        public static TextCommandResult PotFill(ICoreServerAPI api, Vec3d at, string code)
        {
            var pos = at.AsBlockPos;
            var be = api.World.BlockAccessor.GetBlockEntity(pos) as BlockEntityPlantContainer;
            if (be == null) return TextCommandResult.Error($"no flower pot or planter at {pos}");
            var block = api.World.GetBlock(new AssetLocation(code.Contains(':') ? code : "game:" + code));
            if (block == null || block.Id == 0) return TextCommandResult.Error($"no block {code}");
            be.Inventory[0].Itemstack = null;
            if (!be.TrySetContents(new ItemStack(block))) return TextCommandResult.Error($"{block.Code} does not fit the container at {pos}");
            be.MarkDirty(true);
            return TextCommandResult.Success($"{block.Code} put into {be.Block?.Code} at {pos}");
        }

        static void Bushes(ICoreServerAPI api, IServerPlayer plr, int radius, Action<string, bool, string> say)
        {
            var ba = api.World.BlockAccessor;
            var c = plr.Entity.Pos.AsBlockPos;
            var counts = new SortedDictionary<string, int>();
            var absent = new SortedDictionary<string, int>();
            // vanilla plants Real World leaves out (UnderstoryPass.AbsentVanilla): none should be on the ground
            string[] gone = { "fruitingbush-wild-cloudberry", "fruitingbush-wild-beautyberry", "flower-catmint", "flower-edelweiss", "flower-daffodil",
                              "flower-rafflesia", "flower-croton", "mushroom-pinkoyster", "mushroom-shiitake", "mushroom-paddystraw", "silvertorchcactus" };
            var pos = new BlockPos(0);
            for (int x = c.X - radius; x <= c.X + radius; x++)
                for (int z = c.Z - radius; z <= c.Z + radius; z++)
                {
                    pos.Set(x, 0, z);
                    var chunk = ba.GetChunkAtBlockPos(pos);
                    if (chunk == null) continue;
                    int y = ba.GetTerrainMapheightAt(pos);
                    for (int dy = 1; dy <= 2; dy++)
                    {
                        pos.Y = y + dy;
                        var b = ba.GetBlock(pos);
                        if (b.Code?.Domain == "game" && gone.Any(g => b.Code.Path.StartsWith(g)))
                            absent[b.Code.Path] = absent.GetValueOrDefault(b.Code.Path) + 1;
                        if (b.Code?.Domain == "game" && b.Code.Path.StartsWith("fruitingbush-wild-"))
                        {
                            string fruit = b.Code.Path.Split('-')[2];
                            counts[fruit] = counts.GetValueOrDefault(fruit) + 1;
                        }
                    }
                }
            say("absent-vanilla-plants", absent.Count == 0, absent.Count == 0 ? "none found (as intended)" : string.Join(", ", absent.Select(kv => $"{kv.Key} {kv.Value}")));
            say("vanilla-wild-bushes", true, $"within {radius} of {c}: " + (counts.Count == 0 ? "none" : string.Join(", ", counts.Select(kv => $"{kv.Key} {kv.Value}"))));
        }
    }
}
