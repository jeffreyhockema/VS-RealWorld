using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using RealWorldAssets.Zoo;
using Vintagestory.API.MathTools;

/// <summary>The paper guide map: its data's way to the client, the picture of a turned site, the search beside it.</summary>
static class GuideTests
{
    const BindingFlags Any = BindingFlags.Instance | BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    public static void Run(Action<bool, string> check) { Packing(check); Turned(check); Rooms(check); Search(check); Ways(check); }

    static GuideMap Map()
    {
        var m = new GuideMap { Kind = "zoo", Title = "Real World Zoo", X1 = 500000, Z1 = -20, W = 300, H = 200, Stamp = 7 };
        m.Places.Add(new GuidePlace { Number = 2, Name = "Great Basin", Note = "Sagebrush and playa", X = 500010, Z = 5, Type = "area", Area = 1 });
        m.Places.Add(new GuidePlace { Number = 1, Name = "Pacific Coast", Note = "Dunes", X = 500100, Z = 50, Type = "area", Area = 0 });
        m.Places.Add(new GuidePlace { Name = "Gate", X = 500150, Z = -10, Type = "spot" });
        void Add(string name, string group, int place) => m.Entries.Add(new GuideEntry { Name = name, Group = group, Place = place, X = 500020, Z = 9 });
        Add("Steller's jay", "birds", 1); Add("Black bear", "animals", 1); Add("Bearberry", "plants", 0); Add("American black bear", "animals", 0); Add("Señorita's lily", "plants", 0); Add("Forbear grass", "plants", 1);
        return m;
    }

    static void Packing(Action<bool, string> check)
    {
        var m = Map(); var cells = new byte[m.W * m.H]; for (int i = 0; i < cells.Length; i++) cells[i] = (byte)(i * 31 / 97 % 40);
        m.Packed = GuideMap.Pack(cells);
        using var ms = new MemoryStream(); ProtoBuf.Serializer.Serialize(ms, m); ms.Position = 0;
        var n = ProtoBuf.Serializer.Deserialize<GuideMap>(ms);
        check(n.Unpack().SequenceEqual(cells), "a guide map's cells come out as they went in");
        check(n.Places.Count == 3 && n.Places[1].Name == "Pacific Coast" && n.Places[1].Area == 0 && n.Places[2].Area == -1, "a guide map's places keep their areas (0 and none too)");
        check(n.Entries.Count == 6 && n.Entries[2].Place == 0 && n.Entries[0].Place == 1 && n.Stamp == 7, "a guide map's things keep their places (the first one too)");
    }

    /// <summary>Whichever way the site is turned, a place stands on the picture's cell that the plan gave it.</summary>
    static void Turned(Action<bool, string> check)
    {
        var type = typeof(ZooBuilder);
        foreach (int quarter in new[] { 0, 1, 2, 3 })
        {
            var site = (ZooSite)RuntimeHelpers.GetUninitializedObject(typeof(ZooSite)); site.W = 61; site.D = 37;
            var zoo = RuntimeHelpers.GetUninitializedObject(type); var map = new GuideMap { Kind = "zoo" };
            var frame = type.GetMethod("SiteFrame", Any).Invoke(null, new object[] { site, new BlockPos(1000, 110, 2000, 0), (float)(quarter * Math.PI / 2) });
            type.GetField("site", Any).SetValue(zoo, site); type.GetField("frame", Any).SetValue(zoo, frame); type.GetField("guide", Any).SetValue(zoo, map);
            Func<int, int, byte> at = (u, v) => u == 7 && v == 30 ? (byte)99 : GuideCell.Lawn;
            type.GetMethod("GuidePicture", Any).Invoke(zoo, new object[] { at });
            type.GetMethod("GuidePlaceAt", Any).Invoke(zoo, new object[] { 1, "a", "b", 7, 30, "area", 0 });
            var p = map.Places[0]; int i = (p.Z - map.Z1) * map.W + p.X - map.X1; var cells = map.Unpack();
            check(cells.Length == 61 * 37 && i >= 0 && i < cells.Length && cells[i] == 99 && cells.Count(c => c == 99) == 1, $"turned {quarter * 90} degrees, a place stands on its cell ({map.W} x {map.H})");
        }
    }

