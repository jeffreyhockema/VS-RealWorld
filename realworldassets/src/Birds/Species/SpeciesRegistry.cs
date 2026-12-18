using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json;
using Vintagestory.API.Common;

namespace RealWorldAssets.Birds.Species
{
    /// <summary>All species definitions, loaded from assets/realworldassets/config/birds/*.json on both sides.</summary>
    public class SpeciesRegistry
    {
        readonly Dictionary<string, SpeciesDef> byId = new Dictionary<string, SpeciesDef>();
        public List<SpeciesDef> All { get; } = new List<SpeciesDef>();

        /// <summary>Identifies the data read by Load: two loads of the same files have the same value.</summary>
        public int Fingerprint { get; private set; }

        /// <summary>Reads the species files into this registry. Meant for a registry nobody else holds yet (see BirdsMod.AssetsLoaded).</summary>
        public void Load(ICoreAPI api)
        {
            byId.Clear();
            All.Clear();
            var hash = new HashCode();
            foreach (IAsset asset in api.Assets.GetMany("config/birds/", BirdsMod.Domain, true))
            {
                try
                {
                    string text = asset.ToText();
                    hash.Add(asset.Location.ToString()); hash.Add(text);
                    var def = JsonConvert.DeserializeObject<SpeciesDef>(text);
                    if (def == null || string.IsNullOrEmpty(def.Id)) { api.Logger.Warning("[birds] species file {0} has no id, skipped", asset.Location); continue; }
                    if (byId.ContainsKey(def.Id)) { api.Logger.Warning("[birds] duplicate species id {0} in {1}, skipped", def.Id, asset.Location); continue; }
                    def.Index = All.Count;
                    byId[def.Id] = def;
                    All.Add(def);
                }
                catch (Exception e)
                {
                    api.Logger.Error("[birds] could not read species file {0}: {1}", asset.Location, e.Message);
                }
            }
            All.Sort((a, b) => string.CompareOrdinal(a.Id, b.Id));
            for (int i = 0; i < All.Count; i++) All[i].Index = i;
            Fingerprint = hash.ToHashCode();
        }

        public SpeciesDef Get(string id) => id != null && byId.TryGetValue(id, out var d) ? d : null;

        /// <summary>Species of an entity code realworldassets:&lt;id&gt;-&lt;form&gt;.</summary>
        public SpeciesDef ForEntityCode(AssetLocation code)
        {
            if (code == null || code.Domain != BirdsMod.Domain) return null;
            string path = code.Path;
            int dash = path.IndexOf('-');
            return Get(dash < 0 ? path : path.Substring(0, dash));
        }

        public IEnumerable<string> Ids => All.Select(s => s.Id);
    }
}
