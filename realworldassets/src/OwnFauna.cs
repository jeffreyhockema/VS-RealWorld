using System;
using System.Collections.Generic;
using Vintagestory.API.Common;
using Vintagestory.API.Common.Entities;
using Vintagestory.API.MathTools;
using Vintagestory.API.Server;
using static RealWorldAssets.ModFauna;

namespace RealWorldAssets
{
    /// <summary>
    /// Our own animals' real place (docs/GAMEPLAY.md, "Wildlife"): the elevation band in real metres, the climate limits and the
    /// real range (latitude and longitude boxes), the same design as <see cref="ModFauna"/>'s rows. The entity files carry placeholder
    /// heights, since a relative height means different metres in each world's vertical mode; <see cref="Apply"/> sets the band
    /// and limits of each <see cref="Rows"/> entry on the entity types in memory, once, in Real World worlds only, and registers
    /// one OnTrySpawnEntity handler that refuses a try outside the boxes. The range of each species is its range today (IUCN,
    /// state wildlife agencies) on our map, as the species' review docs (docs/reviews/graphics/*-r1.md, "For the coordinator")
    /// proposed it; where a proposal was missing or unclear the row's comment says what was chosen.
    /// <para>Land species are kept off the Channel Islands (their fauna is the island fox's own) unless the row lists the islands
    /// it lives on (<see cref="Row.IslandRange"/>); a row's mainland boxes never admit an island. At-sea rows (sea otter, whales)
    /// keep the entity's own depth band and are not kept off the islands' waters.</para>
    /// <para>The zoo's animals are spawned directly (World.SpawnEntity), never through the spawner's try, so this handler never sees
    /// them. Babies and the rest of a herd come from the multiply behaviour and companions, which do not fire it either.</para>
    /// </summary>
    public static class OwnFauna
    {
        /// <summary>
        /// One kind of our animal. <c>Prefix</c> starts the entity path (domain realworldassets). A limit left null keeps the entity
        /// file's own; the four oldest rows (horse, burro, marmot, pika) set <c>ZeroMins</c>, which writes 0 to the forest, shrub and
        /// forest-or-shrubs minimums they have always had.
        /// </summary>
        public sealed class Row
        {
            public string Prefix, Note;
            public double MinM, MaxM;
            public float? MinT, MaxT, MinRain, MaxRain, MinForest, MaxForest, MinShrubs, MaxShrubs, MinForestOrShrubs;
            public bool ZeroMins;
            /// <summary>Mainland boxes (none: anywhere the climate allows).</summary>
            public Box[] Range = Array.Empty<Box>();
            /// <summary>The Channel Islands it lives on: the boxes inside the islands' own boxes where it may spawn.</summary>
            public Box[] IslandRange = Array.Empty<Box>();
            /// <summary>At sea: the entity's own depth band stays.</summary>
            public bool Sea;
            /// <summary>At sea but hauling out (sea otter): the band's top becomes this many metres of real height.</summary>
            public double SeaTopM = -1;
            /// <summary>Leave the runtime spawner's temperatures as the entity file has them (they read today's temperature, not the annual mean).</summary>
            public bool KeepRuntimeTemp;
        }

        const double Open = 1e5;

        static readonly Box Catalina = ChannelIslands[2];
        static readonly Box NorthernIslands = ChannelIslands[0];   // San Miguel, Santa Rosa, Santa Cruz
        /// <summary>The whole coast of the three states, at sea (the Salton Sea lies east of it).</summary>
        static readonly Box WholeCoast = B(32.5, 49.0, -126.0, -117.1);

        // -------------------------------------------------------------------------------------------------------------------

