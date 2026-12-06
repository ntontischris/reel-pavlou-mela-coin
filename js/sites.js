// Neighbourhood works as building sites: a sandy lot ringed with cones becomes the work piece by piece
// (its pad spreads, then each part drops in), and once built it comes alive (kids, seesaws, balls, cars).
(function () {
  const {
    seg,
    smooth,
    easeOutBack,
    easeOutBounce,
    mesh,
    roundBox,
    cyl,
    sph,
    mat,
  } = window.KIT;
  const TY = window.TOYS;

  // Remember each part's resting transform so the build can be posed from t alone.
  function rig(g) {
    const parts = g.children.map((m) => ({
      m,
      y: m.position.y,
      s: m.scale.clone(),
    }));
    return { g, pad: parts[0], parts: parts.slice(1) };
  }

  // pad spreads from its centre, then each part drops in with a bounce; the whole build ends by t0 + dur
  function assemble(k, t, t0, dur) {
    k.g.visible = t >= t0;
    const sp = Math.max(0.001, easeOutBack(seg(t, t0, t0 + 0.35)));
    k.pad.m.scale.set(sp * k.pad.s.x, k.pad.s.y, sp * k.pad.s.z);
    const step = (dur - 0.75) / Math.max(1, k.parts.length);
    k.parts.forEach((p, i) => {
      const at = t0 + 0.25 + i * step;
      p.m.visible = t >= at;
      p.m.position.y = p.y + (1 - easeOutBounce(seg(t, at, at + 0.5))) * 4;
      const s = 0.5 + 0.5 * easeOutBack(seg(t, at, at + 0.3));
      p.m.scale.copy(p.s).multiplyScalar(Math.max(0.001, s));
    });
  }

  // sandy lot with a cone at each corner; the cones shrink away when the work starts
  function lot(w, d) {
    const g = TY.pad(w + 0.8, d + 0.8, 0xd8c3a0, { p: [0, -0.06, 0] });
    const cones = [-1, 1].flatMap((sx) =>
      [-1, 1].map((sz) =>
        TY.trafficCone({ p: [sx * (w / 2 + 0.2), 0, sz * (d / 2 + 0.2)] }),
      ),
    );
    return { g: TY.group(g, ...cones), cones };
  }
  function clearLot(l, t, t0) {
    const s = 1 - smooth(seg(t, t0, t0 + 0.3));
    l.cones.forEach((c) => {
      c.visible = s > 0.01;
      c.scale.setScalar(Math.max(0.001, s));
    });
  }

  const CAR_COLS = [0xf2766b, 0x5c8fd6, 0xf7b955, 0x6e9c78, 0xfff4e2];
  function car(i) {
    const wheels = [-0.55, 0.55].flatMap((x) =>
      [-0.45, 0.45].map((z) =>
        mesh(cyl(0.2, 0.2, 0.16, 12), mat(0x3a3436), [x, 0.2, z]).rotateX(
          Math.PI / 2,
        ),
      ),
    );
    return TY.tag(
      TY.group(
        mesh(roundBox(1.9, 0.5, 0.95, 0.18), mat(CAR_COLS[i % 5]), [0, 0.14, 0]),
        mesh(roundBox(1.0, 0.42, 0.85, 0.14), mat(0xfff4e2), [-0.1, 0.6, 0]),
        ...wheels,
      ),
      { type: "car", seed: i },
    );
  }
  // lane: { x0, x1, z, dir, speed, phase, from } in the parent's local frame; loops, shrinking at the ends
  function drive(c, t, ln) {
    const on = smooth(seg(t, ln.from, ln.from + 0.4));
    const L = ln.x1 - ln.x0;
    const u = ((((t - ln.from) * ln.speed + ln.phase) % L) + L) % L;
    const edge = Math.min(1, Math.min(u, L - u) / 1.2);
    c.visible = on * edge > 0.01;
    c.position.set(ln.dir > 0 ? ln.x0 + u : ln.x1 - u, 0.02, ln.z);
    c.rotation.y = ln.dir > 0 ? 0 : Math.PI;
    c.scale.setScalar(Math.max(0.001, on * edge));
  }

  // a kid running laps around a playground, hopping as it goes
  function kid(i) {
    return TY.person({
      kid: true,
      col: CAR_COLS[(i + 2) % 5],
      hair: i % 2 ? 0x2e2320 : 0x8a5a3c,
    });
  }
  function run(k, t, c, i, from) {
    const on = easeOutBack(seg(t, from, from + 0.4));
    const a = t * (i % 2 ? -1.1 : 0.9) + i * 2.1;
    k.visible = on > 0.01;
    k.scale.setScalar(Math.max(0.001, on));
    k.position.set(
      c[0] + Math.cos(a) * 3.1,
      0.06 + Math.abs(Math.sin(t * 7 + i)) * 0.14,
      c[2] + Math.sin(a) * 2.6,
    );
    k.rotation.y = -a + (i % 2 ? 0 : Math.PI);
  }

  // basketball bouncing between the hoops (court-local x is its length)
  function ball() {
    return mesh(sph(0.24, 14), mat(0xf28a3c), [0, 0.3, 0]);
  }
  function bounce(b, t, i, from) {
    b.visible = t >= from;
    b.position.set(
      Math.sin(t * 1.3 + i) * 2.3,
      0.3 + Math.abs(Math.sin(t * 4.2 + i * 1.7)) * 1.4,
      Math.cos(t * 0.9 + i) * 0.9,
    );
  }

  window.Sites = {
    rig,
    assemble,
    lot,
    clearLot,
    car,
    drive,
    kid,
    run,
    ball,
    bounce,
  };
})();
