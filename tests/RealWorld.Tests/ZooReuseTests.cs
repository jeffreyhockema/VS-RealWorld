using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using Newtonsoft.Json.Linq;
using RealWorldAssets.Zoo;

/// <summary>The builder keeps a site's plan for the next build (ZooBuilder.PlanThread): laying a build out on it must leave it as it
/// was, so the second layout on it comes out like the first.</summary>
static class ZooReuseTests
{
    public static void Run(string root, Action<bool, string> check)
    {
        // a zoo of the released version, as its save has it (no guide map, no birds' poses)
        var old = Newtonsoft.Json.JsonConvert.DeserializeObject<ZooRecord>("{\"X1\":100,\"Z1\":200,\"X2\":707,\"Z2\":775,\"Y0\":112,\"Height\":110,\"Plots\":[],\"Kind\":\"site\","
            + "\"Points\":[{\"Code\":\"gate\",\"Name\":\"the gate\",\"X\":400.5,\"Y\":113.0,\"Z\":190.5,\"Heading\":180.0,\"Pitch\":0.0}],"
            + "\"Aviaries\":[{\"Cage\":[1.0,2.0,3.0,4.0],\"Y\":112,\"Birds\":[{\"Code\":\"realworldassets:bird-a\",\"Kind\":0,\"X\":1.0,\"Y\":2.0,\"Z\":3.0,\"Height\":1.0,\"FaceYaw\":null}]}],\"Unfinished\":null,\"Previous\":null}");
        check(old.Kind == "site" && old.X2 == 707 && old.Height == 110 && old.Points.Count == 1 && old.Aviaries[0].Birds.Count == 1 && old.Guide == null, "a released zoo's record still loads");

        check(Kept(false) == 1 && Kept(true) == 2, "a chunk written to keeps its blocks when the server puts an older packed copy in place");

        var gen = new Vintagestory.ServerMods.TreeGen(new Vintagestory.ServerMods.NoObf.TreeGenConfig(), 0, null);
        var own = RealWorld.ClimateRules.TreeRoster.Own(gen);
        check(own is Vintagestory.ServerMods.TreeGen && own != gen && own == RealWorld.ClimateRules.TreeRoster.Own(gen), "a tree is grown with a generator of the thread's own");

        // where a site stands with land in the way: straight ahead, slid the short way, or nowhere
        var none = new List<(int, int, int, int)>(); (int, int, int, int) at = (1000, 1000, 1511, 1511), ahead = (1400, 1300, 1430, 1330);
        (int x, int z) left = (1, 0), fwd = (0, 1);
        check(SiteRoom.Find(at, left, fwd, none, 9000, 9000) == (0, 0), "a site with nothing in the way stands straight ahead");
        check(SiteRoom.Find(at, left, fwd, new[] { ahead }, 9000, 9000) == (-112, 0), "a site slides sideways, no farther than it takes, past claimed land");
        check(SiteRoom.Find(at, left, fwd, new[] { (900, 900, 1600, 1060) }, 9000, 9000) == (0, 64), "a site slides ahead when that is the shorter way");
        check(SiteRoom.Find(at, left, fwd, new[] { (0, 0, 4000, 4000) }, 9000, 9000) == null && SiteRoom.Find(at, left, fwd, none, 1500, 1200) == null, "no place for a site in reach: none is given");
        check(SiteRoom.Compass(5, 0) == "east" && SiteRoom.Compass(-5, -5) == "northwest" && SiteRoom.Compass(1, 9) == "south" && SiteRoom.Compass(0, -3) == "north", "the compass word of a way");

        string file = Path.Combine(root, "realworldassets", "assets", "realworldassets", "config", "zoo.json");
        if (!File.Exists(file)) { check(false, "zoo.json found for the reuse test"); return; }
        var cat = ZooCatalogue.Parse(JObject.Parse(File.ReadAllText(file)), "test");
        foreach (var (name, site) in new[] { ("zoo", ZooSite.Make(cat)), ("museum", ZooSite.MakeMuseum(cat)) })
        {
            string a = Layout(site), b = Layout(site);
            check(a == b, $"a second {name} laid out on the kept plan is like the first");
        }
    }

    /// <summary>A chunk packed between two writes, as the server's packing thread does it in the middle of a build, and the copy put in
    /// place long after: the blocks left, without and with the build's SiteWrites.Hold after the second write.</summary>
    static int Kept(bool hold)
    {
        var chunk = Vintagestory.Server.ServerChunk.CreateNew(new Vintagestory.Common.ChunkDataPool(32, null));
        chunk.Unpack(); chunk.Data[5] = 7;
        chunk.Pack();
        chunk.Unpack(); chunk.Data[6] = 8;
        if (hold) SiteWrites.Hold(chunk);
        chunk.TryCommitPackAndFree(0);
        chunk.Unpack();
        return (chunk.Data[5] == 7 ? 1 : 0) + (chunk.Data[6] == 8 ? 1 : 0);
    }

    static string Layout(ZooSite s)
    {
        var l = new ZooLayout(s, _ => { });
        var all = new List<string>();
        for (int k = 0; k < s.Habs.Count; k++)
        {
            var plan = ZooPlan.Make(s.Habs[k], true, _ => (0.8, 0.8), e => e.Contains("pinniped"), Array.Empty<string>());
            var h = l.PlanHabitat(k, plan.Pens.Select(p => (p, p.Entities[0].entity, false)).ToList());
            all.Add(string.Join(" ", h.Encls.Select(e => e.Inner.Count + ":" + e.Door)) + string.Join(" ", h.Beds.Select(b => b.Sign)) + string.Join(" ", h.Trees.Select(t => t.Species + t.U + "," + t.V)));
        }
        l.PlanLamps(); l.PlanVerge(); l.PlanBorder();
        all.Add(string.Join(" ", l.Lamps) + string.Join(" ", l.Verge.Concat(l.Banks).Select(v => v.Kind + v.U + "," + v.V)) + string.Join(" ", l.PlanTerrain()));
        all.Add(string.Join("", l.H.Cast<int>()));
        return string.Join("\n", all);
    }
}