        static readonly Row[] Rows =
        {
            // ---- the oldest four: the same numbers and behaviour as ever (docs/GAMEPLAY.md). Temperature is open for the alpine pair
            // because the runtime spawner reads the sea-level climate, which would shut them out of the mountains; the height band is the limit
            new Row { Prefix = "horse-",  MinM = 200,  MaxM = 2800, MinT = 4,   MaxT = 14, MinRain = 0.10f, MaxRain = 0.45f, MaxForest = 0.30f, MaxShrubs = 1, ZeroMins = true },
            new Row { Prefix = "burro-",  MinM = -150, MaxM = 2300, MinT = 12,  MaxT = 28, MinRain = 0.00f, MaxRain = 0.25f, MaxForest = 0.15f, MaxShrubs = 1, ZeroMins = true },
            // the two marmots have their own ranges (2026-12-16: central Oregon had hoary marmots, which live from the northern Washington Cascades north)
            new Row { Prefix = "marmot-hoary-", MinM = 1300, MaxM = Open, MinT = -30, MaxT = 30, MinRain = 0.00f, MaxRain = 0.90f, MaxForest = 0.35f, MaxShrubs = 1, ZeroMins = true,
                Note = "hoary marmot: talus and alpine meadow of the northern and central Washington Cascades (south to Mount Rainier and Goat Rocks) and the Okanogan and Selkirk highlands; none in Oregon or California (the Olympic marmot is another species)",
                Range = new[] { B(46.4, 49.0, -122.2, -119.5), B(48.0, 49.0, -118.5, -116.9) } },
            new Row { Prefix = "marmot-yellowbellied-", MinM = 1300, MaxM = Open, MinT = -30, MaxT = 30, MinRain = 0.00f, MaxRain = 0.90f, MaxForest = 0.35f, MaxShrubs = 1, ZeroMins = true,
                Note = "yellow-bellied marmot: rock slopes and meadows east of the crest, the Cascades' east side, Blue and Wallowa Mountains, the Sierra and the Great Basin ranges; not the Coast Range or Olympics",
                Range = new[] { B(35.8, 49.0, -121.9, -114.0) } },
            new Row { Prefix = "pika-",   MinM = 1200, MaxM = Open, MinT = -30, MaxT = 30, MinRain = 0.00f, MaxRain = 0.90f, MaxForest = 0.60f, MaxShrubs = 1, ZeroMins = true,
                Note = "American pika: talus in and beside subalpine forest, the Cascades, Klamath mountains, Sierra, Blue and Wallowa Mountains, Steens and the other Great Basin ranges; none on the Olympic Peninsula or in the Coast Range",
                Range = new[] { B(45.5, 49.0, -122.2, -120.4), B(42.0, 45.6, -122.2, -121.5), B(40.3, 42.0, -122.6, -121.2), B(35.8, 40.4, -120.6, -117.8), B(44.6, 46.2, -119.2, -116.4), B(42.3, 43.0, -118.9, -118.2), B(41.3, 42.0, -120.4, -119.8), B(40.7, 42.0, -123.5, -122.6), B(48.0, 49.0, -120.4, -117.0) } },

            // ---- rodents (rodents-r1.md)
            new Row { Prefix = "groundsquirrel-", MinM = 0, MaxM = 2500, MinT = 2, MaxT = 22, MinRain = 0.10f, MaxRain = 0.75f, MaxForest = 0.45f, MaxShrubs = 1,
                Note = "California ground squirrel: grassland, oak savanna, pasture; California west of the deserts, Oregon, south-central Washington; Catalina only of the islands",
                Range = new[] { B(32.5, 42.0, -124.5, -117.0), B(42.0, 45.7, -124.5, -120.5), B(45.5, 46.9, -122.5, -119.0) }, IslandRange = new[] { Catalina } },
            // fresh water everywhere: spawning inside water does the placing
            new Row { Prefix = "beaver-", MinM = -10, MaxM = 2900, MinT = -12, MaxT = 24, MinRain = 0.12f, MaxRain = 1, MaxForest = 1, MaxShrubs = 1, Note = "beaver: any stream, river, pond or marsh" },
            new Row { Prefix = "mountainbeaver-", MinM = 0, MaxM = 2400, MinT = 0, MaxT = 17, MinRain = 0.45f, MaxRain = 1, MinForest = 0.3f, MaxForest = 1, MaxShrubs = 1,
                Note = "mountain beaver: damp forest and thicket, the coast and Cascades from northern California into Washington, the Sierra",
                Range = new[] { B(40.0, 49.1, -124.8, -121.2), B(38.0, 41.0, -124.5, -122.4), B(36.0, 40.5, -121.3, -118.2) } },

            // ---- badger, ringtail, Douglas squirrel (fauna round 2, 2026-12-21)
            new Row { Prefix = "badger-", MinM = 0, MaxM = 3000, MinT = 1, MaxT = 23, MinRain = 0.03f, MaxRain = 0.50f, MaxForest = 0.30f, MaxShrubs = 1,
                Note = "American badger: open grassland, steppe and desert edge with soil to dig in; all of California but the humid north coast, east of the Cascades in Oregon and Washington",
                Range = new[] { B(32.5, 38.5, -123.0, -114.1), B(38.5, 42.0, -122.9, -114.1), B(42.0, 49.0, -121.6, -116.4) } },
            new Row { Prefix = "ringtail-", MinM = 0, MaxM = 2400, MinT = 6, MaxT = 23, MinRain = 0.06f, MaxRain = 0.85f, MaxForest = 0.80f, MaxShrubs = 1,
                Note = "ringtail: rocky canyons, chaparral and riparian woodland of California and southwestern Oregon",
                Range = new[] { B(32.5, 42.0, -124.2, -114.1), B(42.0, 43.5, -124.4, -122.3) } },
            new Row { Prefix = "douglassquirrel-", MinM = 0, MaxM = 3300, MinT = 0, MaxT = 16, MinRain = 0.35f, MaxRain = 1, MinForest = 0.45f, MaxForest = 1, MaxShrubs = 1,
                Note = "Douglas squirrel: conifer forest from the coast to the Cascades' east slope, south along the coast to the Bay's north side, and the Sierra",
                Range = new[] { B(42.0, 49.0, -124.8, -120.3), B(38.2, 42.0, -124.5, -121.0), B(35.7, 40.5, -121.6, -118.0), B(44.0, 45.6, -120.4, -118.2) } },
            new Row { Prefix = "flyingsquirrel-", MinM = 0, MaxM = 3000, MinT = 0, MaxT = 14, MinRain = 0.38f, MaxRain = 1, MinForest = 0.55f, MaxForest = 1, MaxShrubs = 1,
                Note = "northern (and Humboldt's) flying squirrel: old conifer forest of the Olympics, Coast Range, Cascades, Klamaths, Sierra, Blue Mountains, Selkirks and the San Bernardino Mountains",
                Range = new[] { B(42.0, 49.0, -124.8, -120.3), B(38.4, 42.0, -124.4, -121.0), B(35.7, 40.5, -121.5, -118.1), B(44.0, 46.1, -120.4, -116.7), B(47.8, 49.0, -120.3, -116.9), B(34.0, 34.4, -117.3, -116.6) } },
            new Row { Prefix = "porcupine-", MinM = 0, MaxM = 3300, MinT = -2, MaxT = 15, MinRain = 0.10f, MaxRain = 1, MinForest = 0.08f, MaxForest = 1, MaxShrubs = 1,
                Note = "North American porcupine: Oregon and Washington, northern California and the Sierra; pine woods, streamside trees in the steppe",
                Range = new[] { B(42.0, 49.0, -124.6, -116.4), B(38.4, 42.0, -124.3, -119.5), B(35.9, 38.4, -120.6, -117.8) } },
            new Row { Prefix = "kangaroorat-", MinM = -80, MaxM = 1700, MinT = 12, MaxT = 27, MinRain = 0.00f, MaxRain = 0.16f, MaxForest = 0.08f, MaxShrubs = 0.8f,
                Note = "desert kangaroo rat: dunes and sandy flats of the Mojave and Colorado deserts, north to the Owens Valley",
                Range = new[] { B(34.3, 37.6, -118.4, -114.1), B(32.5, 34.3, -116.8, -114.1) } },

            // ---- lagomorphs (lagomorphs-r1.md); only snowshoehare-summer spawns (the winter coat has no spawn rows, so the prefix is safe)
            new Row { Prefix = "cottontail-brush-", MinM = -10, MaxM = 2000, MinT = 8, MaxT = 20, MinRain = 0.30f, MaxRain = 1, MaxForest = 0.70f, MinForestOrShrubs = 0.2f, MaxShrubs = 1,
                Note = "brush rabbit: dense brush from the Columbia south, west of the Cascade-Sierra crest",
                Range = new[] { B(42.0, 46.3, -124.7, -122.0), B(38.5, 42.0, -124.5, -121.0), B(35.0, 38.5, -123.0, -119.6), B(32.5, 35.0, -121.0, -116.3) } },
            new Row { Prefix = "cottontail-desert-", MinM = -100, MaxM = 2000, MinT = 12, MaxT = 28, MinRain = 0.00f, MaxRain = 0.50f, MaxForest = 0.30f, MaxShrubs = 1,
                Note = "desert cottontail: the Central Valley, southern California and its deserts (none in Oregon or Washington on our map)",
                Range = new[] { B(35.0, 40.6, -123.0, -118.5), B(32.5, 35.0, -120.8, -114.1), B(35.0, 37.6, -118.5, -114.1) } },
            new Row { Prefix = "cottontail-mountain-", MinM = 300, MaxM = 3400, MinT = -6, MaxT = 16, MinRain = 0.05f, MaxRain = 0.55f, MaxForest = 0.50f, MaxShrubs = 1,
                Note = "mountain cottontail: sagebrush east of the Cascades and Sierra",
                Range = new[] { B(42.0, 49.0, -121.6, -116.4), B(40.0, 42.0, -122.0, -119.9), B(35.8, 40.0, -119.8, -117.5) } },
            new Row { Prefix = "snowshoehare-", MinM = 600, MaxM = 3300, MinT = -30, MaxT = 30, MinRain = 0.30f, MaxRain = 1, MinForest = 0.4f, MaxForest = 1, MaxShrubs = 1,
                Note = "snowshoe hare: conifer forest of the Olympics, Cascades, Okanogan, Blue Mountains and Sierra; temperature open (sea-level climate), the band and boxes limit it",
                Range = new[] { B(47.3, 48.3, -124.5, -122.8), B(45.6, 49.0, -122.2, -120.3), B(47.5, 49.0, -120.3, -116.9), B(44.3, 46.3, -119.6, -116.4), B(42.0, 45.6, -122.6, -121.2), B(37.5, 41.0, -121.8, -119.3) } },

            // ---- otters (otters-r1.md)
            new Row { Prefix = "riverotter-", MinM = -5, MaxM = 2000, MinT = -2, MaxT = 19, MinRain = 0.30f, MaxRain = 1, MaxForest = 1, MaxShrubs = 1,
                Note = "river otter: Washington, Oregon and California north of Morro Bay and the southern Sierra; none on the islands",
                Range = new[] { B(35.0, 49.0, -124.8, -116.5) } },
            new Row { Prefix = "seaotter-", Sea = true, SeaTopM = 8, MinM = 0, MaxM = 8, Note = "sea otter: central California (Half Moon Bay to Point Conception), the Washington outer coast, San Nicolas Island; none on the Oregon coast",
                Range = new[] { B(34.40, 37.55, -122.60, -120.40), B(47.30, 48.42, -124.80, -124.20), B(33.20, 33.30, -119.60, -119.40) } },

            // ---- mustelids (mustelids-r1.md); the forest minimums are the coordinator's answers of 2026-12-15 (fisher 0.55, marten 0.5).
            // One marten row, not two (the Humboldt marten of the coast has its own box inside it)
            new Row { Prefix = "fisher-", MinM = 100, MaxM = 2500, MinT = -10, MaxT = 22, MinRain = 0.35f, MaxRain = 1, MinForest = 0.55f, MaxForest = 1, MaxShrubs = 1,
                Note = "fisher: mature forest of the southern Sierra, the Klamath, southern Oregon Cascades, Olympics and Washington Cascades",
                Range = new[] { B(35.7, 37.8, -120.2, -118.2), B(40.4, 43.4, -124.3, -122.2), B(42.2, 43.6, -122.6, -121.8), B(47.3, 48.3, -124.7, -123.0), B(46.0, 48.9, -122.2, -120.6) } },
            new Row { Prefix = "marten-", MinM = 0, MaxM = 3300, MinT = -30, MaxT = 30, MinRain = 0.35f, MaxRain = 1, MinForest = 0.5f, MaxForest = 1, MaxShrubs = 1,
                Note = "Pacific marten: old-growth conifer to subalpine (Sierra, Klamath, Cascades, Olympics); the Humboldt marten on the northern coast",
                Range = new[] { B(35.8, 40.5, -121.5, -118.0), B(40.6, 42.6, -123.9, -122.3), B(42.0, 49.0, -122.4, -120.5), B(47.4, 48.2, -124.2, -123.0), B(40.8, 46.3, -124.7, -123.2) } },
            new Row { Prefix = "wolverine-", MinM = 1200, MaxM = 4000, MinT = -30, MaxT = 30, MinRain = 0.15f, MaxRain = 1, MaxForest = 0.80f, MaxShrubs = 1,
                Note = "wolverine: the North and South Cascades of Washington, the Sierra Nevada (rare)",
                Range = new[] { B(46.0, 49.0, -122.0, -120.3), B(36.4, 39.5, -120.6, -118.2) } },

            // ---- skunks and the opossum (skunkopossum-r1.md)
            new Row { Prefix = "skunk-striped-", MinM = 0, MaxM = 2700, MinT = -2, MaxT = 24, MinRain = 0.05f, MaxRain = 1, MaxForest = 0.80f, MaxShrubs = 1,
                Note = "striped skunk: all three states; none on the islands", Range = new[] { B(32.5, 49.0, -124.8, -114.1) } },
            new Row { Prefix = "skunk-spotted-", MinM = 0, MaxM = 2400, MinT = 3, MaxT = 24, MinRain = 0.10f, MaxRain = 1, MaxForest = 0.85f, MaxShrubs = 1,
                Note = "western spotted skunk: all three states; the island spotted skunk on Santa Cruz and Santa Rosa (San Miguel's east end falls in the same box)",
                Range = new[] { B(32.5, 49.0, -124.8, -114.1) }, IslandRange = new[] { NorthernIslands } },
            // the review's first box ended at -121.3 and so left out the Central Valley and the Sierra foothills it names: widened to -120.0
            // (the Virginia opossum is established in the Central Valley; the 1,200 m band and the rain floor keep it off the high country)
            new Row { Prefix = "opossum-", MinM = 0, MaxM = 1200, MinT = 7, MaxT = 24, MinRain = 0.20f, MaxRain = 1, MaxForest = 0.90f, MaxShrubs = 1,
                Note = "Virginia opossum (introduced, persists): the coast, Willamette and Puget lowlands, the Central Valley, southern California's coastal basins; none east of the Cascades, none on the islands",
                Range = new[] { B(32.5, 49.0, -124.8, -120.0), B(32.5, 35.5, -120.0, -116.8) } },

            // ---- pronghorn (pronghorn-r1.md): the four herds, the Mono Basin one included
            new Row { Prefix = "pronghorn-", MinM = 250, MaxM = 2800, MinT = 3, MaxT = 17, MinRain = 0.00f, MaxRain = 0.40f, MaxForest = 0.15f, MaxShrubs = 1,
                Note = "pronghorn: sagebrush steppe of NE California and SE Oregon, central Washington, the Carrizo Plain, the Mono Basin",
                Range = new[] { B(40.3, 44.8, -121.6, -116.5), B(46.0, 47.3, -121.0, -119.3), B(34.9, 35.5, -120.1, -119.4), B(37.6, 38.6, -119.4, -118.3) } },

            // ---- whales (whales-r1.md): at sea, the entity's own depth band stays. The month rules (gray whales Dec-May, humpbacks
            // May-Nov, the seasonal pods) are not built: the spawn conditions have no month
            new Row { Prefix = "graywhale-", Sea = true, MinM = 0, MaxM = 0, Note = "gray whale: the whole coast, nearshore (the Salton Sea left out)",
                Range = new[] { B(32.5, 34.6, -121.0, -117.1), B(34.6, 49.0, -126.0, -122.0) } },
            new Row { Prefix = "humpback-", Sea = true, MinM = 0, MaxM = 0, Note = "humpback whale: the whole coast offshore", Range = new[] { WholeCoast } },
            new Row { Prefix = "orca-", Sea = true, MinM = 0, MaxM = 0, Note = "orca: the whole coast (Southern Residents of the Salish Sea, Bigg's and offshore orcas)", Range = new[] { WholeCoast } },
            // the two small toothed whales (dolphins-f2.md)
            new Row { Prefix = "dallsporpoise-", Sea = true, MinM = 0, MaxM = 0, Note = "Dall's porpoise: deeper water off the whole coast and in the Salish Sea", Range = new[] { WholeCoast } },
            new Row { Prefix = "bottlenosedolphin-", Sea = true, MinM = 0, MaxM = 0, Note = "bottlenose dolphin: the coastal animals, within a kilometre or so of the shore from San Diego to just north of San Francisco (the Salton Sea left out)",
                Range = new[] { B(32.5, 34.6, -121.0, -117.1), B(34.6, 38.3, -123.2, -120.4) } },

            // ---- squamates (squamates-r1.md). Annual-mean temperatures go to the worldgen only; the runtime spawner reads today's
            // temperature, so the entity files' own activity band (rattlesnakes 14-42, fence lizard 13-42, horned lizards 16-42) stays there
            new Row { Prefix = "rattlesnake-northernpacific-", MinM = 0, MaxM = 2500, MinT = 6, MaxT = 18, MinRain = 0.08f, MaxRain = 0.70f, MaxForest = 0.55f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "Northern Pacific rattlesnake: Washington east of the Cascades, Oregon, northern and central California",
                Range = new[] { B(45.6, 48.9, -121.5, -117.5), B(45.6, 45.8, -122.0, -121.0), B(42.0, 44.0, -121.8, -120.3), B(42.0, 45.2, -123.5, -121.8), B(44.0, 46.0, -121.7, -116.9), B(35.3, 42.0, -124.1, -120.0), B(35.5, 41.5, -121.5, -118.8) } },
            new Row { Prefix = "rattlesnake-southernpacific-", MinM = 0, MaxM = 2700, MinT = 13, MaxT = 22, MinRain = 0.05f, MaxRain = 0.50f, MaxForest = 0.45f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "Southern Pacific rattlesnake: southern California; Santa Catalina Island only of the islands",
                Range = new[] { B(32.53, 35.4, -120.7, -116.0), B(34.5, 35.2, -119.5, -117.0), B(32.6, 33.0, -116.2, -115.5) }, IslandRange = new[] { Catalina } },
            new Row { Prefix = "rattlesnake-greatbasin-", MinM = 600, MaxM = 3000, MinT = 3, MaxT = 14, MinRain = 0.00f, MaxRain = 0.40f, MaxForest = 0.35f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "Great Basin rattlesnake: SE Oregon, NE California, the Mono basin (none in Washington)",
                Range = new[] { B(42.0, 44.6, -120.3, -117.0), B(40.2, 42.0, -121.5, -120.0), B(37.6, 38.3, -119.4, -118.8) } },
            new Row { Prefix = "rattlesnake-mojave-", MinM = 300, MaxM = 2500, MinT = 14, MaxT = 24, MinRain = 0.00f, MaxRain = 0.20f, MaxForest = 0.15f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "Mojave rattlesnake: the Mojave Desert", Range = new[] { B(34.0, 37.0, -118.7, -114.5) } },
            new Row { Prefix = "rattlesnake-sidewinder-", MinM = -80, MaxM = 1830, MinT = 16, MaxT = 26, MinRain = 0.00f, MaxRain = 0.15f, MaxForest = 0.10f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "sidewinder: the Mojave and Colorado deserts", Range = new[] { B(34.0, 36.8, -118.5, -114.6), B(32.6, 34.2, -116.5, -114.4) } },
            new Row { Prefix = "fencelizard-", MinM = 0, MaxM = 3000, MinT = 5, MaxT = 19, MinRain = 0.05f, MaxRain = 0.80f, MaxForest = 0.60f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "western fence lizard: Washington, Oregon and California outside the low deserts; the northern Channel Islands (San Miguel, Santa Rosa, Santa Cruz)",
                Range = new[] { B(45.6, 48.3, -122.0, -117.0), B(47.0, 48.6, -123.0, -122.2), B(42.0, 46.2, -124.2, -117.0), B(32.53, 42.0, -124.4, -117.2), B(36.0, 42.0, -120.5, -117.0) }, IslandRange = new[] { NorthernIslands } },
            // the three lizards of fauna round 2 (lizards-f2.md)
            new Row { Prefix = "desertiguana-", MinM = -80, MaxM = 1500, MinT = 17, MaxT = 27, MinRain = 0.00f, MaxRain = 0.15f, MaxForest = 0.10f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "desert iguana: creosote flats and dunes of the Mojave and Colorado deserts", Range = new[] { B(34.3, 36.6, -117.9, -114.1), B(32.5, 34.3, -116.6, -114.1) } },
            new Row { Prefix = "chuckwalla-", MinM = -80, MaxM = 1800, MinT = 15, MaxT = 27, MinRain = 0.00f, MaxRain = 0.18f, MaxForest = 0.10f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "chuckwalla: boulder slopes and lava of the Mojave and Colorado deserts, north to the Owens Valley", Range = new[] { B(34.3, 37.3, -118.4, -114.1), B(32.5, 34.3, -116.6, -114.1) } },
            new Row { Prefix = "alligatorlizard-", MinM = 0, MaxM = 2200, MinT = 7, MaxT = 20, MinRain = 0.15f, MaxRain = 0.85f, MaxForest = 0.70f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "southern alligator lizard: grass, chaparral and open woodland west of the deserts, the interior valleys of western Oregon, the eastern Columbia Gorge into south-central Washington; the Channel Islands",
                Range = new[] { B(32.5, 42.0, -124.4, -117.0), B(42.0, 45.7, -123.8, -121.0), B(45.4, 47.0, -121.8, -119.6) }, IslandRange = new[] { NorthernIslands, Catalina } },
            // the snakes of fauna round 2 (snakes-f2.md): all harmless ones
            new Row { Prefix = "gophersnake-", MinM = -30, MaxM = 2700, MinT = 7, MaxT = 25, MinRain = 0.00f, MaxRain = 0.65f, MaxForest = 0.50f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "gopher snake: nearly all of California, Oregon but its wet northwest corner, Washington east of the Cascades; Santa Cruz, Santa Rosa and Santa Catalina",
                Range = new[] { B(32.5, 42.0, -124.4, -114.1), B(42.0, 45.3, -123.6, -116.9), B(45.3, 48.9, -121.4, -116.9) }, IslandRange = new[] { NorthernIslands, Catalina } },
            new Row { Prefix = "gartersnake-", MinM = 0, MaxM = 2400, MinT = 4, MaxT = 17, MinRain = 0.30f, MaxRain = 1, MaxForest = 0.75f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "common garter snake: damp meadows, stream and pond edges of Washington, Oregon and California west of the Sierra crest and the deserts",
                Range = new[] { B(42.0, 49.0, -124.8, -116.9), B(37.0, 42.0, -124.4, -119.5), B(32.6, 37.0, -122.1, -117.0) } },
            new Row { Prefix = "kingsnake-california-", MinM = -60, MaxM = 2100, MinT = 10, MaxT = 25, MinRain = 0.00f, MaxRain = 0.65f, MaxForest = 0.50f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "California kingsnake: California but its northwest coast and northeast plateau, the Rogue and Umpqua valleys; Santa Catalina",
                Range = new[] { B(32.5, 38.0, -122.6, -114.1), B(38.0, 41.0, -123.4, -119.5), B(41.0, 43.4, -123.7, -122.0) }, IslandRange = new[] { Catalina } },
            new Row { Prefix = "kingsnake-mountain-", MinM = 100, MaxM = 2700, MinT = 5, MaxT = 16, MinRain = 0.28f, MaxRain = 1, MinForest = 0.20f, MaxForest = 0.90f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "California mountain kingsnake: pine and oak mountains of southern Oregon, the Sierra, the Coast, Transverse and Peninsular Ranges; a lone island of them in the eastern Columbia Gorge",
                Range = new[] { B(40.0, 43.3, -123.9, -121.3), B(35.4, 40.0, -121.4, -118.2), B(35.4, 40.0, -123.6, -121.4), B(32.6, 35.4, -120.2, -116.3), B(45.6, 46.0, -121.6, -120.8) } },
            new Row { Prefix = "rosyboa-", MinM = -60, MaxM = 1700, MinT = 14, MaxT = 26, MinRain = 0.00f, MaxRain = 0.28f, MaxForest = 0.15f, MaxShrubs = 1, KeepRuntimeTemp = true,
                Note = "rosy boa: rocky desert and dry chaparral slopes of southern California, north to Death Valley; none in the San Joaquin valley",
                Range = new[] { B(34.3, 36.8, -118.2, -114.1), B(32.5, 34.3, -118.0, -114.1) } },
            new Row { Prefix = "hornedlizard-coast-", MinM = 10, MaxM = 2400, MinT = 12, MaxT = 20, MinRain = 0.05f, MaxRain = 0.50f, MaxForest = 0.35f, MaxShrubs = 0.8f, KeepRuntimeTemp = true,
                Note = "coast horned lizard: southern California, the central coast and Bay Area, the Sierra foothills and Central Valley edge",
                Range = new[] { B(32.53, 35.2, -120.8, -116.3), B(35.2, 38.2, -122.7, -120.0), B(36.0, 40.8, -122.3, -119.5) } },
            new Row { Prefix = "hornedlizard-desert-", MinM = -60, MaxM = 2000, MinT = 5, MaxT = 26, MinRain = 0.00f, MaxRain = 0.25f, MaxForest = 0.10f, MaxShrubs = 0.8f, KeepRuntimeTemp = true,
                Note = "desert horned lizard: the Mojave and the Great Basin of California, SE Oregon, NE California (unverified); none in Washington",
                Range = new[] { B(34.0, 38.5, -118.6, -114.6), B(42.0, 43.9, -120.5, -117.0), B(42.0, 44.0, -121.8, -120.5), B(40.8, 42.0, -121.0, -120.0) } },

            // ---- turtles (turtles-r1.md)
            new Row { Prefix = "deserttortoise-", MinM = -60, MaxM = 1500, MinT = 16, MaxT = 26, MinRain = 0.00f, MaxRain = 0.20f, MaxForest = 0.15f, MaxShrubs = 1,
                Note = "desert tortoise: the Mojave and Colorado deserts", Range = new[] { B(32.5, 37.6, -118.6, -114.0) } },
            new Row { Prefix = "pondturtle-", MinM = -10, MaxM = 1500, MinT = 8, MaxT = 20, MinRain = 0.20f, MaxRain = 1, MaxForest = 1, MaxShrubs = 1,
                Note = "western pond turtle: western Oregon and California west of the Cascade-Sierra crest, south Puget Sound; spawns in water",
                Range = new[] { B(32.0, 46.3, -124.5, -118.5), B(46.8, 47.4, -123.2, -122.3) } },

            // ---- the cougar (cougar-r2.md proposed nothing): all three states, every elevation a cat walks, no boxes, off the islands.
            // IUCN: the mountain lion ranges over the whole West Coast; the entity file's climate and forest-or-shrubs cover stay
            new Row { Prefix = "cougar-", MinM = -100, MaxM = 3500, Note = "cougar: the three states (chosen here: no proposal), any climate its file allows" },
        };

