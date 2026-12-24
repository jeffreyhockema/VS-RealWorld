using System;
using RealWorld.Data;
using RealWorld.Geo;

namespace RealWorld.Terrain
{
    /// <summary>
    /// The world's shape, from block coordinates: the map's centre is the GPS centre, x grows east and z south (Vintage Story's
    /// north is −z), 1 block = 1 m. Inside the radius and the data's coverage the ground is the real elevation; elsewhere it is
    /// open sea, with a slope down to it along the radius' edge (the baker already slopes the coverage's own edges).
    /// </summary>
    public sealed class TerrainModel
    {
        public readonly WorldParams P;
        public readonly TransverseMercator Projection;
        public readonly CellStore Cells;
        public WaterLines Lines;
        /// <summary>Mapped waterfalls and rapids (null when the bake has none).</summary>
        public WaterPoints Points;
        /// <summary>Roads and railways, when the world has them on (null otherwise).</summary>
        public RoadLines Roads;
        /// <summary>The coastal surface (.rws; null when the bake has none): its specks of surf the DEM took for land
        /// (<see cref="Worldgen.SurfacePass.Awash"/>) are put under the sea.</summary>
        public VegetationMap Surface;
        /// <summary>Basins below sea level that the sea does not reach (<c>.rwn</c>, docs/FORMAT.md "Basins"; null when the data
        /// has none): inside one the ground is not flooded with the sea, dry ground keeps its real height (not squeezed like
        /// the sea floor) and a lake keeps its own surface. Without it, all ground below the sea's surface is sea, as before.</summary>
        public VegetationMap Basins;
        /// <summary>Lakes that are dry most of the year (config/ephemeral-lakes.json; null for none): their bed is laid at the water's
        /// surface, or one block under it for a shallow lake, in place of the baked lake.</summary>
        public EphemeralLakes Ephemeral;
        /// <summary>The rain in a year (mm) at a latitude and longitude, +∞ where the climate data has none; null: not known. Says which
        /// streams are dry washes (<see cref="WorldParams.StreamRules"/>).</summary>
        public Func<double, double, double> RainMm;
        /// <summary>The lidar detail over the 10 m elevation (<c>.rwd</c>; null when the data has none).</summary>
        public DetailDem Detail;
        readonly double cx, cz, radiusM;
        /// <summary>Islets of surf-zone land (<see cref="SurfaceIslets"/>), found per lattice cell and remembered.</summary>
        SurfaceIslets islets;
        SurfaceIslets Islets => islets ?? System.Threading.Interlocked.CompareExchange(ref islets, new SurfaceIslets(SurfaceZoneClass), null) ?? islets;
        /// <summary>The elevation and water surface layers' handles in <see cref="Cells"/> (looked up once, not per sample).</summary>
        readonly int elevLayer, wsurfLayer;

        public int SeaLevel => P.SeaLevel;

        public TerrainModel(WorldParams p, CellStore cells)
        {
            P = p;
            Cells = cells;
            if (cells != null) { elevLayer = cells.LayerHandle("elev"); wsurfLayer = cells.LayerHandle("wsurf"); }
            Projection = new TransverseMercator(p.CenterLat, p.CenterLon);
            cx = p.MapSizeX / 2.0;
            cz = p.MapSizeZ / 2.0;
            radiusM = p.RadiusKm * 1000;
        }

        public void ToGeo(double x, double z, out double lat, out double lon) => Projection.Inverse(x - cx, cz - z, out lat, out lon);

        public void ToBlock(double lat, double lon, out double x, out double z)
        {
            Projection.Forward(lat, lon, out double e, out double n);
            x = cx + e;
            z = cz - n;
        }

        /// <summary>Distance (m) from the world's centre.</summary>
        public double DistanceFromCenter(double x, double z)
        {
            double e = x - cx, n = cz - z;
            return Math.Sqrt(e * e + n * n);
        }

        /// <summary>The real elevation (m) at a block column's centre, or the open sea's floor.</summary>
        public double ElevationAt(double x, double z, out bool inData) => ElevationAt(x, z, out inData, out _, out _);

