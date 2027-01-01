# Independent art review for Blender, Unity and Three.js

## Collect comparable evidence

1. Name the player task, intended appearance and target viewing size before examining the candidate. Use the same camera, projection, crop, colour transform, time, lighting, weather, animation phase, replay and seed. Identify any intentional variable. Keep the real baseline separate from any stripped-down lighting test. Mask personal information in both versions before review.
2. For Blender use [inspect, render and review](verification.md#render) on each trusted source. Check scale, units, pivot, UVs, normals, texture colour spaces, joints and clip bounds. For animation sample anticipation, contact, follow-through and loop seam, then watch at normal speed. Reimport the exported asset in the target renderer and check shader, collision, axes, skinning, LOD switching and grounding. Keep asset and runtime results separate.
3. For a web game select matching successful `case-…` replay directories from an unchanged suite. For Unity or another runtime use equivalent captured PNG/JPEG files from the real player. Compare the play view and a critical area such as a hand, shadow or HUD. Confirm manual alignment for loose captures. Repeat per route, camera and device that can expose a different defect.
4. For motion include matched, local MP4 clips. Check the clips play through and cover the same sequence. Inspect compression, audio and identifying metadata before sharing. Keep the timing run separate. No clips means no motion verdict. For a first build use a fresh candidate-only review and record that historical comparison is unavailable.

## Prepare and review

Set `S` to the absolute skill scripts directory. The commands below assume two matched Blender render folders. Use a neutral brief. For loose stills supply `--build "$BUILD"` using the verified player build identity. Browser and Blender IDs are inferred. Add `--clips old.mp4 new.mp4` for motion when local ffprobe is available.

```sh
python3 "$S/art_review.py" prepare qa/shot-old qa/shot-new --author maker-1 --task "Assess whether the landing pad reads clearly at play size in both views." --out qa/art01
```

Pass **only** `qa/art01/packet/` to a separate reviewer with no implementation history or preferred result. Never provide the mapping, change summary, earlier scores or diagnosis. Use an independent reviewer available within the approved session or a human. Do not invoke paid services. If independence is unavailable record the gap. Self-review remains useful but cannot satisfy this check.

Inspect every supplied image at native and play size, compare silhouettes, occlusion, contact, perspective, materials, shadows, reflections, visual hierarchy and legibility. Check weight transfer, foot sliding, camera stability, input feedback and clipping in motion. Give location or time, severity and consequence for each defect. Record concrete observations on both versions and state limits. Use the response object in `brief.json` with actual values, including the review ID. Write it outside the packet. Use a new response and receipt for each reviewer.

```sh
python3 "$S/art_review.py" check qa/art01 --response qa/art01/response.json --out qa/art01/receipt.json
```

The utility randomises A/B order, checks the media against the packet inventory and maps findings back to the candidate. It checks recorded Blender settings, browser plans and dimensions where available. It checks only dimensions for loose images and metadata for clips. Verify all other conditions yourself. The author and reviewer identifiers are declarations. The tool cannot guarantee independent judgement, remove identifying metadata or grant human approval.

- **CLEAR (0)** means a complete response with no candidate P0/P1 for this material. Review P2/P3 findings and limitations before accepting any change.
- **FAIL (1)** means a candidate blocker or serious defect. Preserve the finding, repair the source, recapture and request a fresh independent review. Verify the old defect and neighbouring routes.
- **BLOCKED (2)** includes missing, mismatched, incomplete or self-reviewed evidence. A missing report, interrupted command or stale candidate remains open.

A source .blend digest only identifies the Blender asset. Use actual player captures for player acceptance. Bind the review to the matching [project checkpoint](continuity.md#bind-art-timing-and-editor-evidence). Keep the original source, render evidence, labels and raw response in private project storage.

## Scene and interface cohesion · 4.4

When a game looks assembled from unrelated parts, start with a representative composition at play size. Use an authorised image or original in-engine mock-up with the character, environment, props and interface together. Record palette, outline weight, perspective, screen scale, shadow direction, material finish and type hierarchy. Keep the clean background, character and controls separately editable. An image is a direction reference. Confirm the result in the running game.

| Symptom | Isolate one cause | Check after repair |
| --- | --- | --- |
| Character looks pasted on | Compare line weight, edge softness, saturation, light direction and contact shadow against nearby props. Match art direction before adding shadows. | Step through stance, lift and landing. Check shadow placement without hiding a sliding foot. |
| Text looks unrelated | Choose an approved family, weight and contrast suited to the scene. Add a stroke or shadow only where the style needs it. | Test CJK, numerals, substitutions, long translations, small screens, scaling and an offline fallback. |
| Controls feel inert | Match bevels or flat silhouettes to the art. Give focus, down, cancel, disabled and release distinct states. | Press, drag off, release and repeat rapidly. Keep the hit area stationary. Never commit on cancel or twice. |
| All actions compete | Pick the current primary action. Reduce competing emphasis, retain access to secondary actions, labels and keyboard focus. | Ask a fresh player what they would do first. Check the actual first input and whether secondary actions remain discoverable. |
| Screen feels lifeless | Make a small idle loop, glance or acknowledgement follow a state change. Limit concurrent motion and sounds. | Verify feedback on success and refusal, interruption, repeated input, mute and reduced motion. Ensure the displayed total settles to the real value. |

**Practice case · pet room.** Lock one original view showing the pet, floor, bowl and actions. Compare the outline of a paw to the edge of the bowl and furniture at the same depth. A broad ink line on the pet against unlined furniture can keep the pet looking cut out even with a correct shadow. Test one edge change before altering the shadow. On a feeding task watch whether a fresh player finds Feed first, can still reach Play and Shop, and sees the pet react once as food decreases once. Try cancelling, interrupting the count and reopening the shop. Verify idle breathing never masks the response. Preserve the untouched version. Use this as an exercise only, with each game's own action hierarchy.

Use a deliberate one-layer mismatch as a diagnostic, freeze other layers, restore the original and verify the controls. Compare intact and altered views with the procedure above. Ask fresh reviewers independently for the first action and the location and consequence of a mismatch before revealing variants. Keep ties and dissent. Ratings can vary between evaluations. Do not use a small decimal-score rise as a release gate, commercial prediction or substitute for observed behaviour. Intentional flat art, quiet scenes and equally important choices remain valid.
