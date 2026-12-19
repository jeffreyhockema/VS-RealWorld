using System;
using System.Collections.Generic;
using System.Reflection.Emit;
using System.Threading;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.Server;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// Keeps a server that has more than one worldgen thread (servermagicnumbers.json, MaxWorldgenThreads; the game's default is 1)
    /// from shutting itself down while it waits for a slow chunk column. A column asked for at once (/rw tp and the F8 menu's
    /// teleport, a respawn, /rw pregen, the spawn area) is waited for by ServerSystemSupplyChunks.loadChunkAreaBlocking, which
    /// throws "Somehow worldgen has become stuck in an endless loop" and stops the server when 12 seconds pass without progress.
    /// It only counts the steps the chunk thread does itself. With extra threads they do passes 1 to 5, so a column that needs
    /// more than 12 seconds there (the first in a new degree, whose map data is opened and read, on a busy machine) counts as
    /// stuck while it is being made. With one thread every pass counts, and nothing is patched.
    /// The test is made against <see cref="Now"/>: the clock stands still while a worldgen thread is in a pass, and for
    /// <see cref="IdleMs"/> after one. A pass that runs longer than <see cref="PassMs"/> really is stuck: the game's own error then.
    /// </summary>
    public static class ForcedLoadGuard
    {
        const string HarmonyId = "realworld.forcedload";
        /// <summary>The game's own patience (ms) when no thread is working.</summary>
        public const int IdleMs = 12000;
        /// <summary>The longest one pass of one column may take (ms).</summary>
        public const int PassMs = 5 * 60 * 1000;
        static Harmony harmony;
        static int running;
        static long lastStep;

        public static void Patch(ILogger log)
        {
            if (harmony != null || MagicNum.MaxWorldgenThreads <= 1) return;
            running = 0;
            lastStep = Environment.TickCount64;
            var h = new Harmony(HarmonyId);
            try
            {
                var t = AccessTools.TypeByName("Vintagestory.Server.ServerSystemSupplyChunks") ?? throw new TypeLoadException("ServerSystemSupplyChunks");
                var pass = AccessTools.Method(t, "PopulateChunk") ?? throw new MissingMethodException(t.FullName, "PopulateChunk");
                var wait = AccessTools.Method(t, "loadChunkAreaBlocking") ?? throw new MissingMethodException(t.FullName, "loadChunkAreaBlocking");
                h.Patch(pass, prefix: new HarmonyMethod(typeof(ForcedLoadGuard), nameof(PassStart)), finalizer: new HarmonyMethod(typeof(ForcedLoadGuard), nameof(PassEnd)));
                h.Patch(wait, transpiler: new HarmonyMethod(typeof(ForcedLoadGuard), nameof(Transpiler)));
                harmony = h;
            }
            catch (Exception e)
            {
                h.UnpatchAll(HarmonyId);
                log.Warning("Real World: this server has {0} worldgen threads, and the wait for a slow chunk column could not be made safe for that ({1}); if it stops with \"worldgen has become stuck\", set MaxWorldgenThreads to 1 in servermagicnumbers.json.", MagicNum.MaxWorldgenThreads, e.Message);
            }
        }

        public static void Unpatch()
        {
            harmony?.UnpatchAll(HarmonyId);
            harmony = null;
        }

        // The time is written before the count changes, and read after it: the waiting thread asks without a pause, and one that saw
        // "nothing runs" with the time of a step begun long ago would stop the server as that step ends (2026-12-19, Seattle's first
        // column: 13 s and more in one pass).
        static void PassStart(out bool __state)
        {
            __state = true;
            Volatile.Write(ref lastStep, Environment.TickCount64);
            Interlocked.Increment(ref running);
        }

        static void PassEnd(bool __state)
        {
            if (!__state) return;
            Volatile.Write(ref lastStep, Environment.TickCount64);
            Interlocked.Decrement(ref running);
        }

        /// <summary>Whether worldgen is moving: a pass runs that started within <see cref="PassMs"/>, or one began or ended within
        /// <see cref="IdleMs"/>.</summary>
        public static bool Working(int running, long sinceLastStepMs) => sinceLastStepMs <= (running > 0 ? PassMs : IdleMs);

        /// <summary>The clock the wait is measured on: <see cref="Environment.TickCount"/>, or before any deadline while worldgen
        /// is moving.</summary>
        public static int Now()
        {
            int n = Volatile.Read(ref running);   // before the time: see PassStart
            return Working(n, Environment.TickCount64 - Volatile.Read(ref lastStep)) ? int.MinValue : Environment.TickCount;
        }

        /// <summary>The one <c>if (Environment.TickCount &lt;= deadline) continue;</c> reads <see cref="Now"/> instead; the calls
        /// that set the deadline stay. Throws when there is not exactly one, so a changed game is reported, not patched blind.</summary>
        static IEnumerable<CodeInstruction> Transpiler(IEnumerable<CodeInstruction> instructions)
        {
            var tick = AccessTools.PropertyGetter(typeof(Environment), nameof(Environment.TickCount));
            var now = AccessTools.Method(typeof(ForcedLoadGuard), nameof(Now));
            var list = new List<CodeInstruction>(instructions);
            int found = 0;
            for (int i = 0; i + 3 < list.Count; i++)
            {
                if (!list[i].Calls(tick) || list[i + 1].opcode != OpCodes.Conv_I8 || !list[i + 2].IsLdloc()) continue;
                if (list[i + 3].opcode != OpCodes.Ble && list[i + 3].opcode != OpCodes.Ble_S) continue;
                found++;
                list[i] = new CodeInstruction(OpCodes.Call, now).MoveLabelsFrom(list[i]).MoveBlocksFrom(list[i]);
            }
            if (found != 1) throw new InvalidOperationException($"expected one test of the deadline in loadChunkAreaBlocking, found {found}");
            return list;
        }
    }
}
