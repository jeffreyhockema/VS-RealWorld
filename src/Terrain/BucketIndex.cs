using System;

namespace RealWorld.Terrain
{
    /// <summary>
    /// A 64-block bucket index over a set of items (segments or footprints) in compressed rows: the sorted keys of the
    /// buckets that hold anything, one start per bucket and one flat item array, built in passes over the items at load.
    /// Within a bucket the items run in ascending number, the order the old per-bucket lists had, so a query that walks
    /// buckets in the same order sees the same sequence.
    /// </summary>
    sealed class BucketIndex
    {
        readonly long[] keys;
        readonly int[] start;
        readonly int[] items;

        public static long Key(int bxi, int bzi) => ((long)bxi << 32) ^ (uint)bzi;

        /// <summary>The bucket ranges (inclusive) item i falls into.</summary>
        public delegate void Range(int i, out int x0, out int x1, out int z0, out int z1);

        public BucketIndex(int n, Range range)
        {
            // pass 1: every (item, bucket) key, then the distinct ones sorted
            long total = 0;
            for (int i = 0; i < n; i++)
            {
                range(i, out int x0, out int x1, out int z0, out int z1);
                total += (long)(x1 - x0 + 1) * (z1 - z0 + 1);
            }
            var all = new long[total];
            long p = 0;
            for (int i = 0; i < n; i++)
            {
                range(i, out int x0, out int x1, out int z0, out int z1);
                for (int bxi = x0; bxi <= x1; bxi++)
                    for (int bzi = z0; bzi <= z1; bzi++) all[p++] = Key(bxi, bzi);
            }
            Array.Sort(all);
            int distinct = 0;
            for (long k = 0; k < all.Length; k++)
                if (k == 0 || all[k] != all[k - 1]) all[distinct++] = all[k];
            keys = new long[distinct];
            Array.Copy(all, keys, distinct);
            all = null;
            // pass 2: how many items each bucket holds; pass 3: fill, in ascending item number
            start = new int[distinct + 1];
            for (int i = 0; i < n; i++)
            {
                range(i, out int x0, out int x1, out int z0, out int z1);
                for (int bxi = x0; bxi <= x1; bxi++)
                    for (int bzi = z0; bzi <= z1; bzi++) start[Array.BinarySearch(keys, Key(bxi, bzi)) + 1]++;
            }
            for (int b = 0; b < distinct; b++) start[b + 1] += start[b];
            items = new int[start[distinct]];
            var fill = new int[distinct];
            for (int i = 0; i < n; i++)
            {
                range(i, out int x0, out int x1, out int z0, out int z1);
                for (int bxi = x0; bxi <= x1; bxi++)
                    for (int bzi = z0; bzi <= z1; bzi++)
                    {
                        int b = Array.BinarySearch(keys, Key(bxi, bzi));
                        items[start[b] + fill[b]++] = i;
                    }
            }
        }

        /// <summary>The items of bucket (bxi, bzi) are <c>Items[from..to)</c>; false when it is empty.</summary>
        public bool TryGet(int bxi, int bzi, out int from, out int to)
        {
            int b = Array.BinarySearch(keys, Key(bxi, bzi));
            if (b < 0) { from = to = 0; return false; }
            from = start[b]; to = start[b + 1];
            return true;
        }

        public int[] Items => items;

        public long Bytes => 8L * keys.Length + 4L * start.Length + 4L * items.Length;
    }
}
