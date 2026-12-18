using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using RealWorld.Data;
using RealWorld.Net;

/// <summary>Place arguments of the QA commands, the menu's action limit, and the place list hash the cheat menu checks.</summary>
static class NetTests
{
    const BindingFlags Any = BindingFlags.Static | BindingFlags.Public | BindingFlags.NonPublic;

    public static void Run(Action<bool, string> check)
    {
        var cmds = typeof(RealWorld.Data.Places).Assembly.GetType("RealWorld.Commands");
        var pregen = cmds.GetMethod("ParsePregen", Any);
        object[] P(string t) { var a = new object[] { t, 0, 0.0, 0.0 }; bool ok = (bool)pregen.Invoke(null, a); return new[] { ok, a[1], a[2], a[3] }; }
        var r = P("");
        check((bool)r[0] && (int)r[1] == 4 && double.IsNaN((double)r[2]), "pregen: nothing is the default radius at you");
        r = P("8");
        check((bool)r[0] && (int)r[1] == 8 && double.IsNaN((double)r[2]), "pregen: a radius alone");
        r = P("8 44.5045 -123.5523");
        check((bool)r[0] && (int)r[1] == 8 && Math.Abs((double)r[2] - 44.5045) < 1e-9 && Math.Abs((double)r[3] + 123.5523) < 1e-9, "pregen: radius and the old lat lon form");
        r = P("24 44.5, -123.25");
        check((bool)r[0] && (int)r[1] == 24 && Math.Abs((double)r[3] + 123.25) < 1e-9, "pregen: radius and a pasted pair");
        r = P("44.5045 -123.5523");
        check((bool)r[0] && (int)r[1] == 4 && Math.Abs((double)r[2] - 44.5045) < 1e-9, "pregen: a place alone");
        r = P("4 44°30'N 123°30'W");
        check((bool)r[0] && (int)r[1] == 4 && Math.Abs((double)r[2] - 44.5) < 1e-9 && Math.Abs((double)r[3] + 123.5) < 1e-9, "pregen: radius and degrees with letters");
        check(!(bool)P("8 44.5")[0], "pregen: a radius and one number is not a place");
        check(!(bool)P("65")[0] && !(bool)P("abc")[0] && !(bool)P("8 nowhere")[0], "pregen: radius over 64 and junk refused");

        var qa = cmds.GetMethod("PlaceAndKm", Any);
        (bool ok, double lat, double lon, double km) Q(string t, double def)
        {
            var a = new object[] { t, def, "waterqa", 0.0, 0.0, 0.0, null };
            bool ok = (bool)qa.Invoke(null, a);
            return (ok, (double)a[3], (double)a[4], (double)a[5]);
        }
        var q = Q("44.38 -123.59", 2);
        check(q.ok && q.km == 2 && Math.Abs(q.lon + 123.59) < 1e-9, "QA place: no km keeps the default");
        q = Q("44.38 -123.59 1.5", 2);
        check(q.ok && q.km == 1.5, "QA place: the old lat lon km form");
        q = Q("44.38, -123.59 3", 2);
        check(q.ok && q.km == 3 && Math.Abs(q.lat - 44.38) < 1e-9, "QA place: a pasted pair and km");
        check(!Q("44.38 -123.59 9", 2).ok, "QA km 9"); check(!Q("44.38 -123.59 0", 2).ok, "QA km 0"); check(!Q("44.38 -123.59 2km", 2).ok, "QA km 2km"); check(!Q("", 2).ok, "QA place: km out of range or junk refused");

        var take = typeof(RealWorldUi).GetMethod("TakeToken", Any, null, new[] { typeof(Dictionary<string, (double Tokens, long At)>), typeof(string), typeof(long) }, null);
        var buckets = new Dictionary<string, (double Tokens, long At)>();
        bool T(string uid, long ms) => (bool)take.Invoke(null, new object[] { buckets, uid, ms });
        int passed = 0;
        for (int i = 0; i < 200; i++) if (T("a", 1000)) passed++;
        check(passed >= 3 && passed <= 8, "action limit: a burst, then nothing at the same instant (" + passed + ")");
        check(T("b", 1000), "action limit: another player is not held back");
        passed = 0;
        for (int ms = 1000; ms < 3000; ms += 5) if (T("a", ms)) passed++;
        check(passed >= 18 && passed <= 30, "action limit: about ten a second (" + passed + " in 2 s)");

        long h = Places.ListHash(new[] { "Salem", "Bend" });
        check(h == Places.ListHash(new[] { "Salem", "Bend" }) && h != 0, "place hash: the same list, the same hash");
        check(h != Places.ListHash(new[] { "Bend", "Salem" }) && h != Places.ListHash(new[] { "Salem" }) && Places.ListHash(new[] { "ab", "c" }) != Places.ListHash(new[] { "a", "bc" }), "place hash: another order, length or split differs");
        var info = new UiWorldInfo { PlaceAvailable = new[] { true, false }, PlacesHash = h };
        var sm = typeof(RealWorld.Client.CheatMenu).GetMethod("SameList", Any);
        check((bool)sm.Invoke(null, new object[] { info, new[] { "Salem", "Bend" } }), "place flags: the same list is matched by index");
        check(!(bool)sm.Invoke(null, new object[] { info, new[] { "Bend", "Salem" } }), "place flags: a different list is not");
        check((bool)sm.Invoke(null, new object[] { new UiWorldInfo { PlaceAvailable = new[] { true } }, new[] { "x" } }), "place flags: no hash sent counts as the same list");
        var ms2 = new MemoryStream();
        ProtoBuf.Serializer.Serialize(ms2, info);
        ms2.Position = 0;
        var back = ProtoBuf.Serializer.Deserialize<UiWorldInfo>(ms2);
        check(back.PlacesHash == h && back.PlaceAvailable.SequenceEqual(info.PlaceAvailable), "place hash: survives the packet");
    }
}
