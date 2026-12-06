// One-take drone camera, pure in t. Keys come from src/shots.py (window.REEL_CUES.cam):
// [t, pos, target, fov, aperture, tilt]. Non-uniform Catmull-Rom (Hermite with time-scaled tangents) gives
// smooth motion through every key without overshoot; shakes are decaying sine accents on beats.
(function () {
  const C = window.REEL_CUES;
  const KEYS = C.cam.map(([t, p, q, fov, ap, tilt]) => ({
    t,
    v: [...p, ...q, fov, ap, tilt],
  }));
  const N = KEYS[0].v.length;

  function hermite(p0, p1, m0, m1, h, s) {
    const s2 = s * s,
      s3 = s2 * s;
    return (
      (2 * s3 - 3 * s2 + 1) * p0 +
      (s3 - 2 * s2 + s) * h * m0 +
      (-2 * s3 + 3 * s2) * p1 +
      (s3 - s2) * h * m1
    );
  }

  // Monotone tangent at key i: zero at turning points and the ends, harmonic mean of the neighbouring slopes
  // elsewhere, so the camera never overshoots a key or swings out of frame between keys.
  function tangent(i, c) {
    if (i <= 0 || i >= KEYS.length - 1) return 0;
    const a = KEYS[i - 1],
      m = KEYS[i],
      b = KEYS[i + 1];
    const d0 = (m.v[c] - a.v[c]) / (m.t - a.t),
      d1 = (b.v[c] - m.v[c]) / (b.t - m.t);
    return d0 * d1 <= 0 ? 0 : (2 * d0 * d1) / (d0 + d1);
  }

  function sample(t) {
    if (t <= KEYS[0].t) return KEYS[0].v.slice();
    const last = KEYS.length - 1;
    if (t >= KEYS[last].t) return KEYS[last].v.slice();
    let i = 0;
    while (KEYS[i + 1].t < t) i++;
    const a = KEYS[i],
      b = KEYS[i + 1],
      h = b.t - a.t;
    const s = (t - a.t) / h;
    const out = [];
    for (let c = 0; c < N; c++)
      out.push(hermite(a.v[c], b.v[c], tangent(i, c), tangent(i + 1, c), h, s));
    return out;
  }

  function shake(t) {
    let x = 0,
      y = 0;
    for (const [t0, amp] of C.shakes) {
      const d = t - t0;
      if (d < 0 || d > 0.8) continue;
      const e = amp * Math.exp(-d * 7);
      x += Math.sin(d * 53) * e;
      y += Math.sin(d * 41 + 1.3) * e;
    }
    return [x, y];
  }

  // { p, q, fov, aperture, tilt, focus }
  function at(t) {
    const v = sample(t);
    const [sx, sy] = shake(t);
    const p = [v[0] + sx, v[1] + sy, v[2]];
    const q = [v[3] + sx * 0.4, v[4] + sy * 0.4, v[5]];
    const focus = Math.hypot(v[0] - v[3], v[1] - v[4], v[2] - v[5]);
    return {
      p,
      q,
      fov: v[6],
      aperture: Math.max(0, v[7]) * 0.8,
      tilt: Math.max(0, v[8]),
      focus,
    };
  }

  // Exposure flash envelope (instant attack, fast decay) from the beat-locked flash list.
  function flash(t) {
    let f = 0;
    for (const [t0, s] of C.flashes) {
      const d = t - t0;
      if (d >= -0.03 && d < 0.6)
        f = Math.max(f, s * Math.exp(-Math.max(0, d) * 9));
    }
    return f;
  }

  window.Cam = { at, flash };
})();
