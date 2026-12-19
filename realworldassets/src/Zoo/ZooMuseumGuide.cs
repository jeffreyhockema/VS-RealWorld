using System.Collections.Generic;

namespace RealWorldAssets.Zoo
{
    public sealed partial class ZooBuilder
    {
        /// <summary>The rooms' places on the guide map, by their code.</summary>
        readonly Dictionary<string, int> roomPlaces = new();

        int RoomPlace(string room) => roomPlaces.TryGetValue(room, out int i) ? i : -1;

        /// <summary>The museum's guide map: the floor plan, the rooms by the numbers of the carved plan in the entrance, and the way
        /// in. The entries follow as the labels are written (GuideNote).</summary>
        void PlanMuseumGuide(ZooCatalogue cat)
        {
            var m = Mus;
            var shown = new Dictionary<(int, int), byte>();
            foreach (var r in m.Rows) foreach (var c in r.Row.Cells()) shown[c] = r.Kind == "tank" ? GuideCell.Water : GuideCell.Display;
            foreach (var b in m.Backs) for (int a = 0; a < b.len; a++) shown[(b.u + b.du * a, b.v + b.dv * a)] = GuideCell.Display;
            foreach (var c in m.Boards()) shown[c] = GuideCell.Wall;
            var glass = m.Room("plants").R;
            GuidePicture((u, v) =>
            {
                if (m.Door(u, v) != null) return GuideCell.Doorway;
                if (m.Wall(u, v)) return glass.Has(u, v) && (!m.Building(u - 1, v) || !m.Building(u, v - 1)) ? GuideCell.Glass : GuideCell.Wall;
                if (shown.TryGetValue((u, v), out byte c)) return c;
                if (m.At(u, v) != null) return GuideCell.Floor;
                return site.PathKind[u, v] != 0 ? GuideCell.Path : BedRow(u, v) is >= 1 and <= 3 ? GuideCell.Bank : GuideCell.Lawn;
            });
            roomPlaces.Clear();
            foreach (var r in m.Rooms) roomPlaces[r.Code] = GuidePlaceAt(r.Number, r.Name, r.Note, r.R.CU, r.Code == "hall" ? m.Front + 33 : r.R.CV, "room");
            GuidePlaceAt(0, "Entrance", "The floor plan, the directory and the mod key", m.CU, m.Rooms[0].R.V0 - 3, "spot");
            QueuePlan("guide check", 0, 0, site.W - 1, site.D - 1, GuideCheck, chunks: false);
        }
    }
}
