// Director: builds the toy municipality, then World.render(t) poses everything from t — camera, moods
// (void spotlight / overcast grey act / golden hour), the colour wave, FX — through the post pipeline.
(function () {
  const T = window.REEL_T;
  const S = window.Story,
    B = S.B;
  const { seg, smooth, lerp, clamp01 } = window.KIT;

  const renderer = new THREE.WebGLRenderer({
    canvas: document.getElementById("three"),
    antialias: false,
    alpha: false,
    preserveDrawingBuffer: true,
  });
  renderer.setPixelRatio(1);
  renderer.setSize(1080, 1920, false);
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, 1080 / 1920, 0.1, 500);
  camera.setViewOffset(1080, 1920, 0, 110, 1080, 1920);
  const SUN_VIS = new THREE.Vector3(-0.75, 0.1, -0.65).normalize();
  const sky = window.Sky.build(scene, SUN_VIS);
  scene.fog = new THREE.Fog(sky.horizon.getHex(), 140, 420);
  const hemi = new THREE.HemisphereLight(0xfff0dc, 0x8a6a58, 0.6);
  const fill = new THREE.DirectionalLight(0xdcd2ff, 0.38);
  const FILL_DIR = new THREE.Vector3(0.7, 0.45, 0.55).normalize();
  const RIM_DIR = new THREE.Vector3(0.25, 0.75, -1).normalize(); // blue hour: fill becomes a back rim
  const FILL_AT = new THREE.Vector3();
  scene.environment = window.KIT.makeEnv(renderer);
  const FXS = { mb: 1, shutter: 1 / 60, fps: 24, ...(window.REEL_FX || {}) };
  const sun = new THREE.DirectionalLight(0xffc27a, 3.1);
  sun.castShadow = true;
  sun.shadow.mapSize.set(4096, 4096);
  sun.shadow.bias = -0.0006;
  sun.shadow.radius = 3;
  const spot = new THREE.SpotLight(0xfff1dc, 0, 0, 0.32, 0.65, 0);
  spot.castShadow = true;
  spot.shadow.mapSize.set(1024, 1024);
  scene.add(hemi, fill, fill.target, sun, sun.target, spot, spot.target);
  const KEY_DIR = new THREE.Vector3(-0.7, 0.55, 0.25).normalize();
  const post = window.Post.create(renderer, 1080, 1920);

  const hoods = window.Hoods.build(scene);
  const street = window.Street.build(scene);
  const plaza = window.Plaza.build(scene);
  const roller = window.Roller.build(scene);
  const envMats = new Set();
  scene.traverse((o) => {
    if (!o.isMesh) return;
    const mats = [].concat(o.material);
    if (mats.some((m) => m.transparent)) {
      o.castShadow = false;
      return;
    }
    if (!mats[0].isMeshBasicMaterial && !mats[0].isShaderMaterial)
      o.castShadow = o.receiveShadow = true;
    mats.forEach((m) => {
      if (!m.isMeshStandardMaterial) return;
      if (m.envMapIntensity === 1) m.envMapIntensity = window.KIT.ENV_I;
      m.userData.envBase = m.envMapIntensity;
      envMats.add(m);
    });
  });
  window.Tint.apply(scene);

  const FX = window.FX;
  FX.init(scene);
  const GREYS = [0x8d8f93, 0xb4b6ba, 0x6f7175];
  const GOLDS = [0xf7b955, 0xffd98a, 0xf2b53c, 0xfff4e2];
  const burst = (t, p, kind, n, o) =>
    FX.add({
      t,
      p,
      kind,
      n,
      speed: 3,
      up: 4,
      g: kind === "spark" ? 3 : 9,
      life: 1.6,
      ...(o || {}),
    });
  const L = S.L;
  burst(B.slam, [0, 0.3, L.letters[2] + 0.6], "spark", 40, {
    colors: GREYS,
    up: 2.5,
  });
  burst(B.crack, [0, 1.0, L.letters[2] + 0.6], "spark", 26, { colors: GREYS });
  burst(B.flip, L.hang, "spark", 90, { colors: GOLDS, speed: 5 });
  burst(B.flip + 0.05, L.hang, "confetti", 140, { up: 6 });
  burst(B.land, [L.hang[0], 0.2, 0], "spark", 28, { colors: GOLDS });
  burst(B.play, [L.hoods.S[0], 4, L.hoods.S[2]], "confetti", 90, { up: 7 });
  burst(B.courts, [L.hoods.E[0], 4, L.hoods.E[2]], "confetti", 90, { up: 7 });
  B.cut.forEach((c, k) =>
    burst(c, [L.plaza[0] + 1, 0.6, L.plaza[2] + 4], "spark", 22, {
      colors: GOLDS,
    }),
  );
  burst(B.today, [L.park[0], 1.5, L.park[2] + 2], "confetti", 90, { up: 5 });
  burst(B.goldWord + 0.3, [L.gold[0], 15, L.gold[2]], "confetti", 220, {
    up: 9,
    speed: 5,
  });
  burst(B.why, [L.gold[0], 14, L.gold[2]], "spark", 140, {
    colors: GOLDS,
    speed: 6,
  });
  burst(T.CARD + 0.3, [64, 10, -6], "confetti", 160, { up: 8 });
  ["S", "P", "E"].forEach((h, i) =>
    burst(
      B.goldWord + 0.5 + i * 0.25,
      [L.hoods[h][0], 3, L.hoods[h][2]],
      "confetti",
      120,
      { up: 8, speed: 5 },
    ),
  );

  // Shadow frustum snapped to whole texels so edges stay put while the camera moves.
  const LR = new THREE.Vector3(),
    LU = new THREE.Vector3(),
    FOC = new THREE.Vector3();
  function setLights(focus, radius, v) {
    const r = Math.pow(2, Math.round(Math.log2(radius) * 2) / 2);
    const texel = (2 * r) / sun.shadow.mapSize.x;
    LR.crossVectors(new THREE.Vector3(0, 1, 0), KEY_DIR).normalize();
    LU.crossVectors(KEY_DIR, LR).normalize();
    FOC.set(...focus);
    const a = FOC.dot(LR),
      b = FOC.dot(LU);
    FOC.addScaledVector(LR, Math.round(a / texel) * texel - a).addScaledVector(
      LU,
      Math.round(b / texel) * texel - b,
    );
    sun.position.copy(FOC).addScaledVector(KEY_DIR, 60);
    sun.target.position.copy(FOC);
    Object.assign(sun.shadow.camera, {
      left: -r,
      right: r,
      top: r,
      bottom: -r,
      near: 1,
      far: 140,
    });
    sun.shadow.normalBias = 0.03 + 0.012 * r;
    sun.shadow.camera.updateProjectionMatrix();
    FILL_AT.copy(FILL_DIR).lerp(RIM_DIR, v).normalize().multiplyScalar(30);
    fill.position.set(
      focus[0] + FILL_AT.x,
      focus[1] + FILL_AT.y,
      focus[2] + FILL_AT.z,
    );
    fill.target.position.set(...focus);
  }

  const C = (h) => new THREE.Color(h);
  const SKY_WARM = {
    uTop: sky.u.uTop.value.clone(),
    uHorizon: sky.u.uHorizon.value.clone(),
    uLow: sky.u.uLow.value.clone(),
  };
  const SKY_GREY = {
    uTop: C(0x8e98a4),
    uHorizon: C(0xc6cbd1),
    uLow: C(0xaeb3b8),
  };
  // blue hour (the "void" acts): deep blue zenith, lighter lavender horizon, moonlit cool key
  const NIGHT = {
    uTop: C(0x081338),
    uHorizon: C(0x6476b4),
    uLow: C(0x1c2850),
  };
  const MOON = C(0xa9bcff),
    HEMI_NIGHT = C(0x8399d8);
  const KIT = window.KIT;
  const WINDOWS = KIT.mat(0xfff1c8, { emissive: 0x7a5530, emissiveIntensity: 0.3 });
  const BULBS = KIT.mat(0xfff1c8, { emissive: 0xffc27a, emissiveIntensity: 0.6 });
  const WIN_DAY = C(0x7a5530),
    WIN_NIGHT = C(0xff9a3c);
  const SUN_WARM = C(0xffc27a),
    SUN_COLD = C(0xc4cedb),
    HEMI_WARM = C(0xfff0dc),
    HEMI_COLD = C(0xb9c6d6),
    FOG = new THREE.Color();

  // v: void (0..1), w: warm golden hour (0 = overcast)
  function setMood(v, w) {
    for (const k of ["uTop", "uHorizon", "uLow"])
      sky.u[k].value.copy(SKY_GREY[k]).lerp(SKY_WARM[k], w).lerp(NIGHT[k], v);
    FOG.copy(sky.u.uHorizon.value).lerp(NIGHT.uLow, 0.45 * v);
    scene.fog.color.copy(FOG);
    scene.fog.near = lerp(140, 26, v);
    scene.fog.far = lerp(lerp(260, 420, w), 120, v);
    sun.intensity = lerp(lerp(1.25, 3.1, w), 0.5, v);
    sun.color.copy(SUN_COLD).lerp(SUN_WARM, w).lerp(MOON, v);
    hemi.color.copy(HEMI_COLD).lerp(HEMI_WARM, w).lerp(HEMI_NIGHT, v);
    hemi.intensity = lerp(lerp(0.85, 0.6, w), 0.4, v);
    fill.intensity = lerp(0.38, 4, v);
    fill.color.setHex(0xdcd2ff).lerp(C(0xe8f0ff), v);
    envMats.forEach(
      (m) => (m.envMapIntensity = m.userData.envBase * (1 - 0.5 * v)),
    );
    spot.intensity = 7.5 * v;
    WINDOWS.emissive.copy(WIN_DAY).lerp(WIN_NIGHT, v);
    WINDOWS.emissiveIntensity = lerp(0.3, 1.6, v);
    BULBS.emissiveIntensity = lerp(0.6, 3, v);
  }

  function setSpot(t) {
    const tgt = t < 6 ? [0, 0.8, L.letters[2]] : L.hang;
    const front = t < 6 ? 9 : 5; // the letters' faces need a frontal key to read
    spot.position.set(tgt[0] + 1.5, tgt[1] + (t < 6 ? 9 : 11), tgt[2] + front);
    spot.target.position.set(...tgt);
    spot.intensity *= t < 6 ? 1.6 : 1.3; // the ΔΑΝΕΙΟ title must read on a phone
  }

  function setTint(t, night) {
    const flip = t >= B.flip;
    const wr = flip
      ? lerp(0, 58, 1 - Math.pow(1 - seg(t, B.flip, B.flip + 2.6), 2.2))
      : 0;
    window.Tint.set({
      all: smooth(seg(t, B.finale + 0.3, B.goldWord + 0.3)),
      wave: [L.hang[0], L.hang[1], L.hang[2], wr],
      ring: flip ? 1.3 * (1 - seg(t, B.flip + 0.6, B.flip + 2.8)) : 0,
      rev: window.Hoods.reveals(t),
      night,
    });
  }

  function setup(t) {
    const c = window.Cam.at(t);
    camera.position.set(...c.p);
    camera.fov = c.fov;
    camera.updateProjectionMatrix();
    camera.lookAt(...c.q);
    const v = S.voidW(t),
      w = S.warm(t);
    setLights(c.q, Math.min(110, Math.max(6, c.focus * 0.5)), v);
    setMood(v, w);
    // keep the high drone shot clear of fog
    const hi = Math.max(0, c.p[1] - 40) * 1.6;
    scene.fog.near += hi;
    scene.fog.far += hi;
    setSpot(t);
    setTint(t, v);
    window.Street.update(street, t);
    window.Plaza.update(plaza, t);
    window.Hoods.update(hoods, t);
    roller.update(t);
    FX.update(t);
    const dusk = 0.18 * smooth(seg(t, T.S7, T.END));
    return { c, v, w, sun: sky.update(camera, dusk) };
  }

  window.World = {
    // for tools/export: pose the scene at t without drawing
    scene,
    camera,
    lights: { sun, hemi, fill, spot },
    pose: (t) => setup(t),
    render(t) {
      const ts = [].concat(t);
      const multi = ts.length > 1;
      let f;
      ts.forEach((tt, k) => {
        f = setup(tt);
        if (multi) post.renderSub(scene, camera, 1 / ts.length, k === 0);
      });
      const tc = ts[ts.length - 1];
      post.render(
        scene,
        camera,
        {
          focus: f.c.focus,
          aperture: f.c.aperture,
          tilt: f.c.tilt,
          sun: { ...f.sun, vis: f.sun.vis * f.w * (1 - f.v) },
          flash: window.Cam.flash(tc),
          exposure: lerp(0.92, 1.0, f.w) * S.lit(tc),
          sat: lerp(lerp(0.62, 1.22, f.w), 1.1, f.v),
          contrast: lerp(0.62, 0.5, f.w),
          vignette: 0.8 + 0.3 * f.v,
          t: tc,
          fps: Math.min(24, FXS.fps),
        },
        multi,
      );
    },
  };
})();
