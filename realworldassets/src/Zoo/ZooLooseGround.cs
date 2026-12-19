using System;
using System.Collections.Generic;
using System.Linq;
using HarmonyLib;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// Sand and gravel stay where they are while a site is built or cleared. Vanilla lets a loose block fall when there is nothing
    /// under it at the moment it is placed, and takes it out of the ground at once, though what carries it is written right after
    /// (305 blocks of one zoo, most of them its own shores; 2026-12-19). Away from the player such a block never lands: it hangs
    /// where it began, is saved so, and when its chunk loads again the game empties that place once more, with whatever of the site
    /// stands there by then.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        static Harmony groundPatch;
        /// <summary>The boxes of the sites being worked on now (replaced whole, never changed).</summary>
        static volatile (ZooBuilder by, int x1, int z1, int x2, int z2)[] held = Array.Empty<(ZooBuilder, int, int, int, int)>();
        int keptUp;

        static void PatchGround(ILogger log)
        {
            if (groundPatch != null) return;
            try
            {
                var h = new Harmony("realworldassets.zooground");
                h.Patch(AccessTools.Method(typeof(BlockBehaviorUnstableFalling), nameof(BlockBehaviorUnstableFalling.createFallingBlock)), prefix: new HarmonyMethod(typeof(ZooBuilder), nameof(MayFall)));
                groundPatch = h;
            }
            catch (Exception e) { log.Warning("[zoo] loose ground may fall while a site is built: {0}", e.Message); }
        }

        static void UnpatchGround()
        {
            held = Array.Empty<(ZooBuilder, int, int, int, int)>();
            groundPatch?.UnpatchAll(groundPatch.Id); groundPatch = null;
        }

        static bool MayFall(BlockPos ourPos)
        {
            foreach (var b in held)
                if (ourPos.X >= b.x1 && ourPos.X <= b.x2 && ourPos.Z >= b.z1 && ourPos.Z <= b.z2) { b.by.keptUp++; return false; }
            return true;
        }

        /// <summary>From the start of a run: the site, and the one before it that the run takes away, with their banks.</summary>
        void HoldGround()
        {
            LetGroundFall();
            PatchGround(api.Logger);
            keptUp = 0;
            var mine = new List<(ZooBuilder, int, int, int, int)>();
            for (var r = record; r != null; r = r.Previous) mine.Add((this, r.X1 - SiteMargin, r.Z1 - SiteMargin, r.X2 + SiteMargin, r.Z2 + SiteMargin));
            held = held.Concat(mine).ToArray();
        }

        /// <summary>When the run is over and its last writes are out (the neighbours of a placed block hear of it a little later).</summary>
        void LetGroundFall()
        {
            if (!held.Any(b => b.by == this)) return;
            held = held.Where(b => b.by != this).ToArray();
            if (keptUp > 0) api.Logger.Notification("[{0}] loose ground kept from falling: {1} x", KindCode, keptUp);
        }

        /// <summary>At the end of a run, before its chunks may unload: blocks that hang on the site as if falling, from before the run.</summary>
        void ClearFalling()
        {
            var found = new Dictionary<string, int>();
            foreach (var e in api.World.LoadedEntities.Values.ToList())
            {
                if (e is not EntityBlockFalling f || f.initialPos is not { } p) continue;
                if (!held.Any(b => b.by == this && p.X >= b.x1 && p.X <= b.x2 && p.Z >= b.z1 && p.Z <= b.z2)) continue;
                string code = f.Block?.Code?.ToString() ?? "?";
                found.TryGetValue(code, out int n); found[code] = n + 1;
                e.Die(EnumDespawnReason.Removed);
            }
            if (found.Count > 0) api.Logger.Notification("[{0}] falling blocks taken away: {1}", KindCode, string.Join(", ", found.Select(c => $"{c.Key} {c.Value} x")));
        }
    }
}