        public double ElevationAt(double x, double z, out bool inData, out double lat, out double lon)
        {
            double e = x - cx, n = cz - z;
            double d = Math.Sqrt(e * e + n * n);
            double sea = -P.OpenSeaDepthM;
            inData = false;
            lat = lon = double.NaN;
            if (d >= radiusM) return sea;
            Projection.Inverse(e, n, out lat, out lon);
            double h = Cells.Sample(elevLayer, lat, lon);
            if (double.IsNaN(h)) return sea;
            inData = true;
            var detail = Detail;   // the field is nulled at shutdown while generation threads may still be here
            if (detail != null) h += detail.Offset(lat, lon);
            double ramp = P.EdgeRampM;
            // new worlds (SeaRules 1) bring deeper sea floor up to the open sea's too, so the sea has no wall at the edge
            if (d > radiusM - ramp && (h > sea || P.SeaRules >= 1))
            {
                double t = (d - (radiusM - ramp)) / ramp;
                t = t * t * (3 - 2 * t);
                h = h + (sea - h) * t;
            }
            return h;
        }

        /// <summary>What a block column is, for <see cref="SurfaceIslets"/>: 0 sea (below the sea's surface, or a speck of surf),
        /// 1 low flat land (no more than <see cref="SurfaceIslets.MaxHalves"/> half blocks over the sea), 2 anything else (higher
        /// ground, a lake or river, a basin, outside the data).</summary>
        internal int SurfaceZoneClass(double x, double z) => LowLandClass(x, z, SurfaceIslets.MaxHalves);

        SurfaceIslets seaRocks;
        /// <summary>Whether a block column is on a sea rock: a piece of land no bigger than about 0.15 ha and nowhere higher than
        /// <see cref="Worldgen.SurfacePass.WashedBlocks"/> blocks over the sea, with the sea all round it. The lidar sees the
        /// rock; the surface classes' 10 m samples miss many of them (Ecola, Cape Perpetua), and they had soil and grass.</summary>
        internal bool OnSeaRock(double x, double z)
        {
            var r = seaRocks ?? System.Threading.Interlocked.CompareExchange(ref seaRocks,
                new SurfaceIslets((a, b) => LowLandClass(a, b, 2 * Worldgen.SurfacePass.WashedBlocks), 170), null) ?? seaRocks;
            return r.IsIslet(x, z, false);
        }

        int LowLandClass(double x, double z, int maxHalves)
        {
            double h = ElevationAt(x, z, out bool inData, out double lat, out double lon);
            if (!inData || InBasinGeo(lat, lon) || !double.IsNaN(Cells.Sample(wsurfLayer, lat, lon, bilinear: true))) return 2;
            int g2 = Halves(h);
            var surface = Surface;
            if (g2 < 0 || (surface != null && surface.ClassAtGeo(lat, lon) == Worldgen.SurfacePass.Awash)) return 0;
            return g2 <= maxHalves ? 1 : 2;
        }

        /// <summary>Whether a place is inside a marked basin (<see cref="Basins"/>): below sea level but not under the sea.</summary>
        public bool InBasinGeo(double lat, double lon) { var basins = Basins; return basins != null && basins.ClassAtGeo(lat, lon) != 0; }

        /// <summary>Whether a block position (x east, z south) is inside a marked basin; false outside the data.</summary>
        public bool InBasin(double x, double z)
        {
            var basins = Basins;
            if (basins == null || !GeoInWorld(x, z, out double lat, out double lon) || basins.ClassAtGeo(lat, lon) == 0) return false;
            return HasElevation(lat, lon);
        }

        /// <summary>The latitude and longitude of a block position inside the world's circle (false outside it, as
        /// <see cref="ElevationAt(double, double, out bool, out double, out double)"/> reads it).</summary>
        bool GeoInWorld(double x, double z, out double lat, out double lon)
        {
            double e = x - cx, n = cz - z;
            lat = lon = double.NaN;
            if (Math.Sqrt(e * e + n * n) >= radiusM) return false;
            Projection.Inverse(e, n, out lat, out lon);
            return true;
        }

