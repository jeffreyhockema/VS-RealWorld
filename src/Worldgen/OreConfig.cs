using System;
using System.Collections.Generic;
using System.Linq;
using Newtonsoft.Json;
using Vintagestory.API.Common;
using Vintagestory.API.Server;
using Vintagestory.ServerMods;

namespace RealWorld.Worldgen
{
    /// <summary>
    /// realworld:config/ores.json: Real World's additions to vanilla's deposits, applied to every GenDeposits instance (the
    /// world generator's and the prospecting pick's) in Real World worlds only. It sits outside worldgen/deposits/ so vanilla
    /// worlds never load it.
    /// <list type="bullet">
    /// <item><c>deposits</c>: extra deposit variants in vanilla's own format, generated before vanilla's (so a limestone lens is
    /// there for malachite to find).</item>
    /// <item><c>extraHosts</c>: rocks a vanilla deposit may also use, its ore looking as in another host
    /// (<see cref="OreDepthSystem.AddHosts"/>).</item>
    /// </list>
    /// </summary>
    public class OreConfig
    {
        public const string AssetPath = "config/ores.json";

        [JsonProperty("deposits")] public DepositVariant[] Deposits;
        [JsonProperty("extraHosts")] public ExtraHost[] ExtraHosts;

        public class ExtraHost
        {
            /// <summary>Codes of the vanilla deposit variants (every variant with that code).</summary>
            [JsonProperty("deposits")] public string[] DepositCodes;
            /// <summary>The vanilla host whose ore blocks and hints the new hosts copy.</summary>
            [JsonProperty("hostLike")] public string HostLike;
            /// <summary>The rock the copies show instead of <see cref="HostLike"/> (null: as HostLike's).</summary>
            [JsonProperty("as")] public string As;
            /// <summary>The new hosts' rock codes (rock-{code}); hosts the deposit already has are kept as they are.</summary>
            [JsonProperty("rocks")] public string[] Rocks;
            /// <summary>The richest grades kept, counted from poor (0: all).</summary>
            [JsonProperty("maxGrades")] public int MaxGrades;
        }

        internal static int logged;

        internal static void Apply(GenDeposits gd, ICoreServerAPI api, bool blockCallbacks, int initSea)
        {
            var asset = api.Assets.TryGet(new AssetLocation("realworld", AssetPath));
            var cfg = asset?.ToObject<OreConfig>();
            int injected = 0, hosts = 0, moved = 0;
            if (cfg?.Deposits != null && cfg.Deposits.Length > 0)
            {
                var noise = OreDepthSystem.ShapeNoise(gd);
                var mine = new List<DepositVariant>();
                foreach (var v in cfg.Deposits)
                {
                    v.fromFile = "realworld:" + AssetPath;
                    v.WithBlockCallback &= blockCallbacks;
                    v.addHandbookAttributes = gd.addHandbookAttributes;
                    if (v.ChildDeposits != null)
                        foreach (var c in v.ChildDeposits)
                        {
                            c.fromFile = v.fromFile;
                            c.WithBlockCallback &= blockCallbacks;
                            OreDepthSystem.SetParent(c, v);
                        }
                    v.Init(api, gd.depositRand, noise);
                    mine.Add(v);
                }
                gd.Deposits = mine.Concat(gd.Deposits).ToArray();
                injected = mine.Count;
            }
            foreach (var v in gd.Deposits) OreDepthSystem.ScaleToVanillaColumn(v, initSea, api.WorldManager.MapSizeY, ref moved);
            if (cfg?.ExtraHosts != null)
                foreach (var x in cfg.ExtraHosts)
                {
                    if (x?.DepositCodes == null || x.Rocks == null || x.HostLike == null) continue;
                    foreach (var v in gd.Deposits)
                        if (Array.IndexOf(x.DepositCodes, v.Code) >= 0) hosts += OreDepthSystem.AddHosts(api, v, x);
                }
            // the world generator's instance and the prospecting pick's both come through here: say it once
            if (System.Threading.Interlocked.Increment(ref logged) == 1)
                api.Logger.Notification("Real World: deposits at vanilla depth under the real ground ({0} moved; sea level {1} for sea-level deposits, was {2}), {3} Real World deposits added, {4} fallback hosts.",
                    moved, OreDepthSystem.SeaLevel, initSea, injected, hosts);
        }
    }
}
