using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using RealWorldAssets.Trees;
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
            var aviaries = AreaAviaries();
            for (int k = 0; k < site.Habs.Count; k++)
            {
                var h = site.Habs[k];
                // ---- enclosures: the aviary first, then the pool, then the pens
                var plan = ZooPlan.Make(h, true, EntitySize, e => e.Contains("pinniped"), Array.Empty<string>());
                var pens = new List<(PenSlot pen, string label, bool pool)>();
                if (aviaries.TryGetValue(h, out var avp)) pens.Add((avp, "Walk-through aviary", false));
                var water = plan.Pens.Where(p => p.Water).ToList();
                if (water.Count > 0)
                {
                    var pool = new PenSlot { Water = true, Label = "pool", FenceH = 2 };
                    foreach (var p in water) pool.Entities.AddRange(p.Entities);
                    pool.Inner = Math.Clamp((int)Math.Ceiling(Math.Sqrt(water.Sum(p => p.Inner * p.Inner))), 14, 22);
                    pool.W = pool.D = pool.Inner + 2;
                    pens.Add((pool, water.Any(p => p.Entities.Any(e => e.entity.Contains("sealion"))) ? "Sea Lion Cove" : "Seal pool", true));
                }
                foreach (var p in plan.Pens.Where(p => !p.Water)) pens.Add((p, PenName(p), false));
                var hl = layout.PlanHabitat(k, pens);
                if (hl.Region.Count == 0) continue;
                exhibitPoints.AddRange(hl.Points);
                // where each enclosure is looked at from, for the checks
                foreach (var en in hl.Encls)
                {
                    var (wx, wz) = frame.W(en.Door.u + en.Front.du * 5, en.Door.v + en.Front.dv * 5);
                    api.Logger.VerboseDebug("[zoo] enclosure {0} {1} {2} at {3} {4} {5} heading {6}", h.Code, en.Pen.Label.Replace(' ', '_'), en.BoxW, wx, siteY0 + 1, wz, frame.Heading(-en.Front.du, -en.Front.dv));
                }
                // the walks to the enclosures: the zone's trail surface
                var trailB = B(site.Zones[site.HabZone[k]].Trail) ?? B("realworld:roadsurface-gravel");
                if (trailB != null) foreach (var en in hl.Encls) foreach (var (u, v) in en.Walk.Concat(en.Pad)) gTop[u, v] = trailB;
                foreach (var en in hl.Encls) PlanPenGround(site.Zones[site.HabZone[k]], en);
                var pond = hl.Pond?.Cells ?? new List<(int u, int v)>();

                // ---- the steps
                foreach (var en in hl.Encls)
                {
                    var all = en.Ring.Concat(en.Walk).Concat(en.Panels).Concat(en.Rail).ToList();
                    if (all.Count == 0) continue;
                    var hh = h; var one = new List<SiteEncl> { en };
                    QueuePlan((en.Aviary ? "aviary " : en.Pool ? "pool " : "pen ") + h.Code, all.Min(c => c.u) - 1, all.Min(c => c.v) - 1, all.Max(c => c.u) + 1, all.Max(c => c.v) + 1, () => BuildEnclosures(hh, one));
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
                        foreach (var (u, v, reader, t) in hlc.TreeSigns) { Label(u, v, TreeName(t.Species), frame.Side(reader)); GuideNote("trees", TreeName(t.Species), GuideAreaOf(hh), u, v); }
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
        /// the water, a cell under the surface), and the list of them on the panel at the pond's edge.</summary>
        void StockPond(ZooHabitat h, List<(int u, int v)> pond, List<((int u, int v) cell, string reader)> signs)
        {
            if (pond.Count == 0) { Warn($"{h.Code}: no pond for its {h.Aquatic.Count} water animals"); return; }
            int pk = 0;
            var names = new List<string>();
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
                names.Add(PlantName(code));
                if (signs.Count > 0) GuideNote("plants", PlantName(code), GuideAreaOf(h), signs[0].cell.u, signs[0].cell.v);
            }
            // water cells hold the keeper's return point; frogs and turtles sit on the bank too: theirs is the pond and two cells round it
            string tag = EnclosureTag(pond, siteY0 - 0.6), bankTag = EnclosureTag(pond, siteY0 - 0.6, 2);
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
            names.InsertRange(0, SpeciesNames(h.Aquatic.Select(a => a.entity)));
            if (signs.Count > 0) foreach (var n in SpeciesNames(h.Aquatic.Select(a => a.entity))) GuideNote("animals", n, GuideAreaOf(h), signs[0].cell.u, signs[0].cell.v);
            if (signs.Count > 0) ListPanels(signs.Select(x => x.cell).ToList(), frame.Side(signs[0].reader), h.WaterKind == "salt" ? "In this pool" : "In this pond", names);
        }

        string PenName(PenSlot pen)
        {
            if (pen.Aviary) return "Aviary";
            return AnimalName(pen.Entities[0].entity);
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
                    if (onB != null) Read.SetBlock(onB.Id, wp.DownCopy());
                    PlacePlant(pb, wp, onB == null ? soil : null, lcg, h.Code);
                    first ??= wp;
                    counts.Plants++;
                }
                if (!bed.Labelled) continue;
                string nm; try { nm = pb.GetPlacedBlockName(api.World, first); } catch { nm = pb.Code.Path; }
                Label(bed.Sign.u, bed.Sign.v, nm, frame.Side(PlanSide(bed.Reader.du, bed.Reader.dv)));
                GuideNote("plants", nm, GuideAreaOf(h), bed.Sign.u, bed.Sign.v);
            }
        }

        void GrowSiteTree(ZooHabitat h, SiteTree t)
        {
            var gp = P(t.U, siteY0 + gH[t.U, t.V], t.V);
            string why;
            if (!TreeRoster.All.ContainsKey(t.Species) && TreeRoster.Resolve(t.Species, t.Size == "sapling" ? "young" : t.Size, out _) == null) why = $"unknown tree species {t.Species}";
            else why = TreeRoster.GrowAt(t.Species, FitSize(t.Size == "sapling" ? "young" : t.Size, gp.Y), gp, (int)(Hash01(t.U, t.V, 3) * 100000), out _);
            if (why != null) { Warn($"{h.Code}: tree {t.Species} {t.Size}: {why}"); return; }
            if (t.Snag) counts.Snags++; else counts.Trees++;
        }

        void BuildEnclosures(ZooHabitat h, List<SiteEncl> encls)
        {
            var collider = B("game:meta-collider");
            if (collider == null) { Warn("game:meta-collider is missing: no enclosures"); return; }
            foreach (var en in encls)
            {
                if (en.Aviary) { counts.Aviaries++; BuildAviary(h, en); }
                else if (en.Pool) { counts.Pens++; BuildPool(h, en); }
                else { counts.Pens++; DressPen(h, en); }
                // the panels: one species' with what there is to know, a shared enclosure's with the list of who lives there
                string reader = frame.Side(PlanSide(en.Front.du, en.Front.dv));
                var who = en.Pen.Entities.Select(e => e.entity).ToList();
                if (en.Aviary) { var names = SpeciesNames(who.Concat(AviaryGuests(h).Select(a => a.entity))); ListPanels(en.Panels, reader, "Walk-through aviary", names); GuideNoteEncl(h, en, names); }
                else if (en.Pen.Label == "small" || en.Pool) { var names = SpeciesNames(who); ListPanels(en.Panels, reader, en.Pool ? en.Label : "Small animals", names); GuideNoteEncl(h, en, names); }
                else
                {
                    if (en.Panels.Count > 0) Panel(en.Panels[0].u, en.Panels[0].v, reader, en.Label, AnimalText(who[0]));
                    GuideNoteEncl(h, en, new[] { en.Label });
                }
                // the animals
                if (!en.Aviary) StockSitePen(en);
            }
        }

        /// <summary>The "rwzoopen" tag of an enclosure: its box (min x, min z, max x, max z; grown by a margin) and where the keeper
        /// puts a stray back: the middle of the cell of the enclosure nearest the box's centre, at the height given. Tags of zoos
        /// built before have only the box; the keeper puts those back at the box's centre.</summary>
        string EnclosureTag(IEnumerable<(int u, int v)> cells, double y, int margin = 0)
        {
            var box = WorldBox(cells);
            double mx = (box.x1 + box.x2 + 1) / 2, mz = (box.z1 + box.z2 + 1) / 2, best = double.MaxValue, bx = mx, bz = mz;
            foreach (var (u, v) in cells)
            {
                var (x, z) = frame.W(u, v);
                double d = (x + 0.5 - mx) * (x + 0.5 - mx) + (z + 0.5 - mz) * (z + 0.5 - mz);
                if (d < best) { best = d; bx = x + 0.5; bz = z + 0.5; }
            }
            return FormattableString.Invariant($"{box.x1 - margin},{box.z1 - margin},{box.x2 + margin},{box.z2 + margin},{bx},{bz},{y}");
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
            var deep = en.Deep.Where(c => !en.Taken.Contains(c)).ToList();
            if (deep.Count == 0) deep = en.Inner.Where(c => !en.Taken.Contains(c)).ToList();
            return deep.Count > 0 ? deep : en.Inner.ToList();
        }

        Block QB(string code)
        {
            if (string.IsNullOrEmpty(code)) return null;
            var b = api.World.GetBlock(new AssetLocation(Own(code)));
            return b == null || b.Id == 0 ? null : b;
        }

        /// <summary>A half slab to stand things on, or null in an ordinary world (where the full block is laid instead).</summary>
        Block QSlab(string code) => ordinary ? null : QB(code);

        void StockSitePen(SiteEncl en)
        {
            var spots = PenSpots(en);
            if (spots.Count == 0) return;
            string tag = EnclosureTag(en.Inner, siteY0 + 1.05);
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

        /// <summary>The keeper: every 3 s, a loaded enclosure animal found outside its enclosure is put back on a cell inside it
        /// (the box's middle for a tag without one; counted; /rw zoo check reports it).</summary>
        void KeeperTick(float dt)
        {
            WildTick();
            if (record == null) return;   // no zoo: no enclosures to keep anything in
            RestockAviaries();
            foreach (var e in api.World.LoadedEntities.Values)
            {
                string tag = e.WatchedAttributes?.GetString("rwzoopen");
                if (string.IsNullOrEmpty(tag) || !e.Alive || !Mine(e)) continue;
                var p = tag.Split(',').Select(s => double.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                double x = e.Pos.X, z = e.Pos.Z;
                if (x >= p[0] && x <= p[2] + 1 && z >= p[1] && z <= p[3] + 1) continue;
                keeperReturns++;
                api.Logger.Notification("[zoo] keeper: {0} was out at {1:0.0} {2:0.0} {3:0.0}; put back", e.Code, x, e.Pos.Y, z);
                e.TeleportTo(p.Length >= 7 ? new Vec3d(p[4], p[6], p[5]) : new Vec3d((p[0] + p[2] + 1) / 2, e.Pos.Y + 0.5, (p[1] + p[3] + 1) / 2));
            }
        }

        // ------------------------------------------------------------------ keeping the animals

        /// <summary>A zoo animal loaded again (a chunk back in range, a restart): no despawning.</summary>
        void KeepZooEntity(Entity e)
        {
            try
            {
                if (e == null || !Mine(e)) return;
                if (LeftOver(e))
                {
                    // not from within the load of its chunk
                    api.Event.EnqueueMainThreadTask(() => { if (e.Alive) e.Die(EnumDespawnReason.Removed); }, "rwzoo-leftover");
                    return;
                }
                if (e.WatchedAttributes.GetBool("rwzoostatue")) { Freeze(e); return; }
                var bs = e.SidedProperties?.Behaviors;
                if (bs != null) foreach (var b in bs.Where(b => b is ITimedDespawn).ToList()) e.RemoveBehavior(b);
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
                if (InMyWildFreeZone(e.Pos.X, e.Pos.Z) && IsWild(e)) { wildNow++; if (wildNow <= 5) sb.Append($"\n  wild: {e.Code} at {e.Pos.X:0} {e.Pos.Y:0} {e.Pos.Z:0}"); }
                if (e.WatchedAttributes?.GetBool("rwzoo") == true && e.GetBehavior<EntityBehaviorTaskAI>()?.TaskManager?.AllTasks.Any(t => t is AiTaskBaseTargetable || t is AiTaskBaseTargetableR) == true)
                { aimed++; if (aimed <= 5) sb.Append($"\n  not calm: {e.Code}"); }
                string tag = e.WatchedAttributes?.GetString("rwzoopen");
                if (string.IsNullOrEmpty(tag) || !Mine(e)) continue;
                n++;
                var p = tag.Split(',').Select(s => double.Parse(s, System.Globalization.CultureInfo.InvariantCulture)).ToArray();
                double x = e.Pos.X, z = e.Pos.Z;
                if (!e.Alive) { dead++; sb.Append($"\n  dead: {e.Code} at {x:0.0} {e.Pos.Y:0.0} {z:0.0}"); continue; }
                if (x < p[0] || x > p[2] + 1 || z < p[1] || z > p[3] + 1)
                {
                    outside++;
                    if (outside <= 12) sb.Append($"\n  OUTSIDE: {e.Code} at {x:0.0} {e.Pos.Y:0.0} {z:0.0}, its enclosure x {p[0]}..{p[2] + 1}, z {p[1]}..{p[3] + 1}");
                }
            }
            return $"{(Museum ? "Museum" : "Zoo")} check: {n} enclosure animals loaded, {outside} outside their enclosures, {dead} dead, {wildNow} wild in the zone, {aimed} not calm; the keeper has put {keeperReturns} back since the server started; {wildRemoved} wild animals removed from the wild-free zone ({WildFreeRadius} blocks round the site)." + sb + SunReport();
        }
    }
}
