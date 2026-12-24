using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json;
using Vintagestory.API.Common;

namespace RealWorldAssets.Birds.Core
{
    /// <summary>Server options, ModConfig/realworldassets-birds.json. Server only (the clients never read it).</summary>
    public class BirdsConfig
    {
        /// <summary>Farthest a gamebird is placed from a player (BirdPopulation.TrySpawnGame), m.</summary>
        public const double GameSpawnMax = 85;
        public const string FileName = "realworldassets-birds.json";
        public static BirdsConfig Current = new BirdsConfig();

        public int ConfigVersion = 1;

        /// <summary>Master switch for the population system (birds still spawn with /rw birds spawn).</summary>
        public bool Spawning = true;
        /// <summary>Target number of birds around each player (shared between nearby players).</summary>
        public int BirdsPerPlayer = 24;
        /// <summary>Ground gamebirds (quail, grouse, chukar, pheasant, turkey; SpeciesDef.Game) per km2 in their best habitat, counted within 96 m of the
        /// player and not part of BirdsPerPlayer. About vanilla's wild chickens (120 per km2). Scaled by DensityMult.</summary>
        public double GamebirdsPerKm2 = 110;
        /// <summary>Most gamebirds kept within 96 m of one player (0.029 km2: 110 per km2 is 3.2 of them).</summary>
        public int GamebirdsMaxPerPlayer = 12;
        /// <summary>Multiplier on BirdsPerPlayer and on group sizes.</summary>
        public double DensityMult = 1.0;
        /// <summary>Birds despawn beyond this distance from every player.</summary>
        public double DespawnDistance = 128;
        /// <summary>Birds spawn this far from the player [min,max].</summary>
        public double SpawnMin = 32, SpawnMax = 80;

        /// <summary>True: birds take no damage (pure ambience). They still flush.</summary>
        public bool Invulnerable = false;
        /// <summary>Multiplier on every flush distance.</summary>
        public double FlushMult = 1.0;
        /// <summary>Modern Arsenal gunshots and explosions flush birds.</summary>
        public bool ArsenalNoiseFlush = true;
        /// <summary>Multiplier on how often birds sing and call (1 = a song or call every 10 s or so by day, an owl every minute or two at night; 0 = only alarms).</summary>
        public double VoiceFrequency = 1.0;
        /// <summary>Species ids that never spawn naturally (e.g. "mallard").</summary>
        [JsonProperty(ObjectCreationHandling = ObjectCreationHandling.Replace)]
        public List<string> DisabledSpecies = new List<string>();
        /// <summary>species id -> mod ids: the species does not spawn naturally when any of those mods is installed.</summary>
        [JsonProperty(ObjectCreationHandling = ObjectCreationHandling.Replace)]
        public Dictionary<string, List<string>> YieldToMods = new Dictionary<string, List<string>>
        {
            ["mallard"] = new List<string> { "flocks" },
        };

        /// <summary>Raptors (hawks, owls, kestrel; tuning "prey") hunt live animals: stoop, kill, carry off.</summary>
        public bool RaptorsHuntAnimals = true;
        /// <summary>Multiplier on how often they hunt (scales the chance to go for sighted prey and divides the rest between hunts).</summary>
        public double RaptorHuntMult = 1.0;
        /// <summary>Entity code patterns ('*' wildcards, with domain) raptors never take, whatever a species' tuning says.</summary>
        [JsonProperty(ObjectCreationHandling = ObjectCreationHandling.Replace)]   // else the file's entries are added to the defaults, again at every start
        public List<string> RaptorSpareCodes = new List<string>
        {
            "game:chicken-*", "game:hen-*", "game:rooster-*", "game:pig-*", "game:sheep-*", "game:goat-*", "game:*-tame*", "game:*-domestic*",
        };

        /// <summary>Log population decisions (spawns, despawns) to the server log.</summary>
        public bool DebugLog = false;

        /// <summary>Passing sky flocks (Sky/SkyTraffic.cs): migration in spring and fall and commutes to and from roosts. Separate from the ground birds.</summary>
        public bool SkyFlocksEnabled = true;
        /// <summary>Flocks per minute per player at weight 1, summed over the species passing now (a common migrant at its peak is 1); dawn and dusk count more.</summary>
        public double SkyFlockChance = 0.25;
        /// <summary>Target number of sky birds within 160 m of each player (a flock is cut to fit what is left).</summary>
        public int SkyBirdsPerPlayer = 80;
        /// <summary>Most birds in one flock (the real flocks of snow geese run to hundreds).</summary>
        public int SkyMaxFlock = 60;

