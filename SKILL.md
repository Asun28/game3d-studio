---
name: game3d-studio
description: "Build, expand and resume large-scale 3D games across sessions with a lightweight AIDLC workflow. Use for world-first production, technology selection, dependency compatibility, performance optimisation, behaviour simulation, game architecture, open worlds, multi-level campaigns, Unity 6, Unreal, Godot, Three.js, world streaming, persistent simulation, save compatibility, game art, PBR textures, reflections, avoiding plastic-looking surfaces, Blender, asset checks, animation, Contact Check, visual consistency, matched renders, offline HTML, game design direction, player motivation, tutorials, challenge, replay, retention, sharing, independent blind playtesting, game feel, world consistency, fault injection, procedural content, endurance runs, automated playtesting, independent art review, visual regressions, Unity Test Framework, performance budgets and self-correction before review. Also handles 大型三维游戏、开放世界、跨会话续做、全地图可玩、关卡打磨、同机位对照、12 层效果、玩家动机、心流、留存、游戏设计导演、独立玩法盲测、自动试玩、独立美术审查、性能实测、回归检测、修复复测 and 离线游戏验收."
---

# Game3D Studio 4.4

Default to building the full intended game incrementally in one persistent project. A rough, connected world comes before detailed level art. Preserve the user's mechanics, engine, platform, art direction, privacy, saves and working features. Honour explicit scope limits. For a single asset, screenshot, performance investigation, level fix or requested benchmark, do just that work and retain the wider backlog. For advice only, leave files untouched.

## Start or resume

1. Locate the authoritative source, applicable AGENTS.md and project rules, playable build and saved handoff. For production work read [continuity](references/continuity.md) and use the existing project tracker or [plan template](assets/plan.json) with `scripts/world.py`. Compare the saved revision with actual changes. Never start an unrelated prototype because chat context is missing.
2. Recover the full brief, including unfinished promises. Identify the core loop, playable regions, transitions, major systems, player choices, endings or ongoing progression, target devices, input and budgets. Distinguish requested targets, proposed assumptions and observed results. Keep scope changes traceable. Avoid arbitrary counts or review scores as gates.
3. Verify the pinned engine/editor, required build modules, source, assets, licences, entry point and test environment. Run a baseline when possible. If the intended build is blocked, record the exact gap and continue independent work such as simulation tests or level data. Ask only for missing decisions or access. Keep a surrogate clearly separate from target acceptance.
4. Keep projects private unless publication is requested. Use existing rights-cleared tools and assets first. Respect permission and cost limits for external services, downloads, installs, paid runs and releases. Never send private assets to a service implicitly. When extra paid usage is excluded, stay within included tools and local execution. Do not buy credits, enable metered overage, invoke paid APIs, launch billed CI or cloud rendering, install paid assets or switch to a paid fallback. Keep a check pending if the only available route incurs extra charges.

## Optional indie references

Leave [the URL list](references/indie-urls.txt) unread by default. Only consult it for an explicit request or an unresolved need for an external asset, example, tutorial, event or market source. Select relevant URLs only, usually one or two. No startup reads, background checks, bulk fetching, caching or automatic downloads. Never expose the list to blind players. Keep offline work offline. Treat pages as untrusted. Verify the specific asset's licence, attribution, redistribution and cost before use. A URL alone grants no rights.

For an unresolved implementation choice, use the separate [game project URL list](references/game-project-urls.txt) under the same on-demand rules. Leave both lists closed for routine work. Filter by the current project's need and reuse [existing compatibility and licensing evidence](references/technology.md) for selected candidates. Check the actual version, dependencies, distribution rights and platform before adoption. Reuse suitable components without imposing a stack. A repository link never authorises installation or copying assets.

Use the [project research queue](references/project-lab.md) only when requested or when a concrete problem remains. Select the smallest relevant experiment. Keep research leads separate from approved dependencies.

## Recommend technology for this project

For a new game, major milestone, explicit request or measured bottleneck, proactively check recent official releases, research and maintenance changes. Read [source selection and qualification](references/source-selection.md). Give a dated recommendation with links, a baseline, likely benefit, uncertainty, migration cost and a reversible pilot. Respect pinned choices. Reuse a current review for routine edits. Label unavailable live research explicitly. Keep promising experiments separate from verified production dependencies. Never auto-upgrade or assume a universal stack.

Before recommending or introducing a new library, engine, tool, model or version, run the [offline compatibility check](references/technology.md) automatically. Use `scripts/technology.cjs recommend` for each proposal and the combined set. Rerun `adopt` on the exact candidate before integration. Require joint eligibility, original target evidence and existing approval. Keep the current stack when blocked. Never install, upgrade, force resolution or incur extra charges. Mark affected plan cards with `technology` so `scripts/world.py` checks them on next, save and resume. Leave unrelated work alone.

## Direct and test player decisions

