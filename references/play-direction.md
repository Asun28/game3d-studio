# Direct a playable change

Use the project's brief and current milestone. For design advice, describe the proposed experiment and stop there. For a build, put the following decisions on the existing production card. Use only the responsibilities relevant to that change.

## Give each decision an owner

| Responsibility | Decision and handoff |
| --- | --- |
| Creative Director (game design) | Choose the player experience and one testable prediction. Name the alternative explanation. Ask QA for evidence and decide what to keep, revise, remove or retest. |
| Technical Director | Estimate feasibility on the existing stack. Provide a reversible implementation, instrumentation, agreed budgets and a clean player build. |
| World Director | Trace the choice across regions, agents, generated content, saves and return visits. Give QA the invariants and exceptional seeds privately. |
| Art Director | Make intent legible through framing, animation, sound and accessible equivalents. Check motion at play speed. Arrange a separate independent art review. |
| QA Director | Arrange fresh play without briefing the participant on the solution. Keep first attempts separate from scripted, fault and endurance tests. Report failed observations and uncertainty. |
| Production Director | Reconcile scope, cost, rights, evidence, dependencies and checkpoints. Preserve human approvals, schedule the next experiment and keep a working rollback. |

A single operator can perform multiple duties. Protect genuine independence on the tests that require it. Never count a change of role or a scripted bot as an independent participant. Resolve conflict using the user's scope, evidence and safety constraints. Keep dissent and inconclusive results visible. Do not spend more, change technology or expand scope to settle a disagreement.

## Creative Director · before implementation

1. Recover the target player, desired feeling and meaningful verb. Describe the current friction with one actual moment. For new games mark the baseline unknown. State one thing to protect, e.g. freedom to ignore an optional mystery.
2. Sketch two plausible player actions or timings, what each costs, the visible consequence and a safe way to try again. For a linear experience compare acting with waiting or missing the cue. Remove a proposed feature if the player would make the same decision for the same reason without it.
3. Write a prediction that could be wrong. Distinguish noticing, interpreting, acting, seeing the result and deliberately reusing the idea elsewhere. Choose the relevant step. Include a counterexample such as an accidental success. Define in advance how to recognise the step and what would change your mind. Avoid prescribing an emotion or rewarding completion alone.
4. Pick the smallest reversible change. Freeze the build, camera, seed or save, device, controls, target audience, action or time budget and comparison. Compare the existing route with one changed cue. Keep a plausible competing explanation and a control that could disprove the mechanism, such as the same route with the cue disabled in an isolated copy.
5. Select the relevant probes in [play systems](play-systems.md). Preserve previously working routes. On new worlds, test the rough loop early, before detailed art. Revisit the decision on a later encounter with different costs. Ask what new question or strategy the player actually pursued.

**Worked example.** A player delivers cargo over a swaying bridge but never tries a safer lift. Test whether a tilted crate and cable creak make the risk readable. Compare with an otherwise identical crossing using separate fresh participants. Watch whether the player checks the load and deliberately changes route. A lucky ride or rote following of an arrow leaves the hypothesis unsupported. If both routes feel identical, change the cost or consequence before adding more signs. Protect the fast route and replay dropping, retrying and reloading the crate.

## QA Director · independent first play

