using System;
using System.Collections.Generic;
using System.IO;
using System.IO.Compression;
using System.Linq;
using Newtonsoft.Json;
using ProtoBuf;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>The two sites the pack builds.</summary>
    public enum SiteKind { Zoo, Museum }

    /// <summary>What a cell of a guide map shows. An area's own colour is <see cref="Area0"/> plus its index in the plan.</summary>
    public static class GuideCell
    {
        public const byte Outside = 0, Lawn = 1, Path = 2, Trail = 3, Water = 4, Wall = 5, Paving = 6, Floor = 7, Display = 8,
            Bank = 9, Enclosure = 10, Aviary = 11, Building = 12, Glass = 13, Trees = 14, Doorway = 15, Area0 = 32;
    }

    /// <summary>A numbered or named place on the map: an area, a room, the gate.</summary>
    [ProtoContract]
    public sealed class GuidePlace
    {
        /// <summary>Its number on the map, 0 for a place with a name only (the gate, the plaza).</summary>
        [ProtoMember(1)] public int Number;
        [ProtoMember(2)] public string Name;
        /// <summary>One short line: what is there.</summary>
        [ProtoMember(3)] public string Note;
        /// <summary>Where its number stands (world block).</summary>
        [ProtoMember(4)] public int X;
        [ProtoMember(5)] public int Z;
        /// <summary>"area", "room", "aviary" or "spot": how it is drawn and grouped.</summary>
        [ProtoMember(6)] public string Type;
        /// <summary>An area's index for its colour (<see cref="GuideCell.Area0"/> + Area), -1 for none.</summary>
        [ProtoMember(7, IsRequired = true)] public int Area = -1;   // (required: a plain 0 would be left out and read back as -1)
    }

    /// <summary>One thing to find: a species, a wood, a rock, with the place it is in and the spot to stand.</summary>
    [ProtoContract]
    public sealed class GuideEntry
    {
        [ProtoMember(1)] public string Name;
        /// <summary>"animals", "birds", "plants", "trees", "woods" or "stone".</summary>
        [ProtoMember(2)] public string Group;
        /// <summary>Index into <see cref="GuideMap.Places"/>, -1 for none.</summary>
        [ProtoMember(3, IsRequired = true)] public int Place = -1;
        [ProtoMember(4)] public int X;
        [ProtoMember(5)] public int Z;
    }

    /// <summary>
    /// A site's guide map: what the paper map shows. The picture is a grid of world blocks, north up (the site may be turned any
    /// way), one <see cref="GuideCell"/> a block. Made by the build (<see cref="ZooBuilder.PlanGuide"/>), kept in the site's record,
    /// sent to a client when the player opens the map.
    /// </summary>
    [ProtoContract]
    public sealed class GuideMap
    {
        [ProtoMember(1)] public string Kind;      // "zoo" or "museum"
        [ProtoMember(2)] public string Title;
        [ProtoMember(3)] public int X1;           // the world block of the picture's top left (north-west) cell
        [ProtoMember(4)] public int Z1;
        [ProtoMember(5)] public int W;
        [ProtoMember(6)] public int H;
        /// <summary>The cells, row by row from the north, deflated.</summary>
        [ProtoMember(7)] public byte[] Packed;
        [ProtoMember(8)] public List<GuidePlace> Places = new();
        [ProtoMember(9)] public List<GuideEntry> Entries = new();
        /// <summary>Changes with every build, so a client can keep the picture it has drawn.</summary>
        [ProtoMember(10)] public long Stamp;

        public static byte[] Pack(byte[] cells)
        {
            using var ms = new MemoryStream();
            using (var d = new DeflateStream(ms, CompressionLevel.Optimal)) d.Write(cells, 0, cells.Length);
            return ms.ToArray();
        }

        public byte[] Unpack()
        {
            var cells = new byte[W * H];
            using var d = new DeflateStream(new MemoryStream(Packed ?? Array.Empty<byte>()), CompressionMode.Decompress);
            int n = 0, k;
            while (n < cells.Length && (k = d.Read(cells, n, cells.Length - n)) > 0) n += k;
            return cells;
        }
    }

    public sealed partial class ZooBuilder
    {
        /// <summary>The site's guide map: places from the plan, entries as the displays are built.</summary>
        GuideMap guide;

        /// <summary>The last build's guide map, or null.</summary>
        public GuideMap Guide => record?.Guide;

        /// <summary>The zoo's and the museum's builder of this world (null before they start).</summary>
        public static ZooBuilder Of(SiteKind kind) => all.FirstOrDefault(b => b.Kind == kind);

        /// <summary>Starts the guide when a build is planned: the picture and the places. The zoo's is in ZooGuideZoo.cs, the museum's in
        /// ZooMuseumGuide.cs; both fill <see cref="GuideMap.Places"/> and call <see cref="GuidePicture"/>.</summary>
        void PlanGuide(ZooCatalogue cat)
        {
            guide = new GuideMap { Kind = KindCode, Title = Museum ? "Real World Museum" : "Real World Zoo", Stamp = DateTime.UtcNow.Ticks };
            try { if (Museum) PlanMuseumGuide(cat); else PlanZooGuide(cat); }
            catch (Exception e) { Warn("the guide map could not be planned: " + e.Message); api.Logger.Error("[zoo] guide map failed: {0}", e); }
        }

        /// <summary>Turns the plan's cells (u, v) into the world picture.</summary>
        void GuidePicture(System.Func<int, int, byte> at)
        {
            var (x1, z1, x2, z2) = SiteArea(frame, site);
            guide.X1 = x1; guide.Z1 = z1; guide.W = x2 - x1 + 1; guide.H = z2 - z1 + 1;
            var cells = new byte[guide.W * guide.H];
            for (int u = 0; u < site.W; u++)
                for (int v = 0; v < site.D; v++)
                {
                    var (x, z) = frame.W(u, v);
                    cells[(z - z1) * guide.W + x - x1] = at(u, v);
                }
            guide.Packed = GuideMap.Pack(cells);
        }

        /// <summary>A place of the map at plan cell (u, v); returns its index.</summary>
        int GuidePlaceAt(int number, string name, string note, int u, int v, string type, int area = -1)
        {
            var (x, z) = frame.W(u, v);
            guide.Places.Add(new GuidePlace { Number = number, Name = name, Note = note, X = x, Z = z, Type = type, Area = area });
            return guide.Places.Count - 1;
        }

        /// <summary>A thing to find at plan cell (u, v). The same name in the same place is listed once.</summary>
        void GuideNote(string group, string name, int place, int u, int v)
        {
            if (guide == null || string.IsNullOrWhiteSpace(name)) return;
            name = name.Replace('\n', ' ').Trim();
            if (guide.Entries.Any(e => e.Place == place && e.Group == group && e.Name == name)) return;
            var (x, z) = frame.W(u, v);
            guide.Entries.Add(new GuideEntry { Name = name, Group = group, Place = place, X = x, Z = z });
        }

        /// <summary>The build is done: the guide goes into the record, and the player who asked for it gets the paper map.</summary>
        void FinishGuide()
        {
            if (guide == null || guide.Packed == null) return;
            guide.Entries = guide.Entries.OrderBy(e => e.Name, StringComparer.OrdinalIgnoreCase).ToList();
            record.Guide = guide; guide = null;
        }
    }

    public static partial class GuideItems
    {
        /// <summary>Puts the site's paper map in a player's hands (or at their feet), unless they carry one.</summary>
        public static void Give(ICoreServerAPI api, IServerPlayer plr, SiteKind kind) => GiveImpl(api, plr, kind);
    }
}