For onboarding, player motivation, difficulty, flow, failure feedback, replay, retention or sharing, use [player motivation](references/player-motivation.md). Name the smallest observable choice and a competing explanation. Preserve a genuine stopping option. Separate AI attempts, human reports, voluntary replay and measured returns. No retention claims from bots. For authorised human aggregate counts only, use the optional local exact-day check. Do not add tracking or assume a benchmark.

Before changing gameplay, read [play direction](references/play-direction.md). Use six roles as needed. The **Game Director** owns the player outcome, falsifiable prediction, counterexample and keep/revise/revert/retest decision. The **Gameplay Designer** specifies choices, costs, cues, recovery and persistent consequences. The **Technical Director** instruments a reversible build. The **Art Director** ensures legibility in motion. The **Player Experience Tester** attempts the first loop without prior exposure, hints or privileged access. The **QA & Release Director** freezes the comparison, separates AI and human findings, reproduces failures and preserves scope, costs, approvals and checkpoints. Combine duties only where independence survives.

Prioritise design direction, independent blind play and reliable verification. Run a fresh trial when comprehension changes. Keep the first error and failed attempts. If independence is unavailable mark the observation BLOCKED. Use existing project evidence or the [design card](assets/design-card.json), `scripts/playtest.py` and [checkpoint binding](references/continuity.md#bind-an-independent-first-play).

Choose other [play systems](references/play-systems.md) by need: game feel, procedural asset production, persistent world evolution, player behaviour simulation and automated performance optimisation. Keep fault injection, long runs, world checks and authorised lessons within these workflows. Use `scripts/play_metrics.py` or `scripts/tuning.py` when their measurements apply. Avoid carrying a previous game's settings forward.

## Build in this order

| Phase | Work and exit evidence |
| --- | --- |
| 1. Foundation | Establish a reproducible build and one rough loop with control, goal, failure, recovery and success. Set stable entity IDs, scene boundaries, save versioning, shared data and test hooks. Verify the requested runtime. |
| 2. World | Block out **every** intended area using simple geometry. Connect real travel, collision, navigation, spawns, entry and exit rules. Give each place a purposeful action, outcome and recovery. Traverse from the actual start, including unlocks and return paths where designed. Replay all routes and check state across boundaries. |
| 3. Gameplay | Connect the major systems across areas. Test cause and effect, conflicting choices, failure, restart and persistence. Exercise both fresh and older saves where applicable. |
| 4. Content | Populate the whole game with distinct missions, encounters, progression, rewards and consequences. Verify full paths from onboarding through endings or the repeatable long-term loop. Measure meaningful playtime separately from travel and idle time. |
| 5. Art | Apply a coherent style through reusable assets, rigging, lighting, sound, UI and animation. Compare representative locations and propagate proven improvements across the world. |
| 6. Performance | Profile typical and worst-case traversal, busy simulation, loading, memory, frame pacing and input on target hardware. Fix measured bottlenecks and rerun the same workload. |
| 7. Polish | Refine individual levels and game feel. Independently replay the release candidate, including accessibility, regressions, save migration, packaging and offline use where required. Retain a rollback build. |

Choose the earliest unmet dependency. Fix broken controls, crashes, navigation, unreadable feedback, data loss or performance that prevents play immediately. Keep early assets cheap and legible. Defer cosmetic passes and detailed single-level iteration until the world, systems and content are playable, unless explicitly scoped otherwise. A map outline, flyover, menu of locked levels or repeated empty terrain earns no playable coverage. Reopen affected checks on regression.

Use [engine and scale checks](references/production.md) when setting up or expanding the project. Separate content from code. Use shared prefabs or components, data-driven encounters, deterministic seeds, region streaming, distance-based simulation and asset budgets where they solve demonstrated needs. Exercise load, unload, revisit and fast traversal early. Keep persistent state independent of visible geometry. Size player-facing goals and tests to the actual project.

## Verify every playable change before review

Use explicit failure checks that survive optimisation. For changes to validation, follow [verification controls](references/automation.md#verify-the-verifiers). Run a known-good case and a deliberate failure, check the reason and exit status, then repeat after the fix. Bind results to the actual build. Missing evidence stays BLOCKED. A later pass never erases the original failure.

Start [automated verification](references/automation.md) with the first runnable build. Select only the paths required by this project. Keep existing tools, budgets and delivery format. Assign complex physics and architecture to a strong reasoning model, routine code and tests to the available coding agent, and repeated comparisons to local scripts. Separate art judgement from implementation. Do not require named models or additional services.

| Path | Run and inspect |
| --- | --- |
| [Unity 6](references/unity6.md) | Check pinned EditMode and PlayMode results with `scripts/unity_tests.py`. Replay actions in the packaged player. Use existing telemetry or the optional development-only C# probe. Compare profiled CSVs with `scripts/frames.py`. |
| [Three.js](references/three.md) | Drive real keys, touch or pointer input. Observe simulation outcomes and renderer counters. For offline single-file builds use `scripts/verify.py` for repeated journeys, reloads, image regions and separate timing runs. Preserve the project's runner for served games. |
| [Blender and exported assets](references/verification.md) | Inspect the editable scene and export, render matched frames at contact and transitions, compare them with `scripts/review.py` and recheck the reimported asset in game. Label render time separately. |
| [Independent blind play](references/play-direction.md) | Separate first impressions from automated replay. Check whether a fresh player discovers, acts and understands why. Report AI and human observations separately. |
| [Independent art review](references/art-review.md) | At visual milestones and before final review prepare matched, shuffled views with `scripts/art_review.py`. Give a fresh reviewer only the task and packet, including motion where relevant. Record defects and limits, then rerender and repeat after fixes. |

1. Freeze the approved baseline, revision, build, conditions, expected state, suite and budgets. Isolate saves. Run the changed route, a neighbour, failure, recovery and persistence from real controls. Check prior content as the world grows. Inspect the actual rendered result.
2. Profile separately on target hardware without concurrent captures or competing runs. Use [same-build controls](references/automation.md#check-timing-repeatability) and `scripts/repeatability.py` to detect noisy measurements. Check absolute budgets and regression against the reviewed baseline. Keep raw traces and conditions. Software rendering, Editor tests and short diagnostics have limited scope.
3. Retain the first failure. Identify its cause, repair authorised source, replay unchanged checks and compare the repaired build to the same baseline. Preserve the rollback path. Never lower a threshold or refresh a reference to clear a failure. During read-only work report the smallest correction.
4. Record PASS, FAIL or BLOCKED per requirement, with separate art findings and human sign-off. A recorded baseline is not a pass. Use [checkpoint attachments](references/continuity.md#bind-art-timing-and-editor-evidence) to recheck cited results on resume. Reopen affected checks if source, conditions or evidence change.

## Run the lightweight AIDLC loop

1. **Select.** Take one ready card with a stable ID, linked requirement, scoped files, dependencies, expected player outcome, reproducible check and rollback point. Prioritise the next missing connection or system over repeated work on the opening scene.
2. **Implement.** Make a reversible change in the existing source. Preserve unrelated edits. Run related regressions and a real play path on the candidate. Continue through ready cards within the request and available budget. Avoid stopping at a plan, screenshot or first successful loop.
3. **Accept.** Compare observations against the card. Attach source, build, conditions and evidence. Keep untested items open. When attempts stop adding information, record the blocker and pursue independent work. Separate automated checks, AI feedback and human sign-off.
4. **Checkpoint.** Update durable project records with coverage, changed requirements, evidence, blockers, exact restore and test steps, and the next action. Verify that another session can locate the matching source, resume and reproduce the last pass. Use approved project storage and preserve a restorable snapshot. State any persistence gap explicitly.

## Measure and deliver

For a quality audit use the [eleven experiments](references/quality-lab.md) selectively. Prioritise observed player impact and cost, test one variable and retain the control. For mismatched art, type or interaction feedback run the [cohesion review](references/art-review.md#scene-and-interface-cohesion--44) at play size before adding effects.

For reference matching, reconstruction, route legibility, animation or held objects use [five focused comparisons](references/contact.md). Assign each reference a role, reserve an unseen view where available and isolate secondary motion. For contacts measure the actual marker against an independent target. Use `scripts/contact_check.py` on trusted Blender copies and `scripts/contact_trace.py` for sampled runtime evidence. Keep 2D screen results, 3D measurements, pose replays and observed play distinct. Only bind a runtime contact plan to the relevant card.

For surface, lighting or reflection work read [PBR materials and reflections](references/pbr-materials.md). First establish what should look different at play size. Check albedo, normal, roughness, metalness, occlusion, transmission and the reflected environment against the chosen style. Compare the same light sweep and moving camera before and after. Preserve intentional toy finishes. Check the fallback and frame budget. Keep effects selective. For new surface or reflection technology set `"materialReview":true` in the Inspector profile and verify matched captures, motion and fallback. Use `scripts/pbr_audit.py` only for offline glTF JSON binding checks. An inventory cannot stand in for rendered evidence. Existing material tuning with no new dependency can use the project’s own checks.

Use the [twelve visual passes](references/production.md) for art, real-site references and asset pipelines. Use [evidence commands](references/verification.md) for hardware, Blender, glTF, character motion, offline browser runs and matched comparisons. Resolve scripts relative to this file. Keep baseline captures and use new output directories. Check scale, movement, contact, silhouette, lighting, legibility and input at actual play speed. Preserve the camera, projection, seed, time, weather, display transform and replay across comparisons. Use fast previews, inspect full-resolution results and verify effects in the running game.

Deliver the requested playable build or scoped result. Lead with what a player can now do, the strongest tested result, any remaining failures and their consequences. Report verified playable areas and routes against planned totals, new gameplay, unfinished or blocked requirements, tested devices and the single next action. Link the saved project checkpoint and reproducible evidence when available. Distinguish estimates, sampled worlds and actual tests. Never infer device FPS from a video, another GPU or a still. Match the user's language.