        /// <summary>Whether the elevation data has a value at a place (ElevationAt's inData, inside the circle): the one
        /// sample, without the lidar detail or the edge ramp, which a yes or no does not need.</summary>
        bool HasElevation(double lat, double lon) => !double.IsNaN(Cells.Sample(elevLayer, lat, lon));

        /// <summary>Metres above sea level (not the data's datum: see <see cref="WorldParams.SeaDatumM"/>) to blocks above sea level, by the world's vertical mode.
        /// <paramref name="dry"/>: the place is dry ground in a basin below sea level (<see cref="InBasin"/>), 1:1 at any depth;
        /// only the sea floor is squeezed by the deep-sea compression.</summary>
        public double VerticalBlocks(double h, bool dry = false)
        {
            if (!dry && h < -P.DeepSeaM && P.SeaRules >= 1) return -DeepBlocks(-h);
            if (P.Vertical != "compressed" || h <= P.CompressAboveM) return h;
            return P.CompressAboveM + (h - P.CompressAboveM) * P.CompressFactor;
        }

        /// <summary>
        /// Blocks below the sea's surface for a depth (m) past <see cref="WorldParams.DeepSeaM"/> (<see cref="WorldParams.SeaRules"/>
        /// 1): 1:1 down to it, then closing smoothly on the world's floor (3 blocks above the mantle) without reaching it,
        /// so the shelf keeps its real shape and the deep sea still fits: with sea level 110 and 40 m, 80 m of water
        /// is 70 blocks, 150 m is 93 and 3,000 m is 106.
        /// </summary>
        double DeepBlocks(double depth)
        {
            double d0 = P.DeepSeaM, room = Math.Max(1, SeaLevel - 4 - d0);
            return d0 + room * (1 - Math.Exp(-(depth - d0) / room));
        }

        /// <summary>The highest ground the chunks get (<see cref="ColumnAt"/> keeps it that far below the world's top).</summary>
        int MaxTop => P.MapSizeY - 3;

        public int TopY(double x, double z)
        {
            double h = ElevationAt(x, z, out bool inData, out double lat, out double lon);
            return Math.Clamp(TopOf(Halves(h, inData && InBasinGeo(lat, lon))), 1, MaxTop);
        }

        /// <summary>Data surfaces at or below this (m, data datum) are tidal: salt water, in worlds whose sea is at 1.0 m.</summary>
        public const double SaltBelowM = 1.5;

        /// <summary>Data surfaces at or below this (m, data datum) are tidal: salt water. Half a metre above the sea's surface
        /// (<see cref="WorldParams.SeaDatumM"/>), never below <see cref="SaltBelowM"/>.</summary>
        public double SaltBelow => Math.Max(SaltBelowM, P.SeaDatumM + 0.5);

        /// <summary>A height (m, data datum) as half blocks above the sea's surface, rounded to the nearest half block.</summary>
        public int Halves(double h, bool dry = false) => (int)Math.Round(2 * VerticalBlocks(h - P.SeaDatumM, dry));

        /// <summary>The top full block under a height in half blocks (<see cref="Halves"/>); an odd count has a slab on it.</summary>
        public int TopOf(int halves) => SeaLevel - 1 + (halves >> 1);

        /// <summary>
        /// A water surface (m, data datum) in half blocks above the sea's surface. Not rounded to the nearest: the baked
        /// levels are in quarter metres, so half of them would sit exactly on a rounding boundary (the sea datum is a whole
        /// metre) and the least wobble of the sampling would flip single blocks up and down across a flat river. The
        /// boundary is moved to 3/4 of a half block, between two quarter-metre steps.
        /// </summary>
        public int WaterHalves(double h, bool dry = false) => (int)Math.Floor(2 * VerticalBlocks(h - P.SeaDatumM, dry) + 0.25);

        /// <summary>The top water block for a surface in half blocks; an odd count is a half-full block.</summary>
        public int WaterTopOf(int halves) => SeaLevel - 1 + ((halves + 1) >> 1);

        /// <summary>A direction's flow index (<see cref="Column.Flow"/>): n, ne, e, se, s, sw, w, nw (x east, z south).</summary>
        public static sbyte FlowIndex(double dx, double dz)
        {
            int sector = (int)Math.Round(Math.Atan2(dz, dx) / (Math.PI / 4));
            return (sbyte)(((sector + 2) % 8 + 8) % 8);
        }

