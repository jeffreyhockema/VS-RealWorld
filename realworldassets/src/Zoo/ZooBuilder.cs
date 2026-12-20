using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Threading;
using Newtonsoft.Json;
using RealWorldAssets.Trees;
using RealWorldAssets.Birds;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>Where a plot is, as the last build placed it (kept in the savegame for /rw zoo list, tp and clear).</summary>
    public sealed class PlotRecord
    {
        public string Code, Name;
        public int X, Z, W, D, Y0;
        public int EntranceX, EntranceZ;
        public int MainZ, PenZ, PenX, AviaryX, AviaryZ, Height;
        public bool Yard;   // where to stand for the trees and plants, the pens, the aviary (0: none)
    }

    /// <summary>The last build: the area it rewrote and the plots in it.</summary>
    public sealed class ZooRecord
    {
        public int X1, Z1, X2, Z2, Y0, Height;
        public List<PlotRecord> Plots = new();
        /// <summary>"plots" (the single-habitat plot builds) or "site" (the zoo: docs/zoo/DESIGN.md).</summary>
        public string Kind = "plots";
        /// <summary>The site's named spots for /rw zoo tp: gate, plaza, overview, the halls, each zone and habitat.</summary>
        public List<SitePoint> Points = new();
        /// <summary>The aviaries' birds: the save does not keep birds, so the keeper puts them back (ZooKeeping.RestockAviaries).</summary>
        public List<AviaryRecord> Aviaries = new();
        /// <summary>"building" or "clearing" while that runs; still there after a restart when the server stopped in the middle.</summary>
        public string Unfinished;
        /// <summary>A build over an earlier zoo: that one, until its blocks and animals are gone.</summary>
        public ZooRecord Previous;
        /// <summary>The site's guide map, as the paper map shows it (null for a zoo built before there was one).</summary>
        public GuideMap Guide;
    }

    /// <summary>An aviary's cage (minX, minZ, maxX, maxZ) and the birds that live in it.</summary>
    public sealed class AviaryRecord
    {
        public double[] Cage;
        public int Y;
        public List<AviaryBird> Birds = new();
    }

    /// <summary>An aviary bird and its home perch.</summary>
    public sealed class AviaryBird
    {
        public string Code;
        public PerchKind Kind;
        public double X, Y, Z, Height;
        public float? FaceYaw;
        /// <summary>A display of the Bird House: the animation it is held in (null: an aviary's bird, which lives its life).</summary>
        public string Pose;
        [JsonIgnore] public long EntityId;
        /// <summary>Put in since its chunks were last loaded (a restart takes the birds away).</summary>
        [JsonIgnore] public bool Stocked;
    }

    /// <summary>A named spot of the site: where to stand, and which way to look (degrees, 180 south) for a picture.</summary>
    public sealed class SitePoint
    {
        public string Code, Name;
        public double X, Y, Z;
        public float Heading, Pitch;
        public bool Fly;
    }

    /// <summary>What a build placed.</summary>
    public sealed class ZooCounts
    {
        public int Plots, Trees, Snags, Plants, Blocks, Pens, Aviaries, Animals, Birds, Signs;
    }

    /// <summary>
    /// /rw zoo build: the test zoo (a habitat plot for every habitat of config/zoo.json, each with its ground, water, trees,
    /// plants, sample blocks, a fenced pen per animal species and a glass aviary), built flat at the caller's ground level.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>Which of the two sites this builder keeps: the zoo (animals outdoors) or the museum (the halls of displays,
        /// under one roof). Each has its own record in the save, and both can stand in a world at once.</summary>
        public readonly SiteKind Kind;
        bool Museum => Kind == SiteKind.Museum;
        string SaveKey => Museum ? "realworldassets-museum" : "realworldassets-zoo";
        /// <summary>The kind as in commands, the log's prefix and an entity's "rwzookind" ("zoo" when it has none).</summary>
        public string KindCode => Museum ? "museum" : "zoo";
        /// <summary>The builders of the world, one a kind.</summary>
        static readonly List<ZooBuilder> all = new();
        readonly ICoreServerAPI api;
        readonly ConcurrentDictionary<string, Block> blocks = new();   // a plan thread asks too
        readonly List<string> warnings = new();
        readonly HashSet<string> warned = new();
        readonly ZooCounts counts = new();
        ZooRecord record;
        Random rnd;
        bool busy;
        /// <summary>A build or a clearing of either site runs.</summary>
        static bool AnyBusy => all.Any(b => b.busy);
        /// <summary>The save holds a zoo record that could not be read: its animals are not taken for a removed zoo's.</summary>
        readonly bool recordUnread;

        public ZooBuilder(ICoreServerAPI api, SiteKind kind)
        {
            this.api = api; Kind = kind;
            try
            {
                var data = api.WorldManager.SaveGame.GetData(SaveKey);
                if (data != null) record = JsonConvert.DeserializeObject<ZooRecord>(Encoding.UTF8.GetString(data));
            }
            catch (Exception e) { recordUnread = true; api.Logger.Warning("Real World Asset Pack: the saved zoo record could not be read: {0}", e.Message); }
            if (record?.Unfinished != null) api.Logger.Warning("[{0}] {1}", KindCode, UnfinishedText());
            api.Event.OnEntityLoaded += KeepZooEntity;
            keeperListener = api.Event.RegisterGameTickListener(KeeperTick, 3000);
            InitWild();
        }

        public ZooRecord Record => record;

        /// <summary>Reads the world, and writes it: while a site is built or cleared, in the way ZooWrites.cs says.</summary>
        IBlockAccessor Read => writes?.Blocks ?? api.World.BlockAccessor;

        /// <summary>The same for many blocks at once; nothing is written before Commit. <paramref name="light"/> = false for blocks
        /// that leave the light as it is.</summary>
        IBulkBlockAccessor Bulk(bool light = true) => writes?.Bulk(light) ?? api.World.GetBlockAccessorBulkUpdate(true, light);

        void Warn(string w) { lock (warnings) if (warned.Add(w)) warnings.Add(w); }

        /// <summary>
        /// The one place Real World's blocks are translated: a Real World world gets the `realworld:` blocks the catalogue names; any
        /// other world gets the pack's own copies of them (`realworldassets:`, the same codes), whether Real World is installed or not.
        /// </summary>
        string Own(string code) => !ordinary || !code.StartsWith("realworld:", StringComparison.Ordinal) ? code : "realworldassets:" + code.Substring("realworld:".Length);

        /// <summary>Whether this is not a Real World world: the ground is vanilla's, with no half slabs (a plant, sign or animal bed on a slab would float).</summary>
        bool ordinary => !Land.Of(api).RealWorld;

        /// <summary>
        /// A tree's size class where it must fit under the sky: an ordinary world is 256 blocks high (Real World's is as high as it
        /// asks), and the old giants (Douglas-fir, sequoia, redwood) stand up to a hundred blocks, so on high ground they grow in
        /// the next smaller class. A Real World world is as before.
        /// </summary>
        string FitSize(string size, int groundY)
        {
            if (!ordinary) return size;
            int room = api.WorldManager.MapSizeY - 3 - groundY;
            if (size == "old" && room < 105) size = "mature";
            if (size == "mature" && room < 75) size = "young";
            if (size == "snag" && room < 70) size = "young";
            return size;
        }

        Block B(string code, string what = null)
        {
            if (string.IsNullOrEmpty(code)) return null;
            code = Own(code);
            if (blocks.TryGetValue(code, out var known)) return known;
            var loc = new AssetLocation(code);
            var b = api.World.GetBlock(loc);
            if (b == null || b.Id == 0)
            {
                // a code with a domain-less wildcard variant etc. is not tried; the catalogue names exact codes
                Warn($"unknown block {code}" + (what != null ? $" ({what})" : ""));
                b = null;
            }
            blocks[code] = b;
            return b;
        }

        /// <summary>The group a sample block belongs to in a dense yard: the tree species named in its code (a wood's products
        /// share a row), else the first word of its path.</summary>
        static string BlockKey(string code)
        {
            var path = new AssetLocation(code).Path;
            foreach (var tok in path.Split('-')) if (TreeRoster.All.ContainsKey(tok)) return tok;
            return path.Split('-')[0];
        }

        static readonly string[] WetWords = { "cattail", "reed", "rush", "sedge", "wapato", "lily", "tule", "horsetail", "marsh", "skunk", "bulrush", "pickle", "kelp", "seagrass", "eelgrass", "algae", "cordgrass", "pickleweed" };
        static bool WetPlant(string code) => WetWords.Any(k => code.Contains(k));

        // ------------------------------------------------------------------ build

        public string Start(IServerPlayer plr, string what, bool context)
        {
            if (AnyBusy) return Msg(plr, "busy");
            // all (or nothing named): the site; one habitat or yard code: that habitat's single plot (as before the site)
            if (what == "confirm") return Confirm(plr);
            if (string.IsNullOrEmpty(what) || what == "all" || what == "site" || what == "context") return PressBuild(plr);
            var cat = ZooCatalogue.Load(api, out string err);
            if (cat == null) return "Error: " + err;
            var picked = cat.Select(what);
            if (picked.Count == 0) return $"Error: no habitat \"{what}\". Habitats: " + string.Join(", ", cat.Habitats.Select(h => h.Code));
            if (record?.Kind == "site") return $"The {KindCode} stands here: /rw {KindCode} clear first (it clears in steps; wait for its message).";
            if (Volatile.Read(ref plansRunning) > 0) return "A plan is being drawn: try again in a moment.";
            Drop();
            warnings.Clear(); warned.Clear();
            counts.Plots = counts.Trees = counts.Snags = counts.Plants = counts.Blocks = counts.Pens = counts.Aviaries = counts.Animals = counts.Birds = counts.Signs = 0;
            rnd = new Random(20260711);

            // the plans: each plot's size follows from what it holds
            var plans = picked.Select(h => ZooPlan.Make(h, context, EntitySize, e => e.Contains("pinniped"),
                h.Blocks.Where(b => B(b, h.Code + " blocks") != null).Select(BlockKey).ToArray(), h.Plants.Select(pl => pl.nearWater || WetPlant(pl.block)).ToArray())).ToList();
            int gap = 2;
            // the natural plots in rows of five, the yards (small, separate) in a row of their own below
            var rel = new (int x, int z)[plans.Count];
            int gw = 0, curZ = gap;
            void LayoutBlock(List<int> idx, int cols)
            {
                if (idx.Count == 0) return;
                var colW = new int[cols]; var rowD = new List<int>();
                for (int k = 0; k < idx.Count; k++)
                {
                    int c = k % cols, r = k / cols;
                    colW[c] = Math.Max(colW[c], plans[idx[k]].W);
                    while (rowD.Count <= r) rowD.Add(0);
                    rowD[r] = Math.Max(rowD[r], plans[idx[k]].D);
                }
                for (int k = 0; k < idx.Count; k++)
                {
                    int c = k % cols, r = k / cols;
                    rel[idx[k]] = (gap * (c + 1) + colW.Take(c).Sum(), curZ + rowD.Take(r).Sum() + gap * r);
                }
                gw = Math.Max(gw, colW.Sum() + gap * (cols + 1));
                curZ += rowD.Sum() + gap * rowD.Count;
            }
            var natural = Enumerable.Range(0, plans.Count).Where(i => !plans[i].H.Yard).ToList();
            var yards = Enumerable.Range(0, plans.Count).Where(i => plans[i].H.Yard).ToList();
            LayoutBlock(natural, Math.Min(5, Math.Max(1, natural.Count)));
            LayoutBlock(yards, Math.Max(1, yards.Count));
            int gd = curZ;

            // the grid starts six blocks ahead of the caller and spreads away from them, centred on their line of sight
            var pos = plr.Entity.Pos.AsBlockPos;
            var look = BlockFacing.HorizontalFromYaw(plr.Entity.Pos.Yaw).Normali;
            int gx, gz;
            if (look.X > 0) { gx = pos.X + 6; gz = pos.Z - gd / 2; }
            else if (look.X < 0) { gx = pos.X - 6 - gw; gz = pos.Z - gd / 2; }
            else if (look.Z > 0) { gx = pos.X - gw / 2; gz = pos.Z + 6; }
            else { gx = pos.X - gw / 2; gz = pos.Z - 6 - gd; }

            string claimed = ClaimsIn(plr, gx - 2, gz - 2, gx + gw + 2, gz + gd + 2);
            if (claimed != null) return claimed;
            if (gx - 2 < 0 || gz - 2 < 0 || gx + gw + 2 >= api.WorldManager.MapSizeX || gz + gd + 2 >= api.WorldManager.MapSizeZ) return "Error: the plots would reach off the map here.";
            if (record != null) ClearPlots();   // the last build first (the checks before it: a refused build leaves it standing)
            int y0 = Math.Max(2, Read.GetTerrainMapheightAt(pos));
            int height = plans.Max(p => p.Height);
            record = new ZooRecord { X1 = gx, Z1 = gz, X2 = gx + gw - 1, Z2 = gz + gd - 1, Y0 = y0, Height = height };
            var origins = new List<(int x, int z)>();
            for (int i = 0; i < plans.Count; i++)
            {
                int ox = gx + rel[i].x, oz = gz + rel[i].z;
                origins.Add((ox, oz));
                var pl = plans[i];
                record.Plots.Add(new PlotRecord { Code = pl.H.Code, Name = pl.H.Name, X = ox, Z = oz, W = pl.W, D = pl.D, Y0 = y0, EntranceX = ox + pl.EntranceU, EntranceZ = oz - 2,
                    Height = pl.Height, Yard = pl.H.Yard, MainZ = oz + pl.MainStart - 2, PenZ = oz + (pl.Pens.Count > 0 ? pl.Pens.Min(q => q.V0) : pl.MainEnd) - 7, PenX = ox + (pl.Pens.Count > 0 ? pl.Pens[0].U0 + pl.Pens[0].W / 2 : pl.W / 2),
                    AviaryX = pl.Aviary == null ? 0 : ox + pl.Aviary.U0 + pl.Aviary.W / 2, AviaryZ = pl.Aviary == null ? 0 : oz + pl.Aviary.V0 });
            }

            // chunk columns first, then plot by plot (a plot a tick, so the server keeps running)
            int cs = GlobalConstants.ChunkSize;
            int cx0 = (int)Math.Floor((gx - 2) / (double)cs), cx1 = (int)Math.Floor((gx + gw + 2) / (double)cs);
            int cz0 = (int)Math.Floor((gz - 2) / (double)cs), cz1 = (int)Math.Floor((gz + gd + 2) / (double)cs);
            string skipped = null;
            int pending = 0;
            var toLoad = new List<(int, int)>();
            for (int cx = cx0; cx <= cx1; cx++) for (int cz = cz0; cz <= cz1; cz++) if (api.WorldManager.GetMapChunk(cx, cz) == null) { pending++; toLoad.Add((cx, cz)); }
            busy = true;
            void Go()
            {
                try { Tell(plr, $"Chunks loaded; building {plans.Count} plot(s) at {gx} {y0} {gz}, {gw} x {gd} blocks."); }
                catch { }
                StepPlot(plr, plans, origins, 0, y0, gx, gz, gw, gd, skipped, cat);
            }
            if (pending == 0) Go();
            else
            {
                int left = pending;
                Tell(plr, $"Loading {pending} chunk columns first.");
                foreach (var (cx, cz) in toLoad)
                    api.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions { OnLoaded = () => { if (System.Threading.Interlocked.Decrement(ref left) == 0) api.Event.EnqueueMainThreadTask(Go, "rwzoo-go"); } });
            }
            return $"Building the zoo: {plans.Count} habitat plot(s), {gw} x {gd} blocks starting {(look.X != 0 ? Math.Abs(gx - pos.X) : Math.Abs(gz - pos.Z))} blocks ahead.";
        }

        int chunkRetries;

        void StepPlot(IServerPlayer plr, List<ZooPlan> plans, List<(int x, int z)> origins, int i, int y0, int gx, int gz, int gw, int gd, string skipped, ZooCatalogue cat)
        {
            try
            {
                if (i == 0) PrepareGrid(gx, gz, gw, gd, y0, plans.Max(p => p.Height), cat);
                if (i < plans.Count)
                {
                    // the plot's chunks must be loaded right now (the server unloads far ones while the build goes on): load what is not, then retry
                    int cs2 = GlobalConstants.ChunkSize;
                    var missing = new List<(int, int)>();
                    for (int cx = origins[i].x / cs2; cx <= (origins[i].x + plans[i].W) / cs2; cx++)
                        for (int cz = origins[i].z / cs2; cz <= (origins[i].z + plans[i].D) / cs2; cz++)
                            if (Read.GetChunkAtBlockPos(new BlockPos(cx * cs2, y0, cz * cs2)) == null) missing.Add((cx, cz));
                    if (missing.Count > 0 && chunkRetries++ < 20)
                    {
                        int left2 = missing.Count;
                        foreach (var (cx, cz) in missing)
                            api.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions { OnLoaded = () => { if (System.Threading.Interlocked.Decrement(ref left2) == 0) api.Event.EnqueueMainThreadTask(() => StepPlot(plr, plans, origins, i, y0, gx, gz, gw, gd, skipped, cat), "rwzoo-retry"); } });
                        return;
                    }
                    chunkRetries = 0;
                    BuildPlot(plans[i], origins[i].x, origins[i].z, y0);
                    counts.Plots++;
                    api.Event.RegisterCallback(_ => StepPlot(plr, plans, origins, i + 1, y0, gx, gz, gw, gd, skipped, cat), 30);
                    return;
                }
                Save();
                busy = false;
                Tell(plr, Report(skipped));
            }
            catch (Exception e)
            {
                busy = false;
                api.Logger.Error("Real World Asset Pack: zoo build failed: {0}", e);
                Tell(plr, "Zoo build failed on plot " + (i < plans.Count ? plans[i].H.Code : "-") + ": " + e.Message + " (see the server log)");
                Save();
            }
        }

        string Report(string skipped)
        {
            var sb = new StringBuilder();
            sb.Append($"Zoo built: {counts.Plots} plots, {counts.Trees} trees, {counts.Snags} snags, {counts.Plants} plants, {counts.Blocks} blocks, {counts.Pens} pens, {counts.Aviaries} aviaries, {counts.Animals} animals + {counts.Birds} birds spawned, {counts.Signs} signs.");
            if (skipped != null) sb.Append(" Skipped: " + skipped + ".");
            if (warnings.Count > 0)
            {
                sb.Append($"\nWARNINGS ({warnings.Count}):");
                foreach (var w in warnings.Take(40)) sb.Append("\n  " + w);
                if (warnings.Count > 40) sb.Append($"\n  ... and {warnings.Count - 40} more (server log)");
                foreach (var w in warnings) api.Logger.Warning("[zoo] {0}", w);
            }
            api.Logger.Notification("[zoo] {0}", sb.ToString().Split('\n')[0]);
            return sb.ToString();
        }

        void Tell(IServerPlayer plr, string msg)
        {
            if (plr != null && plr.ConnectionState == EnumClientState.Playing) plr.SendMessage(GlobalConstants.GeneralChatGroup, msg, EnumChatType.CommandSuccess);
            api.Logger.Notification("[zoo] {0}", msg.Replace('\n', ' '));
        }

        void Save()
        {
            try { api.WorldManager.SaveGame.StoreData(SaveKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(record))); }
            catch (Exception e) { api.Logger.Warning("Real World Asset Pack: the zoo record could not be saved: {0}", e.Message); }
        }

        // ------------------------------------------------------------------ the ground

        /// <summary>The whole grid (plots and the walkways between them): gravel at the build level, air above it.</summary>
        void PrepareGrid(int gx, int gz, int gw, int gd, int y0, int height, ZooCatalogue cat)
        {
            var gravel = B("game:gravel-granite") ?? B("game:gravel-andesite") ?? B("game:soil-medium-none");
            var fill = B("game:rock-granite") ?? gravel;
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);
            for (int x = gx; x < gx + gw; x++) for (int z = gz; z < gz + gd; z++) Column(ba, x, z, y0, Math.Min(height, 60), gravel, gravel, fill);
            ba.Commit();
        }

        /// <summary>One column: top at y0, three of under, fill below that down to the terrain (or <paramref name="maxFill"/>
        /// deep), air above up to the height (as far as there is anything to clear: trees and terrain up to it).</summary>
        void Column(IBlockAccessor ba, int x, int z, int y0, int height, Block top, Block under, Block fill, int maxFill = 40)
        {
            var read = Read;
            var p = new BlockPos(x, 0, z);
            int terr = Math.Max(read.GetTerrainMapheightAt(p), read.GetRainMapHeightAt(x, z));
            int clearTop = Math.Min(y0 + height, Math.Max(terr, y0 + 12));   // plants and bushes are not in the height maps: always clear a little above the ground
            for (int y = y0 + 1; y <= clearTop; y++)
            {
                p.Y = y;
                if (read.GetBlock(p).Id != 0 || read.GetBlock(p, BlockLayersAccess.Fluid).Id != 0) { ba.SetBlock(0, p); ba.SetBlock(0, p, BlockLayersAccess.Fluid); }
            }
            for (int y = y0; y >= y0 - 3; y--)
            {
                p.Y = y;
                ba.SetBlock((y == y0 ? top : under).Id, p);
                if (read.GetBlock(p, BlockLayersAccess.Fluid).Id != 0) ba.SetBlock(0, p, BlockLayersAccess.Fluid);
            }
            int floor = Math.Max(y0 - maxFill, 1);
            for (int y = y0 - 4; y >= floor; y--)
            {
                p.Y = y;
                var b = read.GetBlock(p);
                if (b.Id != 0 && b.BlockMaterial != EnumBlockMaterial.Plant && b.BlockMaterial != EnumBlockMaterial.Wood && b.BlockMaterial != EnumBlockMaterial.Leaves) break;
                ba.SetBlock(fill.Id, p);
                if (read.GetBlock(p, BlockLayersAccess.Fluid).Id != 0) ba.SetBlock(0, p, BlockLayersAccess.Fluid);
            }
        }

        // ------------------------------------------------------------------ a plot

        void BuildPlot(ZooPlan plan, int ox, int oz, int y0)
        {
            var h = plan.H;
            var top = B(h.GroundTop, h.Code + " ground") ?? B("game:soil-medium-none") ?? B("game:gravel-granite");
            var under = B(h.GroundUnder, h.Code + " ground") ?? top;
            var fill = under;
            var patches = h.Patches.Select(pt => (b: B(pt.block, h.Code + " ground patch"), pt.share)).Where(pt => pt.b != null).ToList();
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);

            // the ground, with the patches as discs over it
            var cell = new Block[plan.W, plan.D];
            foreach (var (pb, share) in patches)
            {
                int discs = (int)Math.Round(plan.W * plan.D * share / 8.0);
                for (int k = 0; k < discs; k++)
                {
                    int cu = rnd.Next(plan.W), cv = rnd.Next(plan.D), r = 1 + rnd.Next(2);
                    for (int u = cu - r; u <= cu + r; u++) for (int v = cv - r; v <= cv + r; v++)
                        if (u >= 0 && v >= 0 && u < plan.W && v < plan.D && (u - cu) * (u - cu) + (v - cv) * (v - cv) <= r * r + 1) cell[u, v] = pb;
                }
            }
            for (int u = 0; u < plan.W; u++) for (int v = 0; v < plan.D; v++)
                Column(ba, ox + u, oz + v, y0, plan.Height, cell[u, v] ?? top, under, fill);
            ba.Commit();
            ba = api.World.GetBlockAccessorBulkUpdate(true, true);

            bool yard = h.Yard;
            // water
            string waterCode = h.WaterKind == "salt" ? "game:saltwater-still-7" : "game:water-still-7";
            if (plan.Water is { } wr)
            {
                var water = B(waterCode, h.Code + " water");
                if (water != null) FillWater(ba, ox, oz, y0, wr.u0, wr.v0, wr.u1, wr.v1, water);
            }

            // pens and the aviary
            var pensToStock = new List<PenSlot>();
            foreach (var pen in plan.Pens) { if (yard) break; BuildPen(ba, plan, pen, ox, oz, y0, waterCode); pensToStock.Add(pen); }
            if (plan.Aviary != null) BuildAviary(ba, plan, plan.Aviary, ox, oz, y0, waterCode);

            // the sample blocks
            var sampleBlocks = h.Blocks.Select(c => (c, b: B(c, h.Code + " blocks"))).Where(t => t.b != null).ToList();
            for (int i = 0; i < sampleBlocks.Count && i < plan.Blocks.Count; i++)
            {
                var (u, v) = plan.Blocks[i];
                ba.SetBlock(sampleBlocks[i].b.Id, new BlockPos(ox + u, y0 + 1, oz + v));
            }
            ba.Commit();

            // trees and snags
            var snagSpecies = new HashSet<string>();
            var speciesSizes = new Dictionary<string, (List<string>, int, int, string)>();
            var signJobs = new List<(int x, int z, string text, string facing, int pref)>();
            int seed = 100;
            foreach (var t in plan.Trees)
            {
                string why = null;
                string used = null;
                var gp = new BlockPos(ox + t.U, y0, oz + t.V);
                bool standIn = !TreeRoster.All.ContainsKey(t.Species);
                if (standIn && TreeRoster.Resolve(t.Species, t.Size == "sapling" ? "young" : t.Size, out used) == null) why = $"unknown tree species {t.Species}";
                else if (!standIn && t.Size == "sapling" && TreeRoster.Variant(t.Species, "sapling") == null)
                {
                    var sap = TreeRoster.WoodBlock(t.Species, "sapling-{wood}-free");
                    if (sap == null) why = $"{t.Species} has no sapling block";
                    else api.World.BlockAccessor.SetBlock(sap.Id, gp.UpCopy());
                }
                else if (standIn && t.Size == "sapling") { why = TreeRoster.GrowAt(t.Species, "young", gp, seed++, out _); }
                else why = TreeRoster.GrowAt(t.Species, FitSize(t.Size, gp.Y), gp, seed++, out _);
                if (why != null) { Warn($"{h.Code}: tree {t.Species} {t.Size}: {why}"); continue; }
                if (t.Snag) counts.Snags++; else counts.Trees++;
                if (t.Snag) snagSpecies.Add(t.Species);
                if (!speciesSizes.TryGetValue(t.Species + (t.Snag ? "/snag" : ""), out var rec)) speciesSizes[t.Species + (t.Snag ? "/snag" : "")] = rec = (new List<string>(), ox + t.U, oz + t.V - t.R - 2, standIn ? used : null);
                rec.Item1.Add(t.Snag ? "snag" : t.Size);
            }
            foreach (var kv in speciesSizes)
            {
                string sp = kv.Key.Split('/')[0];
                string nm = Lang.GetIfExists("treegen-species-" + sp) ?? Lang.GetIfExists("realworldassets:treegen-species-" + sp) ?? Pretty(sp);
                signJobs.Add((kv.Value.Item2, kv.Value.Item3, Wrap(nm, string.Join(", ", kv.Value.Item1), kv.Value.Item4 != null ? "stand-in: " + kv.Value.Item4 : ""), "north", 1));
            }

            // plants: a bed of up to three of each species, side by side, a sign at its start
            var lcg = new LCGRandom(api.World.Seed + 7);
            var soil = B("game:soil-medium-normal");
            foreach (var slot in plan.PlantSlots)
            {
                var (code, count, onBlock, nearWater) = h.Plants[slot.Index];
                var pb = B(code, h.Code + " plants");
                if (pb == null) continue;
                var onB = onBlock != null ? B(onBlock, h.Code + " plants onBlock") : null;
                int placed = 0; BlockPos first = null;
                foreach (var (u, v) in slot.Cells)
                {
                    var wp = new BlockPos(ox + u, y0 + 1, oz + v);
                    Read.SetBlock(0, wp);
                    if (onB != null) Read.SetBlock(onB.Id, wp.DownCopy());
                    bool put;
                    try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
                    if (!put && soil != null && onB == null)
                    {
                        var old = Read.GetBlock(wp.DownCopy());
                        Read.SetBlock(soil.Id, wp.DownCopy());
                        try { put = pb.TryPlaceBlockForWorldGen(Read, wp, BlockFacing.UP, lcg); } catch { put = false; }
                        if (!put) Read.SetBlock(old.Id, wp.DownCopy()); else Warn($"{h.Code}: plant {code}: the ground refused it; placed on a soil patch");
                    }
                    if (!put)
                    {
                        // its own placement check refused: set by hand so it can be looked at, and say so
                        Read.SetBlock(pb.Id, wp);
                        Warn($"{h.Code}: plant {code}: its own placement check refused the spot; set by hand (it may float or not render right)");
                    }
                    placed++; first ??= wp;
                }
                if (first == null) continue;
                string nm; try { nm = pb.GetPlacedBlockName(api.World, first); } catch { nm = pb.Code.Path; }
                signJobs.Add((ox + slot.SignU, oz + slot.SignV, Wrap(nm), "north", -1));
                counts.Plants += placed;
            }

            // signs
            signJobs.Add((ox + plan.EntranceU, oz + 1, Wrap(h.Name), "north", -1));
            var sampleNames = new List<string>();
            for (int i = 0; i < sampleBlocks.Count && i < plan.Blocks.Count; i++)
            {
                var (u, v) = plan.Blocks[i];
                if (plan.RowSigns.Count > 0) { counts.Blocks++; continue; }   // a dense yard: signs at the row ends
                string nm; try { nm = sampleBlocks[i].b.GetPlacedBlockName(api.World, new BlockPos(ox + u, y0 + 1, oz + v)); } catch { nm = sampleBlocks[i].b.Code.Path; }
                signJobs.Add((ox + u + 1, oz + v, Wrap(nm), "north", -1));   // beside the sample, so it hides nothing from the path
                counts.Blocks++;
            }
            foreach (var rs in plan.RowSigns)
            {
                string key = rs.key; string nm = Lang.GetIfExists("treegen-species-" + key) ?? Lang.GetIfExists("realworldassets:treegen-species-" + key) ?? Pretty(key);
                var rb = sampleBlocks.Count > rs.first ? sampleBlocks[rs.first].b : null;
                signJobs.Add((ox + rs.u, oz + rs.v, Wrap(nm), "north", -3));
            }
            if (!yard) foreach (var pen in plan.Pens.Concat(plan.Aviary != null ? new[] { plan.Aviary } : Array.Empty<PenSlot>()))
                signJobs.Add((ox + pen.U0 + pen.W / 2 - 2, oz + pen.V0 - 1, Wrap(PenLabel(pen)), "north", -2));
            foreach (var s in signJobs) PlaceSign(s.x, y0, s.z, s.text, s.facing, s.pref);

            // the animals and birds
            if (!yard) foreach (var pen in plan.Pens) StockPen(plan, pen, ox, oz, y0);
            if (!yard && plan.Aviary != null) StockAviary(plan, plan.Aviary, ox, oz, y0);
        }

        static bool IsShoreOk(ZooPlan plan, (int u, int v) c) => c.u >= 1 && c.v >= 1 && c.u < plan.W - 1 && c.v < plan.D - 1 && !plan.Reserved[c.u, c.v];

        void FillWater(IBlockAccessor ba, int ox, int oz, int y0, int u0, int v0, int u1, int v1, Block water)
        {
            var sand = B("game:sand-granite") ?? B("game:gravel-granite");
            for (int u = u0; u <= u1; u++) for (int v = v0; v <= v1; v++)
            {
                var p = new BlockPos(ox + u, y0, oz + v);
                ba.SetBlock(0, p);
                ba.SetBlock(water.Id, p);
                p.Y = y0 - 1; ba.SetBlock(0, p); ba.SetBlock(water.Id, p);
                p.Y = y0 - 2; if (sand != null) ba.SetBlock(sand.Id, p);
            }
        }

        static string Pretty(string s) => char.ToUpperInvariant(s[0]) + s.Substring(1).Replace('-', ' ').Replace('_', ' ');

        /// <summary>Text for a sign: the lines wrapped at about 14 characters (a vanilla sign shows four lines).</summary>
        static string Wrap(params string[] parts)
        {
            var lines = new List<string>();
            foreach (var part in parts)
            {
                var cur = new StringBuilder();
                foreach (var word in part.Split(' ', StringSplitOptions.RemoveEmptyEntries))
                {
                    if (cur.Length > 0 && cur.Length + 1 + word.Length > 14) { lines.Add(cur.ToString()); cur.Clear(); }
                    if (cur.Length > 0) cur.Append(' ');
                    cur.Append(word);
                }
                if (cur.Length > 0) lines.Add(cur.ToString());
            }
            return string.Join("\n", lines.Take(4));
        }

        /// <summary>A ground sign at x, z at the build level (looked for nearby if the cell is taken); pref &gt;= 0: a tree sign,
        /// stepped out until it clears the trunk. readerSide: where the reader stands (north, east, south, west); the text faces
        /// them.</summary>
        /// <remarks>A ground sign's look comes from its block entity's MeshAngleRad, not from the block variant (a sign set by
        /// code keeps angle 0, which shows its text to the south). Both are set as a player's placement sets them: the variant
        /// is the side away from the reader, the angle atan2(dx, dz) toward the reader (vanilla BlockSign.TryPlaceBlock).</remarks>
        void PlaceSign(int x, int y0, int z, string text, string readerSide, int pref)
        {
            var (variant, angle) = readerSide switch
            {
                "south" => ("north", 0f),
                "east" => ("west", GameMath.PIHALF),
                "west" => ("east", -GameMath.PIHALF),
                _ => ("south", GameMath.PI),
            };
            var sign = B("game:sign-ground-" + variant);
            if (sign == null) return;
            var read = Read;
            for (int dz = 0; dz >= -12; dz--)
                foreach (int dx in new[] { 0, -1, 1, -2, 2, -3, 3, -4, 4 })
                {
                    var p = new BlockPos(x + dx, y0 + 1, z + dz);
                    if (read.GetBlock(p).Id != 0 || read.GetBlock(p.DownCopy()).Id == 0 || read.GetBlock(p.DownCopy()).BlockMaterial is EnumBlockMaterial.Wood or EnumBlockMaterial.Leaves) continue;
                    if (read.GetBlock(p.DownCopy(), BlockLayersAccess.Fluid).Id != 0) continue;
                    read.SetBlock(sign.Id, p);
                    if (read.GetBlockEntity(p) is BlockEntitySign be) { be.MeshAngleRad = angle; SetSignText(be, text); }
                    counts.Signs++;
                    return;
                }
            Warn($"no room for the sign \"{text.Replace('\n', ' ')}\" near {x} {z}");
        }

        /// <summary>Text and font size of a sign block entity (the font size through its tree attributes: the vanilla renderer
        /// reads "fontSize" from them; 0 keeps the block's own, 20).</summary>
        void SetSignText(BlockEntitySign be, string text, float fontSize = 0)
        {
            be.SetText(text);
            if (fontSize > 0)
            {
                var tree = new TreeAttribute();
                be.ToTreeAttributes(tree);
                tree.SetFloat("fontSize", fontSize);
                be.FromTreeAttributes(tree, api.World);
            }
            be.MarkDirty(true);
        }

        /// <summary>/rw zoo probe: a test stand south of the caller for the design's open questions. A front sign, three plaque
        /// panels (wall signs on a plank board) at font sizes 12, 14 and 16, and a 3-high column of game:meta-collider beside a
        /// cobble column (is the collider invisible?). All face north, toward the caller.</summary>
        public string Probe(IServerPlayer plr)
        {
            var pos = plr.Entity.Pos.AsBlockPos;
            int x = pos.X, z = pos.Z + 4, y = Math.Max(2, Read.GetTerrainMapheightAt(pos));
            var ba = Read;
            var ground = B("game:gravel-granite"); var board = B("realworldassets:planks-douglasfir-ud") ?? B("game:planks-oak-ud");
            var cobble = B("game:cobblestone-granite"); var meta = B("game:meta-collider");
            var wall = B("game:sign-wall-south");
            if (ground == null || board == null || cobble == null || wall == null) return "Error: a block the probe needs is unknown (game:gravel-granite, a plank block, game:cobblestone-granite, game:sign-wall-south).";
            for (int dx = -6; dx <= 6; dx++) for (int dz = -5; dz <= 2; dz++)
            {
                ba.SetBlock(ground.Id, new BlockPos(x + dx, y, z + dz));
                for (int dy = 1; dy <= 4; dy++) ba.SetBlock(0, new BlockPos(x + dx, y + dy, z + dz));
            }
            PlaceSign(x - 1, y, z, "Steller sea\nlion\nEumetopias\njubatus", "north", -1);
            string[] panels = { "RANGE\nAlaska to central\nCalifornia coast\nHABITAT\nRocky shores, sea\ncaves, offshore rocks",
                                "SIZE\nBulls 3 m, 1 t;\ncows half that.\nDIET\nFish, squid,\noctopus",
                                "DID YOU KNOW?\nBulls roar, not\nbark like the\nCalifornia kind.\nIN GAME: hide,\nfat, meat" };
            float[] sizes = { 12, 14, 16 };
            for (int i = 0; i < 3; i++)
            {
                int bx = x + 1 + i;
                ba.SetBlock(board.Id, new BlockPos(bx, y + 1, z + 1));
                ba.SetBlock(board.Id, new BlockPos(bx, y + 2, z + 1));
                var sp = new BlockPos(bx, y + 2, z);
                ba.SetBlock(wall.Id, sp);
                if (ba.GetBlockEntity(sp) is BlockEntitySign be) SetSignText(be, panels[i], sizes[i]);
            }
            for (int dy = 1; dy <= 3; dy++)
            {
                ba.SetBlock(cobble.Id, new BlockPos(x - 4, y + dy, z));
                if (meta != null) ba.SetBlock(meta.Id, new BlockPos(x - 3, y + dy, z));
            }
            return $"Probe stand at {x} {y} {z}: front sign at x-1, plaque panels (font 12, 14, 16) at x+1..x+3, cobble column x-4, meta-collider column x-3" + (meta == null ? " (game:meta-collider unknown!)" : "") + ".";
        }

        string PenLabel(PenSlot pen)
        {
            if (pen.Aviary) return "Aviary";
            string first = pen.Entities[0].entity;
            string n = EntityName(first);
            int paren = n.IndexOf(" (", StringComparison.Ordinal);
            if (paren > 0) n = n.Substring(0, paren);
            return n + (pen.Vanilla ? " (vanilla)" : "");
        }

        string EntityName(string code)
        {
            var loc = new AssetLocation(code);
            string n = Lang.GetIfExists(loc.Domain + ":item-creature-" + loc.Path) ?? Lang.GetIfExists(loc.Domain + ":entity-" + loc.Path) ?? Pretty(loc.Path);
            return n.Length == 0 ? n : char.ToUpperInvariant(n[0]) + n.Substring(1);
        }

        (double foot, double height) EntitySize(string code)
        {
            var t = api.World.GetEntityType(new AssetLocation(code));
            if (t == null) return (0.6, 0.6);
            return (Math.Max(t.CollisionBoxSize.X, 0.1), t.CollisionBoxSize.Y);
        }

        // ------------------------------------------------------------------ pens

        /// <summary>The fence type string of a fence block by which of its four sides have a fence or gate (n = -z, e = +x, s = +z, w = -x).</summary>
        static string FenceType(HashSet<(int, int)> cells, int x, int z)
        {
            var sb = new StringBuilder();
            if (cells.Contains((x, z - 1))) sb.Append('n');
            if (cells.Contains((x + 1, z))) sb.Append('e');
            if (cells.Contains((x, z + 1))) sb.Append('s');
            if (cells.Contains((x - 1, z))) sb.Append('w');
            return sb.Length == 0 ? "empty" : sb.ToString();
        }

        void BuildPen(IBlockAccessor ba, ZooPlan plan, PenSlot pen, int ox, int oz, int y0, string waterCode)
        {
            counts.Pens++;
            var cells = new HashSet<(int, int)>();
            int x0 = ox + pen.U0, z0 = oz + pen.V0;
            for (int i = 0; i < pen.W; i++) { cells.Add((x0 + i, z0)); cells.Add((x0 + i, z0 + pen.D - 1)); }
            for (int j = 0; j < pen.D; j++) { cells.Add((x0, z0 + j)); cells.Add((x0 + pen.W - 1, z0 + j)); }
            int gateX = x0 + pen.W / 2, gateZ = z0;
            foreach (var (x, z) in cells)
            {
                bool gate = x == gateX && z == gateZ;
                for (int lvl = 1; lvl <= pen.FenceH; lvl++)
                {
                    var p = new BlockPos(x, y0 + lvl, z);
                    if (gate)
                    {
                        if (lvl == 1) { var g = B("game:woodenfencegate-oak-n-closed-left-free"); if (g != null) ba.SetBlock(g.Id, p); }
                        continue;
                    }
                    var f = B("game:woodenfence-oak-" + FenceType(cells, x, z) + "-free");
                    if (f != null) ba.SetBlock(f.Id, p);
                }
            }
            if (pen.Water)
            {
                var water = B("game:saltwater-still-7") ?? B("game:water-still-7");
                if (water != null)
                {
                    int px1 = x0 + pen.W - 2, pz1 = z0 + pen.D - 2;
                    FillWater(ba, 0, 0, y0, px1 - 4, pz1 - 4, px1, pz1, water);
                }
            }
        }

        void BuildAviary(IBlockAccessor ba, ZooPlan plan, PenSlot av, int ox, int oz, int y0, string waterCode)
        {
            counts.Aviaries++;
            var glass = B("game:glass-plain");
            if (glass == null) return;
            int x0 = ox + av.U0, z0 = oz + av.V0, wallH = 5;
            for (int i = 0; i < av.W; i++) for (int j = 0; j < av.D; j++)
            {
                bool edge = i == 0 || j == 0 || i == av.W - 1 || j == av.D - 1;
                bool door = j == 0 && i == av.W / 2;
                for (int lvl = 1; lvl <= wallH; lvl++)
                    if (edge && !(door && lvl <= 2)) ba.SetBlock(glass.Id, new BlockPos(x0 + i, y0 + lvl, z0 + j));
                ba.SetBlock(glass.Id, new BlockPos(x0 + i, y0 + wallH + 1, z0 + j));   // the roof
            }
            if (av.Water)
            {
                var water = B(plan.H.WaterKind == "salt" ? "game:saltwater-still-7" : "game:water-still-7");
                if (water != null) FillWater(ba, 0, 0, y0, x0 + 1, z0 + 3, x0 + 3, z0 + 5, water);   // the pool: three by three, west side, behind the door lane
            }
            // perches: log posts of different height, spaced out along the middle of the aviary
            // thin perches: bare fence posts, 2-4 blocks high (a bird sits on the top), against the back and east walls
            var log = B("game:log-placed-oak-ud");
            var fence = B("game:woodenfence-oak-empty-free");
            if (log == null) return;
            foreach (var (px, pz, ph) in AviaryPosts(av, ox, oz))
            {
                for (int lvl = 1; lvl <= ph; lvl++) ba.SetBlock((fence ?? log).Id, new BlockPos(px, y0 + lvl, pz));
            }
        }

        /// <summary>The perch posts: along the back (south) and east of the aviary, clear of the door lane and the pool.</summary>
        static List<(int x, int z, int h)> AviaryPosts(PenSlot av, int ox, int oz)
        {
            int x0 = ox + av.U0, z0 = oz + av.V0, n = av.Inner;
            var spots = new (int u, int v, int h)[] { (n - 1, n - 1, 3), (n - 4, n - 1, 4), (n - 1, n - 4, 2), (n - 4, n - 4, 3), (n - 7, n - 1, 3) };   // a block in from the glass (a fence post beside a wall grows rails to it), three apart so each reads as one piling
            var list = new List<(int, int, int)>();
            foreach (var (u, v, h) in spots)
            {
                if (u < 1 || v < 1 || u > n || v > n || (u <= 3 && v >= 3 && v <= 5) || (Math.Abs(u - (n + 2) / 2) <= 1 && v <= 3)) continue;   // the pool, and the door lane (the inside camera stands there)
                if (list.Any(q => q.Item1 == x0 + u && q.Item2 == z0 + v)) continue;
                list.Add((x0 + u, z0 + v, h));
            }
            return list;
        }

        // ------------------------------------------------------------------ entities

        Entity SpawnEntity(string code, double x, double y, double z)
        {
            var type = api.World.GetEntityType(new AssetLocation(code));
            if (type == null) { Warn($"unknown entity {code}"); return null; }
            var e = api.World.ClassRegistry.CreateEntity(type);
            if (e == null) { Warn($"entity {code} could not be created"); return null; }
            e.Pos.SetPos(x, y, z);
            e.Pos.Yaw = (float)(rnd.NextDouble() * Math.PI * 2);
            e.WatchedAttributes.SetBool("rwzoo", true);
            e.WatchedAttributes.SetString("rwzookind", KindCode);
            api.World.SpawnEntity(e);
            // a zoo animal stays: no despawn behaviour (hostile-mob style despawning near players, or at night)
            try
            {
                var bs = e.SidedProperties?.Behaviors;
                if (bs != null) foreach (var b in bs.Where(b => b is ITimedDespawn).ToList()) e.RemoveBehavior(b);
            }
            catch { }
            Calm(e);   // the zoo's animals act as if nobody were there (ZooWild)
            return e;
        }

        void StockPen(ZooPlan plan, PenSlot pen, int ox, int oz, int y0)
        {
            int x0 = ox + pen.U0 + 1, z0 = oz + pen.V0 + 1;
            foreach (var (entity, count) in pen.Entities)
                for (int i = 0; i < count; i++)
                {
                    // the dry part of the pen: the water of a pinniped's pen is its far corner
                    double x, z;
                    int tries = 0;
                    do { x = x0 + 0.5 + rnd.NextDouble() * (pen.Inner - 1); z = z0 + 0.5 + rnd.NextDouble() * (pen.Inner - 1); }
                    while (pen.Water && x > x0 + pen.Inner - 5 && z > z0 + pen.Inner - 5 && ++tries < 20);
                    if (SpawnEntity(entity, x, y0 + 1.05, z) != null) counts.Animals++;
                }
        }

        void StockAviary(ZooPlan plan, PenSlot av, int ox, int oz, int y0)
        {
            if (BirdsMod.Population == null || BirdsMod.Species == null) { Warn($"{plan.H.Code}: the bird system is off (the standalone Birds mod is installed?); no birds spawned"); return; }
            int x0 = ox + av.U0 + 1, z0 = oz + av.V0 + 1, x1 = ox + av.U0 + av.W - 2, z1 = oz + av.V0 + av.D - 2;
            var cage = new[] { x0 + 0.25, z0 + 0.25, x1 + 0.75, z1 + 0.75 };
            var posts = AviaryPosts(av, ox, oz);
            if (posts.Count == 0 || Read.GetBlock(new BlockPos(posts[0].x, y0 + 1, posts[0].z)).Id == 0) Warn($"{plan.H.Code}: the aviary's perch posts are missing (post 1 at {posts.FirstOrDefault().x},{y0 + 1},{posts.FirstOrDefault().z}: {(posts.Count == 0 ? "none planned" : Read.GetBlock(new BlockPos(posts[0].x, y0 + 1, posts[0].z)).Code?.ToString())}; inner {av.Inner}; glass corner {Read.GetBlock(new BlockPos(ox + av.U0, y0 + 2, oz + av.V0 + av.D - 1)).Code}; floor {Read.GetBlock(new BlockPos(ox + av.U0 + 2, y0, oz + av.V0 + 2)).Code}; chunk loaded {Read.GetChunkAtBlockPos(new BlockPos(ox + av.U0, y0, oz + av.V0)) != null}; aviary u{av.U0} v{av.V0} {av.W}x{av.D} in plot {plan.W}x{plan.D} at {ox},{oz})");
            int k = 0;
            foreach (var (entity, count) in av.Entities)
            {
                var loc = new AssetLocation(entity);
                if (api.World.GetEntityType(loc) == null) { Warn($"unknown entity {entity}"); continue; }
                var sp = BirdsMod.Species.ForEntityCode(loc);
                if (sp == null) { Warn($"{entity} is not one of the bird species"); continue; }
                var kinds = sp.Perch.Kinds.Select(Terrain.ParseKind).ToList();
                for (int i = 0; i < count; i++, k++)
                {
                    Perch perch;
                    var post = posts[k % posts.Count];
                    bool groundOnly = kinds.All(x => x == PerchKind.Ground || x == PerchKind.Shallows || x == PerchKind.Rock);
                    if (sp.Ground.Swims && av.Water)
                        perch = new Perch { Kind = PerchKind.Water, Pos = new Vec3d(x0 + 0.5 + rnd.NextDouble() * 2, y0 + 0.88, z0 + 2.5 + rnd.NextDouble() * 2), FaceYaw = float.NaN };
                    else if (groundOnly)
                        perch = new Perch { Kind = PerchKind.Ground, Pos = new Vec3d(x0 + 1.5 + rnd.NextDouble() * (av.Inner - 3), y0 + 1, z0 + 1.5 + rnd.NextDouble() * (av.Inner - 4)), FaceYaw = float.NaN };
                    else if (kinds.Contains(PerchKind.Trunk) && !kinds.Contains(PerchKind.Branch) && !kinds.Contains(PerchKind.Canopy) && !kinds.Contains(PerchKind.Shrub) && !kinds.Contains(PerchKind.Snag))
                        perch = new Perch { Kind = PerchKind.Trunk, Pos = new Vec3d(post.x + 0.5, y0 + 1 + Math.Max(2, post.h - 1), post.z - 0.15), FaceYaw = 0 };
                    else
                        perch = new Perch { Kind = PerchKind.Snag, Pos = new Vec3d(post.x + 0.3 + rnd.NextDouble() * 0.4, y0 + 1 + post.h, post.z + 0.3 + rnd.NextDouble() * 0.4), FaceYaw = float.NaN };
                    perch.Height = perch.Pos.Y - y0;
                    var bird = SpawnCaptive(loc, perch, cage);
                    Recorded(cage, y0, entity, perch, bird);
                    if (bird != null) counts.Birds++; else Warn($"{entity} could not be spawned");
                }
            }
        }

        // ------------------------------------------------------------------ clear

        /// <summary>Removes the last build: everything above the build level in its area, and the entities it spawned.</summary>
        public string Clear(IServerPlayer plr)
        {
            if (AnyBusy) return Msg(plr, "busy");
            int killed = KillZooAnimals(null);
            if (record == null) return killed > 0 ? $"No {KindCode} recorded; removed {killed} animals." : $"No {KindCode} built.";
            if (record.Kind == "site") return ClearSiteStaged(plr, killed);
            return ClearPlots() + $" {killed} animals and birds removed.";
        }

        /// <summary>Removes a build of single plots, at once.</summary>
        string ClearPlots()
        {
            KillZooAnimals(null);
            var r = record;
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);
            var read = Read;
            var p = new BlockPos(0);
            int cleared = 0, skippedCols = 0;
            for (int x = r.X1; x <= r.X2; x++)
                for (int z = r.Z1; z <= r.Z2; z++)
                {
                    if (read.GetChunkAtBlockPos(new BlockPos(x, r.Y0, z)) == null) { skippedCols++; continue; }
                    for (int y = r.Y0 + 1; y <= r.Y0 + r.Height; y++)
                    {
                        p.Set(x, y, z);
                        if (read.GetBlock(p).Id == 0 && read.GetBlock(p, BlockLayersAccess.Fluid).Id == 0) continue;
                        ba.SetBlock(0, p); ba.SetBlock(0, p, BlockLayersAccess.Fluid); cleared++;
                    }
                }
            ba.Commit();
            record = null;
            try { api.WorldManager.SaveGame.StoreData(SaveKey, Array.Empty<byte>()); } catch { }
            return $"Zoo cleared: {cleared} blocks removed above the build level" + (skippedCols > 0 ? $"; {skippedCols} columns were not loaded and stay" : "") + ".";
        }

        public string List() => (record?.Unfinished != null && !busy ? UnfinishedText() + "\n" : "") + ListBuilt();

        string UnfinishedText() => record.Unfinished == "clearing"
            ? $"The {KindCode}'s clearing was cut short: /rw {KindCode} clear finishes it."
            : $"The {KindCode}'s build was cut short, so parts of it are missing: /rw {KindCode} clear removes it, or build it again.";

        string ListBuilt()
        {
            if (record != null && record.Kind == "site") return ListSite();
            if (record == null || record.Plots.Count == 0) return $"No {KindCode} built.";
            var sb = new StringBuilder($"Zoo at y {record.Y0}: {record.Plots.Count} plots");
            foreach (var p in record.Plots) sb.Append($"\n  {p.Code,-14} {p.Name}: x {p.X}..{p.X + p.W - 1}, z {p.Z}..{p.Z + p.D - 1} (entrance {p.EntranceX} {p.Y0 + 1} {p.EntranceZ})");
            return sb.ToString();
        }

        public string Teleport(IServerPlayer plr, string code, string where = null)
        {
            if (record != null && record.Kind == "site") return TeleportSite(plr, code, where);
            var p = record?.Plots.FirstOrDefault(q => q.Code == (code ?? "").ToLowerInvariant());
            if (p == null) return "Error: no such plot; /rw zoo list";
            // facing south (+z), into the plot from its northern entrance
            double x = p.EntranceX + 0.5, y = p.Y0 + 1, z = p.EntranceZ + 0.5; bool fly = false;
            switch ((where ?? "entrance").ToLowerInvariant())
            {
                case "entrance": break;
                case "plants": case "trees": x = p.X + p.W / 2 + 0.5; z = p.MainZ; y = p.Y0 + (p.Yard ? 6 : 12); break;
                case "pens": x = p.PenX + 0.5; z = p.PenZ; y = p.Y0 + 9; break;
                case "aviary": if (p.AviaryX == 0) return "Error: this plot has no aviary."; x = p.AviaryX + 0.5; z = p.AviaryZ - 8; y = p.Y0 + 8; break;
                case "inside": if (p.AviaryX == 0) return "Error: this plot has no aviary."; x = p.AviaryX + 0.5; z = p.AviaryZ + 1.5; y = p.Y0 + 1; break;
                case "overview": x = (record.X1 + record.X2) / 2 + 0.5; z = (record.Z1 + record.Z2) / 2 + 0.5; y = p.Y0 + record.Height + 70; fly = true; break;   // over the middle of the whole zoo; look straight down
                case "top": x = p.X + p.W / 2 + 0.5; z = p.Z + p.D + 1.5; y = p.Y0 + p.Height + 8; fly = true; break;   // above the tallest tree, at the plot's south edge; look north and steeply down (-70)
                default: return "Error: where is entrance, plants, trees, pens, aviary, inside, top or overview.";
            }
            if (fly)
            {
                // a viewpoint in the air: the player flies (no block under it to be in the picture)
                try { plr.WorldData.FreeMove = true; plr.BroadcastPlayerData(); } catch { }
            }
            plr.Entity.TeleportTo(new EntityPos(x, y, z, 0, 0, 0));
            return $"At {where ?? "the entrance"} of {p.Name}.";
        }
    }
}