        // -------------------------------------------------------------------------------------------------------------------

        static readonly Dictionary<AssetLocation, Row> byCode = new Dictionary<AssetLocation, Row>();
        static ICoreServerAPI sapi, hooked;
        static Land.Geo model;

        /// <summary>Lets go of the server and the terrain model when the world closes, so they can be collected.</summary>
        internal static void Release()
        {
            byCode.Clear();
            sapi = null; hooked = null; model = null;
        }

        /// <summary>The row of an entity code of ours, or null.</summary>
        internal static Row RowFor(AssetLocation code)
        {
            if (code?.Path == null || code.Domain != "realworldassets") return null;
            foreach (var r in Rows) if (code.Path.StartsWith(r.Prefix)) return r;
            return null;
        }

        internal static bool Is(AssetLocation code) => RowFor(code) != null;

        /// <summary>Sets each row's band and limits on its entity types and hooks the range handler. Returns how many entity types were changed.</summary>
        public static int Apply(ICoreServerAPI api, Land land)
        {
            sapi = api;
            model = land.Model;
            byCode.Clear();
            int n = 0;
            foreach (EntityProperties type in api.World.EntityTypes)
            {
                Row r = RowFor(type.Code);
                var sc = type.Server?.SpawnConditions;
                if (r == null) continue;
                byCode[type.Code] = r;   // also the young (no spawn conditions): they come through the handler as companions
                if (sc == null) continue;
                float minY = land.RelativeY(r.MinM);
                float maxY = r.MaxM >= Open ? 99f : land.RelativeY(r.MaxM);
                float seaTop = r.SeaTopM >= 0 ? land.RelativeY(r.SeaTopM) : 0;
                n += Wildlife.Edit(sc, c =>
                {
                    bool runtime = ReferenceEquals(c, sc.Runtime);
                    if (!r.Sea) { c.MinY = minY; c.MaxY = maxY; }
                    else if (r.SeaTopM >= 0) c.MaxY = seaTop;
                    if (r.MinT.HasValue && !(runtime && r.KeepRuntimeTemp)) c.MinTemp = r.MinT.Value;
                    if (r.MaxT.HasValue && !(runtime && r.KeepRuntimeTemp)) c.MaxTemp = r.MaxT.Value;
                    if (r.MinRain.HasValue) c.MinRain = r.MinRain.Value;
                    if (r.MaxRain.HasValue) c.MaxRain = r.MaxRain.Value;
                    if (r.MinForest.HasValue) c.MinForest = r.MinForest.Value; else if (r.ZeroMins) c.MinForest = 0;
                    if (r.MaxForest.HasValue) c.MaxForest = r.MaxForest.Value;
                    if (r.MinShrubs.HasValue) c.MinShrubs = r.MinShrubs.Value; else if (r.ZeroMins) c.MinShrubs = 0;
                    if (r.MaxShrubs.HasValue) c.MaxShrubs = r.MaxShrubs.Value;
                    if (r.MinForestOrShrubs.HasValue) c.MinForestOrShrubs = r.MinForestOrShrubs.Value; else if (r.ZeroMins) c.MinForestOrShrubs = 0;
                });
            }
            if (byCode.Count > 0 && !ReferenceEquals(hooked, api)) { api.Event.OnTrySpawnEntity += InRange; hooked = api; }
            return n;
        }