        /// <summary>How far (blocks) a lake's or wide river's water looks for the path through it that gives its flow.</summary>
        public const double WideFlowReach = 200;

        public struct Column
        {
            /// <summary>The top solid full block.</summary>
            public int Top;
            /// <summary>Whether a half-block slab goes on <see cref="Top"/> (the real ground is half a block higher).</summary>
            public bool Half;
            /// <summary>The top water block, or −1 for none.</summary>
            public int WaterTop;
            public bool Salt;
            /// <summary>The top water block is half full (the real surface is half a block lower than a full one).</summary>
            public bool WaterHalf;
            /// <summary>Which way the water runs (<see cref="FlowIndex"/>), or −1: standing (lakes, the sea, salt water).</summary>
            public sbyte Flow;
            /// <summary>On a road or railway's surface (graded to it; its water, if any, goes under it as if in a culvert).</summary>
            public bool Road;
            /// <summary>In the channel of a dry wash (<see cref="WorldParams.StreamRules"/>): a bed of sand and gravel, no water.</summary>
            public bool Wash;
        }

        /// <summary>The most a road is cut into or built up from the ground (blocks): past it, the data's road and the DEM disagree.</summary>
        public const int RoadMaxCut = 4, RoadMaxFill = 4, RoadMaxApproachFill = 40;

