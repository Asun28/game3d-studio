# From a playable brief to a witnessed finish

Use this when creating a game, revising motion or difficulty, or checking a playable objective. For a scoped fix rerun the affected steps and neighbouring route. For a campaign keep the [world plan](continuity.md) and cover all required routes before polishing a single one. For a sandbox define a complete, repeatable player goal with a lasting consequence. Do not invent an ending.

## Starting prompt

> Work in the existing project for [audience, device and controls]. Preserve [art direction, mechanics, saves and budget]. Build [player verb] from [normal start] through [landmark] to [goal]. Show [visible consequence], including how to recover from [mistake]. Make a playable pass first. Check it with ordinary controls and keep evidence. Refine the weakest observed cue or obstacle, retest the same route and name anything still unverified.

## Iteration prompts

Use the relevant request below when the evidence warrants it. Save one short entry per change in the existing checkpoint or project log. Record the problem, input and expected result, one change, before and after evidence, decision and next check. Keep hidden test details away from blind players.

| Pass | What to ask the implementer | What QA observes |
| --- | --- | --- |
| Play | Make the core action respond on the target display and connect success, failure and retry. | Drive one real input from a fresh profile. Observe the world and state changing together. Deliberately miss and retry. Keep the first failure. |
| Art and motion | Specify asset role, scale, silhouette, poses, pivot and rights. Reuse cleared work. Generate original assets only if needed, authorised and within included capacity. Keep the approved source and import settings. | Inspect alpha, atlas padding, trim offsets, orientation, and the collision shape after import. Compare distinct contact, push, flight and landing poses at play speed. Mirroring a facing direction cannot supply missing motion phases. |
| Composition | Frame the next interactive surface and keep the background subordinate to the action. | Compare the same camera and input before and after. Check silhouette, hazards, landing edges, occlusion and HUD on the smallest intended viewport and during camera scrolling. |
| Challenge | Change one distance, timing window or assistance setting. Keep the original input replay. | Measure feasible inputs with actual collision extents and physics. Try a centre hit and near-boundary misses on both sides, plus recovery. Confirm at least one legal route using player controls. A solver cannot establish human difficulty. |
| Alignment | Check the reference point over the complete movement loop, transitions and direction changes. | Compare the planted foot or other marker with its support independently of the collider. Separate camera motion, intended lift and unwanted displacement. Correct pivot or rig drift without moving the hitbox to hide it. Repeat the hard passage. |
| Finish | Replay the actual delivery copy from the normal start. Reach the decisive place, complete the interaction and confirm the consequence. | Keep a continuous trace, final picture and independent state observation. Remove the final action or break its consequence in a test copy. Check that the intended test fails, then rerun on the repaired build. Check duplicate rewards, restart and persistence separately where applicable. |

For 3D use the imported rig and running controller, including root motion, foot contacts and camera tracking. See [contact](contact.md), [visual comparisons](visual-delivery.md) and [first play](play-direction.md). For a served web game use the existing Playwright runner or equivalent. For native games drive the packaged player. Retain device-specific controls. Browser emulation does not verify a physical phone. Keep timing runs separate from captures.

## Optional single-file finish evidence

For trusted offline HTML, use [verify.py](automation.md#offline-html) as usual. A new opt-in card field makes a specific continuous replay mandatory on save and resume. Older cards and general smoke suites need no changes. No extra browser package is bundled.

1. Pick a real, observable route with a start, at least one waypoint, arrival and an independent outcome. A menu counter, height or finish location alone is insufficient. Use a read-only observation of the game state, including an accessible status for canvas games. If the target cannot expose this, use its own test harness or report the gap.
2. Review the exact suite and allowed actions independently before testing. Reject debug keys, privileged starts, warps, injected state and hidden success flags. Bind the bytes of the reviewed suite, not a digest obtained from the candidate run. Keep the suite, HTML and evidence inside the game project.
3. Add the following field to the relevant custom plan card. Replace the example values, including the digest, after copying or editing the suite. Paths are relative to the game project. The [synthetic fixture](../assets/finish-fixture.html) and [sample suite](../assets/finish-suite.json) use a beacon at a tower.

```json
{
  "finish_route": {
    "html": "finish-fixture.html",
    "suite": "finish-suite.json",
    "sha256": "1c174f2c65d3f89a61bcbcef4d003ea08cb3547895126946c8b0a394883c9b78",
    "case": "beacon",
    "via": [1, 4, 6],
    "effect": [2, 7, 9],
    "controls": [{"key":"ArrowRight"}, {"key":"Enter"}]
  }
}
```

Numbers are one-based suite steps. Use exact text or attribute checks. The via sequence observes distinct progress on one field. The effect sequence observes another field initially pending, still pending just before the decisive action, then changed after arrival. For automatic outcomes repeat the pending check before the final approach and take no additional input after arrival. For an explicit claim check pending after arrival. Declare transitions for each consecutive location and from both pending observations to the outcome. End with a screenshot and a tight region over the actual world consequence. Disable just that visual in a test copy while keeping the success text. The test should fail. A wide crop can pass on an unrelated character or background. Check normal variation before setting a threshold and inspect the image as well. Keep reloading and alternate branches in separate cases.

From the fixture directory, with S pointing to the scripts directory and CHROMIUM set to an available trusted browser executable, run

```sh
python3 -c "import hashlib,pathlib; print(hashlib.sha256(pathlib.Path('finish-suite.json').read_bytes()).hexdigest())"
python3 -B "$S/verify.py" finish-fixture.html --suite finish-suite.json --out qa/beacon
```

Attach the [verified suite](continuity.md#bind-a-reviewed-browser-replay-to-a-checkpoint) to the usual proof and save with the current HTML SHA-256 as build. The checkpoint checks the chosen case in every round against the active HTML, frozen suite, runner, raw steps, captures and summary. A new revision or missing evidence reopens the card. A normal verifier PASS without that card checks only the declared actions. A baseline is never acceptance.

Review the captured scene and provenance. A digest detects changed files but cannot authenticate game logic, prove the HUD is truthful or decide which controls are legitimate. Cover other endings and required routes separately. Never infer enjoyment, accessibility or human retention from a scripted finish.

## Source and scope

[OpenAI, Brick Platformer](https://developers.openai.com/showcase/brick-platformer) documents a starting prompt, six iterations and a final check. It names GPT-5.5, GPT Image 1.5, Phaser and Playwright. The prompts and evidence checks above are reusable adaptations. The original page reports a reachable treasure route and supplies no executable test suite. Keep the project's existing tools and permissions. Do not copy the example game or import its assets.
