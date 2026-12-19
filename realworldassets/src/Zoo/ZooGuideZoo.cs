using System.Collections.Generic;
using System.Linq;

namespace RealWorldAssets.Zoo
{
    public sealed partial class ZooBuilder
    {
        /// <summary>Each area's place index (the areas come first) and its aviary's, for the entries.</summary>
        int[] guideAviary = System.Array.Empty<int>();

        /// <summary>The zoo's guide map: the picture and the places from the plans (<see cref="ZooGuideData"/>); the entries are
        /// noted as the exhibits are built (<see cref="GuideNoteEncl"/> and the plants' and trees' signs).</summary>
        void PlanZooGuide(ZooCatalogue cat)
        {
            var pic = ZooGuideData.Picture(site, layout);
            GuidePicture((u, v) => pic[u, v]);
            foreach (var p in ZooGuideData.Places(site, layout, out guideAviary))
                GuidePlaceAt(p.Number, p.Name, p.Note, p.U, p.V, p.Type, p.Area);
            // the last step before the build is done: what the guide holds (and, when REALWORLD_RIG_ZOO_GUIDE_DUMP names a folder, the
            // picture and the lists in it, for the offline look at the map)
            QueuePlan("guide check", 0, 0, site.W - 1, site.D - 1, GuideCheck, chunks: false);
        }

        void GuideCheck()
        {
            if (guide == null) return;
            var g = guide.Entries.GroupBy(e => e.Group).OrderBy(x => x.Key).Select(x => $"{x.Count()} {x.Key}");
            api.Logger.Notification("[zoo] guide map {0} x {1}: {2} places, {3} entries ({4})", guide.W, guide.H, guide.Places.Count, guide.Entries.Count, string.Join(", ", g));
            string dir = System.Environment.GetEnvironmentVariable("REALWORLD_RIG_ZOO_GUIDE_DUMP");
            if (string.IsNullOrEmpty(dir)) return;
            System.IO.Directory.CreateDirectory(dir);
            System.IO.File.WriteAllBytes(System.IO.Path.Combine(dir, "zoo-guide.cells"), guide.Unpack());
            System.IO.File.WriteAllText(System.IO.Path.Combine(dir, "zoo-guide.json"), Newtonsoft.Json.JsonConvert.SerializeObject(new { guide.X1, guide.Z1, guide.W, guide.H, guide.Places, guide.Entries }, Newtonsoft.Json.Formatting.Indented));
        }

        /// <summary>The area (place) of a habitat.</summary>
        int GuideAreaOf(ZooHabitat h) { int k = site.Habs.IndexOf(h); return k < 0 ? -1 : site.HabZone[k]; }

        /// <summary>The animals of an enclosure, as its panel names them, where a visitor stands to see them.</summary>
        void GuideNoteEncl(ZooHabitat h, SiteEncl en, IEnumerable<string> names)
        {
            int area = GuideAreaOf(h);
            var (u, v) = ZooGuideData.Viewing(en);
            if (en.Aviary)
            {
                int av = area >= 0 && area < guideAviary.Length && guideAviary[area] >= 0 ? guideAviary[area] : area;
                foreach (var n in names) GuideNote("birds", n, av, u, v);
            }
            else foreach (var n in names) GuideNote("animals", n, area, u, v);
        }
    }
}
