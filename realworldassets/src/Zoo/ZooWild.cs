using System;
using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The zoo's animals and the wild ones around it (docs/zoo/DESIGN.md section 7):
    /// <list type="bullet">
    /// <item><b>Calm stock.</b> A zoo animal acts as if nobody were there: every AI task aimed at another entity (fleeing from a
    /// visitor, stalking, attacking, staring, following) is taken out of its task list on spawn and again whenever it loads, so
    /// it only wanders, idles, grazes, eats and sleeps. The pinnipeds' run-to-the-sea task goes too, and their haul-out ignores
    /// visitors (PinnipedTasks). Captive birds already ignore players (the bird brain's captive mode).</item>
    /// <item><b>The wild-free zone.</b> No natural animal lives within <see cref="WildFreeRadius"/> blocks of the zoo site: the
    /// spawner's tries there are refused (OnTrySpawnEntity), and every 3 s (with the keeper) loaded wild animals inside are
    /// removed. Players' animals (tamed, owned, bred), traders and other people, monsters, butterflies and our wild birds (the bird
    /// population spawns none there; one flying over leaves on its own) are left alone, and so is anything that comes into being
    /// inside the zone after the spawner refused it there: an animal spawned by command (/entity spawnat), from a creature item
    /// or by a mod is marked <c>rwzoovisitor</c> as it spawns and stays (natural spawns there never get that far; worldgen's
    /// animals are loaded with their chunk, not spawned, so they are still cleared; the worldgen's tries to place them are refused
    /// like the spawner's, from the worldgen thread).</item>
    /// </list>
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>How far past the zoo site's edge (blocks) natural animals are cleared.</summary>
        public const int WildFreeRadius = 64;

        int wildRemoved;

        /// <summary>Forgets the zoo when the world closes (<see cref="InWildFreeZone"/> would go on answering for it).</summary>
        public static void Release()
        {
            foreach (var b in all) b.closed = true;   // a plan thread still at work stops
            all.Clear();
            kept.Clear();
            StopLevelling();
            UnpatchGround();
        }

        /// <summary>Whether a spot lies in the zoo's wild-free zone (the site and <see cref="WildFreeRadius"/> round it). For other
        /// spawners (the bird population) to skip it.</summary>
        public static bool InWildFreeZone(double x, double z)
        {
            foreach (var b in all) if (b.InMyWildFreeZone(x, z)) return true;
            return false;
        }

        /// <summary>This site's own wild-free zone: the museum, indoors, keeps only its lawn clear.</summary>
        bool InMyWildFreeZone(double x, double z)
        {
            var r = record;
            if (r == null || r.Kind != "site") return false;
            int m = Museum ? 8 : WildFreeRadius;
            return x >= r.X1 - m && x <= r.X2 + 1 + m && z >= r.Z1 - m && z <= r.Z2 + 1 + m;
        }

        void InitWild()
        {
            if (all.Count == 0)
            {
            // the spawner's tries come from the worldgen thread too (the creatures of a new chunk), so RefuseWildSpawn and
            // InWildFreeZone only read the record, which is not changed once published
            api.Event.OnTrySpawnEntity += RefuseWildSpawn;
            api.Event.OnEntitySpawn += MarkVisitor;
            }
            all.Add(this);
        }

        /// <summary>An animal that spawns inside the zone got past <see cref="RefuseWildSpawn"/>, so someone put it there on
        /// purpose (a command, a creature item, a mod): it is not cleared.</summary>
        void MarkVisitor(Entity e)
        {
            try
            {
                if (e?.WatchedAttributes == null || !InWildFreeZone(e.Pos.X, e.Pos.Z) || !IsWild(e)) return;
                e.WatchedAttributes.SetBool("rwzoovisitor", true);
            }
            catch { }
        }

        bool RefuseWildSpawn(IBlockAccessor ba, ref EntityProperties properties, Vec3d pos, long herdId)
        {
            if (pos == null || properties?.Code == null || !InWildFreeZone(pos.X, pos.Z)) return true;
            // the zoo's own animals are spawned directly, never through the spawner; only monsters (dark spawns) still may
            var rt = properties.Server?.SpawnConditions?.Runtime;
            return rt != null && rt.MaxLightLevel < 8 && properties.Server.SpawnConditions.Worldgen == null;
        }

        /// <summary>A natural animal to clear: alive, an animal (AI or bird brain), not the zoo's, not a player's, not a person.</summary>
        static bool IsWild(Entity e)
        {
            // wild birds are left to fly through: the bird population spawns none in the zone (InWildFreeZone), and one passing
            // over leaves on its own (popping it away looks worse)
            if (e is not EntityAgent || e is EntityPlayer || e is EntityHumanoid || e is EntityButterfly || e is RealWorldAssets.Birds.Entities.EntityBird || !e.Alive) return false;
            var wa = e.WatchedAttributes;
            if (wa == null || wa.GetBool("rwzoo") || wa.GetBool("rwzoovisitor")) return false;
            if (wa.HasAttribute("ownedby") || wa.GetInt("generation") > 0 || wa.HasAttribute("domesticationstatus")) return false;
            string path = e.Code?.Path ?? "";
            if (path.Contains("tamed")) return false;
            var rt = e.Properties?.Server?.SpawnConditions?.Runtime;
            if (rt != null && rt.MaxLightLevel < 8 && e.Properties.Server.SpawnConditions.Worldgen == null) return false;   // a monster
            var bs = e.SidedProperties?.Behaviors;
            return bs != null && bs.Any(b => b.PropertyName() == "taskai");
        }

        /// <summary>The 3 s sweep of the wild-free zone (from the keeper's tick).</summary>
        void WildTick()
        {
            if (record == null || record.Kind != "site" || busy) return;
            foreach (var e in api.World.LoadedEntities.Values.ToList())
            {
                if (!InMyWildFreeZone(e.Pos.X, e.Pos.Z) || !IsWild(e)) continue;
                e.Die(EnumDespawnReason.Removed);
                wildRemoved++;
            }
        }

        /// <summary>Takes every entity-aimed AI task out of a zoo animal's task list (see the class notes).</summary>
        static void Calm(Entity e)
        {
            try
            {
                var tm = e?.GetBehavior<EntityBehaviorTaskAI>()?.TaskManager;
                if (tm == null) return;
                var gone = tm.AllTasks.Where(t => t is AiTaskBaseTargetable || t is AiTaskBaseTargetableR || t is AiTaskPinnipedToSea).ToList();
                if (gone.Count == 0) return;
                tm.StopTasks();
                foreach (var t in gone) tm.RemoveTask(t);
            }
            catch { }
        }
    }
}
