using System;

namespace RealWorld.Geo
{
    /// <summary>
    /// Transverse Mercator on the WGS84 ellipsoid (Krüger's series to third order: well under a millimetre within a few hundred
    /// km of the central meridian), centred on one point: that point maps to (0, 0), easting grows east, northing north, in
    /// metres, with scale 1 on the central meridian. A world centred on its GPS point therefore keeps 1 block = 1 m with
    /// almost no distortion (scale error 1 + (d/R)²/2: 0.46% at 610 km east or west of the centre).
    /// </summary>
    public sealed class TransverseMercator
    {
        const double A = 6378137.0, F = 1 / 298.257223563;
        static readonly double N = F / (2 - F);
        static readonly double Ahat = A / (1 + N) * (1 + N * N / 4 + N * N * N * N / 64);
        static readonly double[] Alpha =
        {
            N / 2 - 2 * N * N / 3 + 5 * N * N * N / 16,
            13 * N * N / 48 - 3 * N * N * N / 5,
            61 * N * N * N / 240,
        };
        static readonly double[] Beta =
        {
            N / 2 - 2 * N * N / 3 + 37 * N * N * N / 96,
            N * N / 48 + N * N * N / 15,
            17 * N * N * N / 480,
        };
        static readonly double[] Delta =
        {
            2 * N - 2 * N * N / 3 - 2 * N * N * N,
            7 * N * N / 3 - 8 * N * N * N / 5,
            56 * N * N * N / 15,
        };
        static readonly double TwoSqrtN = 2 * Math.Sqrt(N) / (1 + N);

        public readonly double Lat0, Lon0;
        readonly double lon0Rad, northing0;

        public TransverseMercator(double lat0, double lon0)
        {
            Lat0 = lat0;
            Lon0 = lon0;
            lon0Rad = lon0 * Math.PI / 180;
            northing0 = 0;
            Forward(lat0, lon0, out _, out double n0);
            northing0 = n0;
        }

        /// <summary>Degrees to metres east and north of the centre.</summary>
        public void Forward(double lat, double lon, out double easting, out double northing)
        {
            double phi = lat * Math.PI / 180, dl = lon * Math.PI / 180 - lon0Rad;
            double sinPhi = Math.Sin(phi);
            double t = Math.Sinh(Atanh(sinPhi) - TwoSqrtN * Atanh(TwoSqrtN * sinPhi));
            double xiP = Math.Atan2(t, Math.Cos(dl));
            double etaP = Atanh(Math.Sin(dl) / Math.Sqrt(1 + t * t));
            double xi = xiP, eta = etaP;
            for (int j = 1; j <= 3; j++)
            {
                xi += Alpha[j - 1] * Math.Sin(2 * j * xiP) * Math.Cosh(2 * j * etaP);
                eta += Alpha[j - 1] * Math.Cos(2 * j * xiP) * Math.Sinh(2 * j * etaP);
            }
            easting = Ahat * eta;
            northing = Ahat * xi - northing0;
        }

        /// <summary>Metres east and north of the centre to degrees.</summary>
        public void Inverse(double easting, double northing, out double lat, out double lon)
        {
            double xi = (northing + northing0) / Ahat, eta = easting / Ahat;
            double xiP = xi, etaP = eta;
            for (int j = 1; j <= 3; j++)
            {
                xiP -= Beta[j - 1] * Math.Sin(2 * j * xi) * Math.Cosh(2 * j * eta);
                etaP -= Beta[j - 1] * Math.Cos(2 * j * xi) * Math.Sinh(2 * j * eta);
            }
            double chi = Math.Asin(Math.Sin(xiP) / Math.Cosh(etaP));
            double phi = chi;
            for (int j = 1; j <= 3; j++) phi += Delta[j - 1] * Math.Sin(2 * j * chi);
            lat = phi * 180 / Math.PI;
            lon = (lon0Rad + Math.Atan2(Math.Sinh(etaP), Math.Cos(xiP))) * 180 / Math.PI;
        }

        static double Atanh(double x) => 0.5 * Math.Log((1 + x) / (1 - x));
    }
}
