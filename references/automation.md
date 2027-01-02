# Automated playtesting and repair

Use the project's established tests when they cover the behaviour. These commands add repeatable checks to gaps. Set `S` to this skill's absolute scripts directory. Use Python 3.10+, trusted local builds, new output directories and disposable save profiles. Avoid personal data in captures and logs. Never install tools or run untrusted game code implicitly.

## Verify the verifiers

- Use explicit exceptions or non-zero exits for all checks. Python optimisation removes bare `assert` statements. Check both the exit status and the expected current receipt. Reject missing, stale, partial or contradictory evidence. Include the reason and first failing action. Use new output paths for every run.
- For changed probes run one known-good case and a deliberately broken counterpart. Require the expected failure reason. Test under ordinary Python, `-O` and `-OO`. A broken tool, timeout or missing dependency never counts as catching the intended failure.
- Run `python3 -B -m unittest discover -s "$S" -p 'test_*.py'` from a trusted workspace. Repeat with `-O` and `-OO` before `-m`. Set `GAME3D_CHROME` to a trusted local Chromium executable for optional Playwright checks. Report skips. These include synthetic controls only. Repeat relevant real [source pilots](source-audit-2027-01-01.md) separately with verified inputs.
- For Blender use `--factory-startup --disable-autoexec --python-exit-code 17` before `--python`. Require the script's final success markers and inspect the actual rendered pixels and saved scene. A changed file hash alone can reflect metadata. The single-file probe uses a known fixture's sample function. Confirm real game output through independent captures as well.

## Choose the right evidence

1. Take the next production card. Define what the player must see or change, the expected failure and recovery, and the prior path that must keep working. Record the source revision including edits, executable or HTML digest, scene, seed or save, inputs, hardware, renderer, quality settings, viewport, clock, sample plan and limits before measuring.
2. Save the suite beside the game. Keep a short route through real controls for each changed system. Retain representative cases for the crowded hub, fastest boundary crossing, costly weather or lighting, and save/quit/resume. Select the applicable cases. Exercise missed input, duplicate rewards, camera obstruction, fallback graphics and unloaded state where relevant. Reuse cheap tests through expansion.
3. Run from a clean start. Observe actual state and inspect the frames at play speed. Check the same moment on both versions. A HUD can update while the world is blank. A non-empty world can hide broken controls. For critical text use a tight region as well as a scene crop. Check the mobile safe area and touch targets separately.
4. On failure preserve the first bad action, expected and observed state, logs and frame or interval. Isolate the cause against the last good build. Fix it within the authorised scope. Replay the failed path and neighbouring cases on the changed build with the same inputs and budgets. Keep every failed attempt. Reproduce intermittent failures rather than selecting a lucky rerun. If a test is wrong, document why, version it and rerun both builds. Never silently replace the baseline.
5. When evidence is incomplete, mark the specific check blocked. Continue independent work. Reopen affected cards immediately. Keep the rollback build, first failure, final evidence and next action with the project. At milestone review ask a fresh reviewer to complete the task and inspect motion, interaction, readability and state independently. Resolve and rerun concrete defects. Retain uncertainty and respect any human approval boundary.

