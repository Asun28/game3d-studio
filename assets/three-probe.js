// QA entry only. Call the returned observer after rendering a checkpoint.
// No renderer resets, save writes, input hooks or exposed game references.
export function threeProbe(renderer, readState) {
  const canvas = renderer.domElement;
  if (!canvas?.setAttribute || !renderer.info || typeof readState !== 'function') {
    throw new TypeError('Expected a Three.js DOM canvas renderer and a state reader');
  }
  let previous = new Set();
  return function observe() {
    const state = readState();
    if (!state || typeof state !== 'object' || Array.isArray(state) || !Object.keys(state).length) {
      throw new TypeError('Provide a nonempty projection of game state');
    }
    const { render, memory } = renderer.info;
    const draws = render.drawCalls ?? (renderer.isWebGLRenderer ? render.calls : undefined);
    const counters = { draws, triangles: render.triangles, geometries: memory.geometries,
      textures: memory.textures };
    const fields = new Map();
    for (const [key, value] of Object.entries(state)) {
      if (!/^[a-z][a-z0-9-]*$/.test(key) || key.startsWith('render-') ||
          !(Number.isFinite(value) || typeof value === 'boolean' ||
            (typeof value === 'string' && value.length <= 460))) {
        throw new TypeError('Invalid QA field ' + key);
      }
      fields.set('data-qa-' + key, String(value));
    }
    for (const [key, value] of Object.entries(counters)) {
      fields.set('data-qa-render-' + key,
        Number.isFinite(value) && value >= 0 ? String(value) : 'unknown');
    }
    for (const name of previous) if (!fields.has(name)) canvas.removeAttribute(name);
    for (const [name, value] of fields) {
      if (canvas.getAttribute(name) !== value) canvas.setAttribute(name, value);
    }
    previous = new Set(fields.keys());
  };
}
