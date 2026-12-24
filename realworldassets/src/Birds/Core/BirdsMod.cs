using System;
using System.Linq;
using RealWorldAssets.Birds.Brain;
using RealWorldAssets.Birds.Client;
using RealWorldAssets.Birds.Core;
using RealWorldAssets.Birds.Entities;
using RealWorldAssets.Birds.Integration;
using RealWorldAssets.Birds.Spawn;
using RealWorldAssets.Birds.Species;
using RealWorldAssets.Birds.World;
using Vintagestory.API.Client;
using Vintagestory.API.Common;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets.Birds
{
    /// <summary>
    /// The mod's wild birds (docs/birds/README.md; formerly the standalone Birds mod): registrations, species data, config,
    /// population, commands, integrations. They live in every world, Real World's and ordinary ones alike; only the real
    /// latitudes of the species data need a Real World world (an ordinary world's birds go by climate, height, forest and water).
    /// </summary>
    public class BirdsMod : ModSystem
    {
        public const string Domain = "realworldassets";

        // after Real World's own system (0.7), whose land and /rw command this uses
        public override double ExecuteOrder() => 0.8;

        public static SpeciesRegistry Species { get; private set; } = new SpeciesRegistry();
        public static PerchFinder Perches { get; private set; }
        public static WeatherSystemBase Weather { get; private set; }
        public static BirdPopulation Population { get; private set; }
        public static Traffic.SkyTraffic Sky { get; private set; }

        ICoreServerAPI sapi;

        public override void Start(ICoreAPI api)
        {
            api.RegisterEntity("realworldassets.EntityBird", typeof(EntityBird));
            api.RegisterEntityBehaviorClass("realworldassets.birdbrain", typeof(EntityBehaviorBirdBrain));
            api.RegisterEntityBehaviorClass("realworldassets.birdclient", typeof(EntityBehaviorBirdClient));
        }

        public override void AssetsLoaded(ICoreAPI api)
        {
            // Built apart and published once complete. In single player the server and the client both load; the second load
            // of the same files keeps the first one's objects, which the birds already hold.
            var loaded = new SpeciesRegistry();
            loaded.Load(api);
            if (Species.All.Count > 0 && Species.Fingerprint == loaded.Fingerprint) return;
            Species = loaded;
            Mod.Logger.Notification("Real World: Flora & Fauna: birds: {0} species loaded: {1}", loaded.All.Count, string.Join(", ", loaded.Ids));
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            if (api.ModLoader.IsModEnabled("birds"))
            {
                Mod.Logger.Warning("Real World: Flora & Fauna: the standalone Birds mod is installed as well; its birds are the same species, so Flora & Fauna's birds stay off. Remove the Birds mod to use these.");
                return;
            }
            sapi = api;
            BirdsConfig.Current = BirdsConfig.Load(api);
            Brain.Soundscape.Clear();      // a world left and loaded again starts its clock over
            Brain.VoiceStats.Reset(0);
            Brain.PlayerCache.Clear();
            Terrain.ResetKinds();   // block ids belong to the world
            Perches = new PerchFinder(api.World);
            foreach (var sp in Species.All)
                if (sp.Forms.Length > 0 && api.World.GetEntityType(new AssetLocation(Domain, sp.Id + "-" + sp.Forms[0].Code)) is { } type) sp.EyeM = type.EyeHeight;
            Weather = api.ModLoader.GetModSystem<WeatherSystemServer>();
            BiomesGate.Start(api);
            Population = new BirdPopulation(api);
            Sky = new Traffic.SkyTraffic(api);
            BirdsCommands.Register(api);
            ArsenalNoise.Register(api);
            api.Event.ServerRunPhase(EnumServerRunPhase.GameReady, SelfTest);
        }

        public override void StartClientSide(ICoreClientAPI api)
        {
        }

        void SelfTest()
        {
            int missing = 0, types = 0;
            foreach (var sp in Species.All)
            {
                foreach (var f in sp.Forms)
                {
                    var t = sapi.World.GetEntityType(new AssetLocation(Domain, sp.Id + "-" + f.Code));
                    if (t == null) { missing++; sapi.Logger.Warning("[birds] species {0}: no entity type for form {1}", sp.Id, f.Code); }
                    else types++;
                }
            }
            if (Species.All.Count > 0 && missing == 0)
                sapi.Logger.Notification("Birds: self-test OK ({0} species, {1} entity types, wingspan={2}, modernarsenal={3})",
                    Species.All.Count, types, sapi.ModLoader.IsModEnabled("wingspan"), sapi.ModLoader.IsModEnabled("modernarsenal"));
            else
                sapi.Logger.Error("Birds: self-test FAILED ({0} species, {1} missing entity types)", Species.All.Count, missing);
            SoakTest.MaybeStart(sapi);
        }

        public override void Dispose()
        {
            // the statics belong to the server side: in single player the client's instance must not clear them under it
            if (sapi == null) return;
            Perches = null; Weather = null; Population = null; Sky = null;
            Brain.PlayerCache.Clear(); Terrain.ResetKinds(); World.Habitat.Release(); BiomesGate.Release(); ArsenalNoise.Release();
        }
    }
}
