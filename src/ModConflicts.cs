using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Server;

namespace RealWorld
{
    /// <summary>
    /// Mods known to break a Real World world. When one is loaded with a Real World world, the server log says so at start
    /// and every admin (controlserver) who joins is told in chat, once a session. Nothing is turned off: the player decides.
    /// </summary>
    static class ModConflicts
    {
        /// <summary>Mod id and what goes wrong with it in a Real World world.</summary>
        static readonly (string modId, string why)[] Known =
        {
            // VS Horror lays its 14 levels over fixed fractions of the map (its log names them: "dimension 12 'The Frozen Lake':
            // x .., z .."). In a vanilla world that is far-off wilderness; a Real World world is the real map out to its edge, so
            // the levels replace real places and an arrival there at the real height falls to the level's floor (2026-12-12).
            ("vshorror", "it builds its horror levels over large parts of the map, which in a Real World world are real places (Yosemite, Lake Tahoe, San Francisco, eastern Oregon and more): those places become its levels, and a teleport there drops you from the real height onto them"),
        };

        static readonly List<string> notes = new List<string>();
        static readonly HashSet<string> told = new HashSet<string>();

        public static void Check(ICoreServerAPI api, ILogger log)
        {
            notes.Clear();
            told.Clear();
            foreach (var (modId, why) in Known)
            {
                Mod mod = api.ModLoader.GetMod(modId);
                if (mod == null) continue;
                string name = mod.Info?.Name ?? modId;
                string note = $"Real World: warning: {name} ({modId}) is installed, and {why}. Turn it off for Real World worlds. Chunks already made with it stay as they are, so start a new world after turning it off.";
                notes.Add(note);
                log.Warning(note);
            }
            if (notes.Count > 0) api.Event.PlayerJoin += Tell;
        }

        static void Tell(IServerPlayer player)
        {
            if (!player.HasPrivilege(Privilege.controlserver) || !told.Add(player.PlayerUID)) return;
            foreach (string note in notes) player.SendMessage(GlobalConstants.GeneralChatGroup, note, EnumChatType.Notification);
        }
    }
}
