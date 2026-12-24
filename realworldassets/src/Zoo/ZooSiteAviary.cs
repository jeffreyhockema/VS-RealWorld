using System;
using System.Collections.Generic;
using System.Linq;
using RealWorldAssets.Birds;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The walk-through aviaries, one in each area (docs/zoo/DESIGN.md section 18): a timber and glass hall twenty across, a path
    /// from the door to the way out at the back, a pool for the water birds, snags with branches to perch on, small trees and
    /// the area's plants; the birds of prey behind a glass partition at the far end. And the sea lions' pool.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        const int AviaryH = 9, AviaryW = 22, AviaryD = 30, MewsD = 9;
        static readonly HashSet<string> PreyRigs = new() { "raptor", "owl", "kestrel", "vulture" };

        /// <summary>The habitat that holds each area's aviary (the one with the most birds) and the aviary with all the area's
        /// birds in it, at most two of a species.</summary>
        Dictionary<ZooHabitat, PenSlot> AreaAviaries()
        {
            var o = new Dictionary<ZooHabitat, PenSlot>();
            for (int z = 0; z < site.Zones.Count; z++)
            {
                var habs = Enumerable.Range(0, site.Habs.Count).Where(k => site.HabZone[k] == z).Select(k => site.Habs[k]).ToList();
                if (habs.All(h => h.Birds.Count + h.AviaryGuests.Count == 0)) continue;
                var pen = new PenSlot { Aviary = true, Label = "aviary", W = AviaryW, D = AviaryD, Inner = AviaryW - 2 };
                foreach (var h in habs) foreach (var b in h.Birds) pen.Entities.Add((b.entity, Math.Min(2, b.count)));
                o[habs.OrderByDescending(h => h.Birds.Count + h.AviaryGuests.Count).First()] = pen;
            }
            return o;
        }

        /// <summary>The mods' fliers of the area the aviary of habitat h stands in.</summary>
        List<(string entity, int count)> AviaryGuests(ZooHabitat h)
        {
            int z = site.HabZone[site.Habs.IndexOf(h)];
            return Enumerable.Range(0, site.Habs.Count).Where(k => site.HabZone[k] == z).SelectMany(k => site.Habs[k].AviaryGuests).ToList();
        }

        static string RigOf(string entity) => BirdsMod.Species?.ForEntityCode(new AssetLocation(entity))?.Rig ?? "passerine";

        void BuildAviary(ZooHabitat h, SiteEncl en)
        {
            var ba = Read; int y = siteY0, w = en.BoxW, d = en.BoxD, a0 = -(w / 2), a1 = a0 + w - 1;
            var f = new PenFrame(en);
            var glass = B("game:glass-plain"); var post = B("realworldassets:log-placed-douglasfir-ud") ?? B("game:log-placed-oak-ud");
            if (glass == null || post == null) return;
            Block LogA() => B(Turn("realworldassets:log-placed-douglasfir-" + (f.Across.du != 0 ? "we" : "ns")));
            Block LogE() => B(Turn("realworldassets:log-placed-douglasfir-" + (f.Back.du != 0 ? "we" : "ns")));
            BlockPos At(int a, int e, int dy) { var (u, v) = f.At(a, e); return P(u, y + dy, v); }
            void Set(Block b, int a, int e, int dy) { if (b != null) ba.SetBlock(b.Id, At(a, e, dy)); }
            var stone = B("game:cobblestone-granite");
            bool Door(int a, int e) => Math.Abs(a) <= 0 && (e == 0 || e == d - 1 && en.BackDoor != null);

            // ---- the hall: a stone foot, glass between log posts, beams across under a glass roof
            foreach (var (u, v) in en.Ring)
            {
                var (a, e) = f.Local(u, v);
                bool frameHere = en.Frame.Contains((u, v));
                for (int dy = 1; dy <= AviaryH; dy++)
                {
                    if (Door(a, e) && dy <= 2) continue;
                    bool jamb = Math.Abs(a) == 1 && (e == 0 || e == d - 1 && en.BackDoor != null) || Door(a, e) && dy == 3;
                    Block b = frameHere && !Door(a, e) ? post : jamb && dy <= 3 ? (Door(a, e) ? LogA() : post) : dy == 1 ? stone : dy == AviaryH ? (e == 0 || e == d - 1 ? LogA() : LogE()) : glass;
                    Set(b, a, e, dy);
                }
            }
            for (int a = a0; a <= a1; a++)
                for (int e = 0; e < d; e++)
                    Set(e % 4 == 0 && e > 0 && e < d - 1 ? LogA() : glass, a, e, AviaryH + (e % 4 == 0 && e > 0 && e < d - 1 ? 0 : 1));
            for (int a = a0; a <= a1; a++) for (int e = 4; e < d - 1; e += 4) Set(glass, a, e, AviaryH + 1);

            // ---- the partition before the birds of prey: glass and posts, a doorway on the path
            var prey = en.Pen.Entities.Where(x => PreyRigs.Contains(RigOf(x.entity))).ToList();
            int part = prey.Count > 0 && d >= 22 ? d - MewsD : 0;
            if (part > 0)
                for (int a = a0 + 1; a < a1; a++)
                    for (int dy = 1; dy < AviaryH; dy++)
                        if (Math.Abs(a) > 1 || dy > 3) Set(a % 4 == 0 && a != 0 ? post : dy == 1 ? stone : glass, a, part, dy);

            // ---- the path through it
            var trail = B(site.Zones[site.HabZone[site.Habs.IndexOf(h)]].Trail) ?? B("realworld:roadsurface-gravel");
            int last = en.BackDoor != null ? d - 1 : d - 4;
            for (int e = 0; e <= last; e++) for (int a = -1; a <= 1; a++) if (Math.Abs(a) <= 0 || e > 0 && e < d - 1) Set(trail, a, e, 0);

            // ---- the pool on the left, for the water birds
            var taken = new HashSet<(int a, int e)>();
            var swim = en.Pen.Entities.Where(x => BirdsMod.Species?.ForEntityCode(new AssetLocation(x.entity))?.Ground.Swims == true).ToList();
            var water = B("game:water-still-7"); var sand = B("game:sand-granite"); var gravel = B("game:gravel-granite");
            int ca = (a0 - 2) / 2, ce = Math.Min(8, (part > 0 ? part : d) / 2), ra = Math.Abs(a0) / 2 - 2, re = 4;
            var pool = new List<(int a, int e)>();
            for (int a = a0 + 1; a <= -2; a++)
                for (int e = 2; e < (part > 0 ? part : d - 1); e++)
                {
                    double x = (a - ca) / (ra + 0.4), z = (e - ce) / (re + 0.4), r = x * x + z * z;
                    if (r <= 1 && water != null)
                    {
                        ba.SetBlock(0, At(a, e, 0)); Set(water, a, e, 0); Set(water, a, e, -1); Set(sand, a, e, -2); ba.SetBlock(water.Id, At(a, e, -1));
                        pool.Add((a, e)); taken.Add((a, e));
                    }
                    else if (r <= 1.8) { Set(gravel, a, e, 0); if (Hash01(a, e, 181) < 0.25) { Set(B("game:soil-medium-none"), a, e, 0); Set(QB("game:tallplant-coopersreed-land-normal-free"), a, e, 1); taken.Add((a, e)); } }
                }

            // ---- the snags: a standing dead trunk with a branch or two; every top and branch end is a perch
            string wood = h.Trees.Select(t => t.species).FirstOrDefault(s => QB("realworldassets:log-placed-" + s + "-ud") != null) ?? "douglasfir";
            var trunk = QB("realworldassets:log-placed-" + wood + "-ud"); var brA = QB(Turn("realworldassets:log-placed-" + wood + "-" + (f.Across.du != 0 ? "we" : "ns"))); var brE = QB(Turn("realworldassets:log-placed-" + wood + "-" + (f.Back.du != 0 ? "we" : "ns")));
            var leaves = wood.Contains("palm") ? null : QB("realworldassets:leaves-placed-" + wood) ?? QB("realworldassets:leavesbranchy-placed-" + wood);
            var perches = new List<(int a, int e, int h, bool prey)>(); var trunks = new List<(int a, int e, int h, bool prey)>();
            foreach (var (a, e) in f.Edge.Keys.OrderBy(c => Hash01(c.a + 70, c.e + 70, 182 + en.Door.u)))
            {
                if (f.D(a, e) < 2 || Math.Abs(a) < 3 || part > 0 && Math.Abs(e - part) <= 1 || taken.Contains((a, e)) || trunks.Any(t => Math.Abs(t.a - a) < 4 && Math.Abs(t.e - e) < 4)) continue;
                bool inMews = part > 0 && e > part;
                int th = 3 + (int)(Hash01(a, e, 183) * 4);
                for (int dy = 1; dy <= th; dy++) Set(trunk, a, e, dy);
                taken.Add((a, e)); trunks.Add((a, e, th, inMews));
                bool tree = !inMews && leaves != null && trunks.Count % 3 == 0;
                if (tree)
                {
                    // a small living tree: a crown round its top
                    for (int x = -2; x <= 2; x++) for (int z = -2; z <= 2; z++) for (int dy = th - 1; dy <= th + 1; dy++)
                                if (x * x + z * z + (dy - th) * (dy - th) * 2 <= 5 && Math.Abs(a + x) > 1 && f.D(a + x, e + z) >= 1 && dy < AviaryH && dy > 2 && Read.GetBlock(At(a + x, e + z, dy)).Id == 0) Set(leaves, a + x, e + z, dy);
                }
                else perches.Add((a, e, th, inMews));
                foreach (var (da, de) in new[] { (1, 0), (-1, 0), (0, 1), (0, -1) }.OrderBy(q => Hash01(a * 5 + q.Item1, e * 5 + q.Item2, 184)).Take(2))
                {
                    int bh = Math.Max(2, th - 1 - perches.Count % 2);
                    if (tree) bh = 2;
                    if (f.D(a + da, e + de) < 1 || Read.GetBlock(At(a + da, e + de, bh)).Id != 0) continue;
                    Set(da != 0 ? brA : brE, a + da, e + de, bh);
                    perches.Add((a + da, e + de, bh, inMews));
                }
            }

            // ---- the planting: the area's shrubs, ferns and grasses in drifts, boulders by the path
            var low = LowPlants(h); var lcg = new Vintagestory.API.MathTools.LCGRandom(api.World.Seed + 97); var soil = B("game:soil-medium-normal");
            var rock = QB("game:looseboulders-granite-free");
            var open = new List<(int a, int e)>();
            foreach (var (a, e) in f.Edge.Keys.OrderBy(c => c.e).ThenBy(c => c.a))
            {
                if (f.D(a, e) < 1 || Math.Abs(a) <= 1 || e == part && part > 0 || taken.Contains((a, e))) continue;
                var (u, v) = f.At(a, e);
                double n = ZooSite.Noise.Fbm(u, v, 5, 185, 2);
                if (n > 0.5 && Hash01(u, v, 186) < 0.62 && low.Count > 0 && QB(low[(int)(ZooSite.Noise.Smooth(u, v, 4, 187) * 0.999 * low.Count)]) is { } pb && Read.GetBlock(At(a, e, 1)).Id == 0)
                { PlacePlant(pb, At(a, e, 1), soil, lcg, "aviary"); counts.Plants++; }
                else if (Hash01(u, v, 188) < 0.03 && rock != null) Set(rock, a, e, 1);
                else open.Add((a, e));
            }
            StockAviary(h, en, f, part, pool, perches, trunks, open);
        }

        void StockAviary(ZooHabitat h, SiteEncl en, PenFrame f, int part, List<(int a, int e)> pool, List<(int a, int e, int h, bool prey)> perches, List<(int a, int e, int h, bool prey)> trunks, List<(int a, int e)> open)
        {
            // the mods' fliers (a swan, a waxwing: not our birds): ordinary animals, kept inside the glass by the keeper
            string gtag = EnclosureTag(en.Inner, siteY0 + 1.05);
            int gk = 0;
            foreach (var (entity, count) in AviaryGuests(h))
                for (int i = 0; i < count && open.Count > 0; i++, gk++)
                {
                    var c = open[(int)(Hash01(gk, 17, en.Door.u) * open.Count) % open.Count];
                    var (u, v) = f.At(c.a, c.e); var (x, z) = frame.W(u, v);
                    var e = SpawnEntity(entity, x + 0.5, siteY0 + 1.05, z + 0.5);
                    if (e == null) continue;
                    e.WatchedAttributes.SetString("rwzoopen", gtag);
                    counts.Animals++;
                }
            if (en.Pen.Entities.Count == 0) return;
            if (BirdsMod.Population == null || BirdsMod.Species == null) { Warn($"{h.Code}: the bird system is off; no birds spawned"); return; }
            int y0 = siteY0, noPerch = 0;
            // a bird's own ground: the open cells round where it stands
            double[] CageOf(IEnumerable<(int a, int e)> cells) { var b = WorldBox(cells.Select(c => f.At(c.a, c.e))); return new[] { b.x1 + 0.25, b.z1 + 0.25, b.x2 + 0.75, b.z2 + 0.75 }; }
            var mainPerch = new Queue<(int a, int e, int h, bool prey)>(perches.Where(p => !p.prey).OrderBy(p => Hash01(p.a + 60, p.e + 60, 191)));
            var preyPerch = new Queue<(int a, int e, int h, bool prey)>(perches.Where(p => p.prey).OrderByDescending(p => p.h));
            var sideTrunk = new Queue<(int a, int e, int h, bool prey)>(trunks.Where(t => !t.prey && t.h >= 4));
            var ground = new Queue<(int a, int e)>(open.Where(c => f.D(c.a, c.e) >= 2 && Math.Abs(c.a) >= 3 && (part == 0 || c.e < part - 1)).OrderBy(c => Hash01(c.a + 60, c.e + 60, 192)));
            var waterQ = new Queue<(int a, int e)>(pool.Where(c => pool.Contains((c.a + 1, c.e)) && pool.Contains((c.a - 1, c.e)) && pool.Contains((c.a, c.e + 1)) && pool.Contains((c.a, c.e - 1))).OrderBy(c => Hash01(c.a + 60, c.e + 60, 193)));
            var midPool = pool.Count > 0 ? CageOf(pool.Where(c => pool.Contains((c.a + 2, c.e)) && pool.Contains((c.a - 2, c.e))).DefaultIfEmpty(pool[0])) : null;
            foreach (var (entity, count) in en.Pen.Entities)
            {
                var loc = new AssetLocation(entity);
                if (api.World.GetEntityType(loc) == null) { Warn($"unknown entity {entity}"); continue; }
                var sp = BirdsMod.Species.ForEntityCode(loc);
                if (sp == null) { Warn($"{entity} is not one of the bird species"); continue; }
                var kinds = sp.Perch.Kinds.Select(Terrain.ParseKind).ToList();
                bool prey = part > 0 && PreyRigs.Contains(sp.Rig);
                bool groundOnly = kinds.All(x => x == PerchKind.Ground || x == PerchKind.Shallows || x == PerchKind.Rock || x == PerchKind.Water);
                bool trunkOnly = kinds.Contains(PerchKind.Trunk) && !kinds.Any(x => x is PerchKind.Branch or PerchKind.Canopy or PerchKind.Shrub or PerchKind.Snag);
                for (int i = 0; i < count; i++)
                {
                    Perch perch; double[] cage;
                    Vec3d Mid(int a, int e, double dy) { var (u, v) = f.At(a, e); var (x, z) = frame.W(u, v); return new Vec3d(x + 0.5, y0 + dy, z + 0.5); }
                    if (sp.Ground.Swims && !prey && waterQ.Count > 0)
                    {
                        var c = waterQ.Dequeue(); waterQ.Enqueue(c);
                        perch = new Perch { Kind = PerchKind.Water, Pos = Mid(c.a, c.e, 0.88), FaceYaw = float.NaN }; cage = midPool;
                    }
                    // when every branch is taken, a bird stands on the ground rather than stay out of the zoo
                    else if ((groundOnly || mainPerch.Count == 0 && !(prey && preyPerch.Count > 0) && !(trunkOnly && sideTrunk.Count > 0)) && ground.Count > 0)
                    {
                        var c = ground.Dequeue(); ground.Enqueue(c);
                        var near = open.Where(o => Math.Abs(o.a - c.a) <= 2 && Math.Abs(o.e - c.e) <= 2 && (o.a < 0) == (c.a < 0)).ToList();
                        perch = new Perch { Kind = PerchKind.Ground, Pos = Mid(c.a, c.e, 1), FaceYaw = float.NaN }; cage = CageOf(near);
                    }
                    else if (trunkOnly && sideTrunk.Count > 0)
                    {
                        var t = sideTrunk.Dequeue(); sideTrunk.Enqueue(t);
                        var m = Mid(t.a, t.e, Math.Max(3, t.h - 1)); m.Z -= 0.65;
                        perch = new Perch { Kind = PerchKind.Trunk, Pos = m, FaceYaw = 0 }; cage = CageOf(new[] { (t.a, t.e) });
                    }
                    else
                    {
                        var q = prey && preyPerch.Count > 0 ? preyPerch : mainPerch;
                        if (q.Count == 0) { noPerch++; continue; }
                        var t = q.Dequeue();
                        if (q.Count == 0 && q == preyPerch) q.Enqueue(t);
                        perch = new Perch { Kind = PerchKind.Snag, Pos = Mid(t.a, t.e, 1 + t.h), FaceYaw = float.NaN }; cage = CageOf(new[] { (t.a, t.e) });
                    }
                    perch.Height = perch.Pos.Y - y0;
                    var bird = SpawnCaptive(loc, perch, cage);
                    Recorded(cage, y0, entity, perch, bird);
                    if (bird != null) counts.Birds++; else Warn($"{entity} could not be spawned");
                }
            }
            if (noPerch > 0) Warn($"{h.Code}: no perch left for {noPerch} birds of the aviary");
        }

        /// <summary>The sea lions' pool: a rocky shore with the hidden barrier on it, a sand beach toward the visitors, a haul-out of
        /// rocks rising from the water at the back, the water three deep.</summary>
        void BuildPool(ZooHabitat h, SiteEncl en)
        {
            var ba = Read; int y = siteY0;
            var collider = B("game:meta-collider"); var rock = B("game:rock-granite"); var mossy = QB("game:mossycobblestone-granite") ?? rock; var loose = QB("game:looseboulders-granite-free");
            var sand = B("game:sand-granite") ?? B("game:gravel-granite"); var salt = B("game:saltwater-still-7") ?? B("game:water-still-7");
            var f = new PenFrame(en);
            foreach (var (u, v) in en.Ring)
            {
                var (a, e) = f.Local(u, v);
                bool front = e <= 4 && Math.Abs(a) <= f.MaxA - 2;
                if (rock != null) { ba.SetBlock(rock.Id, P(u, y, v)); ba.SetBlock(rock.Id, P(u, y - 1, v)); ba.SetBlock(rock.Id, P(u, y - 2, v)); }
                int up = front ? 0 : ZooSite.Noise.Smooth(u, v, 3, 195) > 0.6 ? 2 : ZooSite.Noise.Smooth(u, v, 3, 195) > 0.35 ? 1 : 0;
                for (int dy = 1; dy <= BarrierH; dy++) { var b = dy <= up ? (Hash01(u, v, 196 + dy) < 0.3 ? mossy : rock) : collider; if (b != null) ba.SetBlock(b.Id, P(u, y + dy, v)); }
            }
            foreach (var (u, v) in en.Overhang) if (collider != null) ba.SetBlock(collider.Id, P(u, y + BarrierH, v));
            foreach (var (u, v) in en.Inner)
            {
                var (a, e) = f.Local(u, v);
                int d = f.D(a, e);
                double beach = e + (ZooSite.Noise.Smooth(u, v, 4, 197) - 0.5) * 3;
                if (beach <= f.MaxE * 0.2) { if (sand != null) { ba.SetBlock(sand.Id, P(u, y, v)); if (rock != null) ba.SetBlock(rock.Id, P(u, y - 1, v)); } continue; }
                // the haul-out: low terraces at the back, a step at a time out of the water
                double r = (e - f.MaxE * 0.62) / 2.2 - Math.Abs(a) * 0.16 + (ZooSite.Noise.Smooth(u, v, 3, 198) - 0.5) * 1.2;
                int up = Math.Clamp((int)Math.Round(r), -1, 2);
                if (up >= 0 && rock != null)
                {
                    for (int dy = -2; dy <= up; dy++) ba.SetBlock(rock.Id, P(u, y + dy, v));
                    if (up == 2 && loose != null && Hash01(u, v, 199) < 0.08 && d > 1) ba.SetBlock(loose.Id, P(u, y + 3, v));
                    if (up > 0) en.Taken.Add((u, v));
                    continue;
                }
                if (salt == null) continue;
                for (int dy = 0; dy >= -2; dy--) { var p = P(u, y + dy, v); ba.SetBlock(0, p); ba.SetBlock(salt.Id, p); }
                if (sand != null) ba.SetBlock(sand.Id, P(u, y - 3, v));
            }
        }
    }
}