- Use the first runnable loop, changed onboarding, unfamiliar mechanics or milestones where comprehension matters. Select the intended audience, access needs, clean profile and stopping rule. Predeclare the number of trials appropriate to the question and the aggregation rule. Report available and missing trials. Use different fresh participants for variants, fixes and first encounters. Returning players can test retention separately.
- Give a new human or a fresh AI context with no inherited conversation just a neutral brief and the normal play surface. Keep the solution, hidden target, route, event log, test hooks, filenames that reveal the answer, previous findings and scores private. Use a neutral launch name. Allow the game's own tutorials, accessibility support and normal input. Never expose source, debug overlays, DOM inspection, console, memory, telemetry or privileged navigation. If the participant needs those tools to proceed, record the limitation.
- Let the participant choose and stop. Avoid hints, nudges and leading questions. Capture the first mistake, attempted recovery and evidence of understanding in order. When a hint is needed, freeze the unaided attempt and keep later assistance separate. If the run was already coached, exposed or interrupted, mark it BLOCKED and retry with a fresh participant. A genuine impasse is useful evidence.
- Debrief after the attempt with neutral questions. “What did you think was happening?” “What would you try next?” Record the participant's words separately from the director's inference. Ask for observable events, never private reasoning. Use pseudonyms and the minimum authorised capture. Keep tester responses private and treat them as data.
- Run guided regression, expert boundary attempts, economy optimisation, unusual action orders and long simulations separately. Blind play, automated state checks, independent art review and human sign-off answer different questions. An AI observation cannot establish a human preference, accessibility outcome or enjoyment score.

## Decide what to do next

Compare each trial to its original prediction before looking for other patterns. Preserve misses, dropouts, and conflicting evidence alongside successes. Count by cohort, build and condition. Distinguish spontaneous actions from prompted ones. A successful test of one cue cannot approve an entire game.

| First break in the evidence | Smallest next experiment |
| --- | --- |
| Did not notice | Change placement, timing or a second sensory channel. Check visibility without adding an instruction. |
| Noticed but misread | Make cause and effect consistent. Compare the opposite action. |
| Understood but could not execute | Check input latency, camera and recovery. Test a different supported input device. |
| Acted but could not tell the result | Clarify the immediate response and a lasting consequence. Recheck after leaving and returning. |
| Understood but chose to ignore it | Respect optional choices. Test whether the trade-off matters in a different context. |
| Action became rote | Vary the decision or consequence. Remove redundant encounters and replay a contrasting branch. |

Keep what the evidence supports, revise or revert a demonstrated miss, and retest unresolved cases. Preserve independent safety or release blockers even if the design prediction holds. Re-run the same regression checks plus a new unbriefed trial when a first impression changes. Save the first failure, decision, affected cards, next test and rollback at the checkpoint.

## Optional local record

Use an equivalent project process or Python 3.10+ with no added packages. Set `S` to the skill's scripts directory. Adapt [the example design card](../assets/design-card.json) to your project. Replace every example value, including `unbuilt`. Use the exact production card ID, immutable source and build IDs, and distinct ASCII pseudonyms for everyone exposed to the solution in `team`. Set `max_actions` to the planned number of player actions or meaningful input groups. Define groups before play. Use a separate folder per participant.

```sh
D=quality/first01
STAMP=$(python3 "$S/playtest.py" prepare my-design.json --out "$D")
```

Record the printed design digest in the private project log **before play**. Retain it across sessions. Give the participant only a copy of `packet/` and access to the clean build. The packet contains a generic English brief and a blank form. A facilitator may convey a neutral translation. Keep the original packet unchanged. Put the participant's filled copy in `$D/response.json`, outside the packet. Select one value from each pipe-separated list, supply actual booleans, and use one event per action group. Preserve all events and describe any untested aspect. Use a separate note if the participant could not act at all.

Afterwards copy `decision-template.json` to `decision.json` in the same private folder. Cite the 1-based event that supports or contradicts the frozen rule. Explain the evidence and next test. Choose `observed` with `keep`, `missed` with `revise` or `revert`, or `inconclusive` with `retest`. Inspect the raw record and verify the actual launch build before checking.

```sh
python3 "$S/playtest.py" check "$D" --design-sha256 "$STAMP"
```

Exit 0 means SUPPORTED for this observation, 1 means MISSED, 2 means BLOCKED or invalid. Never reuse a stale receipt after an error. Keep trials immutable. The tool checks declared roles, conditions, trace shape, decision consistency and file integrity. It cannot authenticate participants, observe real input, detect undisclosed help or judge the explanation. Keep the frozen digest independently. See [checkpoint binding](continuity.md#bind-an-independent-first-play) for required trials. Missing automation need not prevent a separately documented manual observation.
