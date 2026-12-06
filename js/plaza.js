// Growth zone (tower floor by floor, coin bars, saplings into trees), the plaza with its growing coin
// tower and traffic cones that pop away, and the park where the kids play.
(function () {
  const { seg, smooth, mulberry32, easeOutBack, popIn, dropIn, lerp } =
    window.KIT;
  const TY = window.TOYS;
  const FLOOR_COLS = [
    0xf2766b, 0xf7b955, 0x9dbf9e, 0x5c8fd6, 0xffc9a3, 0xe58f6e, 0x6e9c78,
  ];

  function tower(scene, p) {
    const g = new THREE.Group();
    g.position.set(...p);
    const glass = window.KIT.mat(0xbfe3f2, {
      emissive: 0xffd9a0,
      emissiveIntensity: 0.25,
      roughness: 0.2,
    });
    const floors = FLOOR_COLS.map((c, i) => {
      const f = TY.group(
        window.KIT.mesh(
          window.KIT.roundBox(3.8, 1.05, 3.2, 0.12),
          window.KIT.plastic(c),
          [0, 0.52, 0],
        ),
        window.KIT.mesh(window.KIT.box(3.3, 0.5, 0.06), glass, [0, 0.55, 1.62]),
      );
      f.position.y = i * 1.1;
      g.add(f);
      return f;
    });
    scene.add(g);
    return floors;
  }

  // one shared gold coin mesh, cloned
  let goldCoin = null;
  const coinMesh = (r) => {
    if (!goldCoin) goldCoin = TY.coin({ r: 0.62, flat: true }).children[0];
    const m = goldCoin.clone();
    m.scale.setScalar(r / 0.62);
    return m;
  };
  function stack(scene, p, n, seed) {
    const rnd = mulberry32(seed);
    const coins = Array.from({ length: n }, (_, i) => {
      const m = coinMesh(0.62);
      m.position.set(
        p[0] + (rnd() - 0.5) * 0.08,
        0.06 + i * 0.118,
        p[2] + (rnd() - 0.5) * 0.08,
      );
      m.rotation.y = rnd() * 6;
      scene.add(m);
      return { m, y: m.position.y };
    });
    return coins;
  }

  function build(scene) {
    const S = window.Story,
      L = S.L;
    const floors = tower(scene, L.tower);
    const bars = [3, 5, 8, 11, 15].map((n, i) =>
      stack(scene, [L.bars[0] - 2.8 + i * 1.4, 0, L.bars[2]], n, 30 + i),
    );
    const saplings = [];
    for (let x = 44; x <= 56; x += 2.4)
      for (const z of [-4.9, 4.9]) {
        const tr = TY.tree({ p: [x, 0.08, z], s: 1 });
        scene.add(tr);
        saplings.push({ tr, d: (x - 44) * 0.03 + (z > 0 ? 0.08 : 0) });
      }
    // plaza
    const P = L.plaza;
    scene.add(TY.pad(16, 16, 0xf3c9a8, { p: [P[0], 0.0, P[2]] }));
    scene.add(TY.townHall({ p: L.hall, s: 1.9 }));
    const tower2 = [
      [P[0] + 0.9, P[2] - 0.2, 26],
      [P[0] + 2.3, P[2] + 0.9, 18],
      [P[0] + 1.9, P[2] - 1.6, 12],
    ].map(([x, z, n], i) => stack(scene, [x, 0, z], n, 50 + i));
    const cones = [0, 1, 2].map((k) => {
      const rnd = mulberry32(70 + k);
      return Array.from({ length: 4 }, (_, i) => {
        const a = -0.6 + k * 1.9 + i * 0.32 + rnd() * 0.1;
        const c = TY.trafficCone({
          p: [P[0] + 1 + Math.sin(a) * 4.6, 0.08, P[2] + Math.cos(a) * 4.6],
        });
        scene.add(c);
        return c;
      });
    });
    // park
    const K = L.park;
    scene.add(TY.ground(14, 9, { p: [K[0] + 1, 0.06, K[2] + 1] }));
    scene.add(TY.playground({ p: [K[0], 0.08, K[2]] }));
    scene.add(TY.bench({ p: [K[0] + 4.2, 0.08, K[2] + 2.5], ry: -0.6 }));
    const rnd = mulberry32(5);
    const kids = [0x5c8fd6, 0xf2766b, 0xf7b955, 0x6e9c78, 0xe58f6e].map(
      (col, i) => {
        const p = TY.person({ col, kid: i !== 4, wave: i === 1 || i === 4 });
        p.position.set(
          K[0] - 3 + i * 1.6 + rnd() * 0.4,
          0.08,
          K[2] + 2.4 + rnd() * 1.4,
        );
        p.rotation.y = 0.4 + rnd() * 0.6;
        scene.add(p);
        return { p, ph: rnd() * 6 };
      },
    );
    const M = window.Mascot.build();
    scene.add(M.root);
    return { floors, bars, saplings, tower2, cones, kids, M };
  }

  function update(st, t) {
    const S = window.Story,
      B = S.B,
      K = S.L.park;
    st.floors.forEach((f, i) => dropIn(f, t, B.tower + i * 0.2, i * 1.1, 6));
    st.bars.forEach((coins, b) =>
      coins.forEach((c, i) => {
        const at = B.bars + 0.05 + b * 0.22 + i * 0.03;
        c.m.visible = t >= at;
        c.m.position.y = c.y + (1 - smooth(seg(t, at, at + 0.2))) * 1.2;
      }),
    );
    st.saplings.forEach((s) => {
      const p = easeOutBack(seg(t, B.trees + s.d, B.trees + s.d + 0.6));
      s.tr.scale.setScalar(Math.max(0.001, lerp(0.25, 1.15, p)));
      s.tr.visible = t > B.ramp;
    });
    st.tower2.forEach((coins, k) =>
      coins.forEach((c, i) => {
        const at = S.T.S5 + 0.3 + (i / coins.length) * 4.6 + k * 0.12;
        const s = seg(t, at, at + 0.3);
        c.m.visible = t >= at;
        c.m.position.y = c.y + (1 - smooth(s)) * 2.5;
      }),
    );
    st.cones.forEach((grp, k) =>
      grp.forEach((c, i) => {
        const at = B.cut[k] + i * 0.05;
        popIn(c, t, S.T.S5 + 0.2 + i * 0.06, 1);
        if (t >= at) {
          const s = seg(t, at, at + 0.35);
          c.scale.setScalar(Math.max(0.001, 1 - s));
          c.position.y = 0.08 + Math.sin(s * Math.PI) * 0.8;
          c.rotation.z = s * 2.5;
        }
      }),
    );
    st.kids.forEach(
      (k) => (k.p.position.y = 0.08 + Math.abs(Math.sin(t * 5 + k.ph)) * 0.12),
    );
    window.Mascot.pose(st.M, {
      x: K[0] + 2.2,
      y: 0.08 + Math.abs(Math.sin(t * 6)) * 0.1,
      z: K[2] + 3.4,
      ry: -0.5,
      happy: t > B.today,
      wave: t > S.T.S6 ? t : 0,
      armsUp: t > B.today ? t : 0,
      visible: t > S.T.S6 - 1 && t < S.T.CARD + 5,
      scale: 0.9,
    });
  }

  window.Plaza = { build, update };
})();
