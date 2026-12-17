using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json.Linq;
using Vintagestory.API.Common;
using Vintagestory.API.Server;

namespace RealWorldAssets.Zoo
{
    /// <summary>
    /// A building template (config/zoo/templates/&lt;code&gt;.json, written by tools/assets/make_zoo_templates.py): layers of
    /// palette characters, the front facing north (z = 0), y = 0 the ground layer. '.' leaves a cell, '_' sets air; a palette
    /// entry is a block code or a list of codes (one picked per cell by a position hash, for river-stone mixes).
    /// </summary>
    public sealed class ZooTemplate
    {
        public string Code;
        public int W, H, D, OriginX, OriginZ;
        public Dictionary<char, string[]> Palette = new();
        public char[,,] Cells;   // [x, y, z]
        public List<(int x, int y, int z, string code, string text, float font)> Signs = new();

        public static ZooTemplate Load(ICoreServerAPI api, string code, out string error)
        {
            error = null;
            var asset = api.Assets.TryGet(new AssetLocation("realworldassets", $"config/zoo/templates/{code}.json"));
            if (asset == null) { error = $"realworldassets:config/zoo/templates/{code}.json is missing (tools/assets/make_zoo_templates.py)"; return null; }
            try
            {
                var j = JObject.Parse(asset.ToText());
                var size = (JArray)j["size"]; var origin = (JArray)j["origin"];
                var t = new ZooTemplate { Code = code, W = (int)size[0], H = (int)size[1], D = (int)size[2], OriginX = (int)origin[0], OriginZ = (int)origin[1] };
                foreach (var kv in (JObject)j["palette"])
                    t.Palette[kv.Key[0]] = kv.Value is JArray a ? a.Select(x => (string)x).ToArray() : new[] { (string)kv.Value };
                t.Cells = new char[t.W, t.H, t.D];
                var layers = (JArray)j["layers"];
                for (int y = 0; y < t.H; y++)
                    for (int z = 0; z < t.D; z++)
                    {
                        string row = (string)layers[y][z];
                        for (int x = 0; x < t.W; x++) t.Cells[x, y, z] = x < row.Length ? row[x] : '.';
                    }
                foreach (var s in j["signs"] as JArray ?? new JArray())
                {
                    var at = (JArray)s["at"];
                    t.Signs.Add(((int)at[0], (int)at[1], (int)at[2], (string)s["code"], (string)s["text"], (float?)s["font"] ?? 20f));
                }
                return t;
            }
            catch (Exception e) { error = $"template {code} does not parse: {e.Message}"; return null; }
        }

        /// <summary>The block code of a template cell at a world position (a list picks by a hash of the position).</summary>
        public string CodeAt(char ch, int wx, int wy, int wz)
        {
            if (!Palette.TryGetValue(ch, out var codes) || codes.Length == 0) return null;
            if (codes.Length == 1) return codes[0];
            uint h = (uint)(wx * 73856093) ^ (uint)(wy * 19349663) ^ (uint)(wz * 83492791);
            h ^= h >> 13; h *= 0x5bd1e995; h ^= h >> 15;
            return codes[h % (uint)codes.Length];
        }
    }
}