For a completion claim select one [continuous finish route](playable-iteration.md#optional-single-file-finish-evidence) with a separate outcome. Use an equivalent project check for served or native games. Keep recovery and persistence tests alongside it.

## Pick the project adapter

Use the [Three.js replay and counters](three.md), [Unity 6 input and timing guide](unity6.md), [Blender inspection and matched renders](verification.md#render) and [independent art review](art-review.md) as applicable. Pair each production card with the relevant evidence. Keep current project settings. The examples use demonstration budgets only. Use an available reviewer within the approved budget. Never launch paid tools automatically.

## Offline HTML

Use Python Playwright, an installed Chromium and Pillow for visual checks. Set `CHROMIUM` to an absolute trusted browser path or use the existing Playwright Chromium installation. The browser runs offline. The suite cannot supply shell commands or arbitrary JavaScript. The game itself must be trusted.

For AFTERLIGHT Karori Street use the [battery handoff replay](../assets/karori-replay.json) with the original offline game. Check the actual browser and update the device label before recording a fresh baseline on a different setup. The replay covers the objective switch, pause, map return, travel and handoff. It ends at the wait objective. The arrival camera moves, so use contrast and state there. The opening camera and HUD have separate pixel checks.

Adapt this example to the actual title. The thresholds are illustrative. Test that an intentional failure in a disposable copy trips the intended check when introducing a new test harness.

```json
{
  "schema": "game3d/suite/v1",
  "device": "QA laptop A / Chromium / fixed renderer and driver / pier seed 7",
  "cases": [{
    "id": "pickup",
    "options": {"width": 960, "height": 540, "rounds": 2},
    "steps": [
      {"exact":["#cargo","0"]}, {"click":"#accept"}, {"exact":["#cargo","1"]},
      {"reload":true}, {"exact":["#cargo","1"]}, {"shot":"pier"}
    ],
    "transitions": [[1,3]],
    "views": {
      "pier": {"rect":[120,90,600,350], "min_sd":10},
      "counter": {"shot":"pier", "rect":[20,20,90,50], "min_sd":12, "max_changed":0.03}
    }
  }]
}
```

- Steps use [browser controls](verification.md). Use `{"down":"Space"}`, a state check, then `{"up":"Space"}` for a held run. Use `{"attribute":["#hud","data-zone","pier"]}` for a visible DOM state. For canvas-only games prefer an existing read-only accessibility or QA surface based on real simulation state. Confirm the rendering separately. Without observable state keep a smoke check and record the gap.
- Each case needs a pair of one-based step numbers in `transitions` for distinct `exact` or `attribute` values on the same field with real input between. Include the actual consequence beyond menu navigation. A reload exercises only same-tab persistence. The runner cannot prove causation, correct animation or whole-game coverage.
- Define at least one region for every shot. Rectangles use CSS pixels left, top, width, height. `min_sd` checks the standard deviation of 8-bit luma. For stable views `max_changed` bounds the fraction of pixels with any RGB channel changing by more than 24 from reference round one. Use multiple reference rounds to check normal variance. For a moving camera rely on state, contrast, matched engine frames and independent visual review. Compare fixed regions only where camera, seed, timing and content are repeatable.
- Use a separate case without shots for `{"sample":"travel"}`. Exercise the actual workload during the sample and assert progress after it. Set `options` such as `{"warmup":30,"seconds":60,"rounds":3}` and a case-level `"budget":{"p95_ms":16.67,"p99_ms":33.33,"over_100ms":0,"max_regression_pct":5}` only when applicable. Only p95_ms is required. Absolute limits apply to each round and sample. Relative limits compare medians of per-round P95. Avoid concurrent testing or screen capture. These are main-thread callback intervals. Short probes, emulated devices and software rendering do not establish target frame rates.
- Other options include `timeout` per step in ms, `dpr`, `touch`, `reduced_motion` and `graphics` set to default, canvas or software. Use `--limit` for the entire case in seconds across all rounds. Allow for warmup and slow startup.

```sh
python3 "$S/verify.py" known-good.html --suite gameplay.json --record --out qa/reference
python3 "$S/verify.py" candidate.html --suite gameplay.json --against qa/reference --out qa/test1
# If test1 fails, diagnose and change the game before running the next command.
python3 "$S/verify.py" repaired.html --suite gameplay.json --against qa/reference --after qa/test1 --out qa/test2
```

With absolute checks only, omit the reference run and both `--against` flags. Use `--record` only on a reviewed reference. It produces BASELINE, never PASS. A missing relative reference blocks the run. `--after` requires an intact FAIL, a changed game digest, the same suite bytes, tools, profile and baseline. A restored build may match the original reference. Digests detect accidental changes and cannot authenticate a device or reviewer.

Read `verify.json`, each case's `play.json`, run-level `checks.json`, captures and raw intervals. Use `review.py` on matched successful case directories when useful. Exit 0 means PASS or a recorded BASELINE, 1 means FAIL, 2 means invalid or blocked. Treat any other nonzero exit, interruption, missing receipt or incomplete run as blocked. The verdict covers only the specified checks. Review observed outcomes before [checkpointing](continuity.md). Preserve evidence byte for byte outside disposable outputs.

## Check timing repeatability

Where performance matters, predeclare an acceptable measurement noise limit. Before interpreting any change, replay the **unchanged** reference build independently under the same conditions with `--against`. Use at least two rounds per run. Then compare the two browser evidence directories, or two profiled native CSV JSON receipts.

```sh
python3 "$S/verify.py" known-good.html --suite gameplay.json --against qa/reference --out qa/control
python3 "$S/repeatability.py" qa/reference qa/control --max-noise-pct "$NOISE" --out qa/noise.json
```

This check requires timed cases. It measures the largest absolute deviation of any round's P95 in either run from the reference median, as a percentage of that median. Also read the signed control median drift. A `NOISY` result (1), invalid or failed control (2) or missing target blocks performance attribution. Preserve observed failures. Inspect contention, warmup, thermal state, driver and route progress. If the methodology changes, version the suite and rerun all sides. Never select a favourable round. `STABLE` (0) only applies to those conditions. Device timing and functional checks remain separate.

## Unity and native players

Prefer the project's pinned scripts. When Unity Test Framework is already present, use a trusted isolated working copy with dependencies, licence and Editor ready. Import can modify files and contact package services. Respect offline and cost limits. Use the full required test names from the project. Run EditMode and PlayMode separately.

```sh
python3 "$S/unity_tests.py" --editor "$UNITY" --project "$PROJECT" --source "$REV" --mode PlayMode --expect City.Travel.ReturnWithCargo --out qa/play01
python3 "$S/frames.py" --workload csv --count 720 --p95-ms 16.67 --out qa/timing.json run1.csv run2.csv run3.csv
```

The Editor runner checks the pinned version, runs the entire selected mode, and checks the exit code, NUnit XML totals, individual results and required names. Skips, missing tests and failed suites prevent a pass. Inspect the Editor log and results. Follow the installed [Test Framework command line](https://docs.unity3d.com/Packages/com.unity.test-framework@1.4/manual/reference-command-line.html). Verify the packaged player separately. For DOTS exercise real jobs, ownership and re-entry after unload. Track state, profiler captures, memory and raw frame timings across the same busy route. Keep a separate recording pass for visual judgement.

Native CSV uses `frame,ms` with consecutive indices starting at 0 after warmup. Supply a file per independent round, default three. Check workload identity, device, build, exit status and clock outside this diagnostic. A P95 breach in any case or round returns 1, malformed input returns 2. Use the actual project budget. For relative limits, use [profiled CSV comparison](unity6.md#check-for-a-slower-build-within-the-absolute-budget).

For Dreamlife use `--workload dreamlife09` with the three original results.tsv files and adjacent config.txt files. This evaluates hidden DX11 Present gaps only. For the separate Unity BayProbe use `--workload bayprobe` with frames.csv and adjacent probe.txt for each round. Require the original player checks and report as well. A scripted camera sweep measures rendering and cannot verify gameplay. Neither format needs `--count`. Use explicit `--rounds 1` for a single diagnostic. Never promote an archived result or a substitute engine to current target acceptance.
