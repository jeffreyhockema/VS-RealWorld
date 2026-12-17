using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using RealWorld;
using RealWorld.ClimateRules;
using RealWorldAssets.Birds;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// Stage 2 of the zoo site (docs/zoo/DESIGN.md sections 3-5): each exhibit's planting (trees inside its U trail, plant
    /// beds along the trail with their signs on the trail side), its water, and its enclosures. The enclosures of a loop
    /// exhibit stand in the zone's strip across the loop, fronting the loop; those of a core exhibit behind its trail. A pen
    /// is a ha-ha: a ditch round it, filled with game:meta-collider (invisible, solid) four blocks up, with a one-cell
    /// overhang at the top for climbers; the pinnipeds share one pool (Sea Lion Cove) with a stone rim and glass above the
    /// water only; the birds a walk-through glass aviary. Planned in site cells at queue time (an occupancy grid keeps
    /// everything apart), built in steps.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>The second plan (ZooLayout): what goes in each habitat's area, the verge, the ground's shape.</summary>
        ZooLayout layout;
        readonly List<(string code, string name, int u, int v, int du, int dv)> exhibitPoints = new();

        static string PlanSide(int du, int dv) => ZooLayout.PlanSide(du, dv);

        bool InSite(int u, int v) => u >= 0 && v >= 0 && u < site.W && v < site.D;

        // ------------------------------------------------------------------ planning

        /// <summary>Plans every habitat's exhibit in its area and queues its steps (after the ground). Called from StartSite.</summary>
        void QueueExhibits(ZooCatalogue cat)
        {
            QueueWater();
            for (int k = 0; k < site.Habs.Count; k++)
            {
                var h = site.Habs[k];
                // ---- enclosures: the aviary first, then the pool, then the pens
                var plan = ZooPlan.Make(h, true, EntitySize, e => e.Contains("pinniped"), Array.Empty<string>());
                var pens = new List<(PenSlot pen, string label, bool pool)>();
                if (plan.Aviary != null) pens.Add((plan.Aviary, "Walk-through aviary", false));
                var water = plan.Pens.Where(p => p.Water).ToList();
                if (water.Count > 0)
                {
                    var pool = new PenSlot { Water = true, Label = "pool", FenceH = 2 };
                    foreach (var p in water) pool.Entities.AddRange(p.Entities);
                    pool.Inner = Math.Clamp((int)Math.Ceiling(Math.Sqrt(water.Sum(p => p.Inner * p.Inner))), 7, 14);
                    pool.W = pool.D = pool.Inner + 2;
                    pens.Add((pool, water.Any(p => p.Entities.Any(e => e.entity.Contains("sealion"))) ? "Sea Lion Cove" : "Seal pool", true));
                }
                foreach (var p in plan.Pens.Where(p => !p.Water)) pens.Add((p, PenName(p), false));
                var hl = layout.PlanHabitat(k, pens);
                if (hl.Region.Count == 0) continue;
                exhibitPoints.AddRange(hl.Points);
                // the walks to the enclosures: the zone's trail surface
                var trailB = B(site.Zones[site.HabZone[k]].Trail) ?? B("realworld:roadsurface-gravel");
                if (trailB != null) foreach (var en in hl.Encls) foreach (var (u, v) in en.Walk) gTop[u, v] = trailB;
                var pond = hl.Pond?.Cells ?? new List<(int u, int v)>();

                // ---- the steps
                var all = new List<(int u, int v)>();
                foreach (var en in hl.Encls) { all.AddRange(en.Ring); all.AddRange(en.Walk); all.Add(en.Sign); all.AddRange(en.SpeciesSigns.Select(x => x.cell)); }
                if (all.Count > 0)
                {
                    var hh = h; var list = hl.Encls;
                    QueuePlan("enclosures " + h.Code, all.Min(c => c.u) - 1, all.Min(c => c.v) - 1, all.Max(c => c.u) + 1, all.Max(c => c.v) + 1, () => BuildEnclosures(hh, list));
                }
                {
                    var hh = h; var hlc = hl;
                    int u0 = hl.Region.Min(c => c.u), v0 = hl.Region.Min(c => c.v), u1 = hl.Region.Max(c => c.u), v1 = hl.Region.Max(c => c.v);
                    // the trees first: the beds and signs then clear any low leaves where they go
                    foreach (var t in hl.Trees)
                    {
                        var tt = t;
                        QueuePlan("tree " + h.Code, t.U - t.R - 3, t.V - t.R - 3, t.U + t.R + 3, t.V + t.R + 3, () => GrowSiteTree(hh, tt));
                    }
                    QueuePlan("planting " + h.Code, u0, v0, u1, v1, () => BuildPlanting(hh, hlc.Beds));
                    QueuePlan("tree signs " + h.Code, u0, v0, u1, v1, () =>
                    {
                        foreach (var (u, v, reader, t) in hlc.TreeSigns)
                        {
                            string nm = Lang.GetIfExists("treegen-species-" + t.Species) ?? Lang.GetIfExists("realworldassets:treegen-species-" + t.Species) ?? Pretty(t.Species);
                            var (text, font) = FitSign(t.Snag ? nm + "\n(snag)" : nm);
                            PlaceSignOn(u, v, text, frame.Side(reader), font);
                        }
                    });
                    if (pond.Count > 0 && (h.Aquatic.Count > 0 || h.Plants.Any(p => IsAquaticPlant(p.block)))) QueuePlan("pond life " + h.Code, u0, v0, u1, v1, () => StockPond(hh, pond, hlc.PondSigns));
                }
            }
        }

        /// <summary>The stream and the ponds' water, a 32-cell tile a step: the surface at the build level, two deep on sand;
        /// the bridge cells (path over the stream) keep the deck the ground put there, with water under it.</summary>
        void QueueWater()
        {
            var tiles = new Dictionary<(int, int), List<(int u, int v, bool salt, bool bridge)>>();
            void Add(int u, int v, bool salt, bool bridge)
            {
                var key = (u / 32, v / 32);
                if (!tiles.TryGetValue(key, out var l)) tiles[key] = l = new();
                l.Add((u, v, salt, bridge));
            }
            for (int u = 0; u < site.W; u++)
                for (int v = 0; v < site.D; v++)
                {
                    if (site.Stream[u, v]) Add(u, v, false, false);
                    else if (site.Bridge[u, v]) Add(u, v, false, true);
                }
            foreach (var p in site.Ponds) foreach (var (u, v) in p.Cells) Add(u, v, p.Salt, false);
            foreach (var (key, cells) in tiles)
            {
                var cl = cells;
                QueuePlan("water", cl.Min(c => c.u), cl.Min(c => c.v), cl.Max(c => c.u), cl.Max(c => c.v), () =>
                {
                    var fresh = B("game:water-still-7"); var salt = B("game:saltwater-still-7") ?? fresh;
                    var sand = B("game:sand-granite") ?? B("game:gravel-granite");
                    foreach (var (u, v, isSalt, bridge) in cl)
                    {
                        var w = isSalt ? salt : fresh;
                        if (w == null) continue;
                        if (!bridge) { var p = P(u, siteY0, v); Read.SetBlock(0, p); Read.SetBlock(w.Id, p); }
                        var q = P(u, siteY0 - 1, v); Read.SetBlock(0, q); Read.SetBlock(w.Id, q);
                        if (sand != null) Read.SetBlock(sand.Id, P(u, siteY0 - 2, v));
                    }
                });
            }
        }

        /// <summary>A plant that grows in water (vanilla's aquatic plants, seaweed, kelp, sea grass, water lilies; ours by name).</summary>
        static bool IsAquaticPlant(string code) => ZooLayout.IsAquaticPlant(code);

        /// <summary>A water plant in a water cell (pos holds water): a lily floats on the surface above it, the rest grow in it.</summary>
        void PlaceInWater(Block pb, BlockPos pos, Block water)
        {
            if (water != null && Read.GetBlock(pos, BlockLayersAccess.Fluid).Id == 0) Read.SetBlock(water.Id, pos);
            if (pb.Code.Path.StartsWith("waterlily")) { Read.SetBlock(pb.Id, pos.UpCopy()); return; }
            Read.SetBlock(pb.Id, pos);
        }

        /// <summary>The habitat's pond life: its water plants (two cells each, on the bottom) and its water animals (spread over
        /// the water, a cell under the surface), a sign per species at the pond's edge.</summary>
        void StockPond(ZooHabitat h, List<(int u, int v)> pond, List<((int u, int v) cell, string reader)> signs)
        {
            if (pond.Count == 0) { Warn($"{h.Code}: no pond for its {h.Aquatic.Count} water animals"); return; }
            int n = 0, pk = 0;
            var waterB = B(h.WaterKind == "salt" ? "game:saltwater-still-7" : "game:water-still-7");
            foreach (var (code, _, _, _) in h.Plants.Where(pl => IsAquaticPlant(pl.block)))
            {
                var pb = B(code, h.Code + " water plants");
                if (pb == null) continue;
                for (int j = 0; j < 2; j++, pk++)
                {
                    var (u, v) = pond[(int)(Hash01(pk, 67, pond.Count) * pond.Count) % pond.Count];
                    bool lily = pb.Code.Path.StartsWith("waterlily");
                    PlaceInWater(pb, P(u, lily ? siteY0 : siteY0 - 1, v), waterB);
                    counts.Plants++;
                }
                if (n >= signs.Count) continue;
                var (cell, reader) = signs[n++];
                string nm; try { nm = pb.GetPlacedBlockName(api.World, P(cell.u, siteY0, cell.v)); } catch { nm = pb.Code.Path; }
                if (pb.Code.Domain == "game") nm += "\nVintage Story";
                var (pt, pf) = FitSign(nm);
                PlaceSignOn(cell.u, cell.v, pt, frame.Side(reader), pf);
            }
            var box = WorldBox(pond);
            string tag = FormattableString.Invariant($"{box.x1},{box.z1},{box.x2},{box.z2}");
            // frogs and turtles sit on the bank too: theirs is the pond and two cells round it
            string bankTag = FormattableString.Invariant($"{box.x1 - 2},{box.z1 - 2},{box.x2 + 2},{box.z2 + 2}");
            int k = 0;
            foreach (var (entity, count) in h.Aquatic)
                for (int i = 0; i < count; i++, k++)
                {
                    bool fish = new AssetLocation(entity).Path.StartsWith("fish");
                    var (u, v) = pond[(int)(Hash01(k, 61, pond.Count) * pond.Count) % pond.Count];
                    var (x, z) = frame.W(u, v);
                    var e = SpawnEntity(entity, x + 0.5, siteY0 - 0.6, z + 0.5);
                    if (e == null) continue;
                    e.WatchedAttributes.SetString("rwzoopen", fish ? tag : bankTag);
                    counts.Animals++;
                }
            foreach (var g in h.Aquatic.GroupBy(a => ZooPlan.SpeciesKey(a.entity)))
            {
                if (n >= signs.Count) break;
                var (cell, reader) = signs[n++];
                string code = g.First().entity, nm = EntityName(code);
                int paren = nm.IndexOf(" (", StringComparison.Ordinal);
                if (paren > 0) nm = nm.Substring(0, paren);
                if (new AssetLocation(code).Domain == "game") nm += "\nVintage Story";
                var (t, font) = FitSign(nm);
                PlaceSignOn(cell.u, cell.v, t, frame.Side(reader), font);
            }
        }

        string PenName(PenSlot pen)
        {
            if (pen.Aviary) return "Aviary";
            string n = EntityName(pen.Entities[0].entity);
            int paren = n.IndexOf(" (", StringComparison.Ordinal);
            if (paren > 0) n = n.Substring(0, paren);
            return n;
        }

        // ------------------------------------------------------------------ building

        void BuildPlanting(ZooHabitat h, List<SiteBed> beds)
        {
            var lcg = new LCGRandom(api.World.Seed + 7);
            var soil = B("game:soil-medium-normal");
            foreach (var bed in beds)
            {
                var (code, count, onBlock, nearWater) = h.Plants[bed.Index];
                var pb = B(code, h.Code + " plants");
                if (pb == null) continue;
                var onB = onBlock != null ? B(onBlock, h.Code + " plants onBlock") : null;
                BlockPos first = null;
                foreach (var (u, v) in bed.Cells)
                {
                    var wp = P(u, siteY0 + gH[u, v] + 1, v);
                    Read.SetBlock(0, wp);
                    if (onB != null) Read.SetBlock(onB.Id, wp.DownCopy());
                    bool put;
                    try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
                    if (!put && soil != null && onB == null)
                    {
                        var old = Read.GetBlock(wp.DownCopy());
                        Read.SetBlock(soil.Id, wp.DownCopy());
                        try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
                        if (!put) Read.SetBlock(old.Id, wp.DownCopy());
                    }
                    if (!put) { Read.SetBlock(pb.Id, wp); Warn($"{h.Code}: plant {code}: its own placement check refused the spot; set by hand"); }
                    first ??= wp;
                    counts.Plants++;
                }
                string nm; try { nm = pb.GetPlacedBlockName(api.World, first); } catch { nm = pb.Code.Path; }
                if (pb.Code.Domain == "game") nm += "\nVintage Story";
                var (text, font) = FitSign(nm);
                PlaceSignOn(bed.Sign.u, bed.Sign.v, text, frame.Side(PlanSide(bed.Reader.du, bed.Reader.dv)), font);
            }
        }

        void GrowSiteTree(ZooHabitat h, SiteTree t)
        {
            var gp = P(t.U, siteY0 + gH[t.U, t.V], t.V);
            string why;
            if (!TreeRoster.All.ContainsKey(t.Species) && TreeRoster.Resolve(t.Species, t.Size == "sapling" ? "young" : t.Size, out _) == null) why = $"unknown tree species {t.Species}";
            else why = TreeRoster.GrowAt(t.Species, t.Size == "sapling" ? "young" : t.Size, gp, (int)(Hash01(t.U, t.V, 3) * 100000), out _);
            if (why != null) { Warn($"{h.Code}: tree {t.Species} {t.Size}: {why}"); return; }
            if (t.Snag) counts.Snags++; else counts.Trees++;
        }

        void BuildEnclosures(ZooHabitat h, List<SiteEncl> encls)
        {
            var ba = Read; int y = siteY0;
            var collider = B("game:meta-collider");
            var glass = B("game:glass-plain");
            var rim = B("game:cobblestone-granite");
            var sand = B("game:sand-granite") ?? B("game:gravel-granite");
            var rock = B("game:rock-granite");
            var gravel = B("realworld:roadsurface-gravel") ?? B("game:gravel-granite");
            var salt = B("game:saltwater-still-7") ?? B("game:water-still-7");
            var post = B("realworldassets:log-placed-douglasfir-ud") ?? B("game:log-placed-oak-ud");
            var edging = B("game:drystone-granite") ?? B("game:cobblestone-granite");
            if (collider == null) { Warn("game:meta-collider is missing: no enclosures"); return; }
            foreach (var en in encls)
            {
                if (en.Aviary)
                {
                    counts.Aviaries++;
                    if (glass == null) continue;
                    foreach (var (u, v) in en.Ring)
                        for (int dy = 1; dy <= 5; dy++)
                            if (!((u, v) == en.Door && dy <= 2)) ba.SetBlock(glass.Id, P(u, y + dy, v));
                    foreach (var (u, v) in en.Ring.Concat(en.Inner)) ba.SetBlock(glass.Id, P(u, y + 6, v));
                    // the timber frame: log posts at the corners and every third cell, a log plate round the top
                    var ringSet = new HashSet<(int, int)>(en.Ring);
                    foreach (var (u, v) in en.Frame)
                        for (int dy = 1; dy <= 6; dy++)
                            if (!((u, v) == en.Door && dy <= 2) && post != null) ba.SetBlock(post.Id, P(u, y + dy, v));
                    var plateA = TB("realworldassets:log-placed-douglasfir-we"); var plateB = TB("realworldassets:log-placed-douglasfir-ns");
                    foreach (var (u, v) in en.Ring)
                    {
                        if (en.Frame.Contains((u, v))) continue;
                        bool alongU = ringSet.Contains((u - 1, v)) || ringSet.Contains((u + 1, v));
                        var pl = alongU ? plateA : plateB;
                        if (pl != null) ba.SetBlock(pl.Id, P(u, y + 6, v));
                    }
                    foreach (var (u, v) in en.Posts)
                    {
                        int ph = 2 + (int)(Hash01(u, v, 5) * 3);
                        for (int dy = 1; dy <= ph; dy++) if (post != null) ba.SetBlock(post.Id, P(u, y + dy, v));
                    }
                                    }
                else if (en.Pool)
                {
                    counts.Pens++;
                    foreach (var (u, v) in en.Ring)
                    {
                        if (rim != null) ba.SetBlock(rim.Id, P(u, y, v));
                        if (glass != null) ba.SetBlock(glass.Id, P(u, y + 1, v));
                        for (int dy = 2; dy <= 4; dy++) ba.SetBlock(collider.Id, P(u, y + dy, v));
                    }
                    foreach (var (u, v) in en.Inner)
                    {
                        if (en.Beach.Contains((u, v))) { if (sand != null) ba.SetBlock(sand.Id, P(u, y, v)); continue; }
                        if (en.Islet.Contains((u, v))) { if (rock != null) ba.SetBlock(rock.Id, P(u, y, v)); continue; }
                        if (salt == null) continue;
                        var p = P(u, y, v); ba.SetBlock(0, p); ba.SetBlock(salt.Id, p);
                        p = P(u, y - 1, v); ba.SetBlock(0, p); ba.SetBlock(salt.Id, p);
                        if (sand != null) ba.SetBlock(sand.Id, P(u, y - 2, v));
                    }
                }
                else
                {
                    counts.Pens++;
                    // the hidden barrier: the ring a flush band of dry stone (the pen's edge, like a mowing strip), the
                    // invisible collider four high over it, an overhang one cell in at the top
                    foreach (var (u, v) in en.Ring)
                    {
                        if (edging != null) ba.SetBlock(edging.Id, P(u, y, v));
                        for (int dy = 1; dy <= 4; dy++) ba.SetBlock(collider.Id, P(u, y + dy, v));
                    }
                    foreach (var (u, v) in en.Overhang) ba.SetBlock(collider.Id, P(u, y + 4, v));
                    FurnishPen(h, en);
                }
                // the sign: name, and the source line for a vanilla animal
                bool vanilla = en.Pen.Vanilla || en.Pen.Entities.All(e => new AssetLocation(e.entity).Domain == "game");
                bool shared = en.Pen.Label == "small";
                string text = shared ? "Small animals" : en.Label + (vanilla && !en.Aviary ? "\nVintage Story" : "");
                var (t, font) = FitSign(text);
                PlaceSignOn(en.Sign.u, en.Sign.v, t, frame.Side(PlanSide(en.Front.du, en.Front.dv)), font);
                if (shared)
                {
                    // a sign per species round the terrarium, its source line only for a vanilla one
                    int k = 0;
                    foreach (var g in en.Pen.Entities.GroupBy(e => ZooPlan.SpeciesKey(e.entity)))
                    {
                        if (k >= en.SpeciesSigns.Count) { Warn($"{h.Code}: no room for the sign of {g.Key} at the small animals"); break; }
                        var ((su, sv), (rdu, rdv)) = en.SpeciesSigns[k++];
                        string code = g.First().entity, nm = EntityName(code);
                        int paren = nm.IndexOf(" (", StringComparison.Ordinal);
                        if (paren > 0) nm = nm.Substring(0, paren);
                        if (new AssetLocation(code).Domain == "game") nm += "\nVintage Story";
                        var (st, sf) = FitSign(nm);
                        PlaceSignOn(su, sv, st, frame.Side(PlanSide(rdu, rdv)), sf);
                    }
                }
                // the animals
                if (en.Aviary) StockSiteAviary(h, en);
                else StockSitePen(en);
            }
        }

        (double x1, double z1, double x2, double z2) WorldBox(IEnumerable<(int u, int v)> cells)
        {
            double x1 = double.MaxValue, z1 = double.MaxValue, x2 = double.MinValue, z2 = double.MinValue;
            foreach (var (u, v) in cells)
            {
                var (x, z) = frame.W(u, v);
                x1 = Math.Min(x1, x); z1 = Math.Min(z1, z); x2 = Math.Max(x2, x); z2 = Math.Max(z2, z);
            }
            return (x1, z1, x2, z2);
        }

        /// <summary>Where a pen's animals are put: its deep cells (two from the edge all round) if it has any, else all of it.</summary>
        static List<(int u, int v)> PenSpots(SiteEncl en)
        {
            var deep = en.Deep.Where(c => !en.Islet.Contains(c)).ToList();
            return deep.Count > 0 ? deep : en.Inner.ToList();
        }

        Block QB(string code)
        {
            if (string.IsNullOrEmpty(code)) return null;
            var b = api.World.GetBlock(new AssetLocation(code));
            return b == null || b.Id == 0 ? null : b;
        }

        /// <summary>A pen's furniture, from its own habitat: a rock (a block of the land's stone with loose boulders at its
        /// foot), a fallen log of one of the habitat's trees, and clumps of its shrubs, ferns and grasses. Never on the cells
        /// the animals are put on, never next to the edge (nothing to climb out from), never two pieces side by side.</summary>
        void FurnishPen(ZooHabitat h, SiteEncl en)
        {
            var spots = new HashSet<(int, int)>();
            var sp = PenSpots(en);
            int total = en.Pen.Entities.Sum(e => e.count);
            for (int k = 0; k < total && sp.Count > 0; k++) spots.Add(sp[(int)(Hash01(k, en.Door.u, en.Door.v) * sp.Count) % sp.Count]);
            var edge = new HashSet<(int, int)>(en.Overhang);
            var cand = en.Inner.Where(c => !edge.Contains(c) && !spots.Contains(c)).OrderBy(c => Hash01(c.u, c.v, 717)).ToList();
            if (cand.Count == 0) return;
            var taken = new List<(int u, int v)>();
            bool Clear((int u, int v) c) => !taken.Any(t => Math.Abs(t.u - c.u) <= 1 && Math.Abs(t.v - c.v) <= 1) && !spots.Contains(c) && !edge.Contains(c) && en.Inner.Contains(c);
            int y = siteY0;
            int zi = site.HabZone[site.Habs.IndexOf(h)];
            bool desert = zi >= 0 && site.Zones[zi].Code == "deserts";
            var rock = QB(desert ? "game:rock-sandstone" : "game:rock-granite");
            var loose = QB(desert ? "game:looseboulders-sandstone-free" : "game:looseboulders-granite-free");
            int pieces = Math.Clamp(en.Inner.Count / 20, 1, 4), done = 0;
            // the rock
            foreach (var c in cand)
            {
                if (done >= 1 || rock == null) break;
                if (!Clear(c)) continue;
                Read.SetBlock(rock.Id, P(c.u, y + 1, c.v));
                taken.Add(c); done++;
                foreach (var (du, dv) in new[] { (1, 0), (0, 1), (-1, 0), (0, -1) })
                {
                    var n = (u: c.u + du, v: c.v + dv);
                    if (loose != null && en.Inner.Contains(n) && !edge.Contains(n) && !spots.Contains(n)) { Read.SetBlock(loose.Id, P(n.u, y + 1, n.v)); break; }
                }
            }
            // the log: two cells along a free line
            var species = h.Trees.Select(t => t.species).FirstOrDefault();
            if (species != null && done < pieces)
                foreach (var c in cand)
                {
                    bool alongU = Hash01(c.u, c.v, 719) < 0.5;
                    var c2 = alongU ? (u: c.u + 1, v: c.v) : (u: c.u, v: c.v + 1);
                    if (!Clear(c) || !Clear(c2)) continue;
                    string axis = alongU ? "we" : "ns";
                    var log = QB(Turn("realworldassets:log-placed-" + species + "-" + axis)) ?? QB(Turn("game:log-placed-" + species + "-" + axis));
                    if (log == null) break;
                    Read.SetBlock(log.Id, P(c.u, y + 1, c.v)); Read.SetBlock(log.Id, P(c2.u, y + 1, c2.v));
                    taken.Add(c); taken.Add(c2); done++;
                    break;
                }
            // the plants
            var plants = h.Plants.Select(p => p.block).Where(c => !IsAquaticPlant(c) && (c.Contains("shrub") || c.Contains("fern") || c.Contains("grass"))).ToList();
            if (plants.Count == 0) return;
            var lcg = new LCGRandom(api.World.Seed + en.Door.u * 31 + en.Door.v);
            var soil = B("game:soil-medium-normal");
            int pi = 0;
            foreach (var c in cand)
            {
                if (done >= pieces + 1) break;
                if (!Clear(c)) continue;
                var pb = QB(plants[(int)(Hash01(c.u, c.v, 721) * plants.Count) % plants.Count]);
                if (pb == null) continue;
                PlacePlant(pb, P(c.u, y + 1, c.v), soil, lcg, h.Code + " pen");
                taken.Add(c); done++; pi++;
            }
        }

        void StockSitePen(SiteEncl en)
        {
            var spots = PenSpots(en);
            if (spots.Count == 0) return;
            var box = WorldBox(en.Inner);
            string tag = FormattableString.Invariant($"{box.x1},{box.z1},{box.x2},{box.z2}");
            int k = 0;
            foreach (var (entity, count) in en.Pen.Entities)
                for (int i = 0; i < count; i++, k++)
                {
                    var (u, v) = spots[(int)(Hash01(k, en.Door.u, en.Door.v) * spots.Count) % spots.Count];
                    var (x, z) = frame.W(u, v);
                    var e = SpawnEntity(entity, x + 0.5, siteY0 + 1.05, z + 0.5);
                    if (e == null) continue;
                    e.WatchedAttributes.SetString("rwzoopen", tag);
                    counts.Animals++;
                }
        }

        int keeperReturns;
        long keeperListener;

        /// <summary>The keeper: every 3 s, a loaded enclosure animal found outside its enclosure is put back in its middle
        /// (and counted; /rw zoo check reports it).</summary>
        void KeeperTick(float dt)
        {
            WildTick();
            foreach (var e in api.World.LoadedEntities.Values)
            {
                string tag = e.WatchedAttributes?.GetString("rwzoopen");
                if (string.IsNullOrEmpty(tag) || !e.Alive) continue;
                var p = tag.Split(',').Select(s => double.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                double x = e.ServerPos.X, z = e.ServerPos.Z;
                if (x >= p[0] && x <= p[2] + 1 && z >= p[1] && z <= p[3] + 1) continue;
                keeperReturns++;
                api.Logger.Notification("[zoo] keeper: {0} was out at {1:0.0} {2:0.0} {3:0.0}; put back", e.Code, x, e.ServerPos.Y, z);
                e.TeleportTo(new Vec3d((p[0] + p[2] + 1) / 2, e.ServerPos.Y + 0.5, (p[1] + p[3] + 1) / 2));
            }
        }

        void StockSiteAviary(ZooHabitat h, SiteEncl av)
        {
            // the mods' fliers (a swan, a waxwing: not our birds): ordinary animals, kept inside the glass by the keeper
            if (h.AviaryGuests.Count > 0)
            {
                var gbox = WorldBox(av.Inner);
                string gtag = FormattableString.Invariant($"{gbox.x1},{gbox.z1},{gbox.x2},{gbox.z2}");
                int gk = 0;
                foreach (var (entity, count) in h.AviaryGuests)
                    for (int i = 0; i < count; i++, gk++)
                    {
                        var c = av.Inner[(int)(Hash01(gk, 17, av.Door.u) * av.Inner.Count) % av.Inner.Count];
                        var (x, z) = frame.W(c.u, c.v);
                        var e = SpawnEntity(entity, x + 0.5, siteY0 + 1.05, z + 0.5);
                        if (e == null) continue;
                        e.WatchedAttributes.SetString("rwzoopen", gtag);
                        counts.Animals++;
                    }
            }
            if (h.Birds.Count == 0) return;
            if (BirdsMod.Population == null || BirdsMod.Species == null) { Warn($"{h.Code}: the bird system is off; no birds spawned"); return; }
            var box = WorldBox(av.Inner);
            var cage = new[] { box.x1 + 0.25, box.z1 + 0.25, box.x2 + 0.75, box.z2 + 0.75 };
            var posts = av.Posts.Select(c => { var (x, z) = frame.W(c.u, c.v); return (x, z, h: 2 + (int)(Hash01(c.u, c.v, 5) * 3)); }).ToList();
            int y0 = siteY0, k = 0;
            foreach (var (entity, count) in av.Pen.Entities)
            {
                var loc = new AssetLocation(entity);
                if (api.World.GetEntityType(loc) == null) { Warn($"unknown entity {entity}"); continue; }
                var sp = BirdsMod.Species.ForEntityCode(loc);
                if (sp == null) { Warn($"{entity} is not one of the bird species"); continue; }
                var kinds = sp.Perch.Kinds.Select(Terrain.ParseKind).ToList();
                for (int i = 0; i < count; i++, k++)
                {
                    Perch perch;
                    bool groundOnly = kinds.All(x => x == PerchKind.Ground || x == PerchKind.Shallows || x == PerchKind.Rock || x == PerchKind.Water);
                    if (groundOnly || posts.Count == 0)
                    {
                        var c = av.Inner[(int)(Hash01(k, 3, 9) * av.Inner.Count) % av.Inner.Count];
                        var (x, z) = frame.W(c.u, c.v);
                        perch = new Perch { Kind = PerchKind.Ground, Pos = new Vec3d(x + 0.5, y0 + 1, z + 0.5), FaceYaw = float.NaN };
                    }
                    else
                    {
                        var post = posts[k % posts.Count];
                        if (kinds.Contains(PerchKind.Trunk) && !kinds.Contains(PerchKind.Branch) && !kinds.Contains(PerchKind.Canopy) && !kinds.Contains(PerchKind.Shrub) && !kinds.Contains(PerchKind.Snag))
                            perch = new Perch { Kind = PerchKind.Trunk, Pos = new Vec3d(post.x + 0.5, y0 + 1 + Math.Max(2, post.h - 1), post.z - 0.15), FaceYaw = 0 };
                        else
                            perch = new Perch { Kind = PerchKind.Snag, Pos = new Vec3d(post.x + 0.5, y0 + 1 + post.h, post.z + 0.5), FaceYaw = float.NaN };
                    }
                    perch.Height = perch.Pos.Y - y0;
                    var bird = BirdsMod.Population.SpawnCaptive(loc, perch, cage);
                    if (bird != null) counts.Birds++; else Warn($"{entity} could not be spawned");
                }
            }
        }

        // ------------------------------------------------------------------ keeping the animals

        /// <summary>A zoo animal loaded again (a chunk back in range, a restart): no despawning.</summary>
        void KeepZooEntity(Entity e)
        {
            try
            {
                if (e?.WatchedAttributes == null || !e.WatchedAttributes.GetBool("rwzoo")) return;
                if (e.WatchedAttributes.GetBool("rwzoostatue")) { Freeze(e); return; }
                var bs = e.SidedProperties?.Behaviors;
                if (bs != null) foreach (var b in bs.Where(b => b.PropertyName() == "despawn").ToList()) e.RemoveBehavior(b);
                Calm(e);
            }
            catch { }
        }

        /// <summary>/rw zoo check: every loaded enclosure animal is inside its enclosure (the escape check).</summary>
        public string Check()
        {
            int n = 0, outside = 0, dead = 0, wildNow = 0, aimed = 0;
            var sb = new StringBuilder();
            foreach (var e in api.World.LoadedEntities.Values.ToList())
            {
                // the wild-free zone holds no natural animal; no zoo animal keeps a task aimed at others (ZooWild)
                if (InWildFreeZone(e.ServerPos.X, e.ServerPos.Z) && IsWild(e)) { wildNow++; if (wildNow <= 5) sb.Append($"\n  wild: {e.Code} at {e.ServerPos.X:0} {e.ServerPos.Y:0} {e.ServerPos.Z:0}"); }
                if (e.WatchedAttributes?.GetBool("rwzoo") == true && e.GetBehavior<EntityBehaviorTaskAI>()?.TaskManager?.AllTasks.Any(t => t is AiTaskBaseTargetable || t is AiTaskBaseTargetableR) == true)
                { aimed++; if (aimed <= 5) sb.Append($"\n  not calm: {e.Code}"); }
                string tag = e.WatchedAttributes?.GetString("rwzoopen");
                if (string.IsNullOrEmpty(tag)) continue;
                n++;
                var p = tag.Split(',').Select(s => double.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                double x = e.ServerPos.X, z = e.ServerPos.Z;
                if (!e.Alive) { dead++; sb.Append($"\n  dead: {e.Code} at {x:0.0} {e.ServerPos.Y:0.0} {z:0.0}"); continue; }
                if (x < p[0] || x > p[2] + 1 || z < p[1] || z > p[3] + 1)
                {
                    outside++;
                    if (outside <= 12) sb.Append($"\n  OUTSIDE: {e.Code} at {x:0.0} {e.ServerPos.Y:0.0} {z:0.0}, its enclosure x {p[0]}..{p[2] + 1}, z {p[1]}..{p[3] + 1}");
                }
            }
            return $"Zoo check: {n} enclosure animals loaded, {outside} outside their enclosures, {dead} dead, {wildNow} wild in the zone, {aimed} not calm; the keeper has put {keeperReturns} back since the server started; {wildRemoved} wild animals removed from the wild-free zone ({WildFreeRadius} blocks round the site)." + sb;
        }
    }
}
