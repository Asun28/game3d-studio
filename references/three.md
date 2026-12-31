# Three.js journeys and rendering checks

Use the project's current renderer, browser test tooling and build mode. Keep the player in control. For a trusted self-contained offline HTML, follow [automated verification](automation.md) with an adapted copy of [three-suite.json](../assets/three-suite.json). Use the existing test server and capture all served build digests for multi-file projects. The offline runner rejects extra files.

## Observe a canvas-only game

Prefer an existing visible HUD or accessibility surface. When missing, bundle [three-probe.js](../assets/three-probe.js) in the QA entry only. Use a dedicated canvas ID (`world` in the example) and map the real simulation fields to small, non-sensitive scalar values. Reserve `data-qa-*` for diagnostics. The game must never read them to decide outcomes.

```js
import { threeProbe } from './three-probe.js';

const capture = threeProbe(renderer, () => ({
  zone: player.regionId, phase: player.phase,
  cargo: inventory.count('crate'),
  marker: player.routeDistance >= buoyDistance ? 'crossed' : 'start'
}));

// At initial readiness and after each observed state change, immediately
// after the real render completes, before any manual statistics reset.
capture();
```

Refresh the observation after input release, reload, transitions and recovery. Derive values from the simulation, independent of the replay. Read `data-qa-zone` and other attributes on the visible canvas. Missing fields are removed. Reserve `render-` keys for `draws`, `triangles`, `geometries` and `textures`. Missing renderer counters read `unknown`. Add explicit attribute checks at fixed checkpoints for counters you can predict. Check [WebGL statistics](https://threejs.org/docs/pages/WebGLRenderer.html) or [WebGPU Info](https://threejs.org/docs/pages/Info.html) for the installed revision. Counts depend on pass boundaries and resets. Log the actual backend and compare identical passes. Resource counts alone cannot establish VRAM usage.

## Adapt the sample routes

- **Recover** grounds a boat, retries and checks the dock. Lock the restart view for comparison.
- **Return** visits a neighbouring bay, loads cargo and verifies it at the dock before and after a same-tab reload. The example expects six draw calls for its six visible meshes in one pass. Replace that assertion with a stable count or a project threshold check. Add a separate cold restart when required.
- **Crossing** holds the movement key through warmup and timing. Release freezes progress before checking the marker. Place the marker beyond the warmup distance, keep the route active throughout and verify the motion separately. The sample measures callback intervals only. For continuous travel, add intermediate progress checkpoints or a separate recorded motion pass. Inspect tail latency and stalls even when median P95 passes. Set P99 and stall limits before measuring when the project defines them.

Replace keys, outcomes, regions, software graphics mode, device label and diagnostic thresholds with the project's own. The supplied short software example only checks the harness. Use a real target and agreed budgets for decisions. Run `verify.py` with `--record` on a reviewed reference, then `--against` on candidates. Preserve the failure and add `--after` for a repair. Inspect actual frames and motion separately. Recheck the shipping build without the probe.
