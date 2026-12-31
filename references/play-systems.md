# Play systems

Choose the checks affected by the card. Keep the project’s existing engine, controls, save format and tools. Record the build, conditions, scope, predeclared limits and rollback point as in [automated verification](automation.md). Keep privileged traces and scripted routes out of blind sessions. Preserve the first counterexample and replay it with the same conditions after repair.

## World consistency · World Director + QA Director

- Write the invariant before the route. Example: a parcel has one owner, one location and at most one payment. Track its stable ID across inventory, physics, NPC dialogue, quest journal, economy and save data.
- Compare giving it away with declining, leaving the area, advancing time, returning and reloading. Test both orders of competing actions. Check visible consequences and the next available action against independent expectations. A matching total can hide a duplicated item and a missing item.
- For simulations, reconcile opening balance + sources − sinks with closing balance per entity and currency. Specify rounding, delayed work and permitted exceptions. Keep the shortest contradicting event sequence.

## Fault injection · Technical Director + QA Director

Use a disposable profile and local test doubles in an isolated development build. Never fault a live service, original save, paid transaction or shared device. Verify the clean route first. Inject one fault at a time and confirm it fired. Remove the hook afterwards and replay the clean route.

| Injection point | Test and recovery |
| --- | --- |
| Before debit, after debit, after durable commit but before acknowledgement | Simulate interruption at each boundary. Restart, retry with the same operation ID and verify one complete effect or a safe retry from the old state. Check the user can continue. |
| During save or load | Have the test storage adapter reject a write or return an incomplete copy. Confirm recovery uses the last good snapshot, explains any loss and leaves that snapshot intact. |
| During streaming or input | Delay a region, cancel an action, lose focus or replay a completion callback. Verify control returns, transient effects clear and no reward duplicates. |

Record the injection receipt, before/after state and recovery path. A hook that never fired leaves the test BLOCKED. A demonstrated loss or duplicate is a failure even if a later retry succeeds.

## Procedural content direction · Creative Director + World Director

- Design a sequence of player decisions. Vary information, risk, available actions and consequences. Alternate discovery, pressure, recovery and a new question where appropriate. Preserve hand-authored beats and accessibility.
- Freeze generator version, seeds, retry budget and a known playable fallback. Include ordinary, boundary and previously failed seeds. Check reachability, return paths, solvability under actual resource limits and persistence. Force an impossible layout once to verify bounded recovery.
- Give equivalent decisions one signature across cosmetic variants. Count meaningful discoveries per active exploration minute, repeated decisions, gaps between discoveries and follow-up questions players pursue without prompting. Compare different choices from the same start. Flag repetitive stretches for review, including intentional practice. Report sampled scope and untested seeds.

## Game feel · Creative Director + Art Director + Technical Director

- Choose one verb and a contrast, e.g. brake versus coast. Record input, first simulation response and first visible feedback against one monotonic clock. Measure speed change, stopping distance, camera overshoot, settling and cue timing as relevant. Repeat at different approach speeds, input devices and supported frame rates. Keep each condition separate.
- Change one variable per comparison. Check missed releases, interrupted animation, repeated actions, reduced motion and whether effects hide the outcome. Compare player observations with instrumented timing. Label render submission, captured frame and measured display response distinctly. A frame interval alone cannot establish input latency.

## Long autonomous play · QA Director + Production Director

- Run an existing local driver with a reproducible seed and bounded time, storage, memory and retry limits. Select relevant behaviours such as exploration, trading, boundary crossing, unexpected action order and repeated save/restart. Keep this separate from independent first-time play.
- Periodically log wall time, simulated time, active time, progress, balances, memory after unloading, pending work and the last valid save. Compare equivalent checkpoints after warm-up. Detect unchanged progress with active input, unreachable objectives, persistent growth and runaway rewards. Check an external heartbeat so a frozen loop cannot certify itself.
- Stop safely on budget exhaustion, stalled heartbeat or a broken invariant. Retain the last good snapshot, input suffix and first bad observation. Replay the shortest failure at normal speed. Report planned versus completed duration, seeds and paths. Accelerated simulation cannot establish real-time endurance. Keep unfinished coverage BLOCKED and confirmed defects open.

## Cross-project lessons · Production Director

Store lessons privately with the originating project by default. Use a shared collection only where authorised. Record condition → symptom → failed approach → verified change → measured difference → exceptions → replay and rollback. Strip personal data, secrets, proprietary content and internal links before sharing. Respect asset permissions. Recheck the conditions, rights, target device and baseline before adopting any lesson in another project. Keep conflicting results and retire stale advice. Never carry over a stack, aesthetic, budget or performance target automatically.

## Optional local measurements

Use the project's own traces or export one UTF-8 CSV per build, condition and session to a fresh directory. Set `S` to this skill's scripts directory. These synthetic examples exercise the parser.

```sh
printf '%s\n' 'seq,input_clock,input_ms,feedback_clock,feedback_ms' '1,app,10,app,28' '2,app,50,app,74' > timing.csv
python3 "$S/play_metrics.py" timing timing.csv --expect 2
printf '%s\n' 'seq,signature' '1,trade' '2,trade' '3,detour' > choices.csv
python3 "$S/play_metrics.py" choices choices.csv --expect 3
```

Use consecutive rows starting at 1 and a planned count independent of the file. Pair each input with its own response before export. Use one clock ID and origin for both columns and order rows by input time. Leave both feedback fields empty for missing responses, or the signature empty for an unclassified decision. Check pairings, clock identity and capture completeness independently.

The examples yield nearest-rank P50/P95 of 18/24 ms and one adjacent repeat across two pairs. Repeat occurrences count all classified decisions after their signature's first appearance. Unknown decisions break adjacency. Percentiles exclude missing responses. Inspect missing counts and never compare a partial subset as complete. Exit 0 indicates complete row coverage only. Exit 2 signals missing or invalid data. A changed feedback clock must be rejected. An empty response must show incomplete coverage. Keep the raw trace beside its summary. Neither command judges enjoyment or approves a release.
