using System;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;

namespace RealWorldAssets.Ordinary
{
    /// <summary>
    /// Our animals in an ordinary world: each where the climate, the cover and the height are its own (<see cref="OwnFauna"/>'s
    /// rows, whose real metres <see cref="Land"/> puts on the world's own heights), beside vanilla's, as other animal mods do.
    /// Vanilla's animals and other mods' keep every number of theirs. The rows' numbers are not touched; what is tuned for an
    /// ordinary world is in this file:
    /// <list type="bullet">
    /// <item><b>How many.</b> The rows' tries and chances were set for the real West Coast, where our animals are meant to be about
    /// 1.25 times vanilla's (<see cref="DensityPlan"/>). Beside a vanilla world's own animals all of ours together should be a
    /// third to a half of vanilla's count where they live, and no species more than a handful in an area of 170 chunk columns, so each
    /// kind has a factor (<see cref="Factors"/>) on its worldgen tries, runtime chance and population caps; big or rare ones are lower still.</item>
    /// <item><b>Which climates.</b> The alpine animals (pika, marmots, wolverine, snowshoe hare, marten) have open temperatures in their
    /// rows because the height band does the limiting; but the spawner reads the sea-level climate, which a 4000 m mountain
    /// in a hot world does not share, so they get a ceiling here (<see cref="Ceilings"/>): none live on the peaks of deserts and jungles.</item>
    /// <item><b>At sea.</b> Seals, sea lions and sea otters spawn on the shore, and their rows allow air at the sea's height anywhere, so
    /// an ordinary world's low plains got them far from the sea: a try now needs salt water close by (<see cref="SaltWaterAround"/>). Whales
    /// need open sea around them, so none spawns in a bay, a pond or on the shore; the gray whale's shallow limit is a little deeper (<see cref="WhaleDepths"/>).</item>
    /// </list>
    /// In a Real World world none of this applies: <see cref="DensityPlan"/> sets the densities there.
    /// </summary>
    static class OrdinaryFauna
    {
        /// <summary>Worldgen tries, runtime chance and caps of a kind of animal (entity code prefix) as a share of the rows' own. First match wins; none: 1.</summary>
        static readonly (string prefix, double factor)[] Factors =
        {
            // small and common: the ones that were too many (15 skunks and 14 ground squirrels in a census of 170 chunk columns)
            ("cottontail-", 0.22), ("groundsquirrel-", 0.14), ("skunk-", 0.25), ("opossum-", 0.30), ("snowshoehare-", 2.0),
            ("fencelizard-", 0.40), ("hornedlizard-", 0.60), ("rattlesnake-", 0.50), ("deserttortoise-", 0.60), ("pondturtle-", 0.70),
            ("desertiguana-", 0.45), ("chuckwalla-", 0.45), ("alligatorlizard-", 0.40), ("ringtail-", 0.40), ("badger-", 0.50), ("douglassquirrel-", 0.40),
            ("flyingsquirrel-", 0.35), ("porcupine-", 0.40), ("kangaroorat-", 0.40), ("gophersnake-", 0.20), ("gartersnake-", 0.25), ("kingsnake-", 0.15), ("rosyboa-", 0.20),
            // the alpine, the water and the woodland animals: few kinds live in a cold world, so each keeps most of its numbers
            ("pika-", 1.0), ("marmot-", 0.65), ("mountainbeaver-", 0.60), ("beaver-", 1.3), ("riverotter-", 0.60),
            ("marten-", 1.5), ("fisher-", 1.5), ("seaotter-", 0.60), ("pinniped-", 0.50),
            // big or rare: a herd or a cat now and then
            ("cougar-", 0.50), ("wolverine-", 0.60), ("horse-", 0.50), ("burro-", 0.45), ("pronghorn-", 0.50),
            ("graywhale-", 0.60), ("humpback-", 0.50), ("orca-", 0.50), ("dallsporpoise-", 0.80), ("bottlenosedolphin-", 0.80),
        };

        /// <summary>The warmest sea-level climate an alpine animal lives under, C (the engine reads the annual mean at the sea's height, not on the mountain).</summary>
        static readonly (string prefix, float maxT)[] Ceilings =
        {
            ("pika-", 14f), ("marmot-hoary-", 12f), ("marmot-yellowbellied-", 16f), ("snowshoehare-", 12f), ("marten-", 16f), ("wolverine-", 8f),
        };

        /// <summary>The least depth of water, in blocks, that a whale's seabed may lie under the sea's surface (the files' own bands allow gray whales 8).</summary>
        static readonly (string prefix, double blocks)[] WhaleDepths = { ("graywhale-", 14) };

        static ICoreServerAPI hooked;
        static int sea;

        public static void Start(ICoreServerAPI api, Land land)
        {
            api.Event.ServerRunPhase(EnumServerRunPhase.ModsAndConfigReady, () =>
            {
                // the black-tailed jackrabbit is vanilla's own hare, which vanilla never spawns: here at a quarter of a hare's numbers (11 on 529 dry, mild chunk columns beside 29 European hares), beside vanilla's hares
                int n = OwnFauna.Apply(api, land) + Wildlife.Pinnipeds(api, land) + Wildlife.Jackrabbit(api, 0.25);
                int cells = Wildlife.OurPlantsAsSpawnCells(api);
                // RW_NOTUNE=1 (a test switch) leaves the rows' own numbers, to census what the tuning changed
                int tuned = Environment.GetEnvironmentVariable("RW_NOTUNE") == "1" ? 0 : Tune(api, land);
                api.Logger.Notification("Flora & Fauna: {0} of our animal types live in this world ({1} tuned to its densities); {2} animal types may spawn among our plants.", n, tuned, cells);
            });
        }

