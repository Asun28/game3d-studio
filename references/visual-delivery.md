# Visual baseline and delivery

Use the sections that apply to the requested work. Keep equivalent project records and agreed targets. The paths below are relative to the **game**. A single change needs only the affected evidence and related regressions.

## Freeze a baseline

1. Inspect the engine, asset pipeline, controls and build. Identify the previous runnable build by digest, its restore path, dependencies, platform, versions, CPU, GPU, memory and display. Label physical devices and emulators separately.
2. Before editing, run the original from launch through movement, the core interaction, failure, recovery, success and results. Save unmodified stills, clips, timings and errors. Record visual, physical, control, feedback, progression and performance findings in `quality/BASELINE.md`. For a first build, establish that path and record an initial baseline. Leave historical comparisons open.
3. For real places, record sources, changes and licences for terrain, streets, buildings, climate, light, surfaces and movement. Mark each claim `VERIFIED`, `DERIVED`, `APPROXIMATE` or `FICTIONAL`. Record metres, seconds, angle units and physical texture scale.
4. Choose a reference composition and agree on scale, detail density, palette, time, light direction and component style. Full productions can keep these topics in their existing `docs/` records or use `ART_DIRECTION`, `MATERIAL_GUIDE`, `LIGHTING_GUIDE`, `CAMERA_GUIDE`, `UI_DESIGN_SYSTEM`, `MOTION_GUIDE`, `PERFORMANCE_BUDGET`, `VISUAL_ACCEPTANCE` and `ASSET_LICENSES`.
5. Freeze `quality/config/benchmark-config.json` with build, seed or save ID, camera pose, projection, time, weather, objects, exposure, resolution, preset, input replay and timestamp. Choose applicable overview, subject, material close-up, follow, backlit and high-load views. Label unavailable views and crops. Keep the original run separate from stripped pass 00.

## Compare the result

For a full [pass comparison](production.md#twelve-additive-passes), capture 00 then 01–12 under the same frozen conditions and sampling. Keep any higher-spec master separate. Record each pass's files, duration, differences, limitations and one implementation state. Keep the verification verdict separate.

| State | Meaning |
| --- | --- |
| `IMPLEMENTED` | The intended technique runs in the target path. |
| `PRE_RENDERED` | The runtime displays a precomputed image or sequence. |
| `APPROXIMATED` | A substitute supplies part of the intended appearance. |
| `UNVERIFIED` | Evidence is insufficient to identify the implementation. |
| `UNSUPPORTED` | The target cannot provide this technique. |
| `NOT_APPLICABLE` | This pass falls outside the agreed design. |

Record N/A for costs that cannot be isolated. Label enlarged views and cached plates. Keep camera projection and controls consistent with the game, including 2D and overhead views.

For an optional [Cycles still](verification.md#render), one final-image profile uses native 1920 × 1080 or higher, 256 samples per pixel with adaptive stopping off, linear EXR with albedo and normal guides, Intel OIDN and a 16-bit AgX PNG. Retain project settings, logs and any deviations. The game's own render and delivery requirements take precedence.

For frequent actions, group related cues and reveal extra choices when needed. Size and place targets for the travel distance and input device (Fitts's law). Check the first unaided attempt, peak moment and ending. Verify consequences, rewards, recovery, sound, mute, pause, accidental input, undo, supported orientations, text scaling and reduced motion. Keep controls responsive during animations. Use the [interface comparison](art-review.md#scene-and-interface-cohesion--44) for specific defects.

## Measure performance

Agree on frame, input, memory and loading budgets per target. A 60 Hz refresh allows about 16.67 ms per interval and 30 Hz about 33.33 ms. With no agreed limit, report observations and a proposed limit separately and leave the budget verdict open.

Use [repeatability controls](automation.md#check-timing-repeatability) before attributing a change. If the project lacks a sampling plan, propose three cold starts and three rounds of 30 seconds of warmup plus 60 seconds of fixed input per route. Cover typical and busiest routes, with observable progress. Separate capture, profiling and parallel builds from timing.

Keep raw series, device and renderer, changes in resolution, concurrent load, CPU, GPU, RAM, VRAM, draw calls, triangles, texture use, startup, input, P50/P95/P99, maximum interval, stalls and 1% low where available. State the calculation, sampling window and clock. Use N/A for unavailable metrics. Distinguish callback intervals, display presentation and input-to-photon latency. Compare changes such as culling, LOD, instancing, compression, prewarming and caching only after isolating the cost.

## Review and hand off

Review the baseline and full route, scale and composition, materials, lighting, environmental physics, camera and sound, controls and performance. Inspect the whole frame, native 100% and labelled 200% details, then continuous motion at play speed. Obtain [independent review](art-review.md) and replay from the delivery copy. If changes stop helping, preserve the attempts and try a different approach.

Track each issue by ID, severity (P0 blocker, P1 serious impact, P2 local defect, P3 suggestion), location or timecode, evidence, cause, files changed, before/after views, performance delta and decision. Preserve the first failure and [rerun the affected checks](automation.md#choose-the-right-evidence).

Use the project's layout or organise applicable evidence under `quality/` in `baseline`, `config`, `references`, `screenshots` or `stills`, `videos`, `performance`, `reviews`, `logs` and `final`. Retain source, offline package, editable scene, baseline and pass comparisons, demonstration and gameplay clips, rendered images, raw timings, independent findings and reproduction commands as applicable. Share only the authorised subset.

Use the project's machine report format or `quality-report.json` with `build_id`, `engine`, `platform`, `device`, `resolution`, `random_seed`, `stages`, `performance`, `regressions`, `verification` and `human_approval`. Initialise `human_approval` to `false` for each candidate. Only explicit human sign-off for that candidate may change it.

Run the applicable capture, pass, comparison, timing, regression, report and delivery checks. Recheck configuration, asset digests, decoding, nonempty results, expected differences, shader and runtime errors, playable outcomes and budgets. Pixel differences locate changes. Use observed play and review to judge quality. Report launch, evidence completeness, performance, independent review and human approval separately. Keep missing checks open in the [checkpoint](continuity.md).
