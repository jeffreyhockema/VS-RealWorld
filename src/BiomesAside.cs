using System;
using System.Linq;
using HarmonyLib;
using Vintagestory.API.Server;

namespace RealWorld
{
    /// <summary>
    /// The Biomes mod in a Real World world. Biomes divides a map into realms (nearctic, palearctic, afrotropic ...) and lets each
    /// animal, tree and plant grow only in its own. A Real World world is one real place, whose plants and animals come from the
    /// real map, and whose realm by Biomes' reckoning would be a belt of Eurasia: nearly all of it would be shut out. So Biomes
    /// stays out of the way here: what it hooked into the game when the server started is taken off again. In ordinary worlds it works
    /// as ever (it hooks itself in again at each world's start), and Real World: Flora &amp; Fauna brings its realms for them.
    /// </summary>
    static class BiomesAside
    {
        /// <summary>Its mod id, which is also its Harmony id.</summary>
        const string Id = "biomes";

        /// <summary>Call after Biomes' own StartServerSide (execute order 0.1) and only in a Real World world.</summary>
        public static void Step(ICoreServerAPI api)
        {
            if (!api.ModLoader.IsModEnabled(Id)) return;
            try
            {
                int before = Count();
                new Harmony("realworld.biomes").UnpatchAll(Id);
                int after = Count();
                if (before == 0) api.Logger.Warning("Real World: the Biomes mod is installed, but this version of it does not hook into the game as Real World knows; if animals or plants are missing here, turn it off for Real World worlds.");
                else if (after > 0) api.Logger.Warning("Real World: {0} of the Biomes mod's {1} hooks could not be taken off; if animals or plants are missing here, turn it off for Real World worlds.", after, before);
                else api.Logger.Notification("Real World: the Biomes mod is installed and stays out of this world: its animals and plants are the real place's ({0} of its hooks taken off; ordinary worlds keep them).", before);
            }
            catch (Exception e) { api.Logger.Warning("Real World: the Biomes mod could not be kept out of this world ({0}); if animals or plants are missing here, turn it off for Real World worlds.", e.Message); }
        }

        static int Count() => Harmony.GetAllPatchedMethods().Count(m => Harmony.GetPatchInfo(m)?.Owners.Contains(Id) == true);
    }
}
