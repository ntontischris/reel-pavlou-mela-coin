// Shared helpers for the 3D world: easing, seeded random, mesh factory. Pure, no state.
(function () {
  const clamp01 = (x) => Math.min(1, Math.max(0, x));
  const seg = (t, a, b) => clamp01((t - a) / (b - a));
  const smooth = (x) => {
    x = clamp01(x);
    return x * x * (3 - 2 * x);
  };
  const easeOutBack = (x) => {
    const c1 = 1.70158,
      c3 = c1 + 1;
    return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2);
  };
  const easeOutBounce = (x) => {
    const n = 7.5625,
      d = 2.75;
    if (x < 1 / d) return n * x * x;
    if (x < 2 / d) return n * (x -= 1.5 / d) * x + 0.75;
    if (x < 2.5 / d) return n * (x -= 2.25 / d) * x + 0.9375;
    return n * (x -= 2.625 / d) * x + 0.984375;
  };
  const lerp = (a, b, k) => a + (b - a) * k;
  function mulberry32(a) {
    return function () {
      a |= 0;
      a = (a + 0x6d2b79f5) | 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  // ---- Materials: toy plastic gets a clearcoat highlight; wood, rubber, grass and asphalt stay matte. ----
  // mat(c, o) keeps its signature. Unless o.kind or o.roughness says otherwise, the material kind is picked from
  // the colour: dark = rubber/asphalt, low-saturation browns = wood, everything else = vinyl toy plastic.
  // Extra option `kind`: "plastic" | "matte" | "rubber" | "wood" | "grass" | "asphalt" | "metal".
  const ENV_I = 0.2; // scene.environment strength for every material built here
  const KINDS = {
    plastic: { roughness: 0.46, clearcoat: 0.5, clearcoatRoughness: 0.28 },
    matte: { roughness: 0.86 },
    rubber: { roughness: 0.95 },
    wood: { roughness: 0.8 },
    grass: { roughness: 0.92 },
    asphalt: { roughness: 0.9 },
    paving: { roughness: 0.88 },
    metal: { roughness: 0.34, metalness: 0.7 },
  };
  const _hsl = { h: 0, s: 0, l: 0 };
  function autoKind(c, o) {
    if (o.metalness) return "metal";
    if (o.roughness !== undefined) return o.roughness >= 0.7 ? "matte" : "plastic";
    new THREE.Color(c).getHSL(_hsl);
    if (_hsl.l < 0.17) return "rubber";
    const brown = _hsl.h > 0.03 && _hsl.h < 0.1 && _hsl.s > 0.2 && _hsl.s < 0.65 && _hsl.l < 0.5;
    return brown ? "wood" : "plastic";
  }
  const matCache = {};
  const mat = (c, o) => {
    const k = c + JSON.stringify(o || {});
    if (!matCache[k]) {
      const { kind, ...rest } = o || {};
      const base = KINDS[kind || autoKind(c, rest)];
      const Ctor = base.clearcoat ? THREE.MeshPhysicalMaterial : THREE.MeshStandardMaterial;
      matCache[k] = new Ctor({ color: c, envMapIntensity: ENV_I, ...base, ...rest });
      matCache[k].userData.kind = kind || autoKind(c, rest); // Blender picks surface textures by kind
    }
    return matCache[k];
  };
  const plastic = (c, o) => mat(c, { kind: "plastic", ...(o || {}) });
  const matte = (c, o) => mat(c, { kind: "matte", ...(o || {}) });
  const rubber = (c, o) => mat(c, { kind: "rubber", ...(o || {}) });
  const wood = (c, o) => mat(c, { kind: "wood", ...(o || {}) });
  const grass = (c, o) => mat(c, { kind: "grass", ...(o || {}) });
  const asphalt = (c, o) => mat(c, { kind: "asphalt", ...(o || {}) });
  const glow = (c) => new THREE.MeshBasicMaterial({ color: c });
  function mesh(geo, m, p, s) {
    const x = new THREE.Mesh(geo, m);
    x.castShadow = true;
    x.receiveShadow = true;
    if (p) x.position.set(p[0], p[1], p[2]);
    if (s) x.scale.set(s[0], s[1], s[2]);
    return x;
  }
  const sph = (r, w) =>
    new THREE.SphereGeometry(
      r,
      w || 28,
      Math.max(12, Math.round((w || 28) * 0.7)),
    );
  const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
  const cyl = (a, b, h, n) => new THREE.CylinderGeometry(a, b, h, n || 24);
  const cone = (r, h, n) => new THREE.ConeGeometry(r, h, n || 24);

  // A piece that drops in from above with a bounce when its build time comes.
  function dropIn(obj, local, at, baseY, height) {
    const p = seg(local, at, at + 0.55);
    obj.visible = local >= at;
    obj.position.y = baseY + (1 - easeOutBounce(p)) * (height || 7);
    const s = 0.6 + 0.4 * easeOutBack(seg(local, at, at + 0.35));
    obj.scale.setScalar(Math.max(0.001, s));
  }
  function popIn(obj, local, at, full) {
    const p = easeOutBack(seg(local, at, at + 0.45));
    obj.visible = p > 0.001;
    obj.scale.setScalar(Math.max(0.001, p * (full || 1)));
  }
  // glow sprite (radial) for fake bloom
  let glowTex = null;
  function glowSprite(color, size) {
    if (!glowTex) {
      const c = document.createElement("canvas");
      c.width = c.height = 128;
      const g = c.getContext("2d");
      const r = g.createRadialGradient(64, 64, 0, 64, 64, 64);
      r.addColorStop(0, "rgba(255,255,255,1)");
      r.addColorStop(0.35, "rgba(255,255,255,0.35)");
      r.addColorStop(1, "rgba(255,255,255,0)");
      g.fillStyle = r;
      g.fillRect(0, 0, 128, 128);
      glowTex = new THREE.CanvasTexture(c);
    }
    const s = new THREE.Sprite(
      new THREE.SpriteMaterial({
        map: glowTex,
        color,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
    );
    s.scale.setScalar(size);
    return s;
  }

  // Soft rounded box (toy look): rounded-rect footprint extruded upward, base at y=0.
  const rbCache = {};
  function roundBox(w, h, d, r) {
    const k = [w, h, d, r].join(",");
    if (rbCache[k]) return rbCache[k];
    const rr = Math.min(r, w / 2 - 0.01, d / 2 - 0.01);
    const s = new THREE.Shape();
    const x0 = -w / 2 + rr, x1 = w / 2 - rr, z0 = -d / 2 + rr, z1 = d / 2 - rr;
    s.moveTo(x0, -d / 2);
    s.lineTo(x1, -d / 2);
    s.quadraticCurveTo(w / 2, -d / 2, w / 2, z0);
    s.lineTo(w / 2, z1);
    s.quadraticCurveTo(w / 2, d / 2, x1, d / 2);
    s.lineTo(x0, d / 2);
    s.quadraticCurveTo(-w / 2, d / 2, -w / 2, z1);
    s.lineTo(-w / 2, z0);
    s.quadraticCurveTo(-w / 2, -d / 2, x0, -d / 2);
    const bev = Math.min(rr, h / 4, 0.12);
    const g = new THREE.ExtrudeGeometry(s, { depth: h - 2 * bev, bevelEnabled: true, bevelThickness: bev, bevelSize: bev * 0.6, bevelSegments: 3, curveSegments: 6 });
    g.rotateX(-Math.PI / 2);
    g.translate(0, bev, 0);
    rbCache[k] = g;
    return g;
  }

  // Small procedural studio for reflections on toy plastic: peach-cream gradient room with a warm key softbox
  // on the sun side, a cool fill box opposite, a top box and a thin rim strip. Returns a PMREM texture.
  function makeEnv(renderer) {
    const sc = new THREE.Scene();
    const sphere = new THREE.SphereGeometry(60, 32, 16);
    const pos = sphere.attributes.position,
      col = new Float32Array(pos.count * 3);
    const top = new THREE.Color(0xffd9c2),
      mid = new THREE.Color(0xfff1dc),
      low = new THREE.Color(0xb88f7c),
      c = new THREE.Color();
    for (let i = 0; i < pos.count; i++) {
      const y = pos.getY(i) / 60;
      (y > 0 ? c.copy(mid).lerp(top, y) : c.copy(mid).lerp(low, Math.min(1, -y * 1.6))).toArray(col, i * 3);
    }
    sphere.setAttribute("color", new THREE.BufferAttribute(col, 3));
    sc.add(new THREE.Mesh(sphere, new THREE.MeshBasicMaterial({ vertexColors: true, side: THREE.BackSide })));
    const box = (w, h, rgb, p) => {
      const m = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
      m.color.setRGB(rgb[0], rgb[1], rgb[2]);
      const b = new THREE.Mesh(new THREE.PlaneGeometry(w, h), m);
      b.position.set(p[0], p[1], p[2]);
      b.lookAt(0, 0, 0);
      sc.add(b);
    };
    box(26, 16, [7, 5.2, 3.2], [-26, 22, 12]);
    box(30, 18, [1.3, 1.5, 2.1], [30, 16, 26]);
    box(24, 24, [2.8, 2.6, 2.3], [0, 40, 0]);
    box(36, 4, [4.5, 3.4, 2.4], [8, 18, -34]);
    const pm = new THREE.PMREMGenerator(renderer);
    const tex = pm.fromScene(sc, 0.05).texture;
    pm.dispose();
    return tex;
  }
  window.KIT = {
    makeEnv,
    roundBox,
    clamp01,
    seg,
    smooth,
    easeOutBack,
    easeOutBounce,
    lerp,
    mulberry32,
    mat,
    plastic,
    matte,
    rubber,
    wood,
    grass,
    asphalt,
    ENV_I,
    glow,
    mesh,
    sph,
    box,
    cyl,
    cone,
    dropIn,
    popIn,
    glowSprite,
  };
})();
