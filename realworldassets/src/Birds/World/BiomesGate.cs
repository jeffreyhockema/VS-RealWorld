using System;
using System.Collections.Generic;
using System.Collections.Specialized;
using System.Linq;
using System.Reflection;
using RealWorldAssets.Birds.Species;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Birds.World
{
    /// <summary>
    /// The Biomes mod (mods.vintagestory.at/biomes) splits an ordinary world into realms and lets an animal spawn only in the realms its
    /// entity type names (<c>attributes.biorealm</c>). It does that inside the vanilla spawner, which our birds do not go through (BirdPopulation
    /// and SkyTraffic place them), so this asks it instead: whether the realm of a spot is one the species lived in before 1492 (our
    /// tools/assets/biorealms.json table puts the same list on the entity types).
    /// <para>Everything is by reflection, the pack does not reference Biomes' assembly, and every doubt allows the bird: Biomes not installed,
    /// a Real World world (Real World switches Biomes off there), a version without <c>ExternalData.GetBiomeData</c> or
    /// <c>ExternalRegistry.RealmIndexes</c>, a chunk it has not tagged yet, a species without realms. A failure is logged once and turns the
    /// check off. The realm bits of a chunk are cached here (they never change once Biomes has set them), so a spawn try costs a dictionary lookup.</para>
    /// </summary>
    public static class BiomesGate
    {
        const int RealmMask = 0xFFFF;   // Biomes: bits 0-15 of a chunk's data are the realms
        static bool on;
        static ICoreServerAPI sapi;
        static System.Func<BlockPos, object> getData;
        static FieldInfo valueField;
        static IDictionary<string, int> realmIndex;
        static readonly Dictionary<string, int> speciesRealms = new Dictionary<string, int>();
        static readonly Dictionary<long, int> chunkRealms = new Dictionary<long, int>();
        [ThreadStatic] static BlockPos probe;

        /// <summary>True while the check is in force (Biomes is there, the world is an ordinary one, and nothing has gone wrong).</summary>
        public static bool Active => on;

        public static void Start(ICoreServerAPI api)
        {
            Release();
            sapi = api;
            if (!api.ModLoader.IsModEnabled("biomes") || Land.Of(api).RealWorld) return;
            on = true;   // resolved on the first use: Biomes registers itself late in its own start
        }

        public static void Release()
        {
            on = false; sapi = null; getData = null; valueField = null; realmIndex = null;
            speciesRealms.Clear(); chunkRealms.Clear();
        }

        static bool Resolve()
        {
            if (getData != null) return true;
            var asm = AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(a => a.GetName().Name == "Biomes");
            var data = asm?.GetType("Biomes.Api.ExternalData");
            var reg = asm?.GetType("Biomes.Api.ExternalRegistry");
            var get = data?.GetMethod("GetBiomeData", BindingFlags.Public | BindingFlags.Static, null, new[] { typeof(BlockPos) }, null);
            var indexes = reg?.GetProperty("RealmIndexes", BindingFlags.Public | BindingFlags.Static)?.GetValue(null) as IDictionary<string, int>;
            var value = get?.ReturnType.GetField("Value", BindingFlags.Public | BindingFlags.Instance);
            if (get == null || indexes == null || value == null || value.FieldType != typeof(BitVector32))
                throw new MissingMemberException("this version of Biomes has no ExternalData.GetBiomeData / ExternalRegistry.RealmIndexes as expected");
            valueField = value;
            realmIndex = indexes;
            getData = pos => get.Invoke(null, new object[] { pos });
            return true;
        }

        /// <summary>Whether a species may live at a spot as far as Biomes' realms say.</summary>
        public static bool Allows(SpeciesDef sp, Vec3d at)
        {
            if (!on) return true;
            try
            {
                if (!Resolve()) return true;
                int want = RealmsOf(sp);
                if (want == 0) return true;
                int x = (int)Math.Floor(at.X), z = (int)Math.Floor(at.Z);
                long key = ((long)(x >> 5) << 32) ^ (uint)(z >> 5);
                if (!chunkRealms.TryGetValue(key, out int have))
                {
                    var p = probe ??= new BlockPos(0);
                    p.Set(x, 0, z);
                    object bd = getData(p);
                    have = ((BitVector32)valueField.GetValue(bd)).Data & RealmMask;
                    if (have == 0) return true;   // not tagged yet: not cached either
                    if (chunkRealms.Count > 4096) chunkRealms.Clear();
                    chunkRealms[key] = have;
                }
                return (have & want) != 0;
            }
            catch (Exception e)
            {
                on = false;
                sapi?.Logger.Warning("Flora & Fauna: the Biomes mod could not be asked where birds may live ({0}); birds are not kept to its realms.", e.InnerException?.Message ?? e.Message);
                return true;
            }
        }

        /// <summary>The realm bits of a species (its entity type's biorealm attribute); 0 when it names none or Biomes has none of the names.</summary>
        static int RealmsOf(SpeciesDef sp)
        {
            if (speciesRealms.TryGetValue(sp.Id, out int mask)) return mask;
            var form = sp.Forms.Length > 0 ? sp.Forms[0].Code : "adult";
            var type = sapi.World.GetEntityType(new AssetLocation(BirdsMod.Domain, sp.Id + "-" + form));
            var names = type?.Attributes?["biorealm"];
            if (names != null && names.Exists)
                foreach (string name in names.AsArray<string>(new string[0]))
                    if (name != null && realmIndex.TryGetValue(name, out int i)) mask |= 1 << i;
            return speciesRealms[sp.Id] = mask;
        }
    }
}
