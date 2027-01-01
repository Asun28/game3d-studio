# Player motivation, challenge, return and sharing

Use only the section that could change the current decision. Keep the game's audience, style, controls, business model and access needs. A satisfying ending can be a success for a short game. Do not add accounts, telemetry, multiplayer, paid incentives or sharing by default.

## One question per design card

Use the [existing direction and blind play process](play-direction.md). Before a change, the Game Director names one point of friction, the intended behaviour, a competing explanation and what would reverse the decision. The Gameplay Designer changes one cue, choice or cost. Technical and Art Directors protect timing, readability and safe stopping. QA freezes scope and separates evidence. The independent tester sees only the neutral packet and the game.

Use existing card fields. In **conditions** include audience, input, build, prior exposure, stopping rule, denominator and the events that count. In **prediction** specify a cue, an action and a different situation where it should transfer. In **counterexample** include a lucky success, rote compliance or disengagement. In **decision_rule** state what would warrant keeping, revising, reverting or retesting. Keep analysis notes outside the blind packet. Do not add keys to the strict JSON card.

| Decision | Observe in play | Countercheck |
| --- | --- | --- |
| Will a newcomer start? | From first controllable frame to first intentional action and understandable consequence. Record skipped prompts, confusion, help and exits. | A tap on a compulsory prompt is not mastery. Distinguish time waiting for load from a player's hesitation. Never estimate reaction time from an AI screenshot loop. |
| Does it feel learnable? | Let a player predict a result, change one input and reuse it when a constraint changes. | Count players who encountered the constraint. Record anyone who stopped earlier separately. |
| Is there a meaningful choice? | Offer two viable approaches with visible trade-offs, including declining help. | If every option gives the same outcome or the alternative is hidden, test the choice before adding rewards. |
| Can players connect? | Where relevant test a useful contribution, recognition or a story someone else understands. | Respect solo play, private sessions, accessibility and an easy opt-out. |
| Is there a reason to return? | Finish a goal, bank progress and offer a visible unanswered possibility. Test save, exit and resume. | Separate deliberate replay, retry, advancing, stated plans and observed return. |

### First minutes and difficulty

For a quick game, try a safe first action, an immediate readable effect, then a changed condition within the opening minutes. For a complex game compare discovery alone with optional help at the point of need, plus a way to replay it. Compare separate fresh players. Do not impose a fixed clock or tutorial length. Protect access features in both versions.

Use GameFlow as a review prompt. Can the player concentrate, understand the goal, act, read feedback and exercise control? Compare the challenge with demonstrated skills. Check immersion and social interaction where relevant. Ask humans about their experience after play. Success, long sessions or a bot's persistence cannot establish flow.

Test a wave of learning, safe practice, challenge, relief and a new use. Return to a familiar obstacle after an upgrade to check that mastery still matters. Change one variable at a time. Keep optional mastery goals distinct from the basic pass. If results diverge, check device, latency, camera, input access, route and selected equipment before changing difficulty.

### Failure and recovery

1. Record the actual warning, action, outcome, explanation and next available choice. In blind play capture the first error before intervening. After play ask what happened and what they would try. Record no exposure if no failure occurred.
2. On a disposable copy, replay the same state with the suggested correction and the opposite one. Check repeatability, retry cost, lost progress and the ability to stop. If a near miss is shown, verify its actual margin. Never manufacture a near miss, withhold a win or secretly change odds.
3. For an aiming or timing game, sample a declared input grid from a fixed state. Record range, spacing, assists, timings, optional goal, route and sample coverage. Count winning samples and the widest contiguous success interval. Recheck narrow or empty intervals on a finer grid. Test another legal action such as moving a weight or changing timing. Validate reachability in the real controls. A grid with no solution does not prove an impossible level. Its fraction of winning samples is not a player success rate.
4. If more aim attempts fail but a different strategy works, cue the missing choice before reducing difficulty. Test on a fresh player. Preserve the original cause and counterexample even when the repair succeeds.

### Surprise, replay and stopping

Use a surprising but learnable interaction, such as combining two ordinary abilities to cross an obstacle. Can a player intentionally reproduce it elsewhere? Keep earned progress safe. Prefer curiosity over loss threats, hidden odds, paid random rewards, forced streaks, nagging or penalties for taking a break. A named character can remember a choice without a daily timer.

In a free session, allow stopping from the start. After a completed goal, classify the first unprompted choice at a genuine stopping point. Log the opportunity before the action. Keep **continue** (new content), **retry** (failed goal), **replay** (voluntarily repeat a completed goal), **stop**, **no opportunity** and **interrupted** distinct. A prompt, scheduled test or required restart is assisted. Watching a tutorial again is help. If no genuine opportunity exists, report unknown. Count each exposed participant once for a stated question. Preserve excluded cases and reasons.

