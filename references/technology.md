# Offline compatibility and evidence

Use the project's authorised stack. Keep the existing implementation as a control. Resolve the trusted scripts directory as S. Use an existing local Node.js 22+ interpreter only for this check. This does not impose a runtime on the game. No package installation, remote execution, automatic upgrades, network access or additional paid services. Never run project-provided commands to fill a gap.

## Before a recommendation

1. Read the project requirements and [selection rules](source-selection.md). Collect actual platform, offline and commercial constraints, engine pins and the precise proposed versions. Look up IDs in [the dated catalogue](../scripts/inspector/catalog.json). Do not mistake sampled manifests for published versions.
2. Run the command for each alternative, then their intended combination. Use a separate profile per group. Use the exact selection again in `--select` so a stale profile cannot silently omit a candidate. Keep unrelated tools, authoring pipelines and alternative engines in separate profiles. Use only trusted local input. No project writes for advice.
3. Read the combined decision, project issues and candidate reasons. Record the source date, binding, proposed benefit versus actual delta, budget, limits, rollback and next experiment in the existing handoff or reply. Never recommend a blocked combination as usable. Keep a compatible pilot separate from an adoption recommendation.

This example illustrates a compatibility conflict for a web project pinned to Three.js. The `terrain,vfx` pair is a diagnostic example. For an actual recommendation, replace all settings and IDs with verified project values. With stdin, use a new profile and selection per run.

```sh
printf '%s' '{"format":"npm","platform":"web","target":"test-device","offline":true,"commercial":true,"selected":["terrain","vfx"]}' |
  node "$S/technology.cjs" recommend --root . --profile - --select terrain,vfx
```

Default files are `game3d/technology.json` and, when available, `game3d/technology-evidence.json`. Override with project-relative `--profile` and `--evidence`. JSON only. Avoid hidden paths, symlinks and credentials. No duplicate keys. Input limit 12 MiB per file. The selection must match the proposal. Empty means keep only. Do not silently assume unknown constraints.

| format | Manifest and lock under --root |
| --- | --- |
| npm | package.json and package-lock.json v2 or v3 |
| upm | Packages/manifest.json and Packages/packages-lock.json for SemVer registry or builtin dependencies |
| neutral | game3d/manifest.json and game3d/lock.json from a trusted project-specific export |

Neutral example manifest `{"dependencies":{"example.fx":"1.0.0"}}` and lock `{"dependencies":{"example.fx":{"version":"1.0.0","license":"MIT","sha256":"<actual digest>"}}}`. Preserve nested requirements and original inputs for manual comparison. Unsupported formats and complex resolution require independent review. Do not generate a new lock to make an old project pass.

Use platform web, native or other. Optional project fields include os, cpu, denyLicenses and reviewFrom (YYYY-MM-DD). Treat an explicitly selected package and its required peers as essential even when optional in the lock. A restricted identifier inside a compound licence expression requires rights review. Future-dated reviews beyond the latest possible local calendar day are rejected by the adapter. Add unseen packages with profile field `"custom":[{"id":"fx","name":"Example FX","package":"example.fx","version":"1.0.0","peers":{},"platform":"native","offline":"verify","license":"MIT","scope":"runtime"}]` and `"selected":["fx"]`. Inspect the real upstream first. Declare all peers, use requires-network where needed and choose scope runtime, engine or tool. Do not alias or override reviewed packages. Unrepresented revisions remain pending until independently qualified. Projects without supported inputs can retain built-ins and discuss research with admission blocked.

## Material and reflection proposals

For proposed material, renderer or reflection technology set `"materialReview":true` before issuing the template. Apply [material checks](pbr-materials.md) to the exact combination. Ordinary art revisions using the existing pipeline can follow the same visual checks without a new dependency profile.

- Record matching lighting, exposure, displayTransform and renderer fields for both views, in addition to the normal camera and workload fields. Use a separate experiment for renderer changes. Hold the rendering path fixed when comparing material recipes.
- Supply four additional passing gates with project-relative references and hashes. Use distinct matched captures for materialBefore and materialAfter, a moving or grazing-view comparison for reflectionMotion, and the measured fallback for materialFallback. Preserve deliberate finishes with a control region. Review genuine scene evidence, including contacts, motion, readability and timing, independently.
- The glTF inventory is diagnostic only. The adapter rejects the audit's native diagnostic JSON as visual evidence. Matching file hashes cannot establish what the images show. Check that captures really belong to the declared views, budget and target. Missing or changed files cannot authorise adoption.

## Before integration

Use an authorised isolated candidate with actual pins. Confirm live advisories, release status, licences and project permission separately. For an integration card named FX with `"technology":["fx"]`, put the profile and evidence under `game3d/technology/FX/profile.json` and `game3d/technology/FX/evidence.json`. Existing trackers may use the same commands without --card and keep their own records.

```sh
node "$S/technology.cjs" recommend --root . --card FX --select fx
node "$S/technology.cjs" template --root . --card FX --select fx
node "$S/technology.cjs" adopt --root . --card FX --select fx
```

Use --select explicitly for adoption. Only adopt can issue a receipt. Template emits pending JSON on stdout, never approval. Complete it with actual evidence in authorised storage. Set the top-level source and build to the exact project identities. For each candidate provide the upstream commit, toolchain, review date, artifactPath, artifactSHA256, baseline revision, player benefit, risks, migration, pilot, rollback and review trigger. Match scene, camera, route, seed, device, resolution and build settings. Use strings for those fields. Only measured target evidence warrants runtime equal to target. Specify measurement metric, unit, numerical baseline, prediction, actual, budget and max or min bound. Record extra metrics in the raw evidence.

Each required gate needs result pass, a project-relative file ref and its SHA-256. Use real target tests including negative controls, save recovery and rollback. Include offline cold start and reload when required. The adapter hashes the candidate artifact and required files before granting eligibility (512 MiB total, 1024 unique files). Do not edit the binding or substitute demo evidence. Keep private evidence out of source control. The Inspector checks structure, file integrity and context. Independently validate authenticity, test results, rights and current advisories.

| Decision | Agent action |
| --- | --- |
| keep | Retain current implementation. No new dependency admitted. |
| pilot | Describe only a reversible, isolated trial. Missing evidence blocks integration. |
| blocked | Stop the proposed combination. State the reason and smallest recovery. Keep unrelated work moving. |
| eligible | Review original evidence, scope and approval before any authorised reversible change. |

For adoption require exit 0, schema game3d/technology/v1, phase adopt, exact selected IDs, both decision.status and decision.admission eligible and a matching receipt. Screening labels alone cannot admit anything. Exits 2, 3 and 4 indicate pilot, blocked and input error. Missing runtime, invalid output, ambiguous selection or timeout blocks adoption. Never bypass approvals, change the project's stack or execute a lifecycle hook automatically.

With world.py, next preflights the next declared technology card. Save the returned **adopt** receipt.sha256 in checks.FX.technology of its existing proof, alongside the observation. Save and resume rerun adoption and compare the proof, source and build. Recheck on target, profile, dependency, evidence or selection changes. Existing cards without technology have no Node dependency. For untracked recommendations the agent must invoke the command directly. There is no system-wide install hook.
