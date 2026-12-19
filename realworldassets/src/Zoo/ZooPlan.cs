using System;
using System.Collections.Generic;
using System.Linq;
using Vintagestory.API.Common;

namespace RealWorldAssets.Zoo
{
    /// <summary>A tree (or snag) to grow: species, size class, the middle of its footprint in plot cells and its crown radius.</summary>
    public sealed class TreeSlot { public string Species, Size; public bool Snag; public int U, V, R; }

    /// <summary>A pen (fenced, for one animal species) or the aviary: its outer rectangle in plot cells.</summary>
    public sealed class PenSlot
    {
        public int U0, V0, W, D, FenceH = 2, Inner;
        public bool Water, Vanilla, Aviary;
        public string Label;
        public List<(string entity, int count)> Entities = new();
    }

    /// <summary>
    /// Where everything of a habitat goes in its plot, in plot cells (u east, v south, the entrance on the north edge v = 0):
    /// the sample blocks along the entrance, then the trees and plants with the water, then the pens and the aviary along
    /// the south. Pure arithmetic over the catalogue and the animals' sizes: the plot's size is computed from what it holds
    /// (the catalogue's size is a minimum), so a habitat with many pens gets a deeper plot.
    /// </summary>
    public sealed class ZooPlan
    {
        public ZooHabitat H;
        public int W, D, MainStart, MainEnd, Height;
        public readonly List<(int u, int v)> Blocks = new();
        /// <summary>Dense yards: a sign at the start and end of each row of blocks (the row's first block index and the group key).</summary>
        public readonly List<(int u, int v, int first, string key)> RowSigns = new();
        public readonly List<TreeSlot> Trees = new();
        public (int u0, int v0, int u1, int v1)? Water;
        /// <summary>A bed of one plant: its sign cell and the (up to three) cells it grows in, side by side.</summary>
        public sealed class PlantSlot { public int Index, SignU, SignV; public List<(int u, int v)> Cells = new(); }
        public readonly List<PlantSlot> PlantSlots = new();
        public readonly List<PenSlot> Pens = new();
        public PenSlot Aviary;
        public bool[,] Reserved;
        public int EntranceU => W / 2;

        /// <summary>Crown width of a size class in blocks (a rough, generous allowance; the trees differ by species).</summary>
        static int CrownWidth(string size) => size switch { "sapling" => 2, "young" => 4, "mature" => 7, "old" => 10, "snag" => 3, _ => 7 };

        /// <summary>The species an entity code belongs to: its path without the sex and age words ("cougar-adult-male" and
        /// "cougar-baby-female" are both "cougar"), so one pen holds the adults and the young together.</summary>
        public static string SpeciesKey(string entity)
        {
            var loc = new AssetLocation(entity);
            var skip = new HashSet<string> { "adult", "baby", "juvenile", "juv", "male", "female", "pup", "young", "kit", "kitten", "cub", "calf", "foal", "lamb", "fawn", "kid", "piglet", "chick", "bull", "cow", "stag", "doe", "buck", "boar", "sow", "ram", "ewe", "stallion", "mare", "child" };
            var parts = loc.Path.Split('-').Where(p => !skip.Contains(p)).ToList();
            if (parts.Count == 0) parts.Add(loc.Path);
            return loc.Domain + ":" + string.Join("-", parts);
        }

        sealed class Grp : IGrouping<string, (string entity, int count)>
        {
            readonly IEnumerable<(string entity, int count)> items;
            public Grp(string key, IEnumerable<(string entity, int count)> items) { Key = key; this.items = items; }
            public string Key { get; }
            public IEnumerator<(string entity, int count)> GetEnumerator() => items.GetEnumerator();
            System.Collections.IEnumerator System.Collections.IEnumerable.GetEnumerator() => GetEnumerator();
        }

