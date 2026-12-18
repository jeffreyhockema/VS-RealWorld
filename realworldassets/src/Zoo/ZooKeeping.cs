using System;
using System.Linq;
using RealWorldAssets.Birds;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Config;
using Vintagestory.API.MathTools;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// What outlives a build: the aviaries' birds, which the save does not keep (EntityBird.StoreWithChunk is false: wild birds come
    /// and go), so they are put back from the zoo's record whenever their aviary's chunks load; and the animals of a zoo that is
    /// gone, which are removed when the clearing reaches their chunks or, at the latest, when they load.
    /// </summary>
    public sealed partial class ZooBuilder
    {
        /// <summary>A bird the build put in an aviary, into the record.</summary>
        void Recorded(double[] cage, int y, string code, Perch p, Entity bird)
        {
            if (record == null || bird == null) return;
            var av = record.Aviaries.LastOrDefault();
            if (av == null || !av.Cage.SequenceEqual(cage)) record.Aviaries.Add(av = new AviaryRecord { Cage = cage, Y = y, Stocked = true });
            av.Birds.Add(new AviaryBird { Code = code, Kind = p.Kind, X = p.Pos.X, Y = p.Pos.Y, Z = p.Pos.Z, Height = p.Height, FaceYaw = float.IsNaN(p.FaceYaw) ? null : p.FaceYaw, EntityId = bird.EntityId });
        }

        /// <summary>Puts the birds back into each aviary whose chunks have loaded since it was last stocked. Once a load, so a bird
        /// that dies stays gone until then.</summary>
        void RestockAviaries()
        {
            if (busy || record.Unfinished == "clearing" || BirdsMod.Population == null) return;
            foreach (var av in record.Aviaries)
            {
                if (!Loaded(av)) { av.Stocked = false; continue; }
                if (av.Stocked) continue;
                av.Stocked = true;
                int n = 0;
                foreach (var b in av.Birds)
                {
                    if (b.EntityId != 0 && api.World.LoadedEntities.TryGetValue(b.EntityId, out var there) && there.Alive) continue;
                    var perch = new Perch { Kind = b.Kind, Pos = new Vec3d(b.X, b.Y, b.Z), Height = b.Height, FaceYaw = b.FaceYaw ?? float.NaN };
                    var bird = BirdsMod.Population.SpawnCaptive(new AssetLocation(b.Code), perch, av.Cage);
                    if (bird == null) continue;
                    b.EntityId = bird.EntityId;
                    n++;
                }
                if (n > 0) api.Logger.Notification("[zoo] aviary at {0:0} {1} {2:0}: {3} birds back in", av.Cage[0], av.Y, av.Cage[1], n);
            }
        }

        bool Loaded(AviaryRecord av)
        {
            int cs = GlobalConstants.ChunkSize;
            for (int cx = (int)av.Cage[0] / cs; cx <= (int)av.Cage[2] / cs; cx++)
                for (int cz = (int)av.Cage[1] / cs; cz <= (int)av.Cage[3] / cs; cz++)
                    if (Read.GetChunkAtBlockPos(new BlockPos(cx * cs, av.Y, cz * cs)) == null) return false;
            return true;
        }

        /// <summary>Removes the zoo's loaded animals, birds and statues: all, or those in a box of columns. An animal a player has
        /// made their own stays.</summary>
        int KillZooAnimals((int x1, int z1, int x2, int z2)? box)
        {
            int n = 0;
            foreach (var e in api.World.LoadedEntities.Values.ToList())
            {
                if (e.WatchedAttributes?.GetBool("rwzoo") != true || Owned(e)) continue;
                if (box is { } b && (e.Pos.X < b.x1 || e.Pos.X >= b.x2 + 1 || e.Pos.Z < b.z1 || e.Pos.Z >= b.z2 + 1)) continue;
                e.Die(EnumDespawnReason.Removed);
                n++;
            }
            return n;
        }

        static bool Owned(Entity e) => e.WatchedAttributes.HasAttribute("ownedby") || e.Code?.Path.Contains("tamed") == true;

        /// <summary>A zoo animal with no zoo: none is recorded, or the recorded one is elsewhere.</summary>
        bool LeftOver(Entity e)
        {
            if (busy || recordUnread || Owned(e)) return false;
            return record == null || !InZoo(record, e) && (record.Previous == null || !InZoo(record.Previous, e));
        }

        static bool InZoo(ZooRecord r, Entity e) =>
            e.Pos.X >= r.X1 - WildFreeRadius && e.Pos.X <= r.X2 + 1 + WildFreeRadius && e.Pos.Z >= r.Z1 - WildFreeRadius && e.Pos.Z <= r.Z2 + 1 + WildFreeRadius;
    }
}
