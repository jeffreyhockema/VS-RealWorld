using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using RealWorld;
using RealWorld.ClimateRules;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The zoo site build (docs/zoo/DESIGN.md): /rw zoo build [all]. The site plan (ZooSite) is drawn in site cells (u, v) for
    /// a caller facing south; the frame maps it to the world by the caller's facing, so the gate always faces the caller, and
    /// every oriented block turns with it. The build runs as a queue of small steps (a 32 x 32 tile or one structure each,
    /// one step per tick callback), each loading its chunks first.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>Site cells to the world: v along the caller's facing F, u along F's left hand; Quarter = clockwise quarter
        /// turns from the plan's own orientation (F south).</summary>
        sealed class Frame
        {
            public int Ox, Oz, Fx, Fz, Lx, Lz, Quarter;
            public (int x, int z) W(int u, int v) => (Ox + u * Lx + v * Fx, Oz + u * Lz + v * Fz);
            public (int x, int z) Dir(int du, int dv) => (du * Lx + dv * Fx, du * Lz + dv * Fz);
            public static string SideOf(int dx, int dz) => dz < 0 ? "north" : dz > 0 ? "south" : dx > 0 ? "east" : "west";
            /// <summary>A plan side (north, east, south, west) in the world.</summary>
            public string Side(string planSide)
            {
                var (du, dv) = planSide switch { "north" => (0, -1), "south" => (0, 1), "east" => (1, 0), _ => (-1, 0) };
                var (dx, dz) = Dir(du, dv);
                return SideOf(dx, dz);
            }
            /// <summary>Compass heading (0 north, 90 east, 180 south, 270 west) of a plan direction.</summary>
            public float Heading(int du, int dv)
            {
                var (dx, dz) = Dir(du, dv);
                return dz < 0 ? 0 : dx > 0 ? 90 : dz > 0 ? 180 : 270;
            }
        }

        sealed class SiteStep { public string Name; public int X0, Z0, X1, Z1; public Action Do; }

        Frame frame;
        ZooSite site;
        int siteY0;
        Block[,] gTop, gUnder;
        int[,] gH;
        readonly List<SiteStep> siteQueue = new();
        int siteIdx, siteRetries;
        IServerPlayer sitePlr;
        Action siteDone;
        const int SiteHeight = 120;
        /// <summary>The stages that go into a site build (docs/zoo/DESIGN.md section 11): stage 2, the exhibits and their
        /// enclosures and animals; stage 3, the halls. A stage that has not passed its rig check is switched off here.</summary>
        static readonly bool SiteExhibits = true, SiteHalls = true;

        // ------------------------------------------------------------------ start

        (string uid, long ms, BlockPos pos, float yaw, ZooCatalogue cat, ZooSite plan)? pendingSite;

        /// <summary>/rw zoo build [all]: the area the site will flatten, and the confirm request (the user builds it in a world
        /// of their choice: nothing happens until /rw zoo build confirm within 30 s, from where they stood).</summary>
        string AskSite(IServerPlayer plr, ZooCatalogue cat)
        {
            if (cat.Zones.Count == 0) return "Error: zoo.json has no zones (tools/assets/make_zoo.py writes them).";
            var s = ZooSite.Make(cat);
            var pos = plr.Entity.Pos.AsBlockPos;
            float yaw = plr.Entity.Pos.Yaw;
            var look = BlockFacing.HorizontalFromYaw(yaw);
            int y0 = Math.Max(2, Read.GetTerrainMapheightAt(pos));
            var area = SiteArea(SiteFrame(s, pos, yaw), s);
            string no = SiteRefusal(area);
            if (no != null) { pendingSite = null; return no; }
            pendingSite = (plr.PlayerUID, api.World.ElapsedMilliseconds, pos.Copy(), yaw, cat, s);
            return $"The zoo site is {s.W} x {s.D} blocks. It starts 3 blocks {look.Code} of you and spreads {look.Code}, centred on you. " +
                   $"Everything in that area above y {y0} is removed and the ground is flattened to y {y0}: anything built there too, with what its chests hold. " +
                   WhatStandsIn(area, y0) +
                   $"A wall rings it (the gate is the way in), and natural animals within {WildFreeRadius} blocks of it are removed and kept away. " +
                   "Type /rw zoo build confirm (or press Confirm the zoo in the cheat menu's Extras tab) within 30 seconds to build it (from where you stand now).";
        }

        string ConfirmSite(IServerPlayer plr)
        {
            if (busy) return "A zoo build is still running.";
            if (pendingSite is not { } ps || ps.uid != plr.PlayerUID || api.World.ElapsedMilliseconds - ps.ms > 30000)
            { pendingSite = null; return "Nothing to confirm: /rw zoo build (or Create a zoo here in the cheat menu) first, then confirm within 30 seconds."; }
            pendingSite = null;
            // the catalogue and the plan the ask step made are kept for the confirm: the plan is not changed once made, and its
            // habitats are the catalogue's own objects
            return StartSite(plr, ps.cat, ps.pos, ps.yaw, ps.plan);
        }

        string StartSite(IServerPlayer plr, ZooCatalogue cat, BlockPos pos, float yaw, ZooSite plan)
        {
            if (cat.Zones.Count == 0) return "Error: zoo.json has no zones (tools/assets/make_zoo.py writes them).";
            var gate = ZooTemplate.Load(api, "gate", out string terr);
            if (gate == null) return "Error: " + terr;
            if (!FindForcedColumns()) return "Error: this game version does not let the zoo keep its chunks loaded while it builds (the server's chunk list was not found), so nothing was built; the build would lose blocks where a chunk unloads.";
            warnings.Clear(); warned.Clear();
            counts.Plots = counts.Trees = counts.Snags = counts.Plants = counts.Blocks = counts.Pens = counts.Aviaries = counts.Animals = counts.Birds = counts.Signs = 0;
            rnd = new Random(20261213);
            siteQueue.Clear(); siteIdx = 0;
            shore.Clear(); gSlab = null;

            site = plan ?? ZooSite.Make(cat);
            exhibitPoints.Clear();
            var f = SiteFrame(site, pos, yaw);
            var (x1, z1, x2, z2) = SiteArea(f, site);
            string no = SiteRefusal((x1, z1, x2, z2));
            if (no != null) return no;
            frame = f;
            siteY0 = Math.Max(2, Read.GetTerrainMapheightAt(pos));

            // the last build goes first: a site in steps, plots at once
            var old = record != null && record.Kind == "site" ? record : null;
            if (old != null) QueueClear(old);
            else if (record != null) Clear();
            record = new ZooRecord { Kind = "site", X1 = x1, Z1 = z1, X2 = x2, Z2 = z2, Y0 = siteY0, Height = SiteHeight, Unfinished = "building", Previous = old };
            if (old != null) siteQueue.Add(new SiteStep { Name = "cleared", X1 = int.MinValue, Do = () => { KillZooAnimals(null); record.Previous = null; Save(); } });

            layout = new ZooLayout(site, Warn, PlantName);
            PlanGround(cat);
            // the ground, a tile a step
            for (int tu = 0; tu < site.W; tu += 32)
                for (int tv = 0; tv < site.D; tv += 32)
                {
                    int u0 = tu, v0 = tv, u1 = Math.Min(site.W, tu + 32) - 1, v1 = Math.Min(site.D, tv + 32) - 1;
                    QueuePlan("ground", u0, v0, u1, v1, () => GroundTile(u0, v0, u1, v1));
                }
            {
                int mx1 = x1 - SiteMargin, mz1 = z1 - SiteMargin, mx2 = x2 + SiteMargin, mz2 = z2 + SiteMargin;
                for (int x = mx1; x <= mx2; x += 32)
                    for (int z = mz1; z <= mz2; z += 32)
                    {
                        int xa = x, za = z, xb = Math.Min(mx2, x + 31), zb = Math.Min(mz2, z + 31);
                        if (xa >= x1 && xb <= x2 && za >= z1 && zb <= z2) continue;   // wholly inside the site
                        siteQueue.Add(new SiteStep { Name = "margin", X0 = Math.Max(0, xa), Z0 = Math.Max(0, za), X1 = Math.Max(0, xb), Z1 = Math.Max(0, zb), Do = () => MarginTile(xa, za, xb, zb) });
                    }
            }
            QueuePlan("plaza", site.Plaza.U0, site.Plaza.V0, site.Plaza.U1, site.Plaza.V1, BuildPlaza);
            QueuePlan("overlook", site.BermU - site.BermR - 4, site.BermV - site.BermR - 4, site.BermU + site.BermR + 4, site.BermV + site.BermR + 4, BuildOverlook);
            QueuePlan("rail", site.RailU - 2, site.RailV0 - 2, site.RailU + 8, site.RailV1 + 2, BuildRail);
            QueuePlan("gate", site.GateU - gate.OriginX, site.GateV - gate.OriginZ, site.GateU - gate.OriginX + gate.W - 1, site.GateV - gate.OriginZ + gate.D - 1, () => { Stamp(gate, site.GateU, site.GateV); BuildGateSigns(); });
            QueuePlan("gate border", site.GateU - 64, site.WallV - 4, site.GateU + 64, site.WallV, BuildGateBorder);
            if (SiteHalls) try { QueueHalls(cat); }
            catch (Exception e) { Warn("the halls could not be planned: " + e.Message); api.Logger.Error("[zoo] hall planning failed: {0}", e); }
            if (SiteExhibits) try { QueueExhibits(cat); }
            catch (Exception e) { Warn("the exhibits could not be planned: " + e.Message); api.Logger.Error("[zoo] exhibit planning failed: {0}", e); }
            try { QueueGrounds(cat); }
            catch (Exception e) { Warn("the grounds could not be planned: " + e.Message); api.Logger.Error("[zoo] grounds planning failed: {0}", e); }
            // the terrain last: it rises only where nothing planned needs the build level
            try { ApplyTerrain(layout.PlanTerrain()); }
            catch (Exception e) { Warn("the terrain could not be planned: " + e.Message); api.Logger.Error("[zoo] terrain planning failed: {0}", e); }
            foreach (var sg in site.Signs) { var sgc = sg; QueuePlan("sign", sg.U - 1, sg.V - 1, sg.U + 1, sg.V + 1, () => PlaceSitePanel(sgc)); }
            foreach (var mo in site.Monuments) { var m = mo; QueuePlan("zone sign", m.U - 5, m.V - 5, m.U + 5, m.V + 5, () => BuildMonument(m)); }
            foreach (var fp in site.Fingerposts) { var p = fp; QueuePlan("fingerpost", p.U, p.V, p.U, p.V, () => BuildFingerpost(p)); }
            QueuePlan("survey", 0, 0, site.W - 1, site.D - 1, SurveyPaths, chunks: false);
            SitePoints(cat);
            Save();
            string facing = Frame.SideOf(f.Fx, f.Fz);
            RunSite(plr, () => { record.Unfinished = null; Save(); Tell(plr, SiteReport()); });
            return $"Building the zoo site: {site.W} x {site.D} blocks ahead of you (facing {facing}), {site.Habs.Count} exhibits, {siteQueue.Count} steps.";
        }

        void QueuePlan(string name, int u0, int v0, int u1, int v1, Action act, bool chunks = true)
        {
            var a = frame.W(u0, v0); var b = frame.W(u1, v1);
            siteQueue.Add(new SiteStep { Name = name, X0 = Math.Min(a.x, b.x), Z0 = Math.Min(a.z, b.z), X1 = chunks ? Math.Max(a.x, b.x) : int.MinValue, Z1 = Math.Max(a.z, b.z), Do = act });
        }

        /// <summary>The site plan's frame for a caller: they stand at the forecourt's middle, three cells before it.</summary>
        static Frame SiteFrame(ZooSite s, BlockPos pos, float yaw)
        {
            var look = BlockFacing.HorizontalFromYaw(yaw).Normali;
            var f = new Frame { Fx = look.X, Fz = look.Z };
            f.Lx = f.Fz; f.Lz = -f.Fx;
            f.Quarter = (f.Fx, f.Fz) switch { (0, 1) => 0, (-1, 0) => 1, (0, -1) => 2, _ => 3 };
            f.Ox = pos.X - (s.W / 2) * f.Lx + 3 * f.Fx;
            f.Oz = pos.Z - (s.W / 2) * f.Lz + 3 * f.Fz;
            return f;
        }

        static (int x1, int z1, int x2, int z2) SiteArea(Frame f, ZooSite s)
        {
            var c0 = f.W(0, 0); var c1 = f.W(s.W - 1, s.D - 1);
            return (Math.Min(c0.x, c1.x), Math.Min(c0.z, c1.z), Math.Max(c0.x, c1.x), Math.Max(c0.z, c1.z));
        }

        /// <summary>Why the site cannot stand in an area (off the map, on claimed land), or null.</summary>
        string SiteRefusal((int x1, int z1, int x2, int z2) a) =>
            a.x1 < 0 || a.z1 < 0 || a.x2 >= api.WorldManager.MapSizeX || a.z2 >= api.WorldManager.MapSizeZ
                ? "Error: the site would reach off the map here."
                : ClaimsIn(a.x1 - SiteMargin, a.z1 - SiteMargin, a.x2 + SiteMargin, a.z2 + SiteMargin);

        /// <summary>A refusal naming the land claims that reach into an area (players', traders', story places), or null when there are none.</summary>
        string ClaimsIn(int x1, int z1, int x2, int z2)
        {
            var box = new HorRectanglei(x1, z1, x2, z2);
            var names = api.World.Claims.All.Where(c => c?.Areas != null && c.Areas.Any(q => q.Intersects(box)))
                .Select(c => string.IsNullOrEmpty(c.Description) ? c.LastKnownOwnerName ?? "unnamed" : c.Description).Distinct().ToList();
            return names.Count == 0 ? null
                : $"Error: claimed land reaches into the area the zoo would clear ({string.Join(", ", names.Take(5))}{(names.Count > 5 ? ", ..." : "")}). Build it somewhere else, or remove the claim first.";
        }

        /// <summary>For the confirm question: the chests and other containers, and the other players, in an area's loaded part.</summary>
        string WhatStandsIn((int x1, int z1, int x2, int z2) a, int y0)
        {
            int cs = GlobalConstants.ChunkSize, stores = 0;
            bool unloaded = false;
            for (int cx = a.x1 / cs; cx <= a.x2 / cs; cx++)
                for (int cz = a.z1 / cs; cz <= a.z2 / cs; cz++)
                {
                    if (api.WorldManager.GetMapChunk(cx, cz) == null) { unloaded = true; continue; }
                    for (int cy = y0 / cs; cy <= (y0 + SiteHeight) / cs; cy++)
                    {
                        var ch = api.WorldManager.GetChunk(cx, cy, cz);
                        if (ch?.BlockEntities == null) continue;
                        foreach (var be in ch.BlockEntities.Values)
                            if (be is BlockEntityContainer && be.Pos.Y > y0 && be.Pos.X >= a.x1 && be.Pos.X <= a.x2 && be.Pos.Z >= a.z1 && be.Pos.Z <= a.z2) stores++;
                    }
                }
            var inside = api.World.AllOnlinePlayers.Where(p => p.Entity != null && p.Entity.Pos.X >= a.x1 && p.Entity.Pos.X <= a.x2 + 1 && p.Entity.Pos.Z >= a.z1 && p.Entity.Pos.Z <= a.z2 + 1).Select(p => p.PlayerName).ToList();
            string s = stores > 0 ? $"WARNING: {stores} chests or other containers stand in it{(unloaded ? " (in the part that is loaded)" : "")}. "
                : unloaded ? "Part of it is not loaded, so whether anything is built there is not known. " : "";
            return s + (inside.Count > 0 ? $"In it now: {string.Join(", ", inside)} (they should leave first). " : "");
        }

        void QueueClear(ZooRecord r)
        {
            if (r.Previous != null) QueueClear(r.Previous);   // a build cut short before the zoo under it was gone
            int y0 = r.Y0, h = r.Height;
            for (int x = r.X1; x <= r.X2; x += 32)
                for (int z = r.Z1; z <= r.Z2; z += 32)
                {
                    int xa = x, za = z, xb = Math.Min(r.X2, x + 31), zb = Math.Min(r.Z2, z + 31);
                    siteQueue.Add(new SiteStep { Name = "clear", X0 = xa, Z0 = za, X1 = xb, Z1 = zb, Do = () => ClearBox(xa, za, xb, zb, y0, h) });
                }
        }

        void ClearBox(int xa, int za, int xb, int zb, int y0, int h)
        {
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);
            var read = Read; var p = new BlockPos(0);
            for (int x = xa; x <= xb; x++)
                for (int z = za; z <= zb; z++)
                    for (int y = y0 + 1; y <= y0 + h; y++)
                    {
                        p.Set(x, y, z);
                        if (read.GetBlock(p).Id == 0 && read.GetBlock(p, BlockLayersAccess.Fluid).Id == 0) continue;
                        ba.SetBlock(0, p); ba.SetBlock(0, p, BlockLayersAccess.Fluid);
                    }
            ba.Commit();
            // its animals: those of chunks loaded only now were out of reach when the command ran
            cleared += KillZooAnimals((xa, za, xb, zb));
        }

        /// <summary>Animals the running clear has removed.</summary>
        int cleared;

        string ClearSiteStaged(int killed)
        {
            siteQueue.Clear(); siteIdx = 0;
            QueueClear(record);
            // the record goes when the last step is done: a server stopped in the middle still knows what is left to clear
            record.Unfinished = "clearing";
            cleared = killed;
            Save();
            RunSite(null, () =>
            {
                cleared += KillZooAnimals(null);
                record = null;
                try { api.WorldManager.SaveGame.StoreData(SaveKey, Array.Empty<byte>()); } catch { }
                api.Logger.Notification("[zoo] Zoo site cleared; {0} animals and birds removed.", cleared);
            });
            return $"Clearing the zoo site in {siteQueue.Count} steps; {killed} animals and birds near you removed, the others go as it clears.";
        }

        // ------------------------------------------------------------------ the step runner

        void RunSite(IServerPlayer plr, Action done)
        {
            busy = true; sitePlr = plr; siteDone = done; siteIdx = 0; siteRetries = 0;
            api.Event.RegisterCallback(_ => NextSiteStep(), 20);
        }

        void NextSiteStep()
        {
            try
            {
                if (siteIdx >= siteQueue.Count)
                {
                    ReleaseColumns();
                    busy = false;
                    siteDone?.Invoke();
                    return;
                }
                var st = siteQueue[siteIdx];
                if (st.X1 != int.MinValue)
                {
                    int cs = GlobalConstants.ChunkSize;
                    var missing = new List<(int, int)>();
                    for (int cx = st.X0 / cs; cx <= st.X1 / cs; cx++)
                        for (int cz = st.Z0 / cs; cz <= st.Z1 / cs; cz++)
                        {
                            KeepColumn(cx, cz);
                            if (Read.GetChunkAtBlockPos(new BlockPos(cx * cs, siteY0, cz * cs)) == null) missing.Add((cx, cz));
                        }
                    if (missing.Count > 0 && siteRetries++ < 30)
                    {
                        int left = missing.Count;
                        foreach (var (cx, cz) in missing)
                            api.WorldManager.LoadChunkColumnPriority(cx, cz, new ChunkLoadOptions { OnLoaded = () => { if (System.Threading.Interlocked.Decrement(ref left) == 0) api.Event.EnqueueMainThreadTask(NextSiteStep, "rwzoo-site"); } });
                        return;
                    }
                    if (missing.Count > 0) Warn($"step {st.Name} at {st.X0} {st.Z0}: {missing.Count} chunk columns would not load; built what was loaded");
                }
                siteRetries = 0;
                try { st.Do(); }
                catch (Exception e) { Warn($"step {st.Name} at {st.X0} {st.Z0} failed: {e.Message}"); api.Logger.Error("[zoo] step {0} failed: {1}", st.Name, e); }
                siteIdx++;
                int n = siteQueue.Count;
                if (sitePlr != null && n >= 10 && siteIdx % (n / 10) == 0) Tell(sitePlr, $"Zoo: {siteIdx * 100 / n} % ({st.Name})");
                api.Event.RegisterCallback(_ => NextSiteStep(), 20);
            }
            catch (Exception e)
            {
                ReleaseColumns();
                busy = false;
                api.Logger.Error("Real World Asset Pack: zoo site build failed: {0}", e);
                if (sitePlr != null) Tell(sitePlr, "Zoo site build failed: " + e.Message + " (see the server log)");
            }
        }

        // ---- the site's chunk columns stay loaded while it builds. A column the server unloads between two steps is queued
        // for saving, and the next step's load request can be served before that save is written: the column was never
        // saved before, so it is generated afresh and every block the build put there is lost (rig runs 3 and 4,
        // 2026-12-15: one chunk column of the south row back to bare sandstone, its signs with no room). Kept columns are
        // never unloaded; they are let go when the build ends, and unload normally from then on.
        HashSet<long> forcedColumns;
        bool forcedLookedUp;
        readonly List<long> siteKept = new();

        /// <summary>Finds the server's list of chunk columns that stay loaded (an internal field: the public load option does not
        /// let go of a column again without unloading it). False when this game version has no such field.</summary>
        bool FindForcedColumns()
        {
            if (!forcedLookedUp)
            {
                forcedLookedUp = true;
                forcedColumns = api.World.GetType().GetField("forceLoadedChunkColumns",
                    System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic)?.GetValue(api.World) as HashSet<long>;
                if (forcedColumns == null) api.Logger.Warning("[zoo] the server's kept-loaded chunk list was not found: the zoo cannot be built");
            }
            return forcedColumns != null;
        }

        void KeepColumn(int cx, int cz)
        {
            if (!FindForcedColumns()) return;
            long idx = api.WorldManager.MapChunkIndex2D(cx, cz);
            if (forcedColumns.Add(idx)) siteKept.Add(idx);
        }

        void ReleaseColumns()
        {
            if (forcedColumns != null) foreach (long idx in siteKept) forcedColumns.Remove(idx);
            siteKept.Clear();
        }

        string SiteReport()
        {
            var sb = new StringBuilder($"Zoo built: site {site.W} x {site.D}, {site.Habs.Count} exhibits, {counts.Trees} trees, {counts.Snags} snags, {counts.Plants} plants, {counts.Pens} enclosures, {counts.Aviaries} aviaries, {counts.Animals} animals, {counts.Birds} birds, {counts.Signs} signs.");
            // the animals the live spawn conditions added (ZooFauna): the summary here, every species in the server log
            if (ZooFauna.Report.Count > 0)
            {
                sb.Append("\n" + ZooFauna.Report[0] + " (each species: server log)");
                foreach (var line in ZooFauna.Report) api.Logger.Notification("[zoo] fauna: {0}", line);
            }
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

        // ------------------------------------------------------------------ placing in plan cells

        /// <summary>A block code turned with the site (axis blocks -ns/-we swapped by hand on an odd quarter turn).</summary>
        string Turn(string code)
        {
            if (code == null || frame.Quarter == 0) return code;
            if (frame.Quarter % 2 == 1 && (code.EndsWith("-ns") || code.EndsWith("-we")))
                return code.Substring(0, code.Length - 3) + (code.EndsWith("-ns") ? "-we" : "-ns");
            if (code.EndsWith("-ns") || code.EndsWith("-we") || code.EndsWith("-ud")) return code;
            var b = B(code);
            if (b == null) return code;
            try { var r = b.GetRotatedBlockCode(frame.Quarter * 90); return r?.ToString() ?? code; }
            catch { return code; }
        }

        Block TB(string code) => B(Turn(code));

        BlockPos P(int u, int y, int v) { var (x, z) = frame.W(u, v); return new BlockPos(x, y, z); }

        // ------------------------------------------------------------------ the ground

        static double Hash01(int a, int b, int c = 0)
        {
            uint h = (uint)(a * 73856093) ^ (uint)(b * 19349663) ^ (uint)(c * 83492791);
            h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
            return (h & 0xffffff) / (double)0x1000000;
        }

        /// <summary>Smooth value noise in 0..1: <see cref="Hash01"/> on a lattice <paramref name="scale"/> cells apart, blended
        /// between the lattice points (soft-edged clumps instead of a grid of squares).</summary>
        static double Smooth01(int u, int v, int scale, int salt)
        {
            int iu = (int)Math.Floor(u / (double)scale), iv = (int)Math.Floor(v / (double)scale);
            double fu = (u - iu * scale) / (double)scale, fv = (v - iv * scale) / (double)scale;
            fu = fu * fu * (3 - 2 * fu); fv = fv * fv * (3 - 2 * fv);
            double a = Hash01(iu, iv, salt), b = Hash01(iu + 1, iv, salt), c = Hash01(iu, iv + 1, salt), d = Hash01(iu + 1, iv + 1, salt);
            return (a + (b - a) * fu) * (1 - fv) + (c + (d - c) * fu) * fv;
        }

        /// <summary>Every cell's top and under block and its height above the build level (the layout's: the knoll, its stair
        /// and, once the exhibits are planned, the terrain).</summary>
        void PlanGround(ZooCatalogue cat)
        {
            int W = site.W, D = site.D;
            gTop = new Block[W, D]; gUnder = new Block[W, D]; gH = layout.H;
            var lawn = B("game:soil-medium-normal"); var lawnUnder = B("game:soil-medium-none");
            var concrete = B("realworld:roadsurface-concrete"); var asphalt = B("realworld:roadsurface-asphalt");
            var rock = B("game:rock-granite");
            (Block top, Block under, List<(Block b, double share)> patches) Ground(ZooHabitat h)
            {
                if (h == null) return (lawn, lawnUnder, new());
                var t = B(h.GroundTop, h.Code + " ground") ?? lawn;
                return (t, B(h.GroundUnder, h.Code + " ground") ?? t, h.Patches.Select(p => (B(p.block, h.Code + " ground patch"), p.share)).Where(p => p.Item1 != null).ToList());
            }
            var fore = cat.Zones.FirstOrDefault(z => z.Kind == "forecourt");
            var foreG = Ground(fore == null ? null : cat.Habitat(fore.Habitats.FirstOrDefault() ?? ""));
            var habG = site.Habs.Select(Ground).ToList();
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    (Block top, Block under, List<(Block b, double share)> patches) g = (lawn, lawnUnder, null);
                    if (site.Forecourt.Has(u, v))
                    {
                        // a plain paved lot in front of the gate, smooth asphalt throughout (the user, 2026-12-16: no beds,
                        // no signs, no wear; the Reclaimed Lands plants are shown in the Plant Conservatory)
                        g = (asphalt, foreG.under, null);
                    }
                    else if (!site.Inside[u, v]) g = (foreG.top, foreG.under, null);   // outside the wall: the reclaimed land
                    else if (site.InPlaza(u, v)) g = (site.Islands.Any(r => r.Has(u, v)) ? lawn : PlazaPaving(u, v, concrete), lawnUnder, null);
                    else if (site.Front[u, v] || layout.HabNear[u, v] < 0) g = (lawn, lawnUnder, null);
                    else
                    {
                        g = habG[layout.HabNear[u, v]];
                        // the main paths' verge: lawn three cells each side
                        if (layout.MainDist[u, v] <= 3 && site.PathDist[u, v] == layout.MainDist[u, v] && !site.NearKnoll(u, v, 4)) g = (lawn, lawnUnder, null);
                    }
                    Block top = g.top;
                    // the patches in soft-edged drifts (smooth noise over a few cells, a little grain at the edges), not in
                    // a chequer of 3 x 3 squares
                    if (g.patches != null)
                        for (int k = 0; k < g.patches.Count; k++)
                        {
                            double n = ZooSite.Noise.Fbm(u, v, 7, 100 + k * 17, 2) * 0.85 + Hash01(u, v, 120 + k) * 0.15;
                            if (n > 1 - PatchCut(g.patches[k].share)) { top = g.patches[k].b; break; }
                        }
                    gTop[u, v] = top; gUnder[u, v] = g.under;
                    if (gH[u, v] > 0) gUnder[u, v] = rock;   // the knoll: granite under its soil
                }
            // the overlook stair: three cells wide up the knoll's side, cobblestone
            var cobble = B("game:cobblestone-granite");
            foreach (var (u, v, _) in layout.Stair)
                for (int w = -1; w <= 1; w++)
                {
                    int a = u + layout.StairPU * w, b = v + layout.StairPV * w;
                    if (InSite(a, b)) { gTop[a, b] = cobble; gUnder[a, b] = rock; }
                }
            // the paths over everything; a bridge's deck in planks
            var deck = B("realworldassets:planks-redcedar-ud") ?? B("game:planks-oak-ud");
            foreach (var (u, v, block, name) in site.PathCells())
            {
                if (gH[u, v] != 0) continue;
                var b = site.Bridge[u, v] ? deck : B(block, "path " + name);
                if (b != null) gTop[u, v] = b;
            }
        }

        /// <summary>The plaza's floor: concrete with a polished granite border, and a brick ring between two granite bands round
        /// the fountain.</summary>
        Block PlazaPaving(int u, int v, Block field)
        {
            double a = (u - site.PlazaCU) / (double)site.PlazaRX, b = (v - site.PlazaCV) / (double)site.PlazaRY, e = Math.Sqrt(a * a + b * b);
            double d = Math.Sqrt((u - site.PlazaCU) * (double)(u - site.PlazaCU) + (v - site.PlazaCV) * (double)(v - site.PlazaCV)) - site.FountainR;
            if (e > 0.955 || d > 0.5 && d <= 1.5 || d > 4.5 && d <= 5.5) return B("game:rockpolished-granite") ?? field;
            if (d > 1.5 && d <= 4.5) return B("game:brickcourse-four-running-brown") ?? field;
            return field;
        }

        static double[] patchLevels;

        /// <summary>The share of cells whose patch noise lies above a level is not the level itself (the smooth noise bunches
        /// round 0.5): the level is read off the noise's own spread, sampled once.</summary>
        static double PatchCut(double share)
        {
            if (patchLevels == null)
            {
                var l = new double[128 * 128];
                for (int i = 0; i < l.Length; i++) l[i] = ZooSite.Noise.Fbm(i % 128, i / 128, 7, 100, 2) * 0.85 + Hash01(i % 128, i / 128, 120) * 0.15;
                Array.Sort(l);
                patchLevels = l;
            }
            return 1 - patchLevels[(int)Math.Clamp((1 - share) * (patchLevels.Length - 1), 0, patchLevels.Length - 1)];
        }

        /// <summary>The terrain the layout raised (after the exhibits and the verge are planned): the deserts' mesas stand on
        /// sandstone, the rest on their own ground. Then the softening: a half slab of the ground's own kind at the foot of
        /// each one-block rise (the hills and the knoll's terraces climb in half steps; the mesas keep their sheer sides), and
        /// the shores: gravel (sand by salt water) in drifts along the ponds and the stream.</summary>
        void ApplyTerrain(List<(int u, int v)> raised)
        {
            var sandstone = B("game:rock-sandstone");
            foreach (var (u, v) in raised)
            {
                int z = site.ZoneOf[u, v];
                if (z >= 0 && site.Zones[z].Code == "deserts" && sandstone != null) gUnder[u, v] = sandstone;
            }
            int W = site.W, D = site.D;
            gSlab = new Block[W, D];
            var stairCells = new HashSet<(int, int)>();
            foreach (var (u, v, _) in layout.Stair) for (int w = -2; w <= 2; w++) stairCells.Add((u + layout.StairPU * w, v + layout.StairPV * w));
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (!site.Body(u, v) || site.PathKind[u, v] != 0 || stairCells.Contains((u, v))) continue;
                    bool knoll = site.NearKnoll(u, v, 4);
                    if (layout.Occ[u, v] && !knoll) continue;
                    int z = site.ZoneOf[u, v];
                    if (z >= 0 && site.Zones[z].Code == "deserts" && !knoll) continue;
                    int h = gH[u, v]; bool rise = false;
                    foreach (var (du, dv) in new[] { (0, -1), (0, 1), (-1, 0), (1, 0) })
                    {
                        int a = u + du, b = v + dv;
                        if (InSite(a, b) && site.Body(a, b) && gH[a, b] == h + 1 && site.PathKind[a, b] == 0) { rise = true; break; }
                    }
                    if (rise) gSlab[u, v] = SlabOf(gTop[u, v]);
                }
            // the shores
            var gravel = B("game:gravel-granite"); var sand = B("game:sand-granite");
            var water = new bool[W, D]; var salt = new bool[W, D];
            for (int u = 0; u < W; u++) for (int v = 0; v < D; v++) water[u, v] = site.Stream[u, v];
            foreach (var p in site.Ponds) foreach (var (u, v) in p.Cells) { water[u, v] = true; salt[u, v] = p.Salt; }
            for (int u = 0; u < W; u++)
                for (int v = 0; v < D; v++)
                {
                    if (water[u, v] || site.Bridge[u, v] || site.PathKind[u, v] != 0 || gH[u, v] != 0 || !site.Body(u, v)) continue;
                    bool wet = false, brine = false;
                    for (int du = -1; du <= 1; du++) for (int dv = -1; dv <= 1; dv++)
                        if (InSite(u + du, v + dv) && water[u + du, v + dv]) { wet = true; brine |= salt[u + du, v + dv]; }
                    if (!wet || !NaturalGround(gTop[u, v])) continue;
                    if (ZooSite.Noise.Fbm(u, v, 5, 431, 2) * 0.8 + Hash01(u, v, 432) * 0.2 < 0.45) continue;
                    var b = brine ? sand : gravel;
                    if (b != null) { gTop[u, v] = b; shore.Add((u, v, brine)); }
                }
        }

        /// <summary>A ground block of the land itself (soil, forest floor, sand, gravel), not a path, a walk or a floor.</summary>
        static bool NaturalGround(Block b)
        {
            if (b == null || b.Code.Domain != "game") return false;
            string p = b.Code.Path;
            return p.StartsWith("soil-") || p.StartsWith("forestfloor-") || p.StartsWith("sand-") || p.StartsWith("gravel-");
        }

        Block[,] gSlab;
        readonly List<(int u, int v, bool salt)> shore = new();
        readonly Dictionary<int, Block> slabOf = new();

        /// <summary>The half slab of a ground block (Real World's: soil, forest floor, sand, gravel), else null: soil-low-normal
        /// gives realworld:soilslab-low-normal.</summary>
        Block SlabOf(Block top)
        {
            if (top == null) return null;
            if (slabOf.TryGetValue(top.Id, out var known)) return known;
            Block slab = null;
            string path = top.Code.Path; int dash = path.IndexOf('-');
            if (top.Code.Domain == "game" && dash > 0)
            {
                string fam = path.Substring(0, dash), rest = path.Substring(dash + 1);
                if (fam is "soil" or "forestfloor" or "sand" or "gravel")
                {
                    var b = api.World.GetBlock(new AssetLocation("realworld", fam + "slab-" + rest));
                    if (b != null && b.Id != 0) slab = b;
                }
            }
            return slabOf[top.Id] = slab;
        }

        /// <summary>How far under the build level the ground is filled down to the land (a site on a slope: its downhill side
        /// stands on the fill, so it may not stop short and leave the ground floating).</summary>
        const int SiteFillDepth = 200;

        void GroundTile(int u0, int v0, int u1, int v1)
        {
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);
            // below the habitat's under-layers the fill is granite: sand or gravel there (the coast, the desert, the subalpine)
            // would fall wherever the land under the site lies lower than the fill reaches, taking the exhibits with it
            var bedrock = B("game:rock-granite");
            for (int u = u0; u <= u1; u++)
                for (int v = v0; v <= v1; v++)
                {
                    var (x, z) = frame.W(u, v);
                    if (Read.GetChunkAtBlockPos(new BlockPos(x, siteY0, z)) == null) continue;
                    Column(ba, x, z, siteY0 + gH[u, v], SiteHeight - gH[u, v], gTop[u, v], gUnder[u, v], bedrock ?? gUnder[u, v], SiteFillDepth);
                    ClearUp(ba, x, z, siteY0 + gH[u, v] + 1, null);
                    var slab = gSlab?[u, v];
                    if (slab != null) ba.SetBlock(slab.Id, new BlockPos(x, siteY0 + gH[u, v] + 1, z));
                }
            ba.Commit();
        }

        /// <summary>Clears a column upward from yFrom until 24 cells of open air in a row (tall trees' crowns, hills): every
        /// block, or only those <paramref name="which"/> picks.</summary>
        void ClearUp(IBlockAccessor ba, int x, int z, int yFrom, System.Func<Block, bool> which)
        {
            var read = Read; var p = new BlockPos(x, 0, z);
            int top = api.WorldManager.MapSizeY - 1, air = 0;
            for (int y = Math.Max(1, yFrom); y <= top && air < 24; y++)
            {
                p.Y = y;
                var b = read.GetBlock(p);
                bool fluid = read.GetBlock(p, BlockLayersAccess.Fluid).Id != 0;
                if (b.Id == 0 && !fluid) { air++; continue; }
                air = 0;
                if (which != null && !which(b)) continue;
                ba.SetBlock(0, p);
                if (fluid) ba.SetBlock(0, p, BlockLayersAccess.Fluid);
            }
        }

        /// <summary>The margin round the site: the trees (logs and leaves) in a band of <see cref="SiteMargin"/> cells, so no
        /// crown is left floating over a cut trunk; the ground there is left as it is.</summary>
        void MarginTile(int xa, int za, int xb, int zb)
        {
            var ba = api.World.GetBlockAccessorBulkUpdate(true, true);
            var r = record;
            for (int x = xa; x <= xb; x++)
                for (int z = za; z <= zb; z++)
                {
                    if (x >= r.X1 && x <= r.X2 && z >= r.Z1 && z <= r.Z2) continue;
                    if (Read.GetChunkAtBlockPos(new BlockPos(x, siteY0, z)) == null) continue;
                    int terr = Read.GetTerrainMapheightAt(new BlockPos(x, 0, z));
                    ClearUp(ba, x, z, Math.Min(terr, siteY0) - 2, b => b.BlockMaterial == EnumBlockMaterial.Wood || b.BlockMaterial == EnumBlockMaterial.Leaves);
                }
            ba.Commit();
        }

        const int SiteMargin = 12;

        // ------------------------------------------------------------------ the overlook, the rail, the gate

        void BuildOverlook()
        {
            var ba = Read;
            int H = site.BermH, y = siteY0, sdu = site.StairDU, sdv = site.StairDV;
            // the stair: a stone stair block wherever the stair line steps up toward the plateau
            var stair = TB("game:cobblestonestairs-granite-up-" + PlanSide(-sdu, -sdv) + "-free");
            var line = layout.Stair;
            for (int i = 0; i + 1 < line.Count; i++)
            {
                var (u, v, h) = line[i]; int h2 = line[i + 1].h;
                if (h2 > h && stair != null)
                    for (int w = -1; w <= 1; w++) ba.SetBlock(stair.Id, P(u + layout.StairPU * w, y + h + 1, v + layout.StairPV * w));
            }
            // the deck: ponderosa planks on the plateau, a Douglas-fir fence rail round it with the stair's opening; the rail
            // runs on the ring of cells round the deck that touch it (8-neighbours), so the ring is unbroken (4-connected)
            // and every fence post joins its neighbours
            var deck = B("realworldassets:planks-ponderosapine-ud");
            var rail = new HashSet<(int, int)>();
            bool OnDeck(int u, int v) => (u - site.BermU) * (double)(u - site.BermU) + (v - site.BermV) * (double)(v - site.BermV) <= (site.BermTop - 0.5) * (site.BermTop - 0.5);
            for (int u = site.BermU - site.BermTop - 2; u <= site.BermU + site.BermTop + 2; u++)
                for (int v = site.BermV - site.BermTop - 2; v <= site.BermV + site.BermTop + 2; v++)
                {
                    bool on = OnDeck(u, v), ring = false;
                    if (!on) for (int du = -1; du <= 1 && !ring; du++) for (int dv = -1; dv <= 1; dv++) if (OnDeck(u + du, v + dv)) { ring = true; break; }
                    int along = (u - site.BermU) * sdu + (v - site.BermV) * sdv, across = (u - site.BermU) * layout.StairPU + (v - site.BermV) * layout.StairPV;
                    bool opening = Math.Abs(across) <= 1 && along > 0;   // the stair's way onto the deck
                    if ((on || (ring && !opening)) && deck != null) ba.SetBlock(deck.Id, P(u, y + H, v));
                    if (ring && !opening) { var (x, z) = frame.W(u, v); rail.Add((x, z)); }
                }
            foreach (var (x, z) in rail)
            {
                var fb = B("realworldassets:woodenfence-douglasfir-" + FenceType(rail, x, z) + "-free");
                if (fb != null) ba.SetBlock(fb.Id, new BlockPos(x, y + H + 1, z));
            }
        }

        /// <summary>The plaza: the fountain in its middle (a round granite basin, turned marble bowls in the water), a stone curb
        /// and a young bigleaf maple on each lawn island, the two kiosks (ZooCarvings.cs) and the lamps.</summary>
        void BuildPlaza()
        {
            var ba = Read; int y = siteY0;
            var curb = B("game:cobblestoneslab-granite-down-free");
            int seed = 500;
            foreach (var r in site.Islands)
            {
                for (int u = r.U0; u <= r.U1; u++)
                    for (int v = r.V0; v <= r.V1; v++)
                        if ((u == r.U0 || u == r.U1 || v == r.V0 || v == r.V1) && curb != null) ba.SetBlock(curb.Id, P(u, y + 1, v));
                string why = TreeRoster.GrowAt("bigleafmaple", "young", P(r.CU, y, r.CV), seed++, out _);
                if (why != null) Warn($"plaza island tree: {why}");
            }
            // the fountain
            var stone = B("game:cobblestone-granite"); var water = B("game:water-still-7"); var sand = B("game:sand-granite");
            var cap = B("game:cobblestoneslab-granite-down-free");
            int fr = site.FountainR, fu = site.PlazaCU, fv = site.PlazaCV;
            for (int du = -fr - 1; du <= fr + 1; du++)
                for (int dv = -fr - 1; dv <= fr + 1; dv++)
                {
                    double d = Math.Sqrt(du * du + dv * dv);
                    int u = fu + du, v = fv + dv;
                    if (d > fr + 0.5) continue;
                    if (d > fr - 0.5)
                    {
                        // the basin's rim: stone at the plaza's level and one above, capped
                        if (stone != null) { ba.SetBlock(stone.Id, P(u, y, v)); ba.SetBlock(stone.Id, P(u, y - 1, v)); }
                        if (cap != null) ba.SetBlock(cap.Id, P(u, y + 1, v));
                        continue;
                    }
                    if (sand != null) ba.SetBlock(sand.Id, P(u, y - 2, v));
                    if (water != null) foreach (int dy in new[] { -1, 0 }) { var p = P(u, y + dy, v); ba.SetBlock(0, p); ba.SetBlock(water.Id, p); }
                }
            BuildFountainBowls(fu, fv);
            BuildKiosks();
            // lamps round the plaza, between the ways in and clear of the kiosks
            for (int k = 0; k < 8; k++)
            {
                if (k is 5 or 6) continue;
                double a = (22.5 + 45 * k) * Math.PI / 180;
                LampPost(fu + (int)Math.Round(Math.Cos(a) * (site.PlazaRX - 3)), fv + (int)Math.Round(Math.Sin(a) * (site.PlazaRY - 3)));
            }
        }

        void BuildRail()
        {
            var ba = Read; int y = siteY0;
            var rail = TB("realworld:rail-ns");
            for (int v = site.RailV0; v <= site.RailV1; v++) if (rail != null) ba.SetBlock(rail.Id, P(site.RailU, y + 1, v));
            // buffer stops: two log posts and a log beam across, at both ends
            var post = B("realworldassets:log-placed-douglasfir-ud"); var beam = TB("realworldassets:log-placed-douglasfir-we");
            foreach (int v in new[] { site.RailV0 - 1, site.RailV1 + 1 })
            {
                if (post != null) { ba.SetBlock(post.Id, P(site.RailU - 1, y + 1, v)); ba.SetBlock(post.Id, P(site.RailU + 1, y + 1, v)); }
                if (beam != null) for (int du = -1; du <= 1; du++) ba.SetBlock(beam.Id, P(site.RailU + du, y + 2, v));
            }
            // the log stack beside the track's end: logs along the track, four wide, two on top
            var log = TB("realworldassets:log-placed-douglasfir-ns");
            if (log != null)
                for (int v = site.RailV1 - 8; v <= site.RailV1 - 1; v++)
                {
                    for (int du = 3; du <= 6; du++) ba.SetBlock(log.Id, P(site.RailU + du, y + 1, v));
                    for (int du = 4; du <= 5; du++) ba.SetBlock(log.Id, P(site.RailU + du, y + 2, v));
                }
        }

        /// <summary>A template stamped with its origin cell at plan cell (pu, pv), turned with the site.</summary>
        void Stamp(ZooTemplate t, int pu, int pv)
        {
            var ba = Read;
            for (int x = 0; x < t.W; x++)
                for (int z = 0; z < t.D; z++)
                {
                    int u = pu - t.OriginX + x, v = pv - t.OriginZ + z;
                    for (int y = 0; y < t.H; y++)
                    {
                        char ch = t.Cells[x, y, z];
                        if (ch == '.') continue;
                        var p = P(u, siteY0 + y, v);
                        if (ch == '_') { ba.SetBlock(0, p); continue; }
                        var b = TB(t.CodeAt(ch, p.X, p.Y, p.Z));
                        if (b != null) ba.SetBlock(b.Id, p);
                    }
                }
        }

        /// <summary>The last step: every path cell should be open above its surface. A chunk column where nearly all are not did
        /// not take the build (it was replaced after the build wrote to it, or never loaded): named in a warning.</summary>
        void SurveyPaths()
        {
            var cols = new Dictionary<(int, int), (int all, int bad, int gone, Dictionary<string, int> what)>();
            int cs = GlobalConstants.ChunkSize;
            foreach (var (u, v, _, _) in site.PathCells())
            {
                if (!InSite(u, v)) continue;
                var p = P(u, siteY0 + gH[u, v] + 1, v);
                var key = (p.X / cs, p.Z / cs);
                if (!cols.TryGetValue(key, out var c)) c = (0, 0, 0, new Dictionary<string, int>());
                c.all++;
                if (Read.GetChunkAtBlockPos(p) == null) c.gone++;
                else
                {
                    var b = Read.GetBlock(p);
                    if (b != null && b.Id != 0 && b.BlockMaterial != EnumBlockMaterial.Plant && b.BlockMaterial != EnumBlockMaterial.Leaves)
                    {
                        c.bad++;
                        string k = b.Code?.ToString() ?? "?";
                        c.what[k] = c.what.TryGetValue(k, out int n) ? n + 1 : 1;
                    }
                }
                cols[key] = c;
            }
            foreach (var ((cx, cz), c) in cols)
                if (c.bad * 4 > c.all * 3 || c.gone > 0)
                    Warn($"chunk column {cx} {cz} (x {cx * cs}, z {cz * cs}): {c.bad} of {c.all} path cells blocked above the surface"
                        + (c.what.Count > 0 ? $" (mostly {c.what.OrderByDescending(w => w.Value).First().Key})" : "")
                        + (c.gone > 0 ? $", {c.gone} not loaded" : "") + "; the build may not have taken there");
        }

        // ------------------------------------------------------------------ the named spots

        void SitePoints(ZooCatalogue cat)
        {
            var pts = record.Points;
            void Add(string code, string name, int u, int v, int du, int dv, float pitch = 0, int dy = 1, bool fly = false)
            {
                if (pts.Any(p => p.Code == code)) return;
                var (x, z) = frame.W(u, v);
                int h = InSite(u, v) ? gH[u, v] : 0;
                pts.Add(new SitePoint { Code = code, Name = name, X = x + 0.5, Y = siteY0 + h + dy, Z = z + 0.5, Heading = frame.Heading(du, dv), Pitch = pitch, Fly = fly });
            }
            int sdu = site.StairDU, sdv = site.StairDV;
            Add("gate", "the grand gate, from the forecourt", site.GateU, site.GateV - 14, 0, 1, 8);
            Add("plaza", "the entry plaza, from the gate", site.GateU, site.Plaza.V0 + 3, 0, 1, 0);
            Add("fountain", "the plaza fountain", site.PlazaCU, site.PlazaCV - site.FountainR - 5, 0, 1, -12, 2);
            Add("overview", "above the middle of the site", site.W / 2, site.D / 2, 0, 1, -88, 170, true);
            Add("overlook", "the Sierra overlook deck", site.BermU - sdu * 2, site.BermV - sdv * 2, sdu, sdv, -8);
            Add("overlookstair", "the foot of the overlook stair", site.BermU + sdu * (site.BermR + 5), site.BermV + sdv * (site.BermR + 5), -sdu, -sdv, 10);
            Add("rail", "the rail spur's buffer stop", site.RailU - 3, site.RailV0 - 4, 0, 1, -10);
            Add("map", "the zoo map, inside the gate", site.MapU, site.MapV - 5, 0, 1, 10);
            Add("directory", "the directory, inside the gate", site.DirU, site.MapV - 4, 0, 1, 10);
            Add("entrance", "the gate's carved sign, from the drive", site.GateU, site.GateV - 8, 0, 1, 24);
            Add("wayout", "the gate from inside, on the way out", site.GateU, site.GateV + 19, 0, -1, 18);
            Add("gateborder", "the planting beside the gate", site.GateU - 30, site.WallV - 8, 0, 1, 5);
            foreach (var (fp, i) in site.Fingerposts.Select((f, i) => (f, i))) { var to = layout.TowardPath(fp.U, fp.V); Add("fingerpost" + (i + 1), "a fingerpost where the main paths meet", fp.U + to.du * 3, fp.V + to.dv * 3, -to.du, -to.dv, -8); }
            Add("wall", "the perimeter wall and the gate, from the forecourt", site.GateU - 35, site.WallV - 12, 0, 1, 5, 2);
            Add("forecourt", "the paved forecourt, from the drive", site.GateU - 8, 10, -1, 0, 12, 2);
            Add("avenue", "a main path and its verge, looking along it", site.Avenue.u, site.Avenue.v, site.Avenue.du, site.Avenue.dv, 3, 2);
            // a bridge over the stream, looking along the water
            for (int u = 0, found = 0; u < site.W && found == 0; u++)
                for (int v = 0; v < site.D; v++)
                {
                    if (!site.Bridge[u, v] || site.PathKind[u, v] != ZooSite.PathMain) continue;
                    foreach (var (du, dv) in new[] { (0, -1), (0, 1), (-1, 0), (1, 0) })
                        if (InSite(u + du * 3, v + dv * 3) && site.Stream[u + du * 3, v + dv * 3]) { Add("bridge", "a bridge over the stream", u, v, du, dv, -20, 2); found = 1; break; }
                    if (found == 1) break;
                }
            // each zone where a visitor first meets it, across the main path from its sign
            foreach (var (zone, u, v, du, dv) in site.ZoneSpots) Add(zone.Code, zone.Name, u, v, du, dv, -2);
            foreach (var (code, name, u, v, du, dv) in exhibitPoints) Add(code, name, u, v, du, dv, -8);
            // each habitat from the path beside its sign, looking in
            foreach (var (h, u, v, du, dv) in site.HabSpots) Add(h.Code, h.SignName ?? h.Name, u, v, du, dv, -5);
        }

        string ListSite()
        {
            var sb = new StringBuilder($"Zoo site at y {record.Y0}: x {record.X1}..{record.X2}, z {record.Z1}..{record.Z2}");
            foreach (var p in record.Points) sb.Append($"\n  {p.Code,-14} {p.Name} ({p.X:0} {p.Y:0} {p.Z:0}, look {p.Heading:0} {p.Pitch:0})");
            return sb.ToString();
        }

        string TeleportSite(IServerPlayer plr, string code, string where)
        {
            string key = (code ?? "").ToLowerInvariant();
            if (key == "halls") key = "plaza";
            var p = record.Points.FirstOrDefault(q => q.Code == key);
            if (p == null) return "Error: no such spot; spots: " + string.Join(", ", record.Points.Select(q => q.Code));
            if (p.Fly) { try { plr.WorldData.FreeMove = true; plr.BroadcastPlayerData(); } catch { } }
            plr.Entity.TeleportTo(new EntityPos(p.X, p.Y, p.Z, 0, 0, 0));
            return $"At {p.Name}; look {p.Heading:0} {p.Pitch:0}.";
        }
    }
}
