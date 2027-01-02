# Production choices

## Scale from a runnable foundation

Pin the project's actual toolchain. Keep the simplest representative loop while building a second region using the same importer and systems. If adding that region needs a code fork, fix the shared contract before producing dozens of copies.

| Project | Check before expansion | Test again at world scale |
| --- | --- | --- |
| Unity | Match the editor version, packages, render pipeline, platform module and working player build. Confirm any requested Entities systems execute in the player. | Exercise scene or subscene unload and reload. Verify persistent IDs and ownership survive entity recreation. Test a packaged player outside the editor. |
| Unreal | Check project version, target toolchain, plugins, startup map and a cooked build. | Traverse streaming boundaries at player and vehicle speeds. Check collision, navigation, persistent actors and packaged asset references. |
| Godot | Match engine version, renderer, export templates, main scene and an actual export. | Exercise scene changes, resource lifetime and input maps in the export. Verify restored nodes retain their state. |
| Three.js or another web runtime | Verify entry point, asset paths, decoders, input and the requested online or offline launch method. | Repeatedly travel between areas. Check disposal, texture residency, memory growth, mobile input and reconnect or offline behaviour as required. |

Build a route matrix covering normal travel, detours, blocked routes, late unlocks and return trips. Run a scripted traversal from real entry points. Capture seed, inputs, transition timings, checkpoint state before and after, and visible player outcomes. Test a failure near a boundary, a revisit after changing another area and a restart with the same save. For population simulation, advance unloaded districts at a coarse rate, reconcile on return and test that inventory, money, time and ownership stay consistent. Choose representative devices, warm and cold starts, and worst-case density early. A count of spawned props alone says little about playable depth.

## Choose compatible tools for the planned world

Start with supplied data and the existing renderer. Check actual installed versions and current official docs before adopting a tool. Record its version or commit, licence, source, enabled services, data destinations, cost and rollback action. Treat code, weights, training inputs, imagery, exported assets, decoders and paid APIs separately. Use a clean working copy. Do not infer that permission to research tools allows running third-party installation scripts.

| Need | Candidate | Proof to retain |
| --- | --- | --- |
| Surveyed city | Government orthophoto, DEM, DSM and OpenStreetMap. Consider Blosm in a separate compatible Blender copy | Coordinate reference system, vertical datum, capture date, local origin in metres, three surveyed control points, residuals, attribution. Avoid restricted tile redistribution. |
| Hills, trees, rocks | Existing foliage generator, then Infinigen for missing species or variants | Canopy outline at normal distance, terrain contact, scale in metres, seed, triangle and texture budgets. |
| Original fictional concepts | HunyuanWorld only with compatible usage territory and model terms | Mark generated geometry as fictional. Exclude generated geography from factual measurements. |
| Materials and lighting | Existing CC0 Poly Haven assets, HDRIs, then Dream Textures if justified | Correct real-world tile size. Load colour textures as colour and normal, height, metal and roughness as data. Keep original provenance and use reduced runtime versions. |
| Photo to prop | Authorised multi-view set with VGGT, or DA3 for depth. TripoSG or TRELLIS.2 only on suitable hardware | Scale from a known measurement. Record hidden sides as estimates. Verify weight licences and preprocessing dependencies. Keep private imagery local. |
| Clean geometry | Blender, optionally MeshLab | Compare silhouette, topology, normals, UV seams and material slots before and after retopology. Reimport the actual exported asset. |
| Character animation | Existing rig or Mesh2Motion. Consider Kimodo only for a missing movement | Neutral pose, axis, root motion, two planted steps, heel drift, loop seams, prop attachment, body and strap intersections. Reopen export and play at actual speed. |
| Runtime | Retain the current engine. Consider Babylon.js, Filament, Three Geospatial or Spark for suitable new projects | Measure actual load, memory and frame pacing. Bundle assets, shaders and codecs locally. Test without the network and with graphics fallback. |
| Final image | Existing Cycles workflow. Consider MoonRay only for an established interchange need | Linear EXR, albedo and normal guides, final display image and log. |
| Automation | Prefer reviewed local scripts. Review Blender MCP, Blender Skills or Open 3D Skills separately before allowing execution | Scope file writes, examine network listeners and telemetry, inspect generated commands. Never execute untrusted scene code. |

## Twelve additive passes

For any suspected plastic finish, flat lighting or implausible reflection, use the [material and reflection guide](pbr-materials.md) before post-processing. Record the surface, physical cause, map or lighting change, matched views and performance cost. Keep this within the existing passes.

Start at 00 with everything optional disabled. Save each next frame with one added group, keeping the same lens, transform, crop, scene time, seed and inputs. Provide independent toggles where possible and declare dependent passes. A manual difference and an actual toggle are distinct. Use the [pass states and delivery checks](visual-delivery.md#compare-the-result). For each stage record its change, screenshot, incremental cost when measurable, visual fault, decision and next check.

1. Procedural variation. Use metre-scale broad undulations, local weathering and microdetail. Check distant shimmer.
2. Normals and relief. Check tangent orientation, seams, slanted viewing angles, silhouettes and object contact.
3. PBR surfaces. Choose licensed maps by viewing distance and target budget. Consider approved 4K–8K scans for hero assets. Record source resolution, runtime fallback and colour space. Follow runoff, abrasion, wear and puddle edges in roughness. Check metalness in the intended regions.
4. Contact occlusion. Inspect feet, tyres, furniture and foundations for floating, halos and crushed dark tones.
5. Environment lighting. Match sun, sky, interior bounce and window brightness.
6. Soft shadows. Inspect the penumbra at contact and at increasing distance, including animated shadows.
7. Reflections. Identify the actual method, then check direction, missing geometry, roughness and movement.
8. Dynamic water. Check impacts, propagation scale, bank masks, reflected objects and rain occlusion. Regenerate depth and object IDs from the exact final camera.
9. Particles. Verify emission, wind, gravity, lifetime, transparent sorting and collision. Decouple random streams for unrelated effects.
10. Volumetric light. Verify obstruction, depth falloff, noise and contrast. Identify approximations.
11. Motion and camera. Match the game's projection and follow behaviour. Isolate subject motion with a fixed view. For a third-person study, a 35 mm lens on a 36 mm sensor with light damping is one option. Check clipping, camera lag, blur direction, shutter and reduced motion. Keep UI sharp.
12. Colour. Keep linear intermediates, fixed exposure and a documented display transform. Check shadow detail, highlights and legibility.

## Reusable art direction and scene comparisons

Apply [reference, route and motion comparisons](contact.md) where relevant. Protect the primary action when the character, environment and interface are composited. Use [one focused experiment](quality-lab.md) to explain an observed difference.

Compare a representative view from each major environment using the same camera, seed, time, weather, exposure and replay for each before/after pair. In motion check weight transfer, joint limits, hands on props, feet, collision and hit timing. Verify normal play, fail/retry, success, muted audio, reduced motion and touch input where applicable. For a major art pass, have a fresh reviewer inspect actual frames and motion, then rerender after fixes. Keep AI critique distinct from human acceptance.

Establish palette, physical scale, UI spacing, motion duration and sound cues in the existing project conventions. Compare the same states and devices. A changed pre-rendered plate does not add real-time geometry. Always distinguish a still, a live effect and a playable 3D scene. Retain original screenshots and evidence of any unresolved visual compromises.
