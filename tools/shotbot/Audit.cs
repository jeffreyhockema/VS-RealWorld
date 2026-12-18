using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Text;
using System.Text.Json;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.Util;
using Vintagestory.GameContent;

namespace ShotBot;

/// <summary>
/// What the running game itself makes of our assets (tools/assets/handbookcheck.py reads the files):
///   hbaudit [part parts]   every handbook page of our blocks, items and creatures as the player would read it (handbook.jsonl), and our
///                 collectibles with no page of their own (handbook-nopage.txt)
///   recipeaudit   every grid recipe that takes or makes something of ours, laid out in a crafting grid: does the game's own search
///                 find it, or does another recipe take its place (recipes.jsonl)
/// Both work a little each tick, so the client stays connected, and end with "#audit ... done" in the bot's log and in audit.txt.
/// </summary>
public class Audit
{
    static readonly string[] Ours = { "realworld", "realworldassets" };
    readonly ICoreClientAPI capi;
    readonly string dir;
    readonly Action<string> log;
    /// <summary>Set when the started audit has written its file; the bot waits for it.</summary>
    public bool Done { get; private set; }

    public Audit(ICoreClientAPI capi, string dir, Action<string> log) { this.capi = capi; this.dir = dir; this.log = log; }

    static bool IsOurs(AssetLocation c) => c != null && Ours.Contains(c.Domain);

    void Run<T>(string name, List<T> todo, Action<T> each, Action end)
    {
        int i = 0; var total = Stopwatch.StartNew(); long id = 0;
        id = capi.Event.RegisterGameTickListener(_ =>
        {
            var sw = Stopwatch.StartNew();
            while (i < todo.Count && sw.ElapsedMilliseconds < 400)
            {
                try { each(todo[i]); } catch (Exception e) { log("#audit " + name + " " + i + ": " + e.Message); }
                i++;
            }
            if (i < todo.Count) return;
            capi.Event.UnregisterGameTickListener(id);
            end();
            Done = true;
            string done = $"#audit {name} done: {todo.Count} in {total.Elapsed.TotalSeconds:0} s";
            log(done); File.AppendAllText(Path.Combine(dir, "audit.txt"), done + "\n");
        }, 20);
    }

    /// <summary>Part `part` (from 1) of `parts` of the pages: a whole handbook takes minutes, so it can be split over steps or rig lanes.</summary>
    public void Handbook(int part, int parts)
    {
        var all = ObjectCacheUtil.TryGet<ItemStack[]>(capi, "handbookallstacks");
        if (all == null) { log("#audit: the handbook's stacks are not there yet"); Done = true; return; }
        var mine = all.Where(s => IsOurs(s.Collectible.Code)).ToList();
        var paged = new HashSet<string>(mine.Select(s => s.Class + s.Collectible.Code.ToString()));
        File.WriteAllLines(Path.Combine(dir, "handbook-nopage.txt"), capi.World.Collectibles.Where(c => IsOurs(c.Code) && !paged.Contains(c.ItemClass + c.Code.ToString()))
            .Select(c => c.ItemClass + "\t" + c.Code + "\t" + c.GetHeldItemName(new ItemStack(c)) + "\t" + (c.CreativeInventoryTabs?.Length ?? 0) + "\t" + (c.Attributes?["handbook"]?.ToString() ?? "")));
        var sb = new StringBuilder();
        Run($"handbook {part}/{parts}", mine.Where((_, i) => i % parts == part - 1).ToList(), s =>
        {
            var slot = new DummySlot(s);
            var info = s.Collectible.GetBehavior<CollectibleBehaviorHandbookTextAndExtraInfo>().GetHandbookInfo(slot, capi, all, _ => true);
            var text = new StringBuilder();
            foreach (var c in info)
            {
                if (c is RichTextComponent r) text.Append(r.DisplayText);
                else if (c is SlideshowItemstackTextComponent ss) text.Append('[').Append(ss.Itemstacks?.Length > 0 ? string.Join("|", ss.Itemstacks.Take(4).Select(x => x?.GetName())) : "?").Append(']');
                else if (c is SlideshowGridRecipeTextComponent) text.Append("[grid]");
            }
            sb.AppendLine(JsonSerializer.Serialize(new { cls = s.Class.ToString(), code = s.Collectible.Code.ToString(), page = GuiHandbookItemStackPage.PageCodeForStack(s), name = s.GetName(),
                desc = s.Collectible.GetItemDescText(), info = s.GetDescription(capi.World, slot, false), text = text.ToString(), tabs = s.Collectible.CreativeInventoryTabs }));
        }, () => File.AppendAllText(Path.Combine(dir, "handbook.jsonl"), sb.ToString()));
    }

