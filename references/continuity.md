# Resume a production game

Keep one plan and one current checkpoint beside the game source. Reuse equivalent project records if present. In a project running AIDLC, keep its existing card, review, budget and shipping rules. Map area and route tests to those cards. Avoid a second queue or an automatic installation.

For cards introducing technology, declare `"technology":["terrain"]` with the exact candidate IDs. Follow [technology evidence](technology.md) to bind per-card inputs and a fresh receipt to the proof. `world.py next` checks a marked next card and rechecks accepted evidence. Missing, changed or incompatible evidence reopens affected work. Revalidate technology cards on the current source and build before advancing. Carry unrelated historical checks under the existing rules. Other cards retain their original workflow.

For a card requiring measured contact in play, follow [contact evidence](contact.md#optional-checkpoint). Bind the frozen runtime plan via `contact_sha256` and keep its report, plan and trace available on resume. This is optional and independent of technology and first-play checks.

## Set up once

Run from the game root. Set `S` to the absolute path of this skill's `scripts` directory. Use Python 3.10+ or `py -3` on Windows. No third-party packages are needed for world tracking.

1. Find the existing plan, last working build, original requirements, entry point and test commands. Reconcile older prototypes against the playable source. Preserve working content and migrate existing requirements with stable IDs. When a checkpoint is missing, recover it from history or verified tests.
2. For a new plan, adapt [the sample](../assets/plan.json) to `game3d/plan.json`. Replace the entire fictional example with the actual game. Never overwrite a real plan with the sample. Put the intended **whole** world into scope, including unbuilt areas. Record unresolved sizes as assumptions and refine them without reducing the agreed scope. Keep change reasons in project history.
3. Define each meaningful area by an observable player action, outcome and recovery. Each directed pair in `routes` describes intended travel. Add the reverse edge for two-way travel. Model menus, hubs, portals, chapter unlocks and one-way endings according to the game. Use end-to-end checks for conditional routes, mutually exclusive unlocks and return paths. For procedural worlds use every promised region type plus a published seed matrix, boundaries and stress seeds. Disclose sampling.
4. Use stable ASCII IDs with letters, digits, underscores or hyphens. Start with a letter, digit or underscore. Each custom card needs a phase and a reproducible `check`, with optional `needs` containing prerequisite IDs. Keep the sample's six non-world phases represented. Add checks for specific requirements, budgets and platforms. Reference the project's test command, fixture or manual input sequence. Split large features by observable behaviour. Keep touched paths and rollback instructions in the active card or handoff.
5. Keep `game3d/checkpoint.json` and small sanitised test records with the source. Keep a known-good build and a rollback reference in project history. Exclude raw personal data, credentials, machine paths, caches and licensed assets from publication. Keep heavy files in the project's authorised storage. If working without a repository, preserve source, the two JSON files, evidence and restore instructions in a versioned project archive. Verify it reopens. Scratch alone cannot carry progress to another session.

## Run one cycle

Run the real check first. Capture a small immutable UTF-8 JSON result under `game3d/evidence/`. The following illustrates the format for `boot.json`. Replace every value with actual observations. Use a fresh file for each run. Never count a sample or simulated result as gameplay.

```json
{
  "source": "src01",
  "build": "win01",
  "run": "Windows desktop. Run the tutorial with seed 7, drop cargo, retry and deliver. Trace in runs/tutorial-01.txt.",
  "passed": true,
  "checks": {
    "BOOT": {"passed": true, "observed": "Spawned on the pier. Retry restored one crate. Delivery credited exactly one payment."}
  }
}
```

```sh
python3 "$S/world.py" next
# Set REV from a fresh, reviewed next output for this operation.
python3 "$S/world.py" save --expect-revision "$REV" --source src01 --build win01 --note "Pier loop passes. Connect the lift using travel scenes." --proof game3d/evidence/boot.json --passed BOOT
python3 "$S/world.py" next --source src01
```

Use actual source and build identifiers. A source ID identifies the gameplay revision, including local edits, independent of changes to the checkpoint itself. Use a commit plus a patch identifier, a source manifest digest or an immutable archive ID. Use an immutable build ID, or `unbuilt` when no runnable build exists. Never relabel an earlier build with new source. Verify the project, branch, working tree, build and evidence against the saved identifiers before editing. If the project changed, review the diff, retest impacted and dependent behaviour and reopen invalid checks. For a different game or conflicting work, locate the correct source or merge intentionally. Avoid overwriting another session's work. Use a single writer and re-read before saving. Copy the `revision` from `world.py next` into `world.py save --expect-revision "$REV"` alongside the usual save arguments, especially across sessions. This digest covers both plan and checkpoint. A changed revision or busy lock means re-read, reconcile and retest affected work. Never retry blindly. Saves use a local `game3d/.checkpoint.lock` directory. After an interrupted save, remove an empty stale lock only after confirming no writer remains. Other tools and remote checkouts need their own concurrency controls. A failed world sweep reopens its dependants.

- `next` reads local records and returns the earliest unfinished phase, one unblocked check, playable and route counts as [verified, planned], and any stale evidence or blockers. Without `--source` it describes the saved state only. Counts include previously verified behaviour. Check `carried_checks` and `world_replayed` before claiming current coverage. The tool never launches a game or runs commands from the plan. Inspect the evidence yourself.
- `area:pier` requires the local action and recovery. `go:pier:ridge` requires player-controlled travel with a correct arrival and expected state. A destination counts as playable only via a tested path from the start and a tested activity. A teleport used solely for debugging proves neither traversal nor unlocking.
- `WORLD` requires a replay on the current candidate covering all planned areas and links, cross-area consequences, restart or reload as appropriate and failure recovery. A new source or build needs a fresh sweep after the world is connected. Automate it with the game's own runner. Keep earlier card evidence for unchanged behaviour. Changes to areas or travel also reopen the later phases so added places receive systems, content, art and test coverage. Update area-specific wording as the map grows. `FINAL` requires current release checks and independent end-to-end acceptance. Resolve changed, missing or invalid proof first.
- For a batch, add one entry per ID to `checks` and name the passing IDs after `--passed`. The run and each selected observation must pass. Compare each observation with its planned check. Include conditions, reviewer where relevant and raw evidence references. Keep failed records separately and reopen those IDs. For native reports, verify the actual exit code and results before exporting this compact summary. Line ending changes invalidate its digest. Preserve exact bytes. Checkpoint receipts track evidence integrity and scope. They cannot judge what a log proves.
- Use `--reopen ID ...` after regressions or changes. Recheck dependent cards and repeat affected acceptance runs. Include a fresh `WORLD` observation with a later-phase batch when changing candidates, or record the sweep first. Reopen affected downstream areas and routes too. Use `--block ID "cause and recovery"` for an external blocker. Clear it with `--reopen` or an actual passing result. No available next card means inspect blockers or the final status. Work on independent permitted items if possible. A failed or interrupted run is never a pass.
- Include a short `--note` with changes, remaining risk, how to run, rollback point and the next concrete move. Update after a tested batch, before switching contexts and on interruption. Save without `--passed` to preserve unfinished work. Check exit status and run `next` again. Preserve the last working build and version the checkpoint with the project.

```sh
# Set REV from a fresh, reviewed next output for this operation.
python3 "$S/world.py" save --expect-revision "$REV" --source src02 --build win02 --proof game3d/evidence/lift.json --passed area:pier go:pier:ridge area:ridge --note "Replay lift test. Next connect town. Fallback win01."
# Set REV from a fresh, reviewed next output for this operation.
python3 "$S/world.py" save --expect-revision "$REV" --source src03 --build unbuilt --block go:ridge:town "Missing target module. Restore the pinned toolchain." --note "Travel code staged. Rebuild and test town arrival. Fallback win02."
```

Use `python3 "$S/world.py" --root "/path/to/game" next` from another directory. If Python is unavailable, record the same fields and perform the checks manually. Preserve existing machine-written receipts and reconcile pending results when tooling returns.

## Bind a reviewed browser replay to a checkpoint

When storing an automated browser replay with the project, use its HTML SHA-256 as the build ID. Add a top-level `"verified_suite":{"path":"game3d/evidence/test2/verify.json","sha256":"…"}` to the compact proof above. Copy the digest from verify.sha256. Include the actual case ID, observed player consequence and unresolved limitations in the proof. Keep that proof outside the immutable run directory. The tracker checks the PASS receipt, matching build and recorded file digests at save and resume. Preserve raw files with exact line endings. Missing or modified replay data reopens the check. A passing replay alone never signs off the whole world or a release.

For a predeclared end-to-end HTML objective add [finish_route](playable-iteration.md#optional-single-file-finish-evidence) to the relevant custom card. Keep the reviewed suite, delivered HTML and verified_suite proof. Save and resume recheck every round of the named case. Preserve ordinary smoke tests and other engine workflows independently.

## Bind art, timing and Editor evidence

For the checks you actually ran, add the corresponding optional fields to the top level of a compact proof. Each link has a project-relative `path` and the exact file `sha256`. Preserve the original directory layout. Only reference results for this build, source and card. Use actual hashes instead of the illustrative ellipses.

```json
{
  "art_review":{"path":"quality/art01/receipt.json","sha256":"…"},
  "frame_run":{"path":"quality/current/frames.json","sha256":"…",
               "baseline":{"path":"quality/known/frames.json","sha256":"…"}},
  "timing_control":{"path":"quality/noise.json","sha256":"…",
                    "reference":{"path":"quality/known/frames.json","sha256":"…"},
                    "control":{"path":"quality/control/frames.json","sha256":"…"}},
  "editor_runs":[{"path":"quality/play01/unity.json","sha256":"…"}]
}
```

Use `art_review` for the matching player or asset review. Keep its packet and private record together. Use `frame_run` for profiled CSV only. Omit its `baseline` only for absolute checks without comparison. For performance comparisons attach the `timing_control` receipt from [repeatability.py](automation.md#check-timing-repeatability) with reference and unchanged-build control links. For web runs link each run's `verify.json` and the candidate via `verified_suite`. A noisy or unrelated reference blocks the cited proof. Keep functional observations separate from any blocked performance claim. Supply one `editor_runs` link per applicable mode and retain the XML and any recorded log. Editor receipts bind to source, player evidence to build. Checkpoint save and resume re-evaluate cited evidence. Missing, changed or failed attachments invalidate their proof. Keep the matching analyser version to reproduce it. Preserve older proofs. Omitting a link does not verify a required check. Explicitly block any outstanding requirement and keep a separate record of human decisions.

## Bind an independent first play

For a specific first-play requirement, add `"blind_play": true` to that custom card in the plan. For a specified audience also set `"blind_kind": "human"` or `"blind_kind": "ai"`. Omitting it accepts either kind for that observation. Never count AI evidence towards required human play. Use a dedicated card for each required trial. Keep one receipt per proof. Existing plans without the flag retain their original behaviour. An affected flagged card needs fresh evidence when the source or build changes. A flagged early phase will therefore need a fresh participant on every candidate. Apply it at the intended decision point only. Use normal cards for informed replays.

Follow [play direction](play-direction.md) and add a top-level link to the compact proof, for example `"blind_play":{"path":"quality/first01/receipt.json","sha256":"…"}`. Use the exact receipt digest printed by the check. Match design field `card` to the plan card ID and copy `prediction` exactly into its `check` before play. Give each participant a distinct stable pseudonym within the project. For required trials the checkpoint keeps accepted pseudonyms and trial IDs even across reopens. Use `next` to inspect an existing result. A new acceptance after reopening needs a new participant and trial. Maintain a private roster for missed or unrecorded attempts too. Keep the checkpoint private or use non-identifying aliases. Preserve the original packet, design, response and decision beside the receipt in authorised private storage. Validate the pre-play digest against the original log. Re-run `world.py next` after saving. The tracker verifies the linked receipt, recalculates its status, checks the build and source, and reopens the check on changed evidence. For missed, blocked or incomplete trials, retain the failure and use the existing reopen or block workflow. Keep the overall decision and any human approval separate.