        static bool InBoxes(Box[] boxes, double lat, double lon)
        {
            foreach (var b in boxes) if (b.Has(lat, lon)) return true;
            return false;
        }

        /// <summary>Each spawn try of one of our animals: no spawn outside its boxes, and no land animal on the Channel Islands
        /// except where its row lives there.</summary>
        static bool InRange(IBlockAccessor ba, ref EntityProperties properties, Vec3d pos, long herdId)
        {
            if (properties?.Code == null || pos == null || model == null || !byCode.TryGetValue(properties.Code, out Row r)) return true;
            model.ToGeo(pos.X, pos.Z, out double lat, out double lon);
            if (!r.Sea) foreach (var b in ChannelIslands) if (b.Has(lat, lon)) return InBoxes(r.IslandRange, lat, lon);
            return r.Range.Length == 0 || InBoxes(r.Range, lat, lon);
        }

        /// <summary>For /rw wildlife: each row's band, range and islands, and the loaded animals of ours outside their range.</summary>
        public static string Summary()
        {
            if (sapi == null) return "";
            var sb = new System.Text.StringBuilder();
            sb.AppendLine("our animals' real places (OwnFauna; real metres, boxes are latitude/longitude, none = anywhere the climate allows):");
            foreach (var r in Rows)
            {
                string band = r.Sea ? (r.SeaTopM >= 0 ? $"at sea, hauls out to {r.SeaTopM:0} m" : "at sea") : (r.MaxM >= Open ? $"{r.MinM:0} m up" : $"{r.MinM:0}..{r.MaxM:0} m");
                string temp = r.MinT.HasValue || r.MaxT.HasValue ? $", temp {r.MinT}..{r.MaxT}{(r.KeepRuntimeTemp ? " (worldgen)" : "")}" : "";
                string rain = r.MinRain.HasValue || r.MaxRain.HasValue ? $", rain {r.MinRain}..{r.MaxRain}" : "";
                string forest = r.MinForest.HasValue ? $", forest from {r.MinForest}" : "";
                sb.AppendLine(System.FormattableString.Invariant($"  {r.Prefix} {band}{temp}{rain}{forest}, {(r.Range.Length == 0 ? "no boxes" : r.Range.Length + " boxes")}, islands: {(r.IslandRange.Length > 0 ? "yes" : "no")}{(r.Note != null ? " - " + r.Note : "")}"));
            }
            int outside = 0;
            var odd = new SortedSet<string>();
            foreach (var e in sapi.World.LoadedEntities.Values)
            {
                if (e.Code == null || !e.Alive || e.WatchedAttributes.GetBool("rwzoo") || !byCode.ContainsKey(e.Code)) continue;
                EntityProperties p = e.Properties;
                if (!InRange(null, ref p, e.Pos.XYZ, 0)) { outside++; odd.Add(e.Code.Path); }
            }
            sb.AppendLine($"  loaded and outside their range (zoo animals excepted): {outside}" + (odd.Count > 0 ? ": " + string.Join(", ", odd) : ""));
            return sb.ToString().TrimEnd();
        }
    }
}
