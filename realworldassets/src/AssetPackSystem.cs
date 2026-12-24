using Vintagestory.API.Common;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets
{
    /// <summary>
    /// Real World: Flora &amp; Fauna's server side. In a Real World world the assets do most of it: Real World reads the trees,
    /// plants and places of every domain, and here the animals get their real ranges (<see cref="Wildlife"/>). In an ordinary
    /// world (vanilla's, or another world generator's; Real World need not be installed) the mod works like any other flora and
    /// fauna mod: its trees and plants grow beside the world's own in vanilla's "standard" world type (<see cref="Ordinary.OrdinaryFlora"/>;
    /// a world type of another name gets none), its animals live where
    /// their climate is (<see cref="Ordinary.OrdinaryFauna"/>), and nothing of vanilla's is taken away. The birds
    /// (Birds/Core/BirdsMod.cs), the zoo and the museum are in both.
    /// </summary>
    public class AssetPackSystem : ModSystem
    {
        // after Real World's own system (0.7), whose /rw command this adds to
        public override double ExecuteOrder() => 0.8;

        public override bool ShouldLoad(EnumAppSide side) => side == EnumAppSide.Server;

        /// <summary>Set once this instance has started a world on the server: only then does it own the statics below.</summary>
        bool started;

        /// <summary>Lets the statics go of the closed world's server and terrain model (a single-player session can open another
        /// world without restarting the game). An instance that never started a world leaves them alone.</summary>
        public override void Dispose()
        {
            if (!started) return;
            started = false;
            DensityPlan.Release(); OwnFauna.Release(); ModFauna.Release();
            Ordinary.OrdinaryFlora.Release(); Ordinary.OrdinaryFauna.Release();
            Trees.TreeRoster.Unpatch();
            Zoo.ZooBuilder.Release();
        }

        public override void StartServerSide(ICoreServerAPI api)
        {
            // the pinnipeds' own AI tasks (PinnipedTasks.cs); registered everywhere, an animal spawned by command needs them too
            AiTaskRegistry.Register<AiTaskPinnipedToSea>("pinnipedtosea");
            AiTaskRegistry.Register<AiTaskPinnipedHaulOut>("pinnipedhaulout");
            // holds swimming animals at the surface (FloatAtSurface.cs); server behaviors only, this system is server side
            api.RegisterEntityBehaviorClass("realworldassets.floatatsurface", typeof(EntityBehaviorFloatAtSurface));
            started = true;
            var land = Land.Of(api);
            // the mod's own copy of the tree roster (the zoo's and the museum's trees; in an ordinary world the wild ones too)
            Trees.TreeRoster.Init(api, !land.RealWorld);
            if (land.RealWorld)
                api.Event.ServerRunPhase(EnumServerRunPhase.ModsAndConfigReady, () =>
                    Mod.Logger.Notification("Flora & Fauna: wildlife: {0} entity types adjusted (elk, deer, fox, black bear, feral pig, jackrabbit, salmon, trout, wild sheep and goats, our horses, burros, marmots and pikas; installed animal mods' West Coast species let in, the rest shut out).", Wildlife.Apply(api)));
            else
            {
                Mod.Logger.Notification("Flora & Fauna: an ordinary world; our trees, plants, animals and birds live in it beside its own.");
                Ordinary.OrdinaryFlora.Start(api);
                Ordinary.OrdinaryFauna.Start(api, land);
            }
            var rwCommand = RwCommand(api);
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
            Ordinary.Census.Register(api, rwCommand);
            Zoo.ZooCommands.Register(api, rwCommand);
        }

        /// <summary>The /rw command: Real World's in its own worlds; in an ordinary world the mod makes it.</summary>
        internal static IChatCommand RwCommand(ICoreServerAPI api) => api.ChatCommands.Get("rw") ?? api.ChatCommands.Create("rw")
            .WithDescription("Real World: Flora & Fauna: wildlife, birds, the zoo and the museum")
            .RequiresPrivilege(Privilege.chat);
    }
}
