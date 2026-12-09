// Coin paving: the rolling hero coin works like an asphalt roller. Ahead of it the main street is worn and full of
// potholes; behind it a fresh black stroke with crisp white lines. Each pothole it reaches fills with gold, lifts
// flush, flashes and cools to new asphalt. Pure function of t; driven from world.js.
(function () {
  const {
    seg,
    smooth,
    easeOutBack,
    lerp,
    clamp01,
    mulberry32,
    mesh,
    box,
    asphalt,
    glowSprite,
  } = window.KIT;
  const GOLD = 0xf7b955,
    FRESH = 0x2b2729,
    WHITE = 0xfffaf0,
    FILL = 0xb8820a; // deep saturated gold: the Blender sun and AgX lift it to gold, a lighter one reads peach
  const TOP = 0.05; // fresh surface height, just above the worn road's cracks and patches

  // geometry spanning x = 0..1 so scale.x = length from the anchor
  const unit = (w, h, d) => box(w, h, d).translate(w / 2, 0, 0);

  function stroke(scene, x0) {
    const g = new THREE.Group();
    const bed = mesh(
      unit(1, 0.2, 4.4),
      asphalt(FRESH, { roughness: 0.5, clearcoat: 0.35 }),
      [x0, TOP - 0.1, 0],
    );
    const line = window.KIT.matte(WHITE);
    const edges = [-1.85, 1.85].map((z) =>
      mesh(unit(1, 0.012, 0.1), line, [x0, TOP + 0.006, z]),
    );
    const dashes = [];
    for (let x = x0 + 0.5; x < 66; x += 2)
      dashes.push(mesh(unit(0.9, 0.012, 0.13), line, [x, TOP + 0.006, 0]));
    g.add(bed, ...edges, ...dashes);
    scene.add(g);
    return { x0, bed, edges, dashes, sheen: sheen(scene), seam: seam(scene) };
  }

  // warm gold gloss trailing the coin: still-hot asphalt, fades out behind
  function sheen(scene) {
    const c = document.createElement("canvas");
    c.width = 256;
    c.height = 4;
    const x = c.getContext("2d");
    const gr = x.createLinearGradient(0, 0, 256, 0);
    gr.addColorStop(0, "rgba(255,255,255,0)");
    gr.addColorStop(1, "rgba(255,255,255,0.85)");
    x.fillStyle = gr;
    x.fillRect(0, 0, 256, 4);
    const m = new THREE.MeshBasicMaterial({
      color: GOLD,
      map: new THREE.CanvasTexture(c),
      transparent: true,
      depthWrite: false,
    });
    m.userData.noGrey = true;
    const p = new THREE.Mesh(
      new THREE.PlaneGeometry(1, 4.2).translate(-0.5, 0, 0),
      m,
    );
    p.rotation.x = -Math.PI / 2;
    p.scale.x = 1.8;
    scene.add(p);
    return p;
  }

  // bright gold edge where worn becomes fresh, right under the coin
  function seam(scene) {
    const m = new THREE.MeshBasicMaterial({ color: 0xffd98a });
    m.userData.noGrey = true;
    const s = new THREE.Mesh(box(0.16, 0.02, 4.4), m);
    scene.add(s);
    return s;
  }

  function pothole(scene, hx, hz, seed) {
    const g = new THREE.Group();
    g.position.set(hx, 0, hz);
    const rnd = mulberry32(seed);
    const sx = 1.15 + rnd() * 0.3,
      sz = 0.8 + rnd() * 0.15;
    const rim = mesh(
      new THREE.CylinderGeometry(0.66, 0.7, 0.03, 20),
      asphalt(0x9c948b),
      [0, 0.03, 0],
      [sx, 1, sz],
    );
    const pit = new THREE.Mesh(
      new THREE.CircleGeometry(0.52, 24),
      new THREE.MeshBasicMaterial({ color: 0x120f0f }),
    );
    pit.material.userData.noGrey = true;
    pit.rotation.x = -Math.PI / 2;
    pit.position.y = 0.047;
    pit.scale.set(sx, sz, 1);
    const cracks = window.TOYS.crack({
      p: [-0.3, 0.031, 0.05],
      seed: seed + 3,
    });
    cracks.children[cracks.children.length - 1].visible = false;
    const fillM = new THREE.MeshStandardMaterial({
      color: FILL,
      metalness: 0.3,
      roughness: 0.3,
      emissive: 0x8a6400,
      emissiveIntensity: 0.4,
    });
    fillM.userData.noGrey = true;
    const fill = mesh(
      new THREE.CylinderGeometry(0.56, 0.56, 0.1, 24),
      fillM,
      [0, 0, 0],
      [sx, 1, sz],
    );
    const ringM = new THREE.MeshBasicMaterial({
      color: 0xffd98a,
      transparent: true,
      depthWrite: false,
    });
    ringM.userData.noGrey = true;
    const ring = new THREE.Mesh(new THREE.RingGeometry(0.8, 1, 40), ringM);
    ring.rotation.x = -Math.PI / 2;
    ring.position.y = 0.09;
    const flash = glowSprite(0xffa21f, 1);
    flash.position.y = 0.4;
    g.add(rim, pit, cracks, fill, ring, flash);
    scene.add(g);
    return { g, hx, sx, sz, rim, pit, cracks, fill, ring, flash, t: 0 };
  }

  // first time the coin's centre reaches x
  function timeAt(x) {
    const S = window.Story;
    let a = S.COIN_ROLL.t0,
      b = S.COIN_ROLL.t1;
    for (let i = 0; i < 40; i++) {
      const m = (a + b) / 2;
      if (S.coinX(m) < x) a = m;
      else b = m;
    }
    return b;
  }

  const HOLES = [
    [23.6, 0.5],
    [25.6, -0.45],
    [27.7, 0.6],
    [30.0, -0.35],
    [32.4, 0.55],
    [35.0, -0.5],
    [37.6, 0.45],
    [40.3, -0.4],
    [43.0, 0.55],
    [45.8, -0.45],
    [48.6, 0.5],
    [51.4, -0.4],
    [54.2, 0.5],
    [57.0, -0.45],
    [59.8, 0.5],
    [62.6, -0.4],
  ];

  function build(scene) {
    const S = window.Story;
    const holes = HOLES.map(([x, z], i) => {
      const h = pothole(scene, x, z, 31 + i * 7);
      h.t = timeAt(x - 0.55);
      window.FX.add({
        t: h.t + 0.08,
        p: [x, 0.25, z],
        kind: "spark",
        n: 30,
        speed: 2.6,
        up: 4.2,
        g: 3,
        life: 1.1,
        colors: [0xf7b955, 0xffd98a, 0xfff4e2],
      });
      return h;
    });
    return { road: stroke(scene, S.COIN_ROLL.x0 - 2), holes };
  }

  function poseHole(h, t) {
    const pre = seg(t, h.t - 0.45, h.t);
    const lift = seg(t, h.t, h.t + 0.3);
    const cool = smooth(seg(t, h.t + 0.3, h.t + 0.85));
    h.pit.visible = h.rim.visible = t < h.t + 0.1;
    h.cracks.visible = t < h.t + 0.2;
    // gold wells up from below and overshoots just above flush, then cools to asphalt
    h.fill.visible = lift > 0 && cool < 1;
    // once cooled it settles into the fresh stroke
    h.fill.position.y =
      lerp(-0.04, TOP - 0.038, easeOutBack(lift)) - 0.06 * cool;
    h.fill.scale.y = 1 + 0.6 * Math.sin(Math.PI * lift);
    const c = h.fill.material;
    c.color.setHex(FILL).lerp(new THREE.Color(FRESH), cool);
    c.emissiveIntensity =
      (0.15 + 0.3 * Math.sin(Math.PI * lift)) * (1 - cool);
    c.metalness = lerp(0.3, 0, cool);
    // anticipation glow around the rim, then a ring wave out
    const w = seg(t, h.t, h.t + 0.6);
    h.ring.visible = pre > 0 && w < 1;
    h.ring.scale.set(
      h.sx * lerp(0.75, 2.6, smooth(w)),
      h.sz * lerp(0.75, 2.6, smooth(w)),
      1,
    );
    h.ring.material.opacity = w > 0 ? 1 - w : pre;
    const f = seg(t, h.t, h.t + 0.55);
    h.flash.visible = f > 0 && f < 1;
    h.flash.scale.setScalar(lerp(0.9, 2.2, Math.sqrt(f)));
    h.flash.material.opacity =
      0.55 * Math.sin(Math.PI * Math.min(1, f * 1.6)) * (1 - f);
  }

  function poseRoad(R, t) {
    const S = window.Story,
      C = S.COIN_ROLL;
    const on = t >= C.t0;
    const x = on ? S.coinX(t) : R.x0;
    const len = Math.max(0.001, x - R.x0);
    R.bed.visible = on;
    R.bed.scale.x = len;
    R.edges.forEach((e) => ((e.visible = on), (e.scale.x = len)));
    R.dashes.forEach((d) => {
      const k = clamp01((x - d.position.x) / 0.9);
      d.visible = k > 0;
      d.scale.x = Math.max(0.001, k);
    });
    const rolling = on ? 1 - seg(t, C.t1 - 0.3, C.t1 + 0.4) : 0;
    R.seam.visible = R.sheen.visible = rolling > 0.01;
    R.seam.position.set(x, TOP + 0.01, 0);
    R.sheen.position.set(x, TOP + 0.012, 0);
    R.sheen.material.opacity =
      0.45 * rolling * smooth(seg(t, C.t0, C.t0 + 0.4));
  }

  function update(st, t) {
    poseRoad(st.road, t);
    st.holes.forEach((h) => poseHole(h, t));
  }

  window.Paving = { build, update };
})();
