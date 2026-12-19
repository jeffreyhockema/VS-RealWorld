using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.Linq;
using System.Threading;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// How a site gets built: the question, the plan on a thread of its own, and the work in steps on the server's main thread.
    /// <list type="bullet">
    /// <item><b>The question.</b> The first press of the button (or /rw zoo build) says how much ground the site needs; a second one
    /// within <see cref="AskSeconds"/> s, from the same player in the same place, starts it.</item>
    /// <item><b>The plan</b> (<see cref="PlanJob"/>): the catalogue, the site and the layout are arithmetic over the mod's own data
    /// and the block and entity types, which do not change once a world runs, so they are drawn on a background thread while the
    /// player reads the question. Nothing there reads or writes the world. The catalogue and the site plan are kept for the next build.</item>
    /// <item><b>The work</b> (<see cref="SiteRun"/>): all of the site's chunk columns are asked for as the work goes, a few dozen at a time,
    /// nearest to the gate first, and each server tick does steps for <see cref="TickBudgetMs"/> ms.</item>
    /// </list>
    /// The order: first the clearing of the site that stood before; then the ground, a chunk column a step, each as soon as its
    /// column and those beside it are in; and at the same time what stands on the ground, each step only once the ground
    /// <see cref="GroundReach"/> blocks round it is done, in the order queued: a step may only go before earlier ones that still wait
    /// for their land when its box is <see cref="StepReach"/> blocks and more from all of theirs (<see cref="NextStep"/>).
    /// </summary>
    public sealed partial class ZooBuilder
    {
        const int AskSeconds = 30, TickBudgetMs = 45, ColumnsAhead = 40, GroundReach = 16, StepReach = 16, LookAhead = 300;
        /// <summary>How long no asked-for chunk column may arrive before they are asked for again, and how often that is done.</summary>
        const int ColumnPatienceMs = 45000, ColumnTries = 4;

        // ------------------------------------------------------------------ the question and the plan

        /// <summary>A site being planned for a player: where they stood, then what the plan thread made of it.</summary>
        sealed class PlanJob
        {
            public IServerPlayer Plr;
            public BlockPos Pos;
            public float Yaw;
            public int Y0;
            /// <summary>The land the site must stay clear of, and the map's size, as they were when the player asked.</summary>
            public List<(int x1, int z1, int x2, int z2)> Taken;
            public int MapX, MapZ;
            /// <summary>When the player was told what the site needs (0: not yet).</summary>
            public long ToldMs;
            public bool Confirmed;
            // the plan thread's work, read once the flag after it is set
            public ZooCatalogue Cat;
            public ZooSite Site;
            /// <summary>Where the site is built from: <see cref="Pos"/>, or the place it slid to.</summary>
            public BlockPos From;
            public List<SiteStep> Ground, Rest;
            public volatile bool Drawn, Ready, Dropped;
            public volatile string Error;
            public long DrawMs, LayoutMs;
        }

        PlanJob job;
        /// <summary>Plans run one at a time: both sites' use the same tables of the mod.</summary>
        static readonly object planLock = new();
        static int plansRunning;
        ZooCatalogue keptCat;
        ZooSite keptSite;
        volatile bool closed;
        long jobListener;

        /// <summary>The site's own texts ("zoo-msg-ask", "museum-msg-ask") in the player's language.</summary>
        string Msg(IServerPlayer plr, string key, params object[] args) => Lang.GetL(plr?.LanguageCode ?? Lang.CurrentLocale, "realworldassets:" + KindCode + "-msg-" + key, args);

        void Say(IServerPlayer plr, string text)
        {
            if (plr != null && plr.ConnectionState == EnumClientState.Playing) plr.SendMessage(GlobalConstants.GeneralChatGroup, text, EnumChatType.CommandSuccess);
        }

        /// <summary>The build button: the question, or, the second time, the start.</summary>
        string PressBuild(IServerPlayer plr)
        {
            var pos = plr.Entity.Pos.AsBlockPos;
            float yaw = plr.Entity.Pos.Yaw;
            if (job is { } j && !j.Dropped && j.Plr.PlayerUID == plr.PlayerUID)
            {
                // the same place, the same way: the answer to the question (a press before it is shown is not one)
                bool here = Math.Abs(pos.X - j.Pos.X) <= 8 && Math.Abs(pos.Z - j.Pos.Z) <= 8 && BlockFacing.HorizontalFromYaw(yaw) == BlockFacing.HorizontalFromYaw(j.Yaw);
                if (here) return j.ToldMs == 0 ? "" : Confirm(plr);
            }
            if (!FindForcedColumns()) return Msg(plr, "version");
            Drop();
            int y0 = Math.Max(2, Read.GetTerrainMapheightAt(pos));
            var n = job = new PlanJob { Plr = plr, Pos = pos.Copy(), Yaw = yaw, Y0 = y0, Taken = TakenLand(), MapX = api.WorldManager.MapSizeX, MapZ = api.WorldManager.MapSizeZ };
            if (jobListener == 0) jobListener = api.Event.RegisterGameTickListener(JobTick, 50);
            Interlocked.Increment(ref plansRunning);
            new Thread(() => { try { PlanThread(n); } finally { Interlocked.Decrement(ref plansRunning); } }) { IsBackground = true, Priority = ThreadPriority.BelowNormal, Name = "rw-" + KindCode + "-plan" }.Start();
            return "";
        }

        /// <summary>The second press, or /rw zoo build confirm.</summary>
        string Confirm(IServerPlayer plr)
        {
            if (job is not { } j || j.Dropped || j.Plr.PlayerUID != plr.PlayerUID) return Msg(plr, "press-first");
            j.Confirmed = true;
            busy = true;
            return Msg(plr, "begin");
        }

        void Drop()
        {
            if (job != null) job.Dropped = true;
            job = null;
        }

        void PlanThread(PlanJob j)
        {
            lock (planLock)
            {
                if (closed || j.Dropped) return;
                try
                {
                    var sw = Stopwatch.StartNew();
                    if (keptCat == null || Environment.GetEnvironmentVariable("REALWORLD_ZOO_JSON") != null)
                    {
                        var cat = ZooCatalogue.Load(api, out string err);
                        if (cat == null || cat.Zones.Count == 0) { j.Error = err ?? "zoo.json has no zones (tools/assets/make_zoo.py writes them)"; return; }
                        keptSite = MakePlan(cat); keptCat = cat;
                    }
                    j.Cat = keptCat; j.Site = keptSite; j.From = ClearPlace(j);
                    j.DrawMs = sw.ElapsedMilliseconds; sw.Restart();
                    j.Drawn = true;
                    if (closed || j.Dropped) return;
                    PlanSite(j);
                    j.LayoutMs = sw.ElapsedMilliseconds;
                    j.Ready = true;
                }
                catch (Exception e)
                {
                    if (closed) return;
                    j.Error = e.Message;
                    api.Logger.Error("[{0}] planning failed: {1}", KindCode, e);
                }
            }
        }

        /// <summary>The main thread's side of a plan: asks the question when the size is known, starts the build when the player has
        /// confirmed and the plan is ready, and forgets an unanswered question.</summary>
        void JobTick(float dt)
        {
            if (job is not { } j)
            {
                if (jobListener != 0) api.Event.UnregisterGameTickListener(jobListener);
                jobListener = 0;
                return;
            }
            try
            {
                if (j.Error != null)
                {
                    api.Logger.Error("[{0}] not built: {1}", KindCode, j.Error);
                    Say(j.Plr, Msg(j.Plr, "failed"));
                    if (j.Confirmed) busy = false;
                    Drop();
                    return;
                }
                if (!j.Drawn) return;
                if (j.ToldMs == 0)
                {
                    var area = SiteArea(SiteFrame(j.Site, j.From, j.Yaw), j.Site);
                    string no = SiteRefusal(j.Plr, area);
                    if (no != null)
                    {
                        Say(j.Plr, no);
                        if (j.Confirmed) busy = false;
                        Drop();
                        return;
                    }
                    j.ToldMs = api.World.ElapsedMilliseconds;
                    if (!j.Confirmed) Say(j.Plr, Msg(j.Plr, "ask", area.x2 - area.x1 + 1, area.z2 - area.z1 + 1) + WhereItSlid(j) + WhatStandsIn(j.Plr, area, j.Y0));
                }
                if (!j.Confirmed)
                {
                    if (api.World.ElapsedMilliseconds - j.ToldMs > AskSeconds * 1000) Drop();
                    return;
                }
                if (!j.Ready || Volatile.Read(ref plansRunning) > 0) return;
                job = null;
                BeginSite(j);
            }
            catch (Exception e)
            {
                api.Logger.Error("[{0}] the build could not start: {1}", KindCode, e);
                Say(j.Plr, Msg(j.Plr, "failed"));
                busy = false;
                Drop();
            }
        }

        /// <summary>For the question, where a site stands that had to slide; nothing for one straight ahead.</summary>
        string WhereItSlid(PlanJob j)
        {
            int dx = j.From.X - j.Pos.X, dz = j.From.Z - j.Pos.Z;
            if (dx == 0 && dz == 0) return "";
            return " " + Msg(j.Plr, "ask-moved", (int)Math.Round(Math.Sqrt(dx * dx + dz * dz)), Lang.GetL(j.Plr.LanguageCode, "realworldassets:zoo-msg-dir-" + SiteRoom.Compass(dx, dz)));
        }

        // ------------------------------------------------------------------ the work

        sealed class SiteStep
        {
            public string Name;
            /// <summary>The world columns it works in; X1 = int.MinValue: none of its own (it waits for all the ground).</summary>
            public int X0, Z0, X1, Z1;
            public Action Do;
            /// <summary>Instead of <see cref="Do"/>: a long step that may be left off at each yield and gone on with in the next tick.</summary>
            public System.Func<IEnumerator> Parts;
            public bool Done;
            public (int cx, int cz)[] Columns;
        }

        sealed class SiteColumn { public bool Asked, In, Given; public int Cx, Cz; }

        /// <summary>A build or a clearing under way.</summary>
        sealed class SiteRun
        {
            public IServerPlayer Plr;
            /// <summary>What is done first, each step in any order (the clearing of what stood here), and what follows it at once.</summary>
            public List<SiteStep> First = new();
            public Action AfterFirst;
            public List<SiteStep> Ground = new(), Rest = new();
            public Action Finished;
            /// <summary>The key of its progress lines ("progress", "clear-progress").</summary>
            public string Progress;

            public int FirstDone, GroundDone, RestDone;
            /// <summary>The steps of <see cref="Rest"/> before this one are all done.</summary>
            public int RestFrom;
            public IEnumerator Going;
            public SiteStep GoingStep;
            public readonly List<SiteStep> Passed = new();
            public readonly Dictionary<(int, int), SiteColumn> Columns = new();
            public readonly List<SiteColumn> Wanted = new(), Waiting = new();
            public readonly Dictionary<(int, int), SiteStep> GroundAt = new();
            public int NextWanted, ColumnsIn, Had, Tries, Told;
            public long LastColumnMs;
            // what it cost
            public readonly Stopwatch Clock = Stopwatch.StartNew();
            public double WorkMs, LongestMs, LastInS;
            public int Ticks;
            public long Listener;
            public readonly Dictionary<string, (int n, double ms, double max)> Cost = new();
            public string Planned;
        }

        SiteRun run;

        /// <summary>Queues a step of what stands on the ground, in plan cells. The steps run one after the other in the order queued,
        /// each once the chunks of its box are loaded and the ground in and round it is done.</summary>
        void QueuePlan(string name, int u0, int v0, int u1, int v1, Action act, bool chunks = true) => Queue(name, u0, v0, u1, v1, act, null, chunks);

        /// <summary>The same for a long step in parts: each <c>yield return null</c> is a place where the server may go on with its tick.</summary>
        void QueuePlan(string name, int u0, int v0, int u1, int v1, System.Func<IEnumerator> parts) => Queue(name, u0, v0, u1, v1, null, parts, true);

        void Queue(string name, int u0, int v0, int u1, int v1, Action act, System.Func<IEnumerator> parts, bool chunks)
        {
            var a = frame.W(u0, v0); var b = frame.W(u1, v1);
            siteQueue.Add(new SiteStep { Name = name, X0 = Math.Min(a.x, b.x), Z0 = Math.Min(a.z, b.z), X1 = chunks ? Math.Max(a.x, b.x) : int.MinValue, Z1 = Math.Max(a.z, b.z), Do = act, Parts = parts });
        }

        void StartRun(SiteRun r)
        {
            Lit();   // (the site before it was finished)
            busy = true; run = r;
            HoldGround();
            int cs = GlobalConstants.ChunkSize, mx = api.WorldManager.MapSizeX / cs - 1, mz = api.WorldManager.MapSizeZ / cs - 1;
            foreach (var s in r.First.Concat(r.Ground).Concat(r.Rest))
            {
                var l = new List<(int, int)>();
                if (s.X1 != int.MinValue)
                    for (int cx = Math.Max(0, s.X0 / cs); cx <= Math.Min(mx, s.X1 / cs); cx++)
                        for (int cz = Math.Max(0, s.Z0 / cs); cz <= Math.Min(mz, s.Z1 / cs); cz++)
                        {
                            l.Add((cx, cz));
                            if (r.Columns.ContainsKey((cx, cz))) continue;
                            var c = r.Columns[(cx, cz)] = new SiteColumn { Cx = cx, Cz = cz };
                            r.Wanted.Add(c);
                        }
                s.Columns = l.ToArray();
            }
            foreach (var s in r.Ground) r.GroundAt[s.Columns[0]] = s;
            // kept from the start, all of them: see KeepColumn
            foreach (var c in r.Wanted)
            {
                KeepColumn(c.Cx, c.Cz);
                sunColumns.Add((c.Cx, c.Cz));
                if (!Loaded(c)) continue;
                c.In = true; r.ColumnsIn++; r.Had++;
            }
            r.LastColumnMs = api.World.ElapsedMilliseconds;
            sunLeft = null;   // (a check under way begins again after this run)
            StartWrites();
            if (writes != null && record != null) writes.Floor = Math.Max(0, record.Y0 - 1) / cs;
            r.Listener = api.Event.RegisterGameTickListener(RunTick, 1);
        }

        bool Loaded(SiteColumn c) => api.WorldManager.GetChunk(c.Cx, api.WorldManager.MapSizeY / GlobalConstants.ChunkSize - 1, c.Cz) != null;

        void RunTick(float dt)
        {
            var r = run;
            if (r == null) return;
            try
            {
                var sw = Stopwatch.StartNew();
                FetchColumns(r);
                while (sw.ElapsedMilliseconds < TickBudgetMs && OneStep(r)) { }
                writes?.SendBlocks();
                double ms = sw.Elapsed.TotalMilliseconds;
                r.Ticks++; r.WorkMs += ms; r.LongestMs = Math.Max(r.LongestMs, ms);
                TellProgress(r);
                if (r.FirstDone < r.First.Count || r.GroundDone < r.Ground.Count || r.RestDone < r.Rest.Count) return;
                EndRun(r);
                LogTimes(r);
                r.Finished?.Invoke();
            }
            catch (Exception e)
            {
                EndRun(r);
                api.Logger.Error("Real World Asset Pack: {0} build failed: {1}", KindCode, e);
                Say(r.Plr, Msg(r.Plr, "failed"));
            }
        }

        void EndRun(SiteRun r)
        {
            api.Event.UnregisterGameTickListener(r.Listener);
            if (writes != null) { writes.SendBlocks(); writes.SinceEnd = Stopwatch.StartNew(); }
            run = null; busy = false;
            StopLevelling();
            ClearFalling();
            // with the site's own writes the columns stay until their light is done (WritesTick)
            if (writes == null) { LetGroundFall(); ReleaseColumns(); sunColumns.Clear(); }
        }

        /// <summary>Asks for the next chunk columns, a few dozen ahead of what has come in: they are generated together, which is
        /// several times as fast as one after the other, and the server's queue stays short. They go the way a teleport's do, which
        /// makes a column only when it is not there (the ordinary way could make one a second time that loaded meanwhile).</summary>
        void FetchColumns(SiteRun r)
        {
            long now = api.World.ElapsedMilliseconds;
            for (int i = r.Waiting.Count - 1; i >= 0; i--)
            {
                if (!Loaded(r.Waiting[i])) continue;
                r.Waiting[i].In = true; r.Waiting.RemoveAt(i);
                r.ColumnsIn++; r.LastColumnMs = now; r.Tries = 0; r.LastInS = r.Clock.Elapsed.TotalSeconds;
            }
            if (r.Waiting.Count > 0 && now - r.LastColumnMs > ColumnPatienceMs)
            {
                r.LastColumnMs = now;
                if (++r.Tries > ColumnTries)
                {
                    foreach (var c in r.Waiting) { c.Given = true; Warn($"the chunk column {c.Cx} {c.Cz} (x {c.Cx * GlobalConstants.ChunkSize}, z {c.Cz * GlobalConstants.ChunkSize}) would not load: nothing is built there"); }
                    r.Waiting.Clear();
                }
                else foreach (var c in r.Waiting) api.WorldManager.LoadChunkColumnPriority(c.Cx, c.Cz, new ChunkLoadOptions());
            }
            if (r.Waiting.Count > ColumnsAhead / 2) return;
            while (r.NextWanted < r.Wanted.Count && r.Waiting.Count < ColumnsAhead)
            {
                var c = r.Wanted[r.NextWanted++];
                if (c.In) continue;
                if (Loaded(c)) { c.In = true; r.ColumnsIn++; continue; }
                if (r.Waiting.Count == 0) r.LastColumnMs = now;
                r.Waiting.Add(c); c.Asked = true;
                api.WorldManager.LoadChunkColumnPriority(c.Cx, c.Cz, new ChunkLoadOptions());
            }
        }

        static bool Here(SiteRun r, int cx, int cz) => !r.Columns.TryGetValue((cx, cz), out var c) || c.In || c.Given;

        /// <summary>Does the next thing that can be done now; false when all waits for chunks.</summary>
        bool OneStep(SiteRun r)
        {
            if (r.FirstDone < r.First.Count)
            {
                foreach (var s in r.First)
                {
                    if (s.Done || s.Columns.Any(c => !Here(r, c.cx, c.cz))) continue;
                    Run(r, s); s.Done = true;
                    if (++r.FirstDone == r.First.Count) r.AfterFirst?.Invoke();
                    return true;
                }
                return false;
            }
            if (r.RestDone < r.Rest.Count)
            {
                var s = r.GoingStep ?? NextStep(r);
                if (s != null)
                {
                    r.GoingStep = null;
                    if (Run(r, s)) { s.Done = true; r.RestDone++; }
                    else r.GoingStep = s;
                    return true;
                }
            }
            if (r.GroundDone < r.Ground.Count)
                foreach (var s in r.Ground)
                {
                    if (s.Done) continue;
                    // with the columns beside it, so the light runs on across their edges
                    var (cx, cz) = s.Columns[0]; bool all = true;
                    for (int dx = -1; dx <= 1 && all; dx++) for (int dz = -1; dz <= 1 && all; dz++) all = Here(r, cx + dx, cz + dz);
                    if (!all) continue;
                    Run(r, s); s.Done = true; r.GroundDone++;
                    return true;
                }
            return false;
        }

        /// <summary>The next step of what stands on the ground that can be done now: the first in the queue, or one further on that is
        /// well away from all those before it that still wait (so neither sees what the other did). A step with no box of its own
        /// waits for all before it, and none passes it.</summary>
        static SiteStep NextStep(SiteRun r)
        {
            while (r.Rest[r.RestFrom].Done) r.RestFrom++;
            r.Passed.Clear();
            for (int i = r.RestFrom, n = 0; i < r.Rest.Count && n < LookAhead; i++)
            {
                var s = r.Rest[i];
                if (s.Done) continue;
                n++;
                if (s.X1 == int.MinValue) return r.Passed.Count == 0 && CanStand(r, s) ? s : null;
                bool apart = true;
                foreach (var q in r.Passed)
                    if (s.X0 <= q.X1 + StepReach && s.X1 >= q.X0 - StepReach && s.Z0 <= q.Z1 + StepReach && s.Z1 >= q.Z0 - StepReach) { apart = false; break; }
                if (apart && CanStand(r, s)) return s;
                r.Passed.Add(s);
            }
            return null;
        }

        /// <summary>Whether a step's chunks are in and the ground it stands on is done.</summary>
        static bool CanStand(SiteRun r, SiteStep s)
        {
            if (s.X1 == int.MinValue) return r.GroundDone == r.Ground.Count;
            foreach (var (cx, cz) in s.Columns) if (!Here(r, cx, cz)) return false;
            if (r.GroundDone == r.Ground.Count) return true;
            int cs = GlobalConstants.ChunkSize;
            for (int cx = Math.Max(0, s.X0 - GroundReach) / cs; cx <= (s.X1 + GroundReach) / cs; cx++)
                for (int cz = Math.Max(0, s.Z0 - GroundReach) / cs; cz <= (s.Z1 + GroundReach) / cs; cz++)
                    if (r.GroundAt.TryGetValue((cx, cz), out var g) && !g.Done) return false;
            return true;
        }

        /// <summary>Runs a step, or the next part of one in parts; true when it is done. A step that fails is left as it is.</summary>
        bool Run(SiteRun r, SiteStep s)
        {
            long t0 = Stopwatch.GetTimestamp();
            bool done = true;
            if (writes is { } w) RealWorld.ClimateRules.TreeRoster.GrowWith = (() => w.Bulk(true), w.Blocks);
            try
            {
                if (s.Parts == null) s.Do();
                else
                {
                    r.Going ??= s.Parts();
                    done = !r.Going.MoveNext();
                }
            }
            catch (Exception e) { Warn($"step {s.Name} at {s.X0} {s.Z0} failed: {e.Message}"); api.Logger.Error("[{0}] step {1} failed: {2}", KindCode, s.Name, e); }
            finally { RealWorld.ClimateRules.TreeRoster.GrowWith = null; }
            if (done) r.Going = null;
            double ms = (Stopwatch.GetTimestamp() - t0) * 1000.0 / Stopwatch.Frequency;
            // "tree coast" and "tree steppe" are one kind of step
            string kind = s.Name; int sp = kind.LastIndexOf(' ');
            if (sp > 0 && site != null && site.Habs.Any(h => h.Code == kind.Substring(sp + 1))) kind = kind.Substring(0, sp);
            r.Cost.TryGetValue(kind, out var c);
            r.Cost[kind] = (c.n + (done ? 1 : 0), c.ms + ms, Math.Max(c.max, ms));
            return done;
        }

        /// <summary>A line at each quarter.</summary>
        void TellProgress(SiteRun r)
        {
            static double Part(int n, int of) => of == 0 ? 1 : n / (double)of;
            double build = r.Rest.Count == 0 ? 1 : 0.35 * Part(r.ColumnsIn, r.Columns.Count) + 0.15 * Part(r.GroundDone, r.Ground.Count) + 0.5 * Part(r.RestDone, r.Rest.Count);
            double first = r.First.Count == 0 ? 0 : r.Rest.Count == 0 ? 1 : 0.3;
            int q = (int)((first * Part(r.FirstDone, r.First.Count) + (1 - first) * build) * 4 + 1e-6);
            if (q <= r.Told || q >= 4) return;
            r.Told = q;
            Say(r.Plr, Msg(r.Plr, r.Progress, q * 25));
            api.Logger.Notification("[{0}] {1} %: {2} of {3} chunk columns in, {4} of {5} ground steps, {6} of {7} others", KindCode, q * 25, r.ColumnsIn, r.Columns.Count, r.GroundDone, r.Ground.Count, r.RestDone, r.Rest.Count);
        }

        /// <summary>What the build cost, in the server's log.</summary>
        void LogTimes(SiteRun r)
        {
            string F(double x) => x.ToString("0.0", System.Globalization.CultureInfo.InvariantCulture);
            api.Logger.Notification("[{0}] time: {1} s in {2} ticks, {3} s of work, longest {4} ms; {5} chunk columns, {6} of them loaded before, the last in after {7} s; {8} laid as they were made in {9} ms{10}", KindCode,
                F(r.Clock.Elapsed.TotalSeconds), r.Ticks, F(r.WorkMs / 1000), F(r.LongestMs), r.Columns.Count, r.Had, F(r.LastInS), r.Rest.Count > 0 ? levelled : 0, r.Rest.Count > 0 ? levelTicks * 1000 / Stopwatch.Frequency : 0, r.Planned);
            foreach (var part in r.Cost.OrderByDescending(c => c.Value.ms).Select(c => $"{c.Key} {c.Value.n} x, {F(c.Value.ms)} ms (longest {F(c.Value.max)})").Chunk(8))
                api.Logger.Notification("[{0}] time by step: {1}", KindCode, string.Join("; ", part));
        }

        // ------------------------------------------------------------------ what is written, on its way to the players (ZooWrites.cs)

        SiteWrites writes;
        long writesListener;
        Action whenLit;
        /// <summary>The longest wait for the light of a finished site before its player is told.</summary>
        const int LitPatienceMs = 60000;

        /// <summary>Does something once the light of what was built is out: until then its rooms are still dark for the players.</summary>
        void WhenLit(Action then)
        {
            if (writes == null) { then(); return; }
            whenLit += then;
            api.Event.RegisterCallback(_ => { if (whenLit == then) Lit(); }, LitPatienceMs);
        }

        void Lit()
        {
            var then = whenLit; whenLit = null;
            if (!closed) then?.Invoke();
        }

        void StartWrites()
        {
            if (writes != null) return;
            try { writes = NewWrites(); }
            catch (Exception e) { api.Logger.Warning("[{0}] building with the game's own block updates: {1}", KindCode, e.Message); return; }
            writesListener = api.Event.RegisterGameTickListener(WritesTick, 20);
        }

        // apart, so that a game version without one of the types used there fails inside the try above
        [System.Runtime.CompilerServices.MethodImpl(System.Runtime.CompilerServices.MethodImplOptions.NoInlining)]
        SiteWrites NewWrites() => new(api);

        /// <summary>Sends the light of the finished chunks, during the build and after it until all are out.</summary>
        void WritesTick(float dt)
        {
            if (writes is not { } w) return;
            var sw = Stopwatch.StartNew();
            bool all = false;
            try { if (run == null) w.SendBlocks(); all = w.SendLit(); }
            catch (Exception e) { api.Logger.Error("[{0}] sending the light failed: {1}", KindCode, e); all = true; }
            bool late = run == null && w.SinceEnd?.ElapsedMilliseconds > LightPatienceMs;
            if (!all && !late) { w.SendMs += sw.Elapsed.TotalMilliseconds; return; }
            if (run != null || closed) return;
            if (late) api.Logger.Warning("[{0}] the light is not done after {1} s ({2} jobs left, {3} chunks to send, {4} chunk columns to look over): its land is let go", KindCode, LightPatienceMs / 1000, w.LightLeft, w.Unsent, sunLeft?.Count ?? sunColumns.Count);
            else
                try
                {
                    // when all light is done, and again when that of the columns put right has gone out
                    if (sunLeft is not { Count: 0 }) { if (!CheckSun(w) || w.Unsent > 0) return; }
                }
                catch (Exception e) { api.Logger.Error("[{0}] looking over the light failed: {1}", KindCode, e); }
            api.Logger.Notification("[{0}] light: {1} of {2} chunk columns looked over, {3} were dark and lit again, {4} still dark", KindCode, sunSeen, sunColumns.Count, sunDark, sunStill);
            api.Event.UnregisterGameTickListener(writesListener);
            api.Logger.Notification("[{0}] sent: {1} blocks in {2} updates, the light of {3} chunks, the last {4} s after the end; {5} light jobs", KindCode, w.BlocksSent, w.Packets, w.ChunksSent, (w.SinceEnd?.Elapsed.TotalSeconds ?? 0).ToString("0.0", System.Globalization.CultureInfo.InvariantCulture), w.Jobs);
            writes = null; sunLeft = null; sunColumns.Clear();
            LetGroundFall();
            ReleaseColumns();
            Lit();
        }

        // ---- the site's chunk columns stay loaded while it builds. A column the server unloads between two steps is queued
        // for saving, and the next step's load request can be served before that save is written: the column was never
        // saved before, so it is generated afresh and every block the build put there is lost (rig runs 3 and 4,
        // 2026-12-15: one chunk column of the south row back to bare sandstone, its signs with no room). Kept columns are
        // never unloaded; they are let go when the build has ended and its light is done, and unload normally from then on. (The light
        // thread is some 20 s behind the blocks, and passes over chunks that are gone: let go with the last block, columns past the
        // player's view were saved black, 2026-12-19.) All are put on the list at the start, before any is asked for: the chunk
        // thread reads it.
        HashSet<long> forcedColumns;
        bool forcedLookedUp;
        readonly HashSet<long> siteKept = new();
        /// <summary>How many of the sites hold each column: the zoo and the museum may share one.</summary>
        static readonly Dictionary<long, int> kept = new();

        /// <summary>Finds the server's list of chunk columns that stay loaded (an internal field: the public load option does not
        /// let go of a column again without unloading it). False when this game version has no such field.</summary>
        bool FindForcedColumns()
        {
            if (!forcedLookedUp)
            {
                forcedLookedUp = true;
                forcedColumns = api.World.GetType().GetField("forceLoadedChunkColumns",
                    System.Reflection.BindingFlags.Instance | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic)?.GetValue(api.World) as HashSet<long>;
                if (forcedColumns == null) api.Logger.Warning("[{0}] the server's kept-loaded chunk list was not found: the site cannot be built (it would lose blocks where a chunk unloads)", KindCode);
            }
            return forcedColumns != null;
        }

        void KeepColumn(int cx, int cz)
        {
            if (!FindForcedColumns()) return;
            long idx = api.WorldManager.MapChunkIndex2D(cx, cz);
            if (siteKept.Contains(idx)) return;
            kept.TryGetValue(idx, out int n);
            if (!forcedColumns.Add(idx) && n == 0) return;   // kept by someone else, who lets it go
            kept[idx] = n + 1; siteKept.Add(idx);
        }

        void ReleaseColumns()
        {
            foreach (long idx in siteKept)
            {
                if (kept.TryGetValue(idx, out int n) && n > 1) { kept[idx] = n - 1; continue; }
                kept.Remove(idx); forcedColumns?.Remove(idx);
            }
            siteKept.Clear();
        }
    }
}
