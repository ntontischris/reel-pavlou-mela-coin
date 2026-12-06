// Deterministic effects: particle bursts (confetti + glowing sparks), rocket smoke, the magic portal.
// Every burst is registered up front with an absolute time; update(t) poses particles as a pure function of t.
(function () {
  const { mulberry32, seg, glowSprite, easeOutBack, clamp01 } = window.KIT;
  const POOL_C = 1800,
    POOL_S = 2400,
    PER = 40;
  const bursts = [];
  const add = (b) =>
    bursts.push({
      n: PER,
      speed: 4,
      up: 3,
      life: 1.4,
      g: 9,
      colors: [0xf2766b, 0xf7b955, 0x9dbf9e, 0xffc9a3, 0xfff4e2, 0xe58f6e],
      kind: "confetti",
      spread: 1,
      ...b,
    });

  let confetti, sparks, sparkGeo, sparkPos, sparkCol, smoke, portal;
  const dummy = new THREE.Object3D();
  const col = new THREE.Color();

  function init(scene) {
    confetti = new THREE.InstancedMesh(
      new THREE.BoxGeometry(0.12, 0.02, 0.07),
      new THREE.MeshStandardMaterial({ roughness: 0.5 }),
      POOL_C,
    );
    confetti.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
    for (let i = 0; i < POOL_C; i++) confetti.setColorAt(i, col.set(0xffffff));
    scene.add(confetti);
    sparkGeo = new THREE.BufferGeometry();
    sparkPos = new Float32Array(POOL_S * 3);
    sparkCol = new Float32Array(POOL_S * 3);
    sparkGeo.setAttribute("position", new THREE.BufferAttribute(sparkPos, 3));
    sparkGeo.setAttribute("color", new THREE.BufferAttribute(sparkCol, 3));
    const tex = glowSprite(0xffffff, 1).material.map;
    sparks = new THREE.Points(
      sparkGeo,
      new THREE.PointsMaterial({
        size: 0.42,
        map: tex,
        vertexColors: true,
        transparent: true,
        blending: THREE.AdditiveBlending,
        depthWrite: false,
      }),
    );
    sparks.frustumCulled = false;
    scene.add(sparks);
    smoke = [];
    for (let i = 0; i < 40; i++) {
      const s = glowSprite(0xf4ece4, 1);
      s.material.blending = THREE.NormalBlending;
      s.visible = false;
      smoke.push(s);
      scene.add(s);
    }
    portal = buildPortal();
    scene.add(portal.group);
  }

  function buildPortal() {
    const group = new THREE.Group();
    const ringM = new THREE.MeshBasicMaterial({ color: 0xffffff });
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(1.4, 0.13, 16, 64),
      ringM,
    );
    const inner = new THREE.Mesh(
      new THREE.CircleGeometry(1.35, 48),
      new THREE.MeshBasicMaterial({
        color: 0xffffff,
        transparent: true,
        opacity: 0.85,
      }),
    );
    const halo = glowSprite(0xffffff, 6);
    const swirl = new THREE.Group();
    for (let i = 0; i < 3; i++) {
      const arc = new THREE.Mesh(
        new THREE.TorusGeometry(0.9 - i * 0.25, 0.05, 8, 40, Math.PI * 1.2),
        new THREE.MeshBasicMaterial({
          color: 0xffffff,
          transparent: true,
          opacity: 0.8,
        }),
      );
      arc.position.z = 0.02 + i * 0.01;
      swirl.add(arc);
    }
    group.add(halo, inner, ring, swirl);
    group.visible = false;
    return { group, ring, inner, halo, swirl };
  }

  // state: { p:[x,y,z], s: 0..1 open amount, color, t }
  function setPortal(state, camera) {
    if (!state || state.s <= 0.001) {
      portal.group.visible = false;
      return;
    }
    portal.group.visible = true;
    portal.group.position.set(...state.p);
    portal.group.lookAt(camera.position);
    portal.group.scale.setScalar(
      easeOutBack(clamp01(state.s)) * (state.size || 1),
    );
    portal.ring.material.color.set(state.color);
    portal.inner.material.color.set(state.color).offsetHSL(0, 0, 0.18);
    portal.halo.material.color.set(state.color);
    portal.swirl.rotation.z = -state.t * 5;
  }

  function update(t) {
    let ci = 0,
      si = 0;
    for (let i = 0; i < sparkPos.length; i++) sparkPos[i] = 0;
    for (let i = 0; i < POOL_S; i++) sparkPos[i * 3 + 1] = -999;
    for (const b of bursts) {
      const dt = t - b.t;
      if (dt < 0 || dt > b.life) continue;
      const rnd = mulberry32(
        Math.round(b.t * 1000) + b.p[0] * 31 + b.p[2] * 17,
      );
      const fade = 1 - dt / b.life;
      for (let k = 0; k < b.n; k++) {
        const a = rnd() * Math.PI * 2,
          e = rnd();
        const sp = b.speed * (0.4 + rnd() * 0.8);
        const vx = Math.cos(a) * sp * b.spread,
          vz = Math.sin(a) * sp * b.spread,
          vy = b.up * (0.5 + e);
        const drag = b.kind === "spark" ? 1 - Math.min(0.6, dt * 0.5) : 1;
        const x = b.p[0] + vx * dt * drag,
          y = b.p[1] + vy * dt - 0.5 * b.g * dt * dt,
          z = b.p[2] + vz * dt * drag;
        const c = b.colors[Math.floor(rnd() * b.colors.length)];
        const spin = rnd() * 10;
        if (b.kind === "confetti" && ci < POOL_C) {
          dummy.position.set(x, Math.max(0.2, y), z);
          dummy.rotation.set(spin * dt, spin * dt * 1.3, spin * 0.3);
          dummy.scale.setScalar(Math.max(0.001, Math.min(1, fade * 2)));
          dummy.updateMatrix();
          confetti.setMatrixAt(ci, dummy.matrix);
          confetti.setColorAt(ci, col.set(c));
          ci++;
        } else if (b.kind === "spark" && si < POOL_S) {
          sparkPos[si * 3] = x;
          sparkPos[si * 3 + 1] = y;
          sparkPos[si * 3 + 2] = z;
          col.set(c).multiplyScalar(Math.min(1, fade * 1.6));
          sparkCol[si * 3] = col.r;
          sparkCol[si * 3 + 1] = col.g;
          sparkCol[si * 3 + 2] = col.b;
          si++;
        }
      }
    }
    dummy.scale.setScalar(0.0001);
    dummy.updateMatrix();
    for (let i = ci; i < POOL_C; i++) confetti.setMatrixAt(i, dummy.matrix);
    confetti.instanceMatrix.needsUpdate = true;
    if (confetti.instanceColor) confetti.instanceColor.needsUpdate = true;
    sparkGeo.attributes.position.needsUpdate = true;
    sparkGeo.attributes.color.needsUpdate = true;
  }

  // Smoke puffs emitted along a path: emitter(e) -> [x,y,z] for emission time e (absolute).
  // Small, pale exhaust puffs that rise and thin out; they stay readable as exhaust, never a fog bank.
  function updateSmoke(t, from, to, emitter) {
    const rate = 0.07;
    const life = 1.5;
    const k0 = Math.max(0, Math.floor((t - life - from) / rate));
    smoke.forEach((s, i) => {
      const e = from + (k0 + i) * rate;
      const age = t - e;
      if (e > to || age < 0 || age > life) return (s.visible = false);
      const p = emitter(e);
      const r = mulberry32((k0 + i) * 7 + 3);
      s.visible = true;
      s.position.set(
        p[0] + (r() - 0.5) * (0.1 + age * 0.35),
        p[1] + age * 0.55 + r() * 0.05,
        p[2] + (r() - 0.5) * (0.1 + age * 0.35),
      );
      s.scale.setScalar(0.22 + age * 0.62);
      s.material.opacity = 0.26 * Math.min(1, age * 8) * (1 - age / life);
    });
  }
  const hideSmoke = () => smoke.forEach((s) => (s.visible = false));

  window.FX = { init, add, update, setPortal, updateSmoke, hideSmoke };
})();
