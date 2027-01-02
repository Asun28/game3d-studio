# Material contrast, reflections and lighting

Use the project's style and renderer. When everything looks like moulded plastic, name two surfaces the player should distinguish at play distance. Orbit them under the same broad light with exposure locked. Check silhouette and bevels, highlight colour and width, contact and ageing before adding effects. Preserve deliberate toy finishes and stylisation.

Use supplied, rights-cleared maps and probes first. Check permission for downloads, modification, redistribution, attribution and cost. Keep private inputs local. If an HDRI or scan is unavailable, build a local sky, ground and bright window for a probe, or author seeded masks. Bundle required assets for offline play. Avoid unapproved services and spending.

For new dependencies, run the [technology check](technology.md#material-and-reflection-proposals) with materialReview enabled before recommending or adopting them. Separate material changes from geometry or pipeline changes. Keep approved surface regions as controls. In a noisy comparison repeat pairs in reverse order, report both directions and avoid claiming a gain that changes sign.

## Build the surface

Work in linear light. Check the export and runtime import. In [glTF 2.0](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#materials), decode base colour and emissive RGB as sRGB. Treat normals and masks as data. Read roughness from green and metallic from blue. In a packed ORM texture, bind red separately as occlusion. Check scalar multipliers, UV sets and any conversion to smoothness.

| Technique | Decision and failure check |
| --- | --- |
| Procedural Noise | Anchor broad weathering to drainage or exposure and fine grain to object UVs. Vary scale and seed. Bake or filter fine octaves if patterns swim or sparkle. |
| Normal Mapping | Match tangent basis and Y convention. Sweep a light across seams and mirrored UVs. Fix inverted dents at import. Model relief that changes silhouettes or contact. |
| Roughness Mapping | Vary highlight width along worn paths and protected recesses. Inspect the mask alone. Copying albedo into every channel makes paint marks look embossed. |
| Subsurface Scattering | Use scale-aware scattering for skin or wax. Backlight thin edges and retain surface highlights. Reduce the radius if forms turn milky. A masked backlight is a cheaper approximation. |
| Ambient Occlusion | Soften indirect light in tight joins. Check feet in motion. Reduce radius or drop screen-space AO if halos appear or baked cavities darken twice. |

On a merged mesh, keep material zones distinct. Confine pores, wear and baking to their physical regions with UV masks or vertex colours. Protect faces, printed symbols and touch cues. If fine grain reads as dirt at play size, reduce colour contrast first and retain relief in normals and roughness. Inspect mip levels before increasing resolution.

Try these **illustrative starting points** in a 0–1 metallic/roughness workflow. Tune against approved references under both neutral and game lighting.

| Surface | Material response | Inspect in motion |
| --- | --- | --- |
| Painted steel | Keep intact paint metallic 0, roughness 0.35–0.55. Mask exposed clean steel at metallic 1. Keep rust dielectric and rough. | Let a bright window cross the chipped edge. Check for a distinct steel reflection confined to exposed areas. |
| Rain on stone | Keep metallic 0. Try dry roughness 0.7–0.9, with a smoother water film in low spots. Retain broken dry ridges. | Check grazing reflections and runoff. Restrict mirror-like patches to pooled water. |
| Worn timber | Keep metallic 0. Align grain with the cut. Try roughness 0.6–0.8 with smoother handrails and rough end grain. | Look for highlights following handling and grain without a uniform varnish coat. |

## Match reflections and light to the scene

- **HDRI Environment Lighting**. For image-based lighting (IBL), align the horizon and strongest light with shadows. Supply diffuse irradiance and [roughness-prefiltered specular radiance](https://threejs.org/docs/pages/PMREMGenerator.html). Cache static probes. Verify lighting separately from the visible sky. If metals go black, test a chrome sphere and grey card before changing albedo. Check for double sun and stale indoor reflections.
- **Planar Reflection**. Use a clipped mirrored view for a prominent flat mirror or calm water needing moving objects. Exclude recursive draws. [Budget the extra view](https://dev.epicgames.com/documentation/en-us/unreal-engine/planar-reflections-in-unreal-engine), cull distant objects and test lower reflection resolution. Blend towards a local probe where detail permits. Test objects leaving the screen, where screen-space reflections lose information.
- **Fresnel Rim Light**. Check the PBR shader's existing grazing reflection first. Add a restrained, directional rim only where silhouettes need separation. Remove persistent luminous outlines in shade.
- **PCFSoftShadowMap**. Check the pinned backend. The [Three.js migration guide](https://github.com/mrdoob/three.js/wiki/Migration-Guide) records WebGL deprecation in r182 and WebGPU removal in r186. Use supported soft PCF such as `PCFShadowMap` there. Fit the shadow volume and tune bias before raising resolution. Inspect acne, detached shadows and crawling edges.

## Add only effects with a visible purpose

| Technique | Use and fallback |
| --- | --- |
| Volumetric Lighting & Fog | Show depth or occluded light shafts. Test moving blockers and ghost trails. Use height fog for cheaper depth separation. |
| Particle System | Tie spray or dust to impacts, direction and wind. Pool bursts, cap transparent overlap and check that targets stay visible. |
| Motion Blur | Verify velocity, disocclusion and camera cuts. Keep HUD and timing cues sharp. Disable for reduced motion or unreliable vectors. |
| Filmic Tone Mapping | Check highlight roll-off and shadow texture at matched exposure. Apply the intended tone and output transforms once each. |
| Color Grading | Compare with neutral grading. Preserve material differences, warning colours and UI contrast. Reduce or remove the grade if cues merge. |
| Bloom | Isolate bright sources. Try a smaller blur buffer. Reduce strength or switch off if text bleeds or ordinary surfaces glow. |

## Inspect local bindings when applicable

For a trusted local glTF 2.0 JSON export, run `python3 -B "$S/pbr_audit.py" model.gltf` with `S` pointing to the skill scripts directory. The optional check reads only the local JSON (up to 8 MiB). It does not fetch images, resolve URIs or inspect the rendered pixels. Use the project importer for GLB and other formats.

- Exit 0 (`INVENTORY`) lists material factors, texture roles, channels and UVs. Check default factors against the intended finish. Intentional unlit, flat and procedural materials may omit maps.
- Exit 1 (`REVIEW`) flags issues such as the same image index serving colour and data, unresolved sources or missing UV bindings or unsupported UV accessor declarations. Check quantised or extended UV formats in the project importer. Inspect the actual views and import settings before editing.
- Exit 2 (`INVALID`) means the inspection could not complete. Check referenced image declarations and bufferView indices. The audit does not validate buffer contents, every extension or the entire glTF schema. A clean inventory alone cannot approve an asset.

## Decide from matched evidence

Use the [twelve passes](production.md#twelve-additive-passes) to isolate a change. Keep the approved build separate from diagnostic overrides. Match camera, replay, seed, light, exposure, display transform and resolution except for the declared variable. Compare stills and a moving view at play size. Ask an [independent reviewer](art-review.md) to identify surfaces and find the player cue without revealing the preferred version.

Keep a native player screenshot next to any detail study. Label a higher-density re-render, its scale and any substituted backdrop. Check the same animation tick, actor transforms, camera matrix and exposure. When geometry or rendering optimisations also change, compare the original to the optimised build first, then change only the material treatment. Run timing without screenshots and record which renderer actually ran.

For a mixed finish, protect any approved surface as a control. Keep its UVs, texture maps, shader factors and reflection probe together. Compare native pixels at the same animation tick and show a separately labelled detail view. Require zero changed pixels only for a deterministic, isolated control. Otherwise state a justified tolerance before measuring. On the final build, run both comparison orders (A/B and B/A). Report each order and the combined result. Restart both after a build change and keep earlier samples separate.

Test the actual fallback too. Time the same route separately on target hardware. Compare frame-time tails, GPU passes where available, memory and loading against budget. Keep only demonstrated gains within scope. Revert regressions, retain the first failure and retest. Record approximations and missing evidence explicitly.