        /// <summary>
        /// One block column: the ground, then lakes and wide rivers (the wsurf layer), then the stream lines (their channel
        /// carved down to its bed, a bank raised to the water's level where the ground beside it is lower), then the sea.
        /// The ground is worked out to the nearest half block: <see cref="Column.Half"/> marks a slab on the top block.
        /// <paramref name="candidates"/> are the stream segments near this column (<see cref="WaterLines.Candidates"/>), and
        /// <paramref name="roadCandidates"/> the road segments (<see cref="RoadLines.Candidates"/>; null for none). A road
        /// sets the ground to its own smoothed height across its width (at most <see cref="RoadMaxCut"/> or
        /// <see cref="RoadMaxFill"/> blocks from the ground), and the ground beside it slopes back to its own height over a
        /// shoulder 1.5 blocks wide per block of difference. Bridges and tunnels are built by <see cref="Worldgen.RoadPass"/>
        /// (the ground is only cut where a deck is lower than it); lakes and wide rivers are left alone.
        /// </summary>
        public Column ColumnAt(double x, double z, WaterSet candidates,
            RoadSet roadCandidates = null, WaterSet widePaths = null)
        {
            double h = ElevationAt(x, z, out bool inData, out double lat, out double lon);
            // inside a basin below sea level that the sea does not reach: no sea fill, no deep-sea squeeze (docs/FORMAT.md "Basins")
            bool basin = inData && InBasinGeo(lat, lon);
            int g2 = Halves(h, basin);
            int w2 = int.MinValue;
            var c = new Column { WaterTop = -1, Flow = -1 };
            if (inData)
            {
                double ws = Cells.Sample(wsurfLayer, lat, lon, bilinear: true);
                if (!double.IsNaN(ws))
                {
                    int s2 = WaterHalves(ws, basin);
                    if (Ephemeral != null && Ephemeral.At(lat, lon, out bool shallowLake))
                    {
                        // a lake dry most of the year (Soda Lake, Alvord Lake): the bed is the playa floor, at the water's surface
                        // (a block under it for the real shallow lakes, with a sheet of water over it)
                        if (shallowLake) { s2 &= ~1; g2 = Math.Max(g2, s2 - 2); if (s2 > g2) { w2 = s2; c.Salt = false; g2 &= ~1; } }
                        else if (g2 < s2) g2 = s2 & ~1;
                    }
                    else if (s2 > g2)
                    {
                        w2 = s2; c.Salt = ws <= SaltBelow; g2 &= ~1;
                        // a wide river runs the way of the path the stream map draws through it; a lake's path is level
                        if (!c.Salt && widePaths != null && widePaths.Count > 0)
                        {
                            int seg = widePaths.NearestOf(x, z, out double d);
                            if (seg >= 0 && d <= WideFlowReach && widePaths.Flowing(seg))
                            {
                                widePaths.Direction(seg, out double fx, out double fz);
                                c.Flow = FlowIndex(fx, fz);
                            }
                        }
                    }
                }
                else if (Lines != null && candidates != null && candidates.Count > 0
                    && candidates.Nearest(x, z, 1.5, false, out double inside, out double surface, out double bedDepth, out _, out int seg, Channels.Wet))
                {
                    if (inside < 0) c.Wash = CarveWash(ref g2, x, z, candidates, basin);   // a wash up to the bank, which then stands across it
                    // a mapped waterfall: the stream's fall either side of it gathered into one step there
                    if (Points != null && Points.NearestFall(x, z, out double wfx, out double wfz))
                    {
                        candidates.Direction(seg, out double dx, out double dz);
                        double u = (x - wfx) * dx + (z - wfz) * dz, r = WaterPoints.FallReach;
                        if (Math.Abs(u) <= r)
                        {
                            double slope = candidates.Slope(seg);
                            surface += u < 0 ? slope * (u + r) : -slope * (r - u);
                        }
                    }
                    int s2 = WaterHalves(surface, basin);
                    if (inside >= 0)
                    {
                        int bed2 = s2 - 2 * Math.Max(1, (int)Math.Round(bedDepth));
                        if (bed2 < g2) g2 = bed2;
                        if (s2 > g2)
                        {
                            // a stream in a basin below sea level is no tidal water
                            w2 = s2; c.Salt = !basin && surface <= SaltBelow - 0.5; g2 &= ~1;
                            if (!c.Salt && candidates.Flowing(seg))
                            {
                                candidates.Direction(seg, out double fx, out double fz);
                                c.Flow = FlowIndex(fx, fz);
                            }
                        }
                    }
                    // the bank: up to the water's surface where the ground beside the channel is lower. Not where a creek
                    // at sea level crosses ground below the sea (its mouth): that bank was a strip of dry land between the
                    // creek and the sea, and out over tidal flats a levee; there the sea fills in beside the channel
                    else if (g2 < s2 && (basin || g2 >= 0 || s2 > 0)) g2 = s2;
                }
                else if (Lines != null && candidates != null && candidates.Count > 0) c.Wash = CarveWash(ref g2, x, z, candidates, basin);
                // a speck of surf the DEM took for land (lidar on breaking waves): the sea runs over it
                var surf = Surface;
                if (w2 == int.MinValue && g2 >= 0 && surf != null && surf.ClassAtGeo(lat, lon) == Worldgen.SurfacePass.Awash)
                    g2 = -2;
                // low flat ground cut off from the shore by the sea (lidar on the surf over a shelf: grassy "islets" a few blocks
                // off a cliff coast): the sea runs over it too, see SurfaceIslets
                else if (w2 == int.MinValue && g2 >= 0 && g2 <= SurfaceIslets.MaxHalves && surf != null && SurfaceIslets.Enabled
                    && Islets.IsIslet(x, z, basin))
                    g2 = -2;
                if (w2 != int.MinValue)
                {
                    c.WaterTop = WaterTopOf(w2);
                    c.WaterHalf = (w2 & 1) != 0 && !c.Salt;
                }
                if (double.IsNaN(ws) && Roads != null && roadCandidates != null && roadCandidates.Count > 0)
                    GradeRoad(ref c, ref g2, x, z, h, roadCandidates, basin);
            }
            c.Top = TopOf(g2);
            c.Half = (g2 & 1) != 0;
            // ground below the sea's surface with no water above it is sea; not in a basin (its lakes keep their own surface)
            if (!basin && c.Top < SeaLevel - 1 && c.WaterTop < SeaLevel - 1)
            {
                c.WaterTop = SeaLevel - 1; c.Salt = true; c.Half = false; c.WaterHalf = false; c.Flow = -1; c.Wash = false;
            }
            if (c.WaterTop > c.Top) c.Half = false;
            c.Top = Math.Clamp(c.Top, 1, MaxTop);
            if (c.WaterTop >= P.MapSizeY - 2) c.WaterTop = P.MapSizeY - 2;
            return c;
        }