        /// <summary>Lets go of the server when the world closes.</summary>
        internal static void Release() { hooked = null; }

        static double FactorOf(string path)
        {
            foreach (var (prefix, factor) in Factors) if (path.StartsWith(prefix)) return factor;
            return 1;
        }

        /// <summary>Applies the factors, the ceilings and the depths; hooks the sea check. Returns how many entity types were changed.</summary>
        static int Tune(ICoreServerAPI api, Land land)
        {
            sea = land.Sea;
            int n = 0;
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                if (type.Code?.Domain != "realworldassets" || !OwnFauna.Is(type.Code)) continue;
                var sc = type.Server?.SpawnConditions;
                if (sc == null) continue;
                string path = type.Code.Path;
                double f = FactorOf(path);
                bool changed = false;
                if (f != 1)
                {
                    if (sc.Worldgen?.TriesPerChunk != null)
                    {
                        var t = sc.Worldgen.TriesPerChunk;
                        sc.Worldgen.TriesPerChunk = NatFloat.createUniform((float)(t.avg * f), (float)(t.var * f));
                        changed = true;
                    }
                    var rt = sc.Runtime;
                    if (rt != null)
                    {
                        rt.Chance *= f;
                        if (rt.MaxQuantity > 0) rt.MaxQuantity = Math.Max(1, (int)Math.Ceiling(rt.MaxQuantity * f));
                        if (rt.MaxQuantityByGroup != null && rt.MaxQuantityByGroup.MaxQuantity > 0) rt.MaxQuantityByGroup.MaxQuantity = Math.Max(2, (int)Math.Ceiling(rt.MaxQuantityByGroup.MaxQuantity * f));
                        changed = true;
                    }
                }
                foreach (var (prefix, maxT) in Ceilings)
                    if (path.StartsWith(prefix)) { Wildlife.Edit(sc, c => { if (c.MaxTemp > maxT) c.MaxTemp = maxT; }); changed = true; }
                foreach (var (prefix, blocks) in WhaleDepths)
                    if (path.StartsWith(prefix))
                    {
                        float maxY = (float)Math.Max(0, (land.Sea - blocks) / land.Sea);
                        Wildlife.Edit(sc, c => { if (c.MaxY > maxY) c.MaxY = maxY; });
                        changed = true;
                    }
                if (changed) n++;
            }
            if (!ReferenceEquals(hooked, api)) { api.Event.OnTrySpawnEntity += OnTry; hooked = api; }
            return n;
        }

        /// <summary>For the census: whether a shore animal, or a whale (<paramref name="whale"/>), may spawn at a spot as far as the sea check goes.</summary>
        internal static bool SeaOk(IBlockAccessor ba, Vec3d pos, bool whale)
        {
            return whale ? SaltWaterAround(ba, pos, 24, 3, 0.75) : SaltWaterAround(ba, pos, 12, 3, 0);
        }

        static bool IsShore(string path) => path.StartsWith("pinniped-") || path.StartsWith("seaotter-");
        static bool IsWhale(string path) => path.StartsWith("graywhale-") || path.StartsWith("humpback-") || path.StartsWith("orca-") || path.StartsWith("dallsporpoise-") || path.StartsWith("bottlenosedolphin-");

        /// <summary>Each spawn try of a shore animal or a whale: the shore animals need salt water within a few blocks, a whale open sea all round.</summary>
        static bool OnTry(IBlockAccessor ba, ref EntityProperties properties, Vec3d pos, long herdId)
        {
            var code = properties?.Code;
            if (code?.Domain != "realworldassets" || pos == null || ba == null) return true;
            string path = code.Path;
            if (IsShore(path)) return SaltWaterAround(ba, pos, 12, 3, 0);
            if (IsWhale(path)) return SaltWaterAround(ba, pos, 24, 3, 0.75);
            return true;
        }

        /// <summary>
        /// Whether salt water lies at the sea's surface around a spot: probes in 8 directions at <paramref name="rings"/> distances out to
        /// <paramref name="radius"/> blocks; the share of probes in salt water must be above <paramref name="share"/> (0: any one is enough).
        /// Ground not loaded counts as dry.
        /// </summary>
        static bool SaltWaterAround(IBlockAccessor ba, Vec3d pos, int radius, int rings, double share)
        {
            var p = new BlockPos(0);
            int hits = 0, tests = 0;
            for (int ring = 1; ring <= rings; ring++)
            {
                double d = radius * ring / (double)rings;
                for (int i = 0; i < 8; i++)
                {
                    double a = i * Math.PI / 4;
                    p.Set((int)Math.Floor(pos.X + Math.Cos(a) * d), sea - 1, (int)Math.Floor(pos.Z + Math.Sin(a) * d));
                    tests++;
                    if (ba.GetBlock(p, BlockLayersAccess.Fluid).Code?.Path.StartsWith("saltwater") == true) hits++;
                }
            }
            return share <= 0 ? hits > 0 : hits >= tests * share;
        }
    }
}
