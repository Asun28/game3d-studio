# Contact, motion and visual evidence · 4.4

Use only the checks that affect the current card. Leave unrelated engines and old saves alone. Keep original renders, a predeclared comparison and the earliest failure. Test in the actual game even when an authoring diagnostic passes.

## Five focused comparisons

1. **Contact.** Separate approach, load, hold, transfer and release. Give each planted heel or toe, palm, thumb and relevant fingertip its own interval. Pick a visible point on the character independently of the prop. Specify the intended seat in the supporting object's coordinates, transform both into one measured space and record the first error, largest error and nearby frames. Test a mid-hold slip that returns to the start and a constant bad offset. Advance the actual controller once for an in-place walk. Use a moving support for lifts. Treat a deliberately shifting grip as separate contacts. Inspect both sides for intersections, floating geometry, impossible joint limits and skin deformation. Mark occluded evidence unknown.
2. **Unseen geometry.** When there are enough independent views and rights allow it, reserve a side or rear view with its own scale cue before authoring. Keep it out of generation, tuning and camera fitting until the mesh is frozen. Match the camera without altering the mesh. Compare silhouette, negative space, open handles, grounding and collision against plain shaded geometry at known scale. Save the first mismatch. A view used for repair becomes a development view. Label a previously unseen surface inferred if no independent view remains.
3. **Reference scope.** Record each reference's permitted role, exclusions, provenance, rights and the project's protected details. Example A supplies wheelbase, B supplies painted wear, C supplies camera height. Preserve the brief's palette and original markings. Identify contradictions, missing dimensions and invented surfaces. Reject unrequested reference features in the first blockout.
4. **Environmental cues.** On a disposable copy hide only decorative signs or loose set dressing, one category at a time. Keep navigation, collision, essential signals and access aids fixed. Compare first turn, wrong turns, time stuck and recovery on the same route with different fresh players. Check a high view and continuous eye-level travel. Restore every layer and replay. A deliberately sign-led route may legitimately need its signs. Do not count an automated traversal as comprehension.
5. **Secondary motion.** Describe intent, anticipation, action, consequence, recovery and an optional character detail. Compare body/rig alone with one restored layer such as a tail, cuff or spring chain. Lock input, timing, camera and contacts. Check lead, lag, overshoot, settle, clipping, first and last loop frames, interruption, reset and reduced motion. Inspect in real time at play size and step through the worst instant. Distinguish keyed animation from simulation and rebuild affected caches.

## Blender measurement

Use a fresh background process, a trusted self-contained baked copy and metric units. For very large coordinates, rebase a disposable scene copy near the origin and retain the source and export unchanged. No bridge or add-on required. Adapt [the sample](../assets/contact-example.json) with the exact scene name and unique object names. Each interval uses inclusive integer frames, a positive project-specific limit in mm, a marker and optional support. Use a selector such as `{"object":"Rig","bone":"Thumb"}` for a pose bone. Supply `offset` as a three-number marker-local point. The default is the origin. Set `expected` as three coordinates in support-local Blender units, or world units without a support. Without this field the test only measures drift from the first pose. Use an independent `travel` transform only to add missing controller travel to the marker. Omit travel on already moving rigs. Use a separate rule per support, especially during handover.

```sh
blender -b --factory-startup --disable-autoexec scene-copy.blend --python-exit-code 17 -P "$S/contact_check.py" -- plan.json result.json
```

Require exit 0 plus a fresh PASS matching the saved scene, plan, checker and Blender version. On exit 17 inspect the new report and log for FAIL, BLOCKED or script failure. Missing output cannot pass. The report records positional samples at integer frames only. External dependencies, time between samples and post-export poses need separate checks. To exercise synthetic controls, set GAME3D_BLENDER to the trusted binary and run `python3 -B "$S/test_contact.py"`. The fixture creates a new file in temporary storage only.

## Runtime measurement

Use an existing trusted capture path. Record points after animation, constraints and controller movement. In SVG apply the character's own screen matrix to a local marker and the prop's separate screen matrix to a predeclared target. In 3D take world coordinates after pose evaluation. Never calculate the observed point from the target. Preserve the raw transforms, event log and build identity. Cover normal actions, retries, intentional disengagement and a neighbour. Use CSS pixels for projected 2D contacts or metres or millimetres for 3D. Do not infer one from the other.

Freeze the UTF-8 plan before measurement. Choose meaningful limits, interval bounds and maximum allowed sample gap for the game. Label stationary holds with min_motion 0. For moving contacts require a positive excursion. This measures displacement from the first target position. A point on a rotation axis may not move when a dish turns. Track an additional off-axis rim point or preserve an independent angle trace to check rotation. Never move the intended grip point just to pass a motion rule. Use times relative to the recorded event, strictly increasing in each window. Cover at least 75% of the declared span between the first and last sample, with both endpoint omissions shorter than one allowed gap. Inspect observed bounds and unmeasured gaps. Changes to conditions need their own plan.

```json
{"card":"Grip","conditions":"touch 390x844 DPR1","unit":"css_px","contacts":[
 {"name":"lift","marker":"palm","target":"handle","window_ms":[0,100],"limit":0.5,"max_gap_ms":50,"min_motion":2}
]}
```

The following illustrates the matching raw trace. Replace both digest placeholders with lowercase SHA-256 of the exact file bytes. For a multi-file build hash a verified build manifest and verify each file separately. Use unique marker and target labels. Preserve the source of the observations. A file hash cannot authenticate a sensor or detect a fabricated trace.

```json
{"build":"BUILD_SHA256","plan_sha256":"PLAN_SHA256","conditions":"touch 390x844 DPR1","unit":"css_px","contacts":{
 "lift":[{"ms":0,"marker":[4,1],"target":[4,1],"visible":true},
         {"ms":50,"marker":[6,1],"target":[6,1],"visible":true},
         {"ms":100,"marker":[8,1],"target":[8,1],"visible":true}]}}
```

```sh
python3 "$S/contact_trace.py" --build game.html --plan plan.json --trace trace.json --out measured.json
```

Exit 0 means covered samples meet the rule. Exit 1 means measured failure. Exit 2 means blocked or invalid evidence. Read all rows, including any confirmed failures in a partial run. On separate test copies inject a one-frame slip and a constant bad grip beyond tolerance (each FAIL), then a gap beyond the sampling limit (BLOCKED). Verify the expected reason in each run. Restore the original trace and replay the frozen plan. A favourable screenshot, silent log or stationary animation cannot qualify a moving contact.

## Optional checkpoint

For a specific runtime contact card only, set `contact_sha256` to the frozen plan digest. Use the exact card ID in the plan, the actual build digest for the checkpoint build and this top-level evidence field in addition to the normal card result.

```json
{"contact_trace":{"path":"qa/measured.json","sha256":"MEASURED_SHA256","plan":"qa/plan.json","trace":"qa/trace.json"}}
```

Keep paths relative to the project. The tracker replays the measurement on save and resume, rejects changed evidence and reopens marked work on source/build change. Use one matching contact card per proof. A Blender diagnostic alone cannot satisfy it. Continue to require review in motion and independent visual assessment where relevant.
