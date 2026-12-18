using System;
using System.IO;
using System.Threading;
using Vintagestory.API.Config;

namespace RealWorld.Data
{
    /// <summary>
    /// Reading the map data through a passing fault. A file held for a moment by a virus scanner, a backup or a sync client, or
    /// a disk that has to spin up, must not read as "no data": that is open sea, and the chunks made from it are saved for good
    /// (the engine keeps a chunk column even when its generator throws, so failing the chunk would be no better). A read that
    /// fails so is tried again for a while; only then does the caller fall back, and it must not remember the failure.
    /// </summary>
    public static class DataIo
    {
        /// <summary>How long a read is tried again: on a world generation thread, which can wait, and on the server's main thread.</summary>
        public static int MaxWaitMs = 30000, MaxWaitMainMs = 3000;
        /// <summary>After giving up, how long until the same cell or tile is tried again (every sample would wait otherwise).</summary>
        public static int AgainMs = 10000;

        /// <summary>A fault that may pass: the file is there but could not be opened or read now. Not a missing, cut-off or
        /// damaged file, which reads the same the next time.</summary>
        public static bool Passing(Exception e) =>
            e is UnauthorizedAccessException
            || e is IOException && e is not (EndOfStreamException or FileNotFoundException or DirectoryNotFoundException or PathTooLongException);

        /// <summary>Runs a read, again after a growing pause while it fails with a <see cref="Passing"/> fault; the last such
        /// fault is thrown when the time is up, any other at once.</summary>
        public static T Read<T>(string what, Action<string> log, Func<T> read)
        {
            long start = Environment.TickCount64;
            int pause = 25;
            bool told = false;
            while (true)
            {
                try
                {
                    T r = read();
                    if (told) log?.Invoke($"Real World: {what} can be read again.");
                    return r;
                }
                catch (Exception e) when (Passing(e) && Environment.TickCount64 - start < Limit)
                {
                    if (!told && Environment.TickCount64 - start > 500)
                    {
                        told = true;
                        log?.Invoke($"Real World: {what} cannot be read just now ({e.Message}); trying again.");
                    }
                }
                Thread.Sleep(pause);
                pause = Math.Min(1000, pause * 2);
            }
        }

        static int Limit => Environment.CurrentManagedThreadId == RuntimeEnv.ServerMainThreadId ? MaxWaitMainMs : MaxWaitMs;

        /// <summary>A data file opened for reading (<see cref="Read"/>).</summary>
        public static FileStream OpenRead(string path, Action<string> log = null) =>
            Read(Path.GetFileName(path), log, () => File.OpenRead(path));
    }
}