    public void Recipes()
    {
        var world = capi.World; var player = world.Player;
        var fast = world.FastSearchRecipesByIngredient.ToList();
        var byColl = new Dictionary<string, List<GridRecipe>>();
        var colls = world.Collectibles.Where(c => c.Code != null).ToList();
        bool Touches(GridRecipe r) => IsOurs(r.Output?.Code) || IsOurs(r.Name) || r.ResolvedIngredients?.Any(i => IsOurs(i?.Code)) == true;
        var mine = world.GridRecipes.Where(r => r.Enabled && Touches(r)).ToList();
        var off = world.GridRecipes.Where(r => !r.Enabled && Touches(r)).Select(r => r.Name + " " + r.Output?.Code).ToList();
        File.WriteAllLines(Path.Combine(dir, "recipes-disabled.txt"), off);
        // the recipes one stack can be part of, as InventoryCraftingGrid.FindMatchingRecipe lists them
        List<GridRecipe> For(ItemStack st)
        {
            string k = st.Class + st.Collectible.Code.ToString() + st.Attributes?.ToJsonToken();
            if (byColl.TryGetValue(k, out var l)) return l;
            l = new List<GridRecipe>();
            foreach (var f in fast) if (f.Key.SatisfiesAsIngredient(st, false)) foreach (var r in f.Value) if (r is GridRecipe { Enabled: true } g) l.Add(g);
            return byColl[k] = l;
        }
        // a tool is an ingredient of any code with a tag (tool-axe, tool-saw)
        static string TagKey(CraftingRecipeIngredient ing)
        {
            using var ms = new MemoryStream(); using var w = new BinaryWriter(ms);
            ing.Tags.ToBytes(w); w.Flush();
            return Convert.ToBase64String(ms.ToArray());
        }
        var choices = new Dictionary<string, List<ItemStack>>();
        List<ItemStack> Choices(CraftingRecipeIngredient ing)
        {
            string k = ing.Type + "|" + ing.Code + "|" + ing.MatchingType + "|" + string.Join(",", ing.AllowedVariants ?? Array.Empty<string>()) + "|" + string.Join(",", ing.SkipVariants ?? Array.Empty<string>()) + "|" + ing.Quantity + ing.Attributes + "|" + TagKey(ing);
            if (choices.TryGetValue(k, out var l)) return l;
            l = new List<ItemStack>();
            if (ing.ResolvedItemStack != null && ing.MatchingType == EnumRecipeMatchType.Exact) { var s = ing.ResolvedItemStack.Clone(); s.StackSize = Math.Max(1, ing.Quantity); l.Add(s); }
            else foreach (var c in colls)
            {
                if (c.ItemClass != ing.Type) continue;
                var s = new ItemStack(c, Math.Max(1, ing.Quantity));
                if (ing.SatisfiesAsIngredient(s)) l.Add(s);
            }
            return choices[k] = l;
        }
        var sb = new StringBuilder();
        Run("recipes", mine, r =>
        {
            var lists = r.ResolvedIngredients.Select(i => i == null ? null : Choices(i)).ToArray();
            string ings = string.Join(" ", r.ResolvedIngredients.Where(i => i != null).Select(i => i.Code + (i.AllowedVariants == null ? "" : "{" + string.Join(",", i.AllowedVariants.Take(3)) + "}") + "x" + i.Quantity).Distinct());
            void Out(string status, string with) => sb.AppendLine(JsonSerializer.Serialize(new { name = r.Name?.ToString(), output = r.Output?.Code?.ToString(), n = r.Output?.ResolvedItemStack?.StackSize ?? 0, pattern = r.IngredientPattern, ings, status, with }));
            if (r.Width > 3 || r.Height > 3) { Out("too large", ""); return; }
            int bad = Array.FindIndex(lists, l => l != null && l.Count == 0);
            if (bad >= 0) { Out("nothing fits", r.ResolvedIngredients[bad].Code.ToString()); return; }
            var tries = new HashSet<string>(); string last = null;
            foreach (double at in new[] { 0.0, 0.5, 0.999 })
            {
                var slots = new ItemSlot[9]; for (int i = 0; i < 9; i++) slots[i] = new DummySlot();
                for (int i = 0; i < lists.Length; i++) if (lists[i] != null) slots[i / r.Width * 3 + i % r.Width].Itemstack = lists[i][(int)(at * lists[i].Count)].Clone();
                string key = string.Join(" ", slots.Select(s => s.Itemstack?.Collectible.Code.ToString() ?? "_"));
                if (!tries.Add(key)) continue;
                var cands = slots.Where(s => s.Itemstack != null).SelectMany(s => For(s.Itemstack)).Distinct().ToList();
                var hit = cands.FirstOrDefault(c => !c.Shapeless && c.Matches(player, world, slots, 3)) ?? cands.FirstOrDefault(c => c.Shapeless && c.Matches(player, world, slots, 3));
                if (hit == null) { Out("does not match", key); return; }
                if (hit != r && (hit.Output.Code.ToString() != r.Output.Code.ToString() || hit.Output.ResolvedItemStack?.StackSize != r.Output.ResolvedItemStack?.StackSize)) { Out("another recipe wins", key + " -> " + hit.Name + " = " + hit.Output.Code + " x" + hit.Output.ResolvedItemStack?.StackSize); return; }
                last = key;
            }
            Out("ok", last);
        }, () =>
        {
            // the barrel's recipes: what they ask for, put in a barrel, must be found as the barrel finds it (the first recipe that matches)
            var barrels = capi.GetBarrelRecipes();
            foreach (var r in barrels.Where(r => r.Enabled && (IsOurs(r.Output?.Code) || r.Ingredients.Any(i => IsOurs(i.Code)))))
            {
                string status = "ok", with = "";
                try
                {
                    var slots = r.Ingredients.OrderBy(i => i.Litres > 0 || i.ConsumeLitres > 0 ? 1 : 0).Select(i => { var l = Choices(i); var s = l.Count == 0 ? null : l[0].Clone(); if (s != null) s.StackSize = Math.Max(1, i.Quantity); return (ItemSlot)new DummySlot(s); }).ToArray();
                    with = string.Join(" ", slots.Select(s => s.Itemstack?.Collectible.Code + " x" + s.Itemstack?.StackSize));
                    var hit = barrels.FirstOrDefault(b => b.Matches(slots, out int n) && n > 0);
                    if (hit == null) status = "does not match";
                    else if (hit.Output.Code.ToString() != r.Output.Code.ToString()) { status = "another recipe wins"; with += " -> " + hit.Output.Code; }
                }
                catch (Exception e) { status = "error: " + e.Message; }
                sb.AppendLine(JsonSerializer.Serialize(new { name = "barrel " + r.Name, output = r.Output?.Code?.ToString(), n = r.Output?.ResolvedItemstack?.StackSize ?? 0, pattern = "", ings = "", status, with }));
            }
            File.WriteAllText(Path.Combine(dir, "recipes.jsonl"), sb.ToString());
        });
    }
}
