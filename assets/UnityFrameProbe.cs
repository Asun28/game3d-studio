#if DEVELOPMENT_BUILD && !UNITY_EDITOR && !UNITY_WEBGL && !UNITY_SERVER
using System;
using System.Globalization;
using System.IO;
using UnityEngine;
using Stopwatch = System.Diagnostics.Stopwatch;

// Optional Unity 6 QA probe. Call Begin once from the native player's route harness.
// The intervals include waits between LateUpdate calls. They are not GPU timings.
public sealed class UnityFrameProbe : MonoBehaviour
{
    static bool started;
    string output;
    long[] ticks;
    int warmup, previousFrame, index;
    long previousStamp;

    public static string Begin(int warmupFrames, int intervals)
    {
        if (started || !Debug.isDebugBuild || !Application.isFocused || Application.isBatchMode
            || string.IsNullOrEmpty(Application.persistentDataPath) || !Stopwatch.IsHighResolution)
            throw new InvalidOperationException("Probe requires a fresh, focused development player and high-resolution clock.");
        if (warmupFrames < 0 || warmupFrames > 1000000 || intervals < 100 || intervals > 500000)
            throw new ArgumentException("Use 0..1000000 warmup frames and 100..500000 measured intervals.");

        string dir = Path.Combine(Application.persistentDataPath, "game3d-qa");
        Directory.CreateDirectory(dir);
        string path = Path.Combine(dir, Guid.NewGuid().ToString("N") + ".csv");
        if (File.Exists(path) || File.Exists(path + ".partial"))
            throw new IOException("Probe output already exists.");

        started = true;
        var host = new GameObject(nameof(UnityFrameProbe));
        DontDestroyOnLoad(host);
        var probe = host.AddComponent<UnityFrameProbe>();
        probe.output = path;
        probe.warmup = warmupFrames;
        probe.index = -1;
        probe.ticks = new long[intervals];
        Debug.Log($"Frame probe started {Path.GetFileName(path)} build={Application.buildGUID} warmup={warmupFrames} intervals={intervals} hz={Stopwatch.Frequency}");
        return path;
    }

    void OnApplicationFocus(bool focused) { if (!focused) Abort("focus lost"); }
    void OnApplicationPause(bool paused) { if (paused) Abort("player paused"); }
    void OnDisable() { Abort("disabled before completion"); }

    void Abort(string reason)
    {
        if (ticks == null) return;
        ticks = null;
        Debug.LogError("Frame probe aborted, discard this round. " + reason);
        Destroy(gameObject);
    }

    void LateUpdate()
    {
        if (ticks == null) return;
        if (!Application.isFocused) { Abort("unfocused"); return; }
        if (warmup > 0) { warmup--; return; }

        long now = Stopwatch.GetTimestamp();
        int frame = Time.frameCount;
        if (index >= 0)
        {
            if (frame != unchecked(previousFrame + 1) || now <= previousStamp)
            {
                Abort("non-consecutive frame or non-increasing clock");
                return;
            }
            ticks[index] = now - previousStamp;
        }
        previousFrame = frame;
        previousStamp = now;
        if (++index != ticks.Length) return;

        // Publish only a complete trace. Preserve partial writes for diagnosis.
        string partialPath = output + ".partial";
        try
        {
            using (var file = new FileStream(partialPath, FileMode.CreateNew, FileAccess.Write, FileShare.None))
            using (var writer = new StreamWriter(file))
            {
                writer.WriteLine("frame,ms");
                for (int i = 0; i < ticks.Length; ++i)
                {
                    double ms = ticks[i] * 1000.0 / Stopwatch.Frequency;
                    writer.WriteLine(i.ToString(CultureInfo.InvariantCulture) + "," +
                                     ms.ToString("G17", CultureInfo.InvariantCulture));
                }
            }
            File.Move(partialPath, output);
        }
        catch (Exception error)
        {
            Abort(error.GetType().Name);
            return;
        }
        ticks = null;
        Debug.Log("Frame probe completed " + Path.GetFileName(output));
        Destroy(gameObject);
    }
}
#endif
