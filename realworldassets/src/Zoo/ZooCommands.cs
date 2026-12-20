using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>/rw zoo build|clear|list|tp and /rw museum ...: the zoo of the mod's animals and habitats, and the museum of its
    /// displays, to walk through. The cheat menu's Extras tab has a button for each.</summary>
    public static class ZooCommands
    {
        public static void Register(ICoreServerAPI api, Vintagestory.API.Common.IChatCommand rw)
        {
            ZooBuilder.RegisterWorldgen(api);
            var zoo = new ZooBuilder(api, SiteKind.Zoo);
            var museum = new ZooBuilder(api, SiteKind.Museum);
            Add(api, rw, zoo, "a zoo of the mod's animals, trees and plants");
            Add(api, rw, museum, "a museum of everything the mod adds");
            // a button a site, pressed twice as the command is given twice, in Real World's cheat menu (its Extras tab) or, in an
            // ordinary world, in the mod's own (FloraMenu); the commands make their own privilege check (controlserver), so a
            // creative player without it gets their refusal
            var land = Land.Of(api);
            land.AddMenuButton("zoo-build", "realworldassets:zoo-menu", "realworldassets:zoo-menu-build", "realworldassets:zoo-menu-build-hover", "/rw zoo build");
            land.AddMenuButton("museum-build", "realworldassets:zoo-menu", "realworldassets:museum-menu-build", "realworldassets:museum-menu-build-hover", "/rw museum build");
        }

        /// <summary>One site's commands: /rw zoo ... and /rw museum ...</summary>
        static void Add(ICoreServerAPI api, Vintagestory.API.Common.IChatCommand rw, ZooBuilder zoo, string what)
        {
            string k = zoo.KindCode;
            var p = api.ChatCommands.Parsers;
            rw.BeginSubCommand(zoo.KindCode)
                .WithDescription($"Builds {what}")
                .RequiresPrivilege(Privilege.controlserver)
                .BeginSubCommand("build")
                    .WithDescription($"Builds the {k} ahead of you: give the command twice. With a habitat's code: only a test plot of that habitat.")
                    .RequiresPlayer()
                    .WithArgs(p.OptionalWord("habitat"), p.OptionalWord("context"))
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(zoo.Start(plr, args[0] as string, (args[1] as string) == "context" || (args[0] as string) == "context"))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
                .BeginSubCommand("check")
                    .WithDescription("Checks that every animal is in its enclosure")
                    .HandleWith(_ => TextCommandResult.Success(zoo.Check()))
                .EndSubCommand()
                .BeginSubCommand("probe")
                    .WithDescription("Places a few test signs in front of you")
                    .RequiresPlayer()
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(zoo.Probe(plr))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
                .BeginSubCommand("clear")
                    .WithDescription($"Removes the {k} and its animals")
                    .HandleWith(args => TextCommandResult.Success(zoo.Clear(args.Caller.Player as IServerPlayer)))
                .EndSubCommand()
                .BeginSubCommand("list")
                    .WithDescription($"Lists the places of the {k}")
                    .HandleWith(_ => TextCommandResult.Success(zoo.List()))
                .EndSubCommand()
                .BeginSubCommand("map")
                    .WithDescription("A new copy of the paper guide map")
                    .RequiresPlayer()
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr ? GuideItems.Copy(api, plr, zoo.Kind) : TextCommandResult.Error("Players only."))
                .EndSubCommand()
                .BeginSubCommand("tp")
                    .WithDescription($"Takes you to a place of the {k}: /rw {k} tp gate, or any place of /rw {k} list")
                    .RequiresPlayer()
                    .WithArgs(p.Word("habitat"), p.OptionalWord("where"))
                    .HandleWith(args => args.Caller.Player is IServerPlayer plr
                        ? TextCommandResult.Success(zoo.Teleport(plr, (string)args[0], args[1] as string))
                        : TextCommandResult.Error("Players only."))
                .EndSubCommand()
            .EndSubCommand();
        }
    }
}
