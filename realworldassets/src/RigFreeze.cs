using System.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.Server;
using Vintagestory.GameContent;

namespace RealWorldAssets
{
    /// <summary>
    /// /rw freeze &lt;entity code&gt; [radius]: test helper of the client rig (ShotBot's "freeze"). Holds every loaded animal of that exact type
    /// within the radius (default 96) still: its active AI tasks are stopped (their FinishExecute zeroes the path traverser), the AI
    /// behavior is removed so nothing starts a new walk, and the walk controls and horizontal motion are cleared. "rmbh taskai" alone
    /// leaves a walking animal's controls set, and "stoptask" matches the task's optional "id" field, which no vanilla task has.
    /// </summary>
    static class RigFreeze
    {
        public static void Register(ICoreServerAPI api, IChatCommand rw)
        {
            rw.BeginSubCommand("freeze")
                .WithDescription("Test: hold every animal of an exact entity code (domain:path) within a radius still (tasks stopped, taskai removed, controls cleared); /rw freeze <code> [radius]")
                .RequiresPrivilege(Privilege.controlserver)
                .RequiresPlayer()
                .WithArgs(api.ChatCommands.Parsers.Word("code"), api.ChatCommands.Parsers.OptionalInt("radius", 96))
                .HandleWith(args =>
                {
                    string code = (string)args[0];
                    int radius = (int)args[1];
                    var from = args.Caller.Pos;
                    int n = 0;
                    foreach (var e in api.World.GetEntitiesAround(from, radius, radius, x => x is EntityAgent && x.Code?.ToString() == code).OfType<EntityAgent>().ToArray())
                    {
                        var ai = e.GetBehavior<EntityBehaviorTaskAI>();
                        if (ai != null)
                        {
                            ai.TaskManager.StopTasks();
                            e.RemoveBehavior(ai);
                        }
                        foreach (var c in new[] { e.Controls, e.ServerControls })
                        {
                            if (c == null) continue;
                            c.StopAllMovement();
                            c.WalkVector.Set(0, 0, 0);
                        }
                        e.Pos.Motion.X = 0; e.Pos.Motion.Z = 0;
                        n++;
                    }
                    return TextCommandResult.Success("froze " + n + " " + code);
                })
            .EndSubCommand();
        }
    }
}
