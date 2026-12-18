using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>/rw zoo build|clear|list|tp: a test zoo of habitat plots holding every asset of the mod, to walk through in creative mode.</summary>
    public static class ZooCommands
    {
        public static void Register(ICoreServerAPI api, Vintagestory.API.Common.IChatCommand rw)
        {
            var zoo = new ZooBuilder(api);
            var p = api.ChatCommands.Parsers;
            rw.BeginSubCommand("zoo")
                .WithDescription("Test zoo: habitat plots with every tree, plant, block, animal and bird of the mod (/rw zoo build|clear|list|tp)")
                .RequiresPrivilege(Privilege.controlserver)
                .BeginSubCommand("build")
                    .WithDescription("/rw zoo build: the whole zoo site ahead of you (shows the area it will flatten; then /rw zoo build confirm within 30 s). /rw zoo build <habitat> [context]: one habitat plot, built at once with no confirm (context adds its vanilla animals).")
                    .RequiresPlayer()
                    .WithArgs(p.OptionalWord("habitat"), p.OptionalWord("context"))
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(zoo.Start(plr, args[0] as string, (args[1] as string) == "context" || (args[0] as string) == "context"))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
                .BeginSubCommand("check")
                    .WithDescription("The escape check: every loaded zoo enclosure animal is inside its enclosure")
                    .HandleWith(_ => TextCommandResult.Success(zoo.Check()))
                .EndSubCommand()
                .BeginSubCommand("probe")
                    .WithDescription("A test stand south of you: a front sign, plaque panels at three font sizes, an invisible collider column (zoo design checks)")
                    .RequiresPlayer()
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(zoo.Probe(plr))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
                .BeginSubCommand("clear")
                    .WithDescription("Remove the last zoo build and the animals and birds it spawned")
                    .HandleWith(_ => TextCommandResult.Success(zoo.Clear()))
                .EndSubCommand()
                .BeginSubCommand("list")
                    .WithDescription("The plots of the last build with their coordinates")
                    .HandleWith(_ => TextCommandResult.Success(zoo.List()))
                .EndSubCommand()
                .BeginSubCommand("tp")
                    .WithDescription("Teleport: /rw zoo tp gate|plaza|overlook|<zone>|<habitat> on the site (see /rw zoo list); on single plots /rw zoo tp <habitat> [entrance|plants|trees|pens|aviary|inside|top]")
                    .RequiresPlayer()
                    .WithArgs(p.Word("habitat"), p.OptionalWord("where"))
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(zoo.Teleport(plr, (string)args[0], args[1] as string))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
            .EndSubCommand();
            // the cheat menu's Extras tab (Real World's RealWorldUi): the same two steps as the commands, as buttons; the
            // commands make their own privilege check (controlserver), so a creative player without it gets their refusal
            var ui = api.ModLoader.GetModSystem<RealWorld.Net.RealWorldUi>();
            ui?.AddMenuButton("zoo-build", "realworldassets:zoo-menu", "realworldassets:zoo-menu-build", "realworldassets:zoo-menu-build-hover", "/rw zoo build");
            ui?.AddMenuButton("zoo-confirm", "realworldassets:zoo-menu", "realworldassets:zoo-menu-confirm", "realworldassets:zoo-menu-confirm-hover", "/rw zoo build confirm");
        }
    }
}
