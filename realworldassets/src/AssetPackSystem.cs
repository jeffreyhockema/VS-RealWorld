using RealWorld;
using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets
{
    /// <summary>
    /// Real World Asset Pack's code: Oregon's wildlife (<see cref="Wildlife"/>). Everything else of the mod is assets, which Real
    /// World reads from every domain (trees, plants, places). Only in Real World worlds: in any other world it only stops our own
    /// animals from spawning, and patches nothing.
    /// </summary>
    public class AssetPackSystem : ModSystem
    {
        // after Real World's own system (0.7), whose /rw command this adds to
        public override double ExecuteOrder() => 0.8;

        public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Server;

        /// <summary>Set once this instance has started a Real World world on the server: only then does it own the statics below.</summary>
        bool started;

        /// <summary>Lets the statics go of the closed world's server and terrain model (a single-player session can open another
        /// world, or a vanilla one, without restarting the game). An instance that never started a world leaves them alone.</summary>
        public override void Dispose()
        {
            if (!started) return;
            started = false;
            DensityPlan.Release(); OwnFauna.Release(); ModFauna.Release();
            Zoo.ZooBuilder.Release();
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            // the pinnipeds' own AI tasks (PinnipedTasks.cs); registered everywhere, an animal spawned by command needs them too
            AiTaskRegistry.Register<AiTaskPinnipedToSea>("pinnipedtosea");
            AiTaskRegistry.Register<AiTaskPinnipedHaulOut>("pinnipedhaulout");
            // holds swimming animals at the surface (FloatAtSurface.cs); server behaviors only, this system is server side
            api.RegisterEntityBehaviorClass("realworldassets.floatatsurface", typeof(EntityBehaviorFloatAtSurface));
            var rw = api.ModLoader.GetModSystem<RealWorldSystem>();
            if (rw == null || !rw.Active)
            {
                // our own animals (cougar, horses, marmots, ...) spawn only in Real World worlds, like the birds: elsewhere their spawn
                // conditions are dropped once the entity types are loaded, so a vanilla world stays vanilla
                api.Event.ServerRunPhase(EnumServerRunPhase.ModsAndConfigReady, () => NoOwnSpawnsOutsideRealWorld(api));
                return;
            }
            started = true;
            api.Event.ServerRunPhase(EnumServerRunPhase.ModsAndConfigReady, () =>
                Mod.Logger.Notification("Real World Asset Pack: wildlife: {0} entity types adjusted (elk, deer, fox, black bear, feral pig, jackrabbit, salmon, trout, wild sheep and goats, our horses, burros, marmots and pikas; installed animal mods' West Coast species let in, the rest shut out).", Wildlife.Apply(api)));
            var rwCommand = api.ChatCommands.Get("rw");
            if (rwCommand == null) { Mod.Logger.Warning("Real World Asset Pack: Real World's /rw command was not found; no /rw wildlife."); return; }
            rwCommand
                .BeginSubCommand("wildlife")
                    .WithDescription("Elk, deer, fox, black bear, pig, jackrabbit, salmon/trout and the animal mods' West Coast species in the loaded world (counts by code and where the nearest is), their spawn climate, and which animal mods are installed")
                    .RequiresPrivilege(Privilege.controlserver)
                    .HandleWith(args => TextCommandResult.Success(Wildlife.Report(api, args.Caller.Pos)))
                .EndSubCommand()
                .BeginSubCommand("plantqa")
                    .WithDescription("Test: a knife cut on our grasses, the scythe's reach, planting and picking camas and wapato, our plants in a flower pot and a planter, and which meals accept our roots and acorns, on a stand in free air beside you that it takes down again (/rw plantqa keep: leaves it; /rw plantqa bushes [radius]: vanilla's wild berry bushes on the ground around you, by fruit); results in the server log as [plantqa]")
                    .RequiresPrivilege(Privilege.controlserver)
                    .RequiresPlayer()
                    .WithArgs(api.ChatCommands.Parsers.OptionalWord("mode"), api.ChatCommands.Parsers.OptionalInt("radius", 96))
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(PlantQa.Run(api, plr, args[0] as string, (int)args[1]))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
                .BeginSubCommand("potfill")
                        .WithDescription("Put a plant block into the flower pot or planter at a position (~ ~ ~-3 works), as /rw potfill <x y z> <blockcode>; a code without a domain is looked up in game: first")
                        .RequiresPrivilege(Privilege.controlserver)
                        .RequiresPlayer()
                        .WithArgs(api.ChatCommands.Parsers.WorldPosition("pos"), api.ChatCommands.Parsers.Word("blockcode"))
                        .HandleWith(args => PlantQa.PotFill(api, (Vec3d)args[0], (string)args[1]))
                .EndSubCommand();
            RigFreeze.Register(api, rwCommand);
            Zoo.ZooCommands.Register(api, rwCommand);
        }

        /// <summary>Drops the worldgen and runtime spawn conditions of every entity type in our domain.</summary>
        void NoOwnSpawnsOutsideRealWorld(ICoreServerAPI api)
        {
            int n = 0;
            foreach (var type in api.World.EntityTypes)
            {
                var sc = type.Server?.SpawnConditions;
                if (type.Code?.Domain != "realworldassets" || sc == null || (sc.Worldgen == null && sc.Runtime == null)) continue;
                sc.Worldgen = null; sc.Runtime = null; n++;
            }
            if (n > 0) Mod.Logger.Notification("Real World Asset Pack: not a Real World world; {0} of our animals will not spawn here.", n);
        }
    }
}