        /// <summary>Entity footprint (largest of width and length) and height from the type; 0.6 x 0.6 if it is unknown.</summary>
        public delegate (double foot, double height) SizeOf(string entity);

        public static ZooPlan Make(ZooHabitat h, bool context, SizeOf size, System.Func<string, bool> isPinniped, string[] blockKeys, bool[] wetPlants = null)
        {
            var p = new ZooPlan { H = h };
            // ---- what needs room: pens (animals, vanilla context animals) and the aviary
            var groups = new List<PenSlot>();
            // the small animals (frogs, newts, salamanders, mice, snails, crabs, squirrels...) share one terrarium per habitat,
            // a sign per species round it (the site build)
            PenSlot small = null;
            void AddPens(IEnumerable<(string entity, int count)> list, bool vanilla)
            {
                var all = list.ToList();
                // a family with many colour variants (the steppe's horses) is regrouped by its first name and cut into pens of six
                // animals, one foal of each sex kept per colour only up to that
                var fam = all.GroupBy(a => new AssetLocation(a.entity).Path.Split('-')[0]).Where(f => f.Sum(a => a.count) > 8 && f.All(a => { var t = new AssetLocation(a.entity).Path.Split('-'); return t.Length >= 4 && (t[2] == "adult" || t[2] == "baby"); })).Select(f => f.Key).ToHashSet();
                var keyed = all.Select(a => { string f = new AssetLocation(a.entity).Path.Split('-')[0]; return (a, key: fam.Contains(f) ? "family:" + f : SpeciesKey(a.entity)); }).ToList();
                var parts = new List<IGrouping<string, (string entity, int count)>>();
                foreach (var kg in keyed.GroupBy(k => k.key))
                {
                    var items = kg.Select(k => k.a).Where(a => !(kg.Key.StartsWith("family:") && a.entity.EndsWith("baby-male"))).ToList();
                    int chunk = kg.Key.StartsWith("family:") ? 6 : int.MaxValue, i = 0;
                    foreach (var part in items.GroupBy(_ => chunk == int.MaxValue ? 0 : i++ / chunk)) parts.Add(new Grp(kg.Key + "#" + part.Key, part));
                }
                foreach (var g in parts)
                {
                    double foot = 0, height = 0; int n = 0;
                    var pen = new PenSlot { Vanilla = vanilla, Label = g.Key };
                    foreach (var (entity, count) in g)
                    {
                        var (f, ht) = size(entity);
                        foot = Math.Max(foot, f); height = Math.Max(height, ht); n += count;
                        pen.Entities.Add((entity, count));
                    }
                    if (foot < 0.5 && height < 0.7 && !isPinniped(g.First().entity))
                    {
                        small ??= new PenSlot { Label = "small" };
                        small.Entities.AddRange(pen.Entities);
                        continue;
                    }
                    pen.Inner = foot < 0.7 ? 9 : foot < 1.0 ? 11 : foot < 1.5 ? 14 : 16;   // room to walk, hide and lie (DESIGN.md section 18)
                    if (n > 4) pen.Inner += 1;
                    if (n > 6) pen.Inner += 1;
                    pen.Water = isPinniped(g.First().entity);
                    if (pen.Water) pen.Inner = Math.Max(pen.Inner, 14);
                    pen.FenceH = height > 1.2 || foot > 1.2 ? 3 : 2;
                    pen.W = pen.D = pen.Inner + 2;
                    groups.Add(pen);
                }
            }
            AddPens(h.Animals, false);
            if (context) AddPens(h.VanillaContext.GroupBy(c => c).Select(c => (c.Key, c.Count())), true);
            if (small != null)
            {
                int species = small.Entities.Select(e => SpeciesKey(e.entity)).Distinct().Count();
                small.Inner = 9 + (species > 4 ? 1 : 0) + (species > 8 ? 1 : 0);
                small.W = small.D = small.Inner + 2;
                groups.Add(small);
            }
            // at most two of a species: they do not pile up; the mods' fliers (not our birds) live in the aviary too
            int birdCount = h.Birds.Sum(b => Math.Min(2, b.count)) + h.AviaryGuests.Count;
            if (birdCount > 0)
            {
                int inner = birdCount <= 3 ? 5 : birdCount <= 6 ? 6 : 7;
                p.Aviary = new PenSlot { Aviary = true, Inner = inner, W = inner + 2, D = inner + 2, Label = "aviary", Water = h.HasWater };
                foreach (var b in h.Birds) p.Aviary.Entities.Add((b.entity, Math.Min(2, b.count)));
                groups.Add(p.Aviary);
            }

            int nb0 = blockKeys.Length;
            int treeArea = h.Trees.Sum(t => t.sizes.Sum(sz => { int w = CrownWidth(sz); return w * w * t.count; })) + h.Snags.Sum(t => 9 * t.count);
            p.W = Math.Max(Math.Max(22, (groups.Count == 0 ? 0 : groups.Max(g => g.W)) + 2), 36);
            if (h.Yard) p.W = nb0 > 150 ? 56 : Math.Clamp(h.W, 40, 52);

            // ---- the sample blocks: sparse (a sign above each block, two cells per block, three rows) or, for a big yard, dense
            // rows of one group each (a species' wood products), a sign at each end of the row
            int y = 3, nb = blockKeys.Length;
            if (nb <= 150)
            {
                int perRow = Math.Max(1, (p.W - 3) / 2), blockRows = (nb + perRow - 1) / perRow;
                for (int i = 0; i < nb; i++) p.Blocks.Add((2 + i % perRow * 2, 3 + i / perRow * 2));   // a sign in the cell beside each
                p.MainStart = y + blockRows * 2 + 1;
            }
            else
            {
                // dense: rows of one group each (a species' products) one block apart, a sign cell before each group, rows two apart
                                int u = 1, row = 0, i = 0;
                while (i < nb)
                {
                    int j = i; while (j < nb && blockKeys[j] == blockKeys[i]) j++;
                    int len = j - i;
                    if (u + len + 2 > p.W - 1 && u > 1) { row++; u = 1; }
                    p.RowSigns.Add((u, y + row * 2 + 1, i, blockKeys[i]));
                    u++;
                    for (int k = i; k < j; k++)
                    {
                        if (u > p.W - 2) { row++; u = 2; }
                        p.Blocks.Add((u++, y + row * 2 + 1));
                    }
                    u++; i = j;
                }
                p.MainStart = y + (row + 1) * 2 + 1;
            }
            if (h.Yard) { p.D = p.MainStart + 2; p.MainEnd = p.MainStart; p.Height = 12; p.Reserved = new bool[p.W, p.D]; return p; }

            // ---- trees and snags, packed into shelf rows across the plot
            var want = new List<(string sp, string size, bool snag)>();
            foreach (var t in h.Trees)
            {
                // a young tree and a mature one per species (the largest size it has below "old" otherwise)
                var sz = t.sizes.Where(x => x != "sapling").ToList();
                if (sz.Count == 0) sz = t.sizes.ToList();
                string young = sz.Contains("young") ? "young" : null;
                string mature = sz.Contains("mature") ? "mature" : sz.Contains("old") ? "old" : sz.LastOrDefault(x => x != "young");
                if (young != null) want.Add((t.species, young, false));
                if (mature != null) want.Add((t.species, mature, false));
                if (young == null && mature == null && sz.Count > 0) want.Add((t.species, sz[0], false));
            }
            foreach (var t in h.Snags.Take(1)) want.Add((t.species, "snag", true));
            int rowTop = p.MainStart + 1, cursor = 1, rowH = 0, treeEnd = p.MainStart;
            foreach (var (sp, sz, snag) in want)
            {
                int w = CrownWidth(sz), r = w / 2;
                if (cursor + w > p.W - 1 && rowH > 0) { rowTop += rowH + 1; cursor = 1; rowH = 0; }
                p.Trees.Add(new TreeSlot { Species = sp, Size = sz, Snag = snag, R = r, U = cursor + w / 2, V = rowTop + w / 2 });
                cursor += w; rowH = Math.Max(rowH, w); treeEnd = rowTop + rowH;
            }

            // ---- plants: a bed per species (a sign cell and up to three plants side by side), rows two apart, the wet ones last
            int mainEnd = treeEnd + 1;
            if (h.Plants.Count > 0)
            {
                var order = Enumerable.Range(0, h.Plants.Count).OrderBy(i => wetPlants != null && i < wetPlants.Length && wetPlants[i] ? 1 : 0).ToList();
                int pv = mainEnd + 1; cursor = 1;
                foreach (int i in order)
                {
                    int n = Math.Min(3, h.Plants[i].count), need = n + 2;
                    if (cursor + need > p.W - 1) { pv += 2; cursor = 1; }
                    var slot = new PlantSlot { Index = i, SignU = cursor, SignV = pv };
                    for (int k = 0; k < n; k++) slot.Cells.Add((cursor + 1 + k, pv));
                    p.PlantSlots.Add(slot);
                    cursor += need;
                }
                mainEnd = pv + 1;
            }

            // ---- water below the beds
            if (h.HasWater)
            {
                int wd = h.WaterShape == "strip" ? 3 : 4, ww = h.WaterShape == "strip" ? p.W - 2 : Math.Min(h.WaterSize, 6);
                int u0 = h.WaterShape == "strip" ? 1 : p.W - 1 - ww;
                p.Water = (u0, mainEnd + 1, u0 + ww - 1, mainEnd + wd);
                mainEnd += wd + 1;
            }
            p.MainEnd = mainEnd + 1;

            // ---- pens and the aviary, shelf-packed along the south, a sign row above each
            int penTop = p.MainEnd + 1; cursor = 1; rowH = 0; int bottom = penTop;
            foreach (var g in groups)
            {
                if (cursor + g.W > p.W - 1 && rowH > 0) { penTop += rowH + 1; cursor = 1; rowH = 0; }
                g.U0 = cursor; g.V0 = penTop + 1;
                cursor += g.W + 1; rowH = Math.Max(rowH, g.W + 1); bottom = g.V0 + g.D;
                if (!g.Aviary) p.Pens.Add(g);
            }
            p.D = Math.Max(bottom + 2, 16);

            // ---- the tallest the air above has to be clear
            bool tall = p.Trees.Any(t => t.Size == "old" || t.Size == "mature" || t.Size == "snag"), mid = p.Trees.Any(t => t.Size == "young");
            p.Height = tall ? 110 : mid ? 50 : 20;

            // ---- reserved cells: nothing is scattered on them
            p.Reserved = new bool[p.W, p.D];
            for (int u = 0; u < p.W; u++) for (int v = 0; v < Math.Min(p.MainStart, p.D); v++) p.Reserved[u, v] = true;
            for (int u = 0; u < p.W; u++) for (int v = p.MainEnd; v < p.D; v++) p.Reserved[u, v] = true;
            if (p.Water is { } wr) for (int u = wr.u0 - 1; u <= wr.u1 + 1; u++) for (int v = wr.v0 - 1; v <= wr.v1 + 1; v++) p.Mark(u, v);
            foreach (var t in p.Trees) for (int u = t.U - 1; u <= t.U + 1; u++) for (int v = t.V - 1; v <= t.V + 1; v++) p.Mark(u, v);

            return p;
        }

        public void Mark(int u, int v) { if (u >= 0 && v >= 0 && u < W && v < D) Reserved[u, v] = true; }
        public bool Free(int u, int v) => u >= 1 && v >= 1 && u < W - 1 && v < D - 1 && !Reserved[u, v];
    }
}
