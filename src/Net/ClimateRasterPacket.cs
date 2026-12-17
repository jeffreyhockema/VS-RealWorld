using ProtoBuf;

namespace RealWorld.Net
{
    /// <summary>
    /// Server to client, on join, on the "realworld-climate" channel: the real climate over the whole world as a coarse
    /// raster in world block coordinates, for the world map's climate overlay (src/Client/ClimateOverlay.cs). Pixel (i, j)
    /// covers x from i * CellBlocks to (i + 1) * CellBlocks and z from j * CellBlocks to (j + 1) * CellBlocks (north is
    /// small z, as on the map). <see cref="Data"/> is the deflated planes (row-major, little-endian): the annual mean
    /// temperature as ushort tenths of a degree over −100 (65535 = no data), then the annual precipitation as ushort
    /// whole millimetres (65535 = no data); each plane is stored as differences from the pixel to its left.
    /// </summary>
    [ProtoContract(ImplicitFields = ImplicitFields.AllPublic)]
    public class ClimateRaster
    {
        public int Width, Height, CellBlocks;
        public byte[] Data;
    }
}
