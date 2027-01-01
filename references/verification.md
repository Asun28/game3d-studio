# Evidence commands

Set `S` to the absolute path of the scripts directory next to SKILL.md. Use the actual project path in place of each example. Work from a trusted directory, with a trusted interpreter, optional Blender and preinstalled dependencies. Use a new output path for every run. Check exit status and generated files. On Windows use the full paths and `py -3` where available. Scripts use Python 3.10+.

## Preflight

```sh
python3 "$S/game3d.py" probe --out hardware.json
python3 "$S/game3d.py" asset assets/walker.glb --out walker.json
python3 "$S/game3d.py" inspect studio/world.blend --out scene-check
```

Probe reports the machine on which it ran. Dedicated memory comes from nvidia-smi where available. Other GPU and shared memory figures may be unknown. For glTF 2.0, asset reads JSON metadata without fetching resources. Count mesh triangles before instancing, skins, joints, channels, external references and required decoders. Counts do not prove valid weights, clip quality or offline playability. For Blender, inspect samples the timeline and records cameras, rigs, textures, colour spaces and packing. Untrusted scenes must not be opened. Disabled automatic execution is not a security boundary.

## Contact and release

Use [contact checks](contact.md) for an authored scene and its in-game movement. Report peak drift, first breach, interval bounds and missing observations. Inspect release and reacquisition at play size. Keep independent reference views and control renders private.

## Render

```sh
python3 "$S/game3d.py" render studio/a.blend --out shot-a --frame 44 --width 832 --spp 6
python3 "$S/game3d.py" render studio/b.blend --out shot-b --frame 44 --width 832 --spp 6
python3 "$S/review.py" shot-a shot-b --name "Entrance" --note "Compare the base of the tree and paving." --out look.html
```

Pass an absolute `--blender` executable path if Blender is outside PATH. The supplied Blender 4.3.2 workflow uses CPU Cycles, full frame, default 16:9, seed 42, no adaptive sampling or compositing and AgX Medium High Contrast. Choose `--height` explicitly for other projections. A custom compositor or different game engine requires a second check on the real build. For example, use 4–32 samples for previews and 64–128 for review. Match the project's agreed final dimensions and sampling. Native render output includes an EXR with denoising guides and a noisy display PNG.

For independent assessment use [the separate review packet](art-review.md) on these same renders. Keep the labelled HTML comparison with the author until after the reviewer has responded.

For one-view-layer scenes append `--oidn` to each render when PyOIDN, OpenEXR, NumPy and CFFI are already available. This invokes the included hash-checked helper and produces a clean linear EXR and AgX PNG. If unavailable, mark the render undenoised. Do not represent the raw output as the master. Do not install dependencies merely to inspect a file.

Only for the original Karori Library diagnostic, use `game3d.py pair studio/Karori.blend --out trees --width 832 --spp 6`. The exact source hash and frame 44 are enforced. This is the original tree experiment. For other scenes and later revisions, render each version separately. Use review.py for two complete render directories. It checks recorded metadata and images, not unrecorded changes to weather, lights, geometry or drivers.

## Play a local HTML build

For repeatable gameplay, visual and timing checks use [automated verification](automation.md). The lower-level runner below also supports isolated smoke checks.

Use an existing trusted Playwright Python environment and Chromium. Set `CHROMIUM` or pass `--chromium` as an absolute trusted executable path if needed. Each round launches a fresh browser with networking disabled and service workers blocked. Use only trusted HTML. No plan means only loading and one screenshot. Define a plan from real controls and expected visible outcomes. A passing plan covers its steps only.

```json
[
  {"visible":"#start"},
  {"shot":"home"},
  {"click":"#start"},
  {"text":["#objective","Find the key"]},
  {"shot":"level"}
]
```

Save an adapted JSON array. Keep timing samples in a separate plan from screenshots. Use CSS selectors. Steps accept click, tap (needs --touch), key, enabled, visible, hidden, text with [selector,substring], wait_ms, shot and sample. Use exact with [selector,renderedText] or attribute with [selector,name,value] for a visible state. Use down and up with the same key name to hold across steps. For canvas use click_at or tap_at with [x,y] in viewport CSS pixels. Use {"reload":true} with all keys up to test same-tab persistence. Give each shot and sample a unique short ASCII name. Check failure, recovery, actual success and restart where appropriate. Prefer visible state assertions over sleeps. A missing element also satisfies hidden. Check visible before relying on hidden for a transition.

```sh
python3 "$S/check_game.py" old.html --plan route.json --out old-run
python3 "$S/check_game.py" new.html --plan route.json --out new-run
python3 "$S/review.py" old-run new-run --out game-review.html --name "Game" --note "Only this route was tested."
```

For a mobile viewport, use `--width 390 --height 844 --touch --dpr 2` with tap steps. For the software WebGL test use `--graphics software` only with trusted local files. For fallback use `--graphics canvas`. Label emulated devices and the graphics mode. Track camera movements and active input with an engine-specific recording separately.

For a separate sustained benchmark use a plan containing `{"sample":"travel"}` during movement with no shots, for example with `--warmup 30 --seconds 60 --rounds 3` on both builds. The window measures requestAnimationFrame intervals during each sample step. Check actual scene activity before interpreting it. Report medians of the three per-run percentiles, counts over 100 ms, cold load, and test order. Do not time screenshots, record video or render in parallel with a performance benchmark. Where possible measure the full action loop separately. A short probe is only diagnostic. Use the project’s agreed device-specific budget. Capture first visible input response separately and identify the clock used.

Review rejects differing plans, viewports, graphics modes and incompatible recorded camera settings. It embeds first-run images and counts from all rounds. Add an optional `--still "Material" old.jpg new.jpg` for matched independent JPEG/PNG captures. This only checks dimensions. Verify alignment yourself. Inspect every final deliverable on a desktop and a narrow viewport, then disclose any remaining untested requirements.