    /// <summary>The rooms of a floor plan each get their floor, as far as the walls and the doorways.</summary>
    static void Rooms(Action<bool, string> check)
    {
        var plan = new[] { "#######", "#..#..#", "#.d:..#", "#..#..#", "#######", ",,,,,,," };
        var m = new GuideMap { Kind = "museum", X1 = 100, Z1 = -50, W = 7, H = 6 };
        m.Packed = GuideMap.Pack(plan.SelectMany(l => l.Select(c => c switch { '#' => GuideCell.Wall, '.' => GuideCell.Floor, 'd' => GuideCell.Display, ':' => GuideCell.Doorway, _ => GuideCell.Lawn })).ToArray());
        m.Places.Add(new GuidePlace { Number = 1, X = 102, Z = -48, Type = "room" }); m.Places.Add(new GuidePlace { Number = 2, X = 105, Z = -48, Type = "room" }); m.Places.Add(new GuidePlace { X = 103, Z = -45, Type = "spot" });
        GuideDrawing.Rooms(m); var c = m.Unpack();
        check(m.Places.Select(p => p.Area).SequenceEqual(new[] { 0, 1, -1 }), "a floor plan's rooms are numbered as areas, a spot is none");
        check(c.Count(k => k == GuideCell.Area0) == 5 && c.Count(k => k == GuideCell.Area0 + 1) == 6 && c[2 * 7 + 2] == GuideCell.Display && c[2 * 7 + 3] == GuideCell.Doorway, "a room's floor ends at its walls and doorways, its displays stay");
        var before = m.Packed; GuideDrawing.Rooms(m); check(ReferenceEquals(before, m.Packed), "rooms that have their areas are left alone");
    }

    static void Search(Action<bool, string> check)
    {
        var m = Map(); string Names(IEnumerable<int> l) => string.Join(", ", l.Select(i => m.Entries[i].Name));
        check(Names(GuideSearch.Find(m, "bear")) == "Bearberry, American black bear, Black bear, Forbear grass", "names that start with the text come first, then words that do: " + Names(GuideSearch.Find(m, "bear")));
        check(Names(GuideSearch.Find(m, "  BLACK be")) == "Black bear, American black bear", "every word counts, whatever the case");
        check(Names(GuideSearch.Find(m, "stellers")) == "Steller's jay" && Names(GuideSearch.Find(m, "senorita")) == "Señorita's lily", "apostrophes and accents need not be typed");
        check(Names(GuideSearch.Find(m, "bear", "plants")) == "Bearberry, Forbear grass", "a group's tab narrows the search");
        check(Names(GuideSearch.Find(m, "", null, 1)) == "Black bear, Forbear grass, Steller's jay", "a place's things, by name");
        check(GuideSearch.Find(m, "penguin").Count == 0, "nothing is found where there is nothing");
        check(GuideSearch.FindPlaces(m, "").SequenceEqual(new[] { 1, 0, 2 }), "places by number, the named spots last");
        check(GuideSearch.FindPlaces(m, "playa").SequenceEqual(new[] { 0 }), "a place is found by what its note says");
        check(GuideSearch.GroupsOf(m).SequenceEqual(new[] { "animals", "birds", "plants" }), "only groups that have something get a tab");
        for (int i = 0; i < 700; i++) m.Entries.Add(new GuideEntry { Name = "Thing number " + i, Group = "plants" });
        var sw = System.Diagnostics.Stopwatch.StartNew(); for (int i = 0; i < 20; i++) GuideSearch.Find(m, "number 6");
        check(sw.ElapsedMilliseconds / 20 < 20, $"a search of 700 things takes {sw.ElapsedMilliseconds / 20.0} ms");
    }

    static void Ways(Action<bool, string> check)
    {
        var want = new[] { (0, -9), (9, -9), (9, 0), (9, 9), (0, 9), (-9, 9), (-9, 0), (-9, -9) };
        check(want.Select((d, i) => GuideSearch.Direction(d.Item1, d.Item2) == i).All(x => x), "the eight directions, clockwise from north");
        check(GuideSearch.Blocks(3, 4) == 5 && GuideSearch.Blocks(0, 123) == 120, "distances: to the block near by, to the ten far off");
    }
}
