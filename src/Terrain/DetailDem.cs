using System;
using RealWorld.Data;

namespace RealWorld.Terrain
{
    /// <summary>
    /// The lidar detail (<c>&lt;cell&gt;.rwd</c>, docs/FORMAT.md "Detail"): a height offset on a 1/9 arc-second grid (about
    /// 1 m) to add to the 10 m elevation, where lidar shows what the 10 m DEM rounds away (sea cliffs, canyon walls, crater
    /// rims). Zero wherever the bake has no detail; already faded to zero at the lidar's edges, so it needs no blending here.
    /// </summary>
    public sealed class DetailDem : IDisposable
    {
        /// <summary>1/9 arc-second: 9 detail samples per 10 m sample, each way.</summary>
        public const int SamplesPerDegree = 97200;
        /// <summary>Decoded tiles kept (540² int16 each, 583 KB): about 110 MB at most.</summary>
        const int MaxTiles = 192;

        readonly CellStore store;
        readonly int layer;

        DetailDem(CellStore store)
        {
            this.store = store;
            layer = store.LayerHandle("dz");
        }

        /// <summary>The detail in the data folders (each place from the folder that owns it), or null when they have none.</summary>
        public static DetailDem Open(DataRegions regions, Action<string> log)
        {
            var s = new CellStore(regions, log, MaxTiles, ".rwd", SamplesPerDegree);
            if (!s.AnyFiles())
            {
                s.Dispose();
                return null;
            }
            log?.Invoke("Real World: lidar detail found (.rwd): the ground there is refined to about 1 m");
            return new DetailDem(s);
        }

        /// <summary>Metres to add to the 10 m elevation at a point (0 where there is no detail).</summary>
        public double Offset(double lat, double lon) => store.SampleOffset(layer, lat, lon);

        public void Dispose() => store.Dispose();
    }
}
