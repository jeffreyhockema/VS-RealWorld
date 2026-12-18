using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Config;
using Vintagestory.API.Datastructures;
using Vintagestory.API.MathTools;
using Vintagestory.GameContent;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// The zoo's signs (docs/zoo/DESIGN.md section 15).
    /// <list type="bullet">
    /// <item><b>Panels</b> (zoopanel): a title over a text, for a habitat, an enclosure, a pond, an aviary
    /// (texts: config/zoo/info.json).</item>
    /// <item><b>Labels</b> (zoolabel): a name on a short stake (plants, trees, the halls' samples) or on a statue's plinth.</item>
    /// <item><b>Fingerposts</b>: vanilla's signpost at the main paths' junctions.</item>
    /// <item><b>Carvings</b>: ZooCarvings.cs.</item>
    /// </list>
    /// </summary>
    public sealed partial class ZooBuilder
    {
        static readonly int Cream = ColorUtil.ToRgba(255, 236, 224, 190);
        const string VanillaLine = "Vintage Story";

        // ------------------------------------------------------------------ the text areas

        /// <summary>A sign's text area: its texture's width in pixels (always 100 high), and the largest and smallest font.</summary>
        sealed record TextBox(int Width, int Max, int Min, bool Bold);
        static readonly TextBox LabelBox = new(200, 26, 15, false), PlaqueBox = new(275, 34, 20, false), BodyBox = new(170, 15, 10, false),
            TitleBox = new(410, 46, 24, true), ListBox = new(187, 15, 11, false);

        /// <summary>The text wrapped to a text area at the largest font that fits (widths estimated: the server has no font to
        /// measure with). A text that does not fit the smallest font is placed whole and listed in the warnings.</summary>
        (string text, float font) Fit(string text, TextBox box)
        {
            var parts = text.Split('\n');
            List<string> lines = null;
            for (int f = box.Max; f >= box.Min; f--)
            {
                double em = f * (box.Bold ? 0.58 : 0.52);
                int chars = Math.Max(4, (int)((box.Width - 8) / em));
                lines = Wrap(parts, chars);
                if (lines.Count * f * 1.1 <= 96 && lines.All(l => l.Length <= chars)) return (string.Join("\n", lines), f);
            }
            Warn($"sign text too long for its sign: \"{text.Replace('\n', ' ')}\"");
            return (string.Join("\n", lines), box.Min);
        }

        static List<string> Wrap(string[] parts, int width)
        {
            var lines = new List<string>();
            foreach (var part in parts)
            {
                var cur = new StringBuilder();
                foreach (var word in part.Split(' ', StringSplitOptions.RemoveEmptyEntries))
                {
                    if (cur.Length > 0 && cur.Length + 1 + word.Length > width) { lines.Add(cur.ToString()); cur.Clear(); }
                    if (cur.Length > 0) cur.Append(' ');
                    cur.Append(word);
                }
                lines.Add(cur.ToString());
            }
            return lines;
        }

        void SetSign(BlockPos p, string text, TextBox box, float? angle = null)
        {
            if (Read.GetBlockEntity(p) is not BlockEntitySign be) return;
            var (t, font) = Fit(text, box);
            if (angle is { } a) be.MeshAngleRad = a;
            be.SetText(t);
            var tree = new TreeAttribute();
            be.ToTreeAttributes(tree);
            tree.SetFloat("fontSize", font); tree.SetInt("color", Cream);
            be.FromTreeAttributes(tree, api.World);
            be.MarkDirty(true);
        }

        static (string variant, float angle) Facing(string readerSide) => readerSide switch
        {
            "south" => ("north", 0f),
            "east" => ("west", GameMath.PIHALF),
            "west" => ("east", -GameMath.PIHALF),
            _ => ("south", GameMath.PI),
        };

        bool OpenForSign(BlockPos p)
        {
            var here = Read.GetBlock(p);
            return here.Id == 0 || here.BlockMaterial == EnumBlockMaterial.Plant || here.BlockMaterial == EnumBlockMaterial.Leaves;
        }

        /// <summary>A label on a stake on a plan cell's ground (or the nearest free neighbour), read from the given world side.</summary>
        void Label(int u, int v, string text, string readerSide)
        {
            var (variant, angle) = Facing(readerSide);
            var sign = B("realworldassets:zoolabel-ground-" + variant);
            if (sign == null) return;
            foreach (var (du, dv) in new[] { (0, 0), (1, 0), (-1, 0), (0, 1), (0, -1) })
            {
                if (!InSite(u + du, v + dv)) continue;
                var p = P(u + du, siteY0 + gH[u + du, v + dv] + 1, v + dv);
                if (!OpenForSign(p)) continue;
                Read.SetBlock(sign.Id, p);
                SetSign(p, text, LabelBox, angle);
                counts.Signs++;
                return;
            }
            Warn($"no room for the sign \"{text.Replace('\n', ' ')}\" at plan {u} {v}");
        }

        /// <summary>A sign on a wall: the cell before the wall, the plan side the wall lies on.</summary>
        void OnWall(string code, int u, int y, int v, string wallPlanSide, string text, TextBox box)
        {
            var b = B(code + "-" + frame.Side(wallPlanSide));
            if (b == null) return;
            var p = P(u, y, v);
            Read.SetBlock(b.Id, p);
            SetSign(p, text, box);
            counts.Signs++;
        }

        /// <summary>An interpretive panel on a plan cell's ground: the text board and the title over it.</summary>
        void Panel(int u, int v, string readerSide, string title, string body)
        {
            if (!InSite(u, v)) return;
            var (variant, angle) = Facing(readerSide);
            var low = B("realworldassets:zoopanel-body-ground-" + variant); var high = B("realworldassets:zoopanel-title-ground-" + variant);
            if (low == null || high == null) return;
            var p = P(u, siteY0 + gH[u, v] + 1, v);
            if (!OpenForSign(p))
            {
                Warn($"no room for the sign \"{title}\" at plan {u} {v} ({Read.GetBlock(p).Code} in the way)");
                return;
            }
            var q = p.UpCopy();
            Read.SetBlock(low.Id, p); Read.SetBlock(high.Id, q);
            SetSign(p, body, BodyBox, angle); SetSign(q, title, TitleBox, angle);
            counts.Signs++;
        }

        /// <summary>A list of names over a row of panels, as even as it goes; a vanilla name is marked and the mark explained.</summary>
        void ListPanels(List<(int u, int v)> cells, string readerSide, string title, List<(string name, bool vanilla)> names)
        {
            if (cells.Count == 0 || names.Count == 0) return;
            names = names.GroupBy(n => n.name).Select(g => g.First()).ToList();
            // a panel holds some 150 letters; only as many panels as the list needs
            int letters = names.Sum(n => n.name.Length + 3);
            int pages = Math.Clamp((int)Math.Ceiling(letters / 150.0), 1, cells.Count), i = 0;
            for (int p = 0; p < pages; p++)
            {
                int n = (names.Count - i + (pages - p) - 1) / (pages - p);
                var part = names.Skip(i).Take(n).ToList(); i += n;
                if (part.Count == 0) break;
                bool all = part.All(x => x.vanilla);
                string body = string.Join(", ", part.Select(x => x.name + (x.vanilla && !all ? "*" : "")));
                if (all) body += "\n" + VanillaLine; else if (part.Any(x => x.vanilla)) body += "\n* " + VanillaLine;
                Panel(cells[p].u, cells[p].v, readerSide, title, body);
            }
        }

        /// <summary>An animal's name without what stands in brackets ("Cougar (adult male)").</summary>
        string AnimalName(string code)
        {
            string n = EntityName(code);
            int paren = n.IndexOf(" (", StringComparison.Ordinal);
            return paren > 0 ? n.Substring(0, paren) : n;
        }

        static bool IsVanilla(string code) => new AssetLocation(code).Domain == "game";

        /// <summary>The names of the species among some animals, each once.</summary>
        List<(string name, bool vanilla)> SpeciesNames(IEnumerable<string> entities) =>
            entities.GroupBy(ZooPlan.SpeciesKey).Select(g => (AnimalName(g.First()), IsVanilla(g.First()))).ToList();

        string PlantName(string code)
        {
            var b = QB(code);
            if (b == null) return code;
            try { return b.GetHeldItemName(new ItemStack(b)); } catch { return code; }
        }

        string TreeName(string species) => Lang.GetIfExists("treegen-species-" + species) ?? Lang.GetIfExists("realworldassets:treegen-species-" + species) ?? Pretty(species);

        // ------------------------------------------------------------------ the texts

        JObject signInfo;

        JObject Info()
        {
            if (signInfo != null) return signInfo;
            try { signInfo = JObject.Parse(api.Assets.TryGet(new AssetLocation("realworldassets", "config/zoo/info.json")).ToText()); }
            catch (Exception e) { Warn("config/zoo/info.json could not be read: " + e.Message); signInfo = new JObject(); }
            return signInfo;
        }

        /// <summary>A species' panel text: its scientific name and a line about it, the source line for a vanilla animal.</summary>
        string AnimalText(string code)
        {
            string key = ZooPlan.SpeciesKey(code);
            var e = (Info()["animals"] as JArray)?.FirstOrDefault(a => key.Contains((string)a["match"]));
            if (e == null) api.Logger.Notification("[zoo] no panel text for {0}", key);
            string t = e == null ? "" : (string)e["sci"] + "\n" + (string)e["text"];
            if (IsVanilla(code)) t += (t.Length > 0 ? "\n" : "") + VanillaLine;
            return t;
        }

        void PlaceSitePanel(SiteSign s)
        {
            string body = s.H != null ? (string)Info()["habitats"]?[s.H.Code] ?? "" : "A granite knoll. Climb the stair for the view over the whole zoo.";
            Panel(s.U, s.V, frame.Side(s.Reader), s.Text, body);
        }

        // ------------------------------------------------------------------ the grounds' signs and lamps

        /// <summary>Vanilla's signpost with an arm per way.</summary>
        void BuildFingerpost(SitePost s)
        {
            var b = B("game:signpost");
            if (b == null) return;
            var p = P(s.U, siteY0 + gH[s.U, s.V] + 1, s.V);
            Read.SetBlock(b.Id, p);
            if (Read.GetBlockEntity(p) is not { } be) return;
            var tree = new TreeAttribute();
            be.ToTreeAttributes(tree);
            foreach (var (du, dv, text) in s.Arms)
            {
                var (dx, dz) = frame.Dir(du, dv);
                for (int i = 0; i < Cardinal.ALL.Length; i++)
                    if (Cardinal.ALL[i].Normali.X == dx && Cardinal.ALL[i].Normali.Z == dz) tree.SetString("text" + i, text);
            }
            be.FromTreeAttributes(tree, api.World);
            be.MarkDirty(true);
            counts.Signs++;
        }

        /// <summary>A lamp post: three lengths of fence and a lantern.</summary>
        void LampPost(int u, int v)
        {
            if (!InSite(u, v)) return;
            var fence = B("realworldassets:woodenfence-douglasfir-empty-free"); var lamp = B("game:lantern-large-up");
            int y = siteY0 + gH[u, v];
            if (fence == null || lamp == null || !OpenForSign(P(u, y + 1, v))) return;
            for (int dy = 1; dy <= 3; dy++) Read.SetBlock(fence.Id, P(u, y + dy, v));
            Read.SetBlock(lamp.Id, P(u, y + 4, v));
        }

        /// <summary>A pen's viewing place: the rail across its front and the trail's surface before it.</summary>
        void BuildViewing(SiteEncl en, Block pad)
        {
            // a panel place that stayed empty is fence like the rest
            bool IsPanel((int u, int v) c) => Read.GetBlock(P(c.u, siteY0 + 1, c.v)).Code?.Path.StartsWith("zoopanel") == true;
            foreach (var (u, v) in en.Pad) if (pad != null) Read.SetBlock(pad.Id, P(u, siteY0, v));
            var rail = new HashSet<(int, int)>(en.Rail.Where(c => !IsPanel(c)).Select(c => frame.W(c.u, c.v)));
            foreach (var (x, z) in rail)
            {
                var p = new BlockPos(x, siteY0 + 1, z);
                var b = B("realworldassets:woodenfence-douglasfir-" + FenceType(rail, x, z) + "-free");
                if (b != null && OpenForSign(p)) Read.SetBlock(b.Id, p);
            }
        }
    }
}