Freeze the action trace before a neutral debrief such as “What led you to stop here?” An AI can describe the interface and the next move it selected. Human intention needs a voluntary human response. Human same-session behaviour needs an actual opportunity and an observed choice. Neither proves a later return.

### Optional sharing

Test one idea at a time using STEPPS. Let someone show a clever decision (social currency), connect it to a familiar cue (triggers), recognise an emotion, see the outcome (public visibility), teach a tactic (practical value) or retell a surprising reversal (stories). These are creative prompts, with no minimum score or prediction of virality.

For an offline test, privately show an authorised short clip or still to a new observer. Ask what the player did, what changed and what they would tell someone else. Record whether the cause survives without captions or a briefing. Test redaction and cancellation. Keep understanding, self-reported intent, actual voluntary sends and attributable visits separate. Never publish, contact friends, upload or read contacts as part of this test.

## Measuring return with permission

When no authorised human cohort exists, report human D1/D7/D30 as unmeasured. Keep AI, scripts, recruited test sessions and incentivised returns separate. Use existing aggregate evidence only. Do not add trackers or send raw logs.

For exact-day retention, group distinct players by first eligible play on UTC day 0. For day N, count those active on exactly that UTC date once. Include only cohorts with the full target day closed. A player may return on D7 without returning on D1. For a pooled result sum eligible returners and divide by the sum of eligible players. Never average daily percentages without weights. Define the active event before play. Keep build assignment, variant, platform, acquisition, audience, genre and calendar stable. Show counts, dates, exclusions and uncertainty. Require an appropriate comparison design before assigning causality.

Optional offline check for this definition only, with Python 3.10+ and no new packages. From the skill root run

```sh
python3 -B scripts/retention.py assets/retention-example.json
```

The [example](../assets/retention-example.json) is synthetic. Its D1 is 12/100, D7 is 4/10 with 90 pending, and D30 is unavailable. Use one file per segment and variant. Keep the scope labels anonymous. List every date from first to last, even zero-player dates. Set through to the last fully observed UTC day. Enter null for immature cells, zero only for a measured zero. Missing mature data invalidates the calculation. Use population human only for verified, authorised human aggregates. Rolling windows, installs, sessions and mixed definitions need separate analysis. Exit 2 means invalid. Exit 0 verifies arithmetic on declared counts only. The tool cannot validate consent, authenticity, deduplication, sampling or causality.

For a new benchmark, retrieve the vendor's current methodology only when needed. Match population, data period, first event, time zone, windows, percentiles versus means and distribution. The [GameAnalytics 2026 report](https://www.gameanalytics.com/reports/2026-mobile-pc-gaming-benchmarks) describes 2025 mobile percentiles. [AppsFlyer](https://www.appsflyer.com/glossary/retention-rate/) reports platform-specific figures. Compare like with like. Neither sets a universal target.

## Evidence limits

- [Ryan, Rigby and Przybylski, 2006](https://doi.org/10.1007/s11031-006-9051-8) connect autonomy, competence and relatedness with motivation. Use these as questions, without ranking one need universally or claiming a validated PENS score from a homemade checklist.
- [Andersen et al., 2012](https://grail.cs.washington.edu/wp-content/uploads/2015/08/andersen2012tio.pdf) found different tutorial effects across three games. The largest playtime effect is specific to the complex game.
- [Sweetser and Wyeth, 2005](https://doi.org/10.1145/1077246.1077253) propose an enjoyment review model. The wave above is a design experiment. [Charlton and Danforth, 2007](https://doi.org/10.1016/j.chb.2005.07.002) distinguish high engagement from problematic use. Never diagnose a player from telemetry.
- [Schultz et al., 1997](https://www.gatsby.ucl.ac.uk/~dayan/papers/sdm97.html) examine prediction error. [Koepp et al., 1998](https://www.nature.com/articles/30498) use an indirect PET measure. [Reanalysis](https://pmc.ncbi.nlm.nih.gov/articles/PMC3797507/) shows sensitivity to analysis choices. These studies do not establish a universal dopamine multiplier, reward schedule or retention effect.
- [Berger's STEPPS workbook](https://jonahberger.com/wp-content/uploads/2013/03/Crafting-Contagious-Workbook.pdf) offers prompts. [Berger and Milkman, 2012](https://doi.org/10.1509/jmr.10.0353) studied online sharing and [Salganik et al., 2006](https://doi.org/10.1126/science.1121066) studied an artificial music market. Extrapolation to a game's distribution needs its own evidence.