        /// <summary>
        /// The channel of a dry wash (<see cref="WaterSet.Dry"/>) cut into the ground, where a column is in one. Beside a lake, pond or wide river
        /// the bed stands level with the water, so that nothing runs out into the wash (beside a stream its bank does that: <see cref="ColumnAt"/>).
        /// </summary>
        bool CarveWash(ref int g2, double x, double z, WaterSet candidates, bool basin)
        {
            if (!candidates.Nearest(x, z, 0, false, out _, out double surface, out double bedDepth, out _, out _, Channels.Dry)) return false;
            int bed2 = WaterHalves(surface, basin) - 2 * Math.Max(1, (int)Math.Round(bedDepth));
            for (int k = 0; k < 4; k++)
            {
                double ws = WaterAreaSurface(x + (k == 0 ? 1 : k == 1 ? -1 : 0), z + (k == 2 ? 1 : k == 3 ? -1 : 0));
                if (!double.IsNaN(ws)) bed2 = Math.Max(bed2, WaterHalves(ws, basin));
            }
            // low ground by the sea: not cut below the sea's level, which would fill it with the sea
            if (!basin) bed2 = Math.Max(bed2, 0);
            if (bed2 < g2) g2 = bed2;
            return true;
        }

        void GradeRoad(ref Column c, ref int g2, double x, double z, double h, RoadSet roadCandidates, bool basin)
        {
            int natural = Halves(h, basin);
            // a bridge deck lower than the ground (its ends, where the data's heights disagree): the ground is cut to it
            if (Roads.Query(x, z, roadCandidates, out var bridge, RoadLines.Kind.Bridge) && bridge.Inside)
            {
                int deck = DeckHalves(bridge, basin);
                if (deck <= g2) { g2 = deck; c.WaterTop = -1; c.Road = true; c.Wash = false; return; }
            }
            if (!Roads.Query(x, z, roadCandidates, out var hit)) return;
            // a bridge's approach is built up on purpose (the baker raised it to meet a level deck): let it stand high
            int fill = (hit.Flags & RoadLines.FlagApproach) != 0 ? RoadMaxApproachFill : RoadMaxFill;
            int ry = Math.Clamp(Halves(hit.Z, basin), natural - 2 * RoadMaxCut, natural + 2 * fill);
            // rails sit in the block over the ballast: railways keep to whole blocks
            if (hit.Class == RoadLines.ClassRail) ry &= ~1;
            double outside = hit.D - hit.HalfWidth;
            if (outside <= 0)
            {
                g2 = ry;
                c.WaterTop = -1;
                c.Road = true;
                c.Wash = false;
                return;
            }
            // the shoulder: back to the ground (or the stream bank) beside the road; a stream's own water is left alone
            if (c.WaterTop > TopOf(g2)) return;
            double blend = Math.Max(1, Math.Abs(ry - g2) * 0.75);
            if (outside >= blend) return;
            g2 = (int)Math.Round(ry + (g2 - ry) * (outside / blend));
        }

        /// <summary>A bridge deck's height in half blocks; railway decks are whole blocks (the rails stand on them).</summary>
        public int DeckHalves(RoadLines.Hit bridge, bool dry = false)
        {
            int d = Halves(bridge.Z, dry);
            return bridge.Class == RoadLines.ClassRail ? d & ~1 : d;
        }

        /// <summary>Whether a lake, pond or wide river (the wsurf layer) covers a column, as <see cref="ColumnAt"/> reads it.</summary>
        public bool WaterAreaAt(double x, double z) => !double.IsNaN(WaterAreaSurface(x, z));

        /// <summary>The surface (m) of the lake, pond or wide river that covers a column (<see cref="WaterAreaAt"/>), or NaN.</summary>
        public double WaterAreaSurface(double x, double z)
        {
            if (!GeoInWorld(x, z, out double lat, out double lon)) return double.NaN;
            double ws = Cells.Sample(wsurfLayer, lat, lon, bilinear: true);
            return double.IsNaN(ws) || !HasElevation(lat, lon) ? double.NaN : ws;
        }
    }
}
