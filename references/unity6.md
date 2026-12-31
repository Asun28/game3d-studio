# Unity 6 verification

Use only for an existing Unity project or one that explicitly selects Unity. Keep the pinned Editor, packages, build target, scripting backend, render pipeline, input bindings and save format. Use a trusted disposable copy, an already licensed installation, cached dependencies, a disposable save profile and local tools. If unavailable, record the exact gap and continue checks that can run offline. Do not start cloud builds, acquire licences, or install packages for this procedure.

## Automate the player journey

1. Pin the route, seed, input sequence, timeout and expected player-visible outcomes before changing code. Start at the real entry point. For example, take a parcel, encounter a locked exit, recover, cross to another region, deliver once, return, save, quit and reload. Check inventory, unlocks, position and absence of duplicate rewards. Include an adjacent route and an old save copy where applicable.
2. Reuse project PlayMode tests. With an installed [Input System test fixture](https://docs.unity3d.com/Packages/com.unity.inputsystem@1.11/manual/Testing.html), create virtual devices matching the bindings, initialise project registrations, press and release controls through the real input actions and let normal gameplay advance between events. Use bounded waits on observable outcomes. Avoid direct grants, teleports and handler calls in the journey. Keep scene shortcuts separate for diagnosis. Confirm the test detects a deliberate failure in a disposable copy.
3. Run [the Editor checks](automation.md#unity-and-native-players) for both applicable modes with required names in separate new directories. Inspect the XML and logs. A passing simulation covers only that configuration.
4. In the packaged player, drive the same route through the existing input replay driver or OS controls. Check focus, input response, collisions, streaming, save reload and scene state. For Entities, verify identities and ownership after subscene reload. Keep player logs, exit status and timed checkpoints. If no driver exists, add one within scope or record the manual route and keep automated player coverage open.
5. Use a separate capture run for independent review at gameplay speed. Supply matched images and motion, including failure and recovery. Rerun the same route after fixes. Preserve the source, player and data hashes, failed evidence and rollback build.

## Measure a native development player

Prefer existing project telemetry. For a missing interval trace, copy [UnityFrameProbe.cs](../assets/UnityFrameProbe.cs) into a temporary QA runtime assembly accessible to the harness. Never attach it to a shipping scene. Invoke once on the main thread at a replay checkpoint, after startup and focus, in a visible standalone or mobile development build. Guard the call like the component.

```csharp
#if DEVELOPMENT_BUILD && !UNITY_EDITOR && !UNITY_WEBGL && !UNITY_SERVER
string tracePath = UnityFrameProbe.Begin(warmupFrames, intervalCount);
#endif
```

Use project values. The probe skips the specified number of callbacks, takes an anchor and measures 100–500000 consecutive [LateUpdate](https://docs.unity3d.com/6000.0/Documentation/ScriptReference/MonoBehaviour.LateUpdate.html) intervals with [Stopwatch](https://learn.microsoft.com/en-us/dotnet/api/system.diagnostics.stopwatch.gettimestamp). Keep gameplay active through the full sample. Verify recorded progress before, during and after it. Abandon runs that idle, finish early, lose focus, pause, change settings, time out or miss their expected outcome.

Run one fresh player process per round. Take only the new CSV named by the matching start and completion log entries under `Application.persistentDataPath/game3d-qa`. A missing file, partial write, mismatched build or aborted round blocks that measurement. Set a watchdog in the harness and archive the log and raw files before cleanup. Exclude this probe and call from release builds. Confirm the uninstrumented package separately.

Use the actual project budget and count. For three independent traces, set `S` to the skill scripts directory and run once per build in separate evidence directories.

```sh
python3 "$S/frames.py" --workload csv --count "$COUNT" --p95-ms "$P95_MS" --out frames.json round1.csv round2.csv round3.csv
```

Keep device, OS, driver, power and thermal state, graphics API, resolution, quality, VSync, frame cap, clock, input replay, warmup, interval count and profiler settings comparable. Record differences. Time typical and busy routes separately without screenshots, video or profiling overhead. Inspect every round's P95, P99, maximum and stalls. Compare median per-round P95 with the reviewed baseline using the project's agreed tolerance. Preserve first failures. Treat unmatched profiles as incomparable. Investigate regressions with a separate [target-device Profiler](https://docs.unity3d.com/6000.0/Documentation/Manual/profiler-profiling-applications.html) pass for CPU, GPU, allocations and memory. Callback intervals include waits and developer instrumentation. They cannot certify GPU cost, presented FPS or release performance.

## Check for a slower build within the absolute budget

Use independent CSVs and a completed copy of [frame-profile.json](../assets/frame-profile.json) beside each receipt. Name the actual build, record matching conditions and set the project tolerance before recording. Replace all placeholders. The sample 5% is illustrative. A fixed time window and a fixed interval count are different experiments. Use the project's existing time-based harness when exact duration is required.

```sh
python3 "$S/frames.py" --workload csv --count "$COUNT" --p95-ms "$P95_MS" --profile known/profile.json --out known/frames.json known/a.csv known/b.csv known/c.csv
python3 "$S/frames.py" --workload csv --count "$COUNT" --p95-ms "$P95_MS" --profile current/profile.json --against known/frames.json --out current/frames.json current/a.csv current/b.csv current/c.csv
```

Inspect and approve the reference independently before comparison. Use the same analyser and an intact standalone reference, not a previous relative result. The tool recalculates raw reference intervals, rejects reused traces and mismatched settings, and compares median per-round P95. Any absolute P95 breach or excessive relative increase returns 1. Invalid evidence returns 2. Check `diagnostic_passed` and `comparison` alongside per-round figures. Verify provenance and conditions separately. [Bind results to the project checkpoint](continuity.md#bind-art-timing-and-editor-evidence).