        public void Sanitize(ILogger log)
        {
            BirdsPerPlayer = Clamp(BirdsPerPlayer, 0, 200, 24, "BirdsPerPlayer", log);
            GamebirdsPerKm2 = Clamp(GamebirdsPerKm2, 0, 2000, 110, "GamebirdsPerKm2", log);
            GamebirdsMaxPerPlayer = Clamp(GamebirdsMaxPerPlayer, 0, 60, 12, "GamebirdsMaxPerPlayer", log);
            DensityMult = Clamp(DensityMult, 0, 10, 1, "DensityMult", log);
            DespawnDistance = Clamp(DespawnDistance, 48, 512, 128, "DespawnDistance", log);
            SpawnMin = Clamp(SpawnMin, 8, 200, 32, "SpawnMin", log);
            SpawnMax = Clamp(SpawnMax, SpawnMin + 8, 256, 80, "SpawnMax", log);
            // a bird spawned out to SpawnMax (a gamebird to GameSpawnMax) must not be past the despawn distance at once
            double needed = Math.Max(SpawnMax, GameSpawnMax) + 16;
            if (DespawnDistance < needed)
            {
                log.Warning("[birds] config DespawnDistance={0} is inside the spawn distance, using {1}", DespawnDistance, needed);
                DespawnDistance = needed;
            }
            FlushMult = Clamp(FlushMult, 0, 10, 1, "FlushMult", log);
            DisabledSpecies ??= new List<string>();
            RaptorHuntMult = Clamp(RaptorHuntMult, 0, 20, 1, "RaptorHuntMult", log);
            RaptorSpareCodes = (RaptorSpareCodes ?? new List<string>()).Distinct().ToList();   // files written by 0.900.0-pre.1 and before hold repeats
            VoiceFrequency = Clamp(VoiceFrequency, 0, 10, 1, "VoiceFrequency", log);
            YieldToMods ??= new Dictionary<string, List<string>>();
            SkyFlockChance = Clamp(SkyFlockChance, 0, 20, 0.25, "SkyFlockChance", log);
            SkyBirdsPerPlayer = Clamp(SkyBirdsPerPlayer, 0, 400, 80, "SkyBirdsPerPlayer", log);
            SkyMaxFlock = Clamp(SkyMaxFlock, 2, 200, 60, "SkyMaxFlock", log);
        }

        static double Clamp(double v, double min, double max, double def, string name, ILogger log)
        {
            if (double.IsNaN(v) || double.IsInfinity(v)) { log.Warning("[birds] config {0} invalid, using {1}", name, def); return def; }
            if (v < min || v > max) { double c = Math.Clamp(v, min, max); log.Warning("[birds] config {0}={1} out of range, using {2}", name, v, c); return c; }
            return v;
        }

        static int Clamp(int v, int min, int max, int def, string name, ILogger log)
        {
            if (v < min || v > max) { int c = Math.Clamp(v, min, max); log.Warning("[birds] config {0}={1} out of range, using {2}", name, v, c); return c; }
            return v;
        }

        /// <summary>Reads the file. Returns null when it cannot be read (the file is left alone), unless <paramref name="keepOnError"/> is false: then defaults.</summary>
        public static BirdsConfig Load(ICoreAPI api, bool keepOnError = false)
        {
            BirdsConfig cfg = null;
            bool parsed = true;
            try { cfg = api.LoadModConfig<BirdsConfig>(FileName); }
            catch (Exception e)
            {
                parsed = false;
                api.Logger.Error("[birds] ModConfig/{0} could not be read ({1}); using defaults and leaving the file alone", FileName, e.Message);
            }
            if (!parsed && keepOnError) return null;
            cfg ??= new BirdsConfig();
            cfg.Sanitize(api.Logger);
            if (parsed)
            {
                // writes new options into old files; a read-only or locked file is no reason to keep the birds off
                try { api.StoreModConfig(cfg, FileName); }
                catch (Exception e) { api.Logger.Warning("[birds] could not write ModConfig/{0} ({1}); the settings read are used", FileName, e.Message); }
            }
            return cfg;
        }
    }
}
