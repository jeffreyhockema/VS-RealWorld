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
    /// <summary>A test plot of one habitat, as releases that could build them saved it (read so such a record still loads; its
    /// area can be cleared).</summary>
    public sealed class PlotRecord
    {
        public string Code, Name;
        public int X, Z, W, D, Y0;
        public int EntranceX, EntranceZ;
        public int MainZ, PenZ, PenX, AviaryX, AviaryZ, Height;
        public bool Yard;   // where to stand for the trees and plants, the pens, the aviary (0: none)
    }

    /// <summary>The last build: the area it rewrote and what is kept of it.</summary>
    public sealed class ZooRecord
    {
        public int X1, Z1, X2, Z2, Y0, Height;
        public List<PlotRecord> Plots = new();
        /// <summary>"site" (the zoo or the museum: docs/zoo/DESIGN.md), or "plots" (the single-habitat test plots of older releases).</summary>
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
        public int Trees, Snags, Plants, Blocks, Pens, Aviaries, Animals, Birds, Signs;
    }

    /// <summary>
    /// /rw zoo build and /rw museum build: the site of config/zoo.json (the zoo's enclosures, aviaries, planting and signs, or
    /// the museum's halls of displays), planned on a thread of its own (ZooRun) and built in steps (ZooSiteBuild).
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
            catch (Exception e) { recordUnread = true; api.Logger.Warning("Real World: Flora & Fauna: the saved zoo record could not be read: {0}", e.Message); }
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
        string Own(string code) => code.StartsWith("game:", StringComparison.Ordinal) ? Present(code)
            : !ordinary || !code.StartsWith("realworld:", StringComparison.Ordinal) ? code : "realworldassets:" + code.Substring("realworld:".Length);

        /// <summary>Vanilla's plants that Wildcraft: Fruits and Nuts turns off, and its own of the same species in their place.</summary>
        static readonly Dictionary<string, string> WildcraftPlants = new(StringComparer.Ordinal)
        {
            ["game:fruitingbush-wild-strawberry-free"] = "wildcraftfruit:groundberryplant-strawberry-ripe",
            ["game:fruitingbush-wild-cranberry-free"] = "wildcraftfruit:groundberryplant-cranberry-ripe",
            ["game:fruitingbush-wild-blackcurrant-free"] = "wildcraftfruit:berrybush-blackcurrant-ripe",
            ["game:fruitingbush-wild-redcurrant-free"] = "wildcraftfruit:berrybush-redcurrant-ripe",
            ["game:fruitingbush-wild-whitecurrant-free"] = "wildcraftfruit:berrybush-whitecurrant-ripe",
            ["game:saguarocactus-segment"] = "wildcraftfruit:cactus-topsaguaro-ripe",
        };

        /// <summary>The code itself, or Wildcraft's plant for it where the block is gone and that one is there.</summary>
        string Present(string code) => WildcraftPlants.TryGetValue(code, out var other) && api.World.GetBlock(new AssetLocation(code)) == null
            && api.World.GetBlock(new AssetLocation(other)) != null ? other : code;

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

        // ------------------------------------------------------------------ build

        /// <summary>/rw zoo build (what the menu's button sends): the question, or, given again or with "confirm", the start.</summary>
        public string Start(IServerPlayer plr, string what)
        {
            if (AnyBusy) return Msg(plr, "busy");
            if (what == "confirm") return Confirm(plr);
            if (string.IsNullOrEmpty(what)) return PressBuild(plr);
            return $"Error: \"{what}\" is not known: give /rw {KindCode} build, then /rw {KindCode} build confirm.";
        }

        void Save()
        {
            try { api.WorldManager.SaveGame.StoreData(SaveKey, Encoding.UTF8.GetBytes(JsonConvert.SerializeObject(record))); }
            catch (Exception e) { api.Logger.Warning("Real World: Flora & Fauna: the zoo record could not be saved: {0}", e.Message); }
        }

        static string Pretty(string s) => char.ToUpperInvariant(s[0]) + s.Substring(1).Replace('-', ' ').Replace('_', ' ');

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

        // ------------------------------------------------------------------ fences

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

        /// <summary>Removes the test plots of an older release, at once.</summary>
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
            if (record == null) return $"No {KindCode} built.";
            return record.Kind == "site" ? ListSite() : PlotsText();
        }

        string PlotsText() => $"Test plots of an older release stand here: /rw {KindCode} clear removes them.";

        public string Teleport(IServerPlayer plr, string code, string where = null)
        {
            if (record == null) return $"No {KindCode} built.";
            return record.Kind == "site" ? TeleportSite(plr, code, where) : PlotsText();
        }
    }
}
