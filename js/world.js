// Main street world: the cracked ΔΑΝΕΙΟ, the grey street with its pothole and raining coins, the hero coin
// (hang → flip → drop → roll), the fresh road it leaves behind, and the giant gold ΔΑΝΕΙΟ of the finale.
(function () {
  const { seg, smooth, mulberry32, easeOutBounce, easeOutBack, lerp, clamp01 } =
    window.KIT;
  const TY = window.TOYS;
  const X0 = -14,
    X1 = 58,
    SEG = 4;

  function letters(scene, L) {
    const metal = new THREE.MeshStandardMaterial({
      color: 0xf0e4cc,
      metalness: 0.3,
      roughness: 0.36,
      emissive: 0x6b5434,
      emissiveIntensity: 2,
    });
    metal.userData.noGrey = true; // keeps the warm spot / cool rim colours: legible in the blue-hour opening
    const W = window.Glyphs.word("ΔΑΝΕΙΟ", {
      cap: 1.5,
      depth: 0.55,
      mat: metal,
      gap: 1.0,
    });
    W.g.position.set(...L.letters);
    scene.add(W.g);
    // crack: a jagged dark seam across the front faces, revealed left to right
    const rnd = mulberry32(4);
    const crack = new THREE.Group();
    let x = -W.width / 2 - 0.1,
      y = 0.85;
    const dark = new THREE.MeshBasicMaterial({ color: 0x141214 });
    dark.userData.noGrey = true;
    while (x < W.width / 2 + 0.1) {
      const nx = x + 0.18 + rnd() * 0.25,
        ny = clamp01((y + (rnd() - 0.5) * 0.5) / 1.5) * 1.1 + 0.2;
      const len = Math.hypot(nx - x, ny - y);
      const m = new THREE.Mesh(new THREE.BoxGeometry(len, 0.045, 0.05), dark);
      m.position.set((x + nx) / 2, (y + ny) / 2, 0.42);
      m.rotation.z = Math.atan2(ny - y, nx - x);
      crack.add(m);
      x = nx;
      y = ny;
    }
    W.g.add(crack);
    return { ...W, crack };
  }

  function street(scene) {
    const roads = [];
    for (let x = X0 + SEG / 2; x < X1; x += SEG) {
      const r = window.Hoods.roadPair(SEG, [x, 0, 0]);
      scene.add(r.g);
      roads.push(r);
    }
    const rnd = mulberry32(7);
    let i = 0;
    for (let x = X0 + 1; x <= X1 - 1; x += 3.3, i++) {
      if (!(x > 31 && x < 54))
        scene.add(TY.house({ p: [x, 0, -7.4], h: 2.2 + rnd() * 2, i }));
      if (x < -8)
        scene.add(
          TY.house({
            p: [x, 0, 7.4],
            h: 2.2 + rnd() * 2,
            i: i + 3,
            ry: Math.PI,
          }),
        );
    }
    for (let x = X0 + 2; x <= X1 - 2; x += 4.6) {
      if (x > 42 || Math.abs(x) < 7) continue;
      scene.add(
        TY.tree({ p: [x + rnd() * 0.6, 0.08, -4.9], s: 0.9 + rnd() * 0.2 }),
      );
    }
    for (let x = X0 + 3; x <= X1 - 2; x += 6.5)
      if (Math.abs(x) > 8 && Math.abs(x - 22) > 4) scene.add(TY.lamp({ p: [x, 0.08, 4.5] }));
    return roads;
  }

  function rain(scene, L) {
    const rnd = mulberry32(19);
    return Array.from({ length: 12 }, (_, i) => {
      const a = rnd() * Math.PI * 2,
        r = 0.9 + rnd() * 1.6;
      const c = TY.coin({ r: 0.38, gold: false, flat: true });
      scene.add(c);
      return {
        c,
        t0: 4.9 + i * 0.62,
        a,
        r,
        spin: 2 + rnd() * 2,
        ry: rnd() * 6,
      };
    });
  }

  function heroCoin(scene) {
    const g = TY.coin({ r: window.Story.R_COIN, gold: false, glow: true });
    const m = g.children[0];
    const [side, face] = m.material;
    face.userData.noGrey = side.userData.noGrey = true;
    const string = new THREE.Mesh(
      new THREE.CylinderGeometry(0.012, 0.012, 12, 6),
      new THREE.MeshBasicMaterial({ color: 0x222222 }),
    );
    string.position.y = 6.6;
    g.add(string);
    scene.add(g);
    return { g, side, face, glow: g.children[1], string };
  }

  function build(scene) {
    const S = window.Story,
      L = S.L;
    const ground = new THREE.Mesh(
      new THREE.BoxGeometry(700, 0.2, 700),
      window.KIT.grass(0x7fa77f),
    );
    ground.position.y = -0.13;
    ground.receiveShadow = true;
    scene.add(ground);
    const hole = new THREE.Mesh(
      new THREE.CircleGeometry(1.5, 40),
      new THREE.MeshBasicMaterial({ color: 0x0b0a0a }),
    );
    hole.rotation.x = -Math.PI / 2;
    hole.position.set(L.hole[0], 0.035, L.hole[2]);
    hole.material.userData.noGrey = true;
    scene.add(
      hole,
      TY.crack({ p: [L.hole[0] - 2.2, 0.03, L.hole[2] - 0.4], seed: 8 }),
    );
    const goldMat = new THREE.MeshStandardMaterial({
      color: 0xf4b83e,
      metalness: 0.9,
      roughness: 0.24,
      emissive: 0x6b3d00,
      emissiveIntensity: 0.5,
    });
    goldMat.userData.noGrey = true;
    const gold = window.Glyphs.word("ΔΑΝΕΙΟ", {
      cap: 5.4,
      depth: 1.6,
      mat: goldMat,
      gap: 1.0,
    });
    gold.g.position.set(...L.gold);
    scene.add(gold.g);
    return {
      words: letters(scene, L),
      roads: street(scene),
      rain: rain(scene, L),
      coin: heroCoin(scene),
      gold,
      hole,
      paving: window.Paving.build(scene),
    };
  }

  const GREY = new THREE.Color(0xa3a7ad),
    GOLD = new THREE.Color(0xf2b53c);

  function poseLetters(W, t, B) {
    W.letters.forEach((l, i) => {
      const at = B.slam - 0.3 + i * 0.035;
      const s = seg(t, at, at + 0.3);
      l.m.visible = t >= at - 0.01;
      l.m.position.y = (1 - easeOutBounce(s)) * 9;
      const sag = smooth(seg(t, B.crack, B.crack + 0.25));
      l.m.rotation.z =
        sag * (i % 2 ? 0.05 : -0.04) * (i === 0 || i === 5 ? 1.6 : 1);
      l.m.position.y -= sag * 0.04 * (i % 3);
    });
    const c = seg(t, B.crack - 0.02, B.crack + 0.22);
    W.crack.visible = c > 0;
    W.crack.children.forEach((m, i, a) => (m.visible = i / a.length <= c));
  }

  function poseCoin(C, t) {
    const s = window.Story.coin(t);
    C.g.visible = !!s;
    if (!s) return;
    C.g.position.set(...s.p);
    C.g.rotation.set(s.rx, s.ry, s.rz);
    const col = GREY.clone().lerp(GOLD, s.gold);
    C.side.color.copy(col);
    C.face.color.copy(col);
    C.side.roughness = C.face.roughness = lerp(0.45, 0.26, s.gold);
    C.side.emissive.setHex(0x5a3000).multiplyScalar(s.gold * 0.6);
    C.glow.material.opacity = s.glow;
    C.glow.visible = s.glow > 0.01;
    C.string.visible = t < window.Story.B.drop;
  }

  function poseRain(R, t, B, hole) {
    R.forEach((r) => {
      const fall = seg(t, r.t0, r.t0 + 0.55);
      const swirl = smooth(seg(t, B.count + r.a * 0.05, B.sil - 0.15));
      const a = r.a + swirl * swirl * 9;
      const rad = r.r * (1 - swirl);
      r.c.visible = t >= r.t0 && swirl < 0.98;
      r.c.position.set(
        hole[0] + Math.cos(a) * rad,
        0.06 + (1 - easeOutBounce(fall)) * 7 - swirl * 0.5,
        hole[2] + Math.sin(a) * rad,
      );
      r.c.rotation.set((1 - fall) * r.spin * 3, r.ry + swirl * 6, swirl * 0.6);
    });
  }

  function update(st, t) {
    const S = window.Story,
      B = S.B;
    poseLetters(st.words, t, B);
    poseCoin(st.coin, t);
    poseRain(st.rain, t, B, S.L.hole);
    // the coin paves as it lands: the old pothole is gone from the fresh street behind it
    st.hole.visible = t < B.land;
    window.Paving.update(st.paving, t);
    const cx = t >= B.land ? S.coinX(t) : -1e9;
    const rx = window.Roller ? S.rollerX(t) : -1e9;
    st.roads.forEach((r) =>
      // a main-street block turns fresh only once wholly behind the coin; Paving draws the edge under it
      r.set(r.x + SEG / 2 < cx || (t >= S.ROLL.t0 && r.x < rx - 1.5)),
    );
    const gs = easeOutBack(seg(t, B.goldWord - 0.25, B.goldWord + 0.45));
    st.gold.g.visible = gs > 0.001;
    st.gold.g.position.y = lerp(-3, 11, Math.min(1, gs));
    // lean back to face the drone overhead
    st.gold.g.rotation.x = -0.95 * Math.min(1, gs);
    st.gold.letters.forEach(
      (l, i) =>
        (l.m.rotation.y =
          (1 -
            smooth(
              seg(t, B.goldWord - 0.2 + i * 0.05, B.goldWord + 0.6 + i * 0.05),
            )) *
          1.4),
    );
  }

  window.Street = { build, update };
})();
