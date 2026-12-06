// «Μάστορας»: small builder robot with a hard hat. Rigged legs/arms, costumes per world.
// pose() is a pure function of the state object it gets.
(function () {
  const { mat, glow, mesh, sph, box, cyl, cone } = window.KIT;
  const TEAL = 0x35cbd6,
    DARK = 0x10162a,
    AMBER = 0xffb23f;

  function limb(parent, pos, parts) {
    const g = new THREE.Group();
    g.position.set(...pos);
    parts.forEach((p) => g.add(p));
    parent.add(g);
    return g;
  }

  function build() {
    const root = new THREE.Group();
    const body = new THREE.Group();
    root.add(body);
    const teal = mat(TEAL, { metalness: 0.05, roughness: 0.42 });
    const cream = mat(0xfff4e2, { roughness: 0.5 });
    const coral = mat(0xf2766b, { roughness: 0.45 });
    const dark = mat(DARK, { roughness: 0.25 });
    const legs = [-1, 1].map((s) =>
      limb(
        body,
        [s * 0.2, 0.36, 0],
        [
          mesh(cyl(0.09, 0.09, 0.3, 14), dark, [0, -0.16, 0]),
          mesh(box(0.26, 0.12, 0.36), dark, [0, -0.3, 0.04]),
        ],
      ),
    );
    body.add(mesh(box(0.74, 0.56, 0.52), teal, [0, 0.62, 0]));
    body.add(mesh(box(0.78, 0.09, 0.56), coral, [0, 0.4, 0]));
    const rim = mesh(cyl(0.16, 0.16, 0.03, 24), cream, [0, 0.66, 0.265]);
    rim.rotation.x = Math.PI / 2;
    body.add(rim);
    // back: cream panel with vents, battery light, bolts, so he is not a blank box from behind
    body.add(mesh(box(0.5, 0.4, 0.05), cream, [0, 0.66, -0.28]));
    [0.1, 0.02, -0.06].forEach((y) => body.add(mesh(box(0.34, 0.03, 0.02), dark, [0, 0.66 + y, -0.31])));
    body.add(mesh(cyl(0.05, 0.05, 0.03, 14), glow(AMBER), [0, 0.8, -0.31]).rotateX(Math.PI / 2));
    [-1, 1].forEach((s) => [0.5, 0.82].forEach((y) => body.add(mesh(sph(0.03, 8), cream, [s * 0.2, y, -0.31]))));
    const chest = mesh(cyl(0.11, 0.11, 0.04, 24), glow(AMBER), [0, 0.66, 0.285]);
    chest.rotation.x = Math.PI / 2;
    body.add(chest);
    const head = new THREE.Group();
    head.position.y = 1.2;
    body.add(head);
    head.add(mesh(box(0.86, 0.6, 0.64), teal, [0, 0, 0]));
    head.add(mesh(box(0.7, 0.42, 0.02), dark, [0, -0.01, 0.33]));
    const eyes = new THREE.Group();
    eyes.position.set(0, 0.04, 0.345);
    const eyeM = glow(0x9ff6ff);
    [-1, 1].forEach((s) =>
      eyes.add(mesh(box(0.13, 0.15, 0.01), eyeM, [s * 0.16, 0, 0])),
    );
    head.add(eyes);
    const happy = new THREE.Group();
    happy.position.set(0, 0.06, 0.345);
    [-1, 1].forEach((s) =>
      happy.add(
        mesh(new THREE.TorusGeometry(0.065, 0.02, 6, 16, Math.PI), eyeM, [
          s * 0.16,
          -0.03,
          0,
        ]),
      ),
    );
    head.add(happy);
    const mouth = mesh(box(0.2, 0.035, 0.01), eyeM, [0, -0.12, 0.345]);
    head.add(mouth);
    [-1, 1].forEach((s) =>
      head.add(
        mesh(cyl(0.07, 0.07, 0.06, 16), mat(AMBER), [s * 0.45, 0, 0]).rotateZ(
          Math.PI / 2,
        ),
      ),
    );
    const hat = new THREE.Group();
    const hy = mat(0xffc23f, { roughness: 0.4 });
    hat.add(
      mesh(
        new THREE.SphereGeometry(0.4, 28, 12, 0, Math.PI * 2, 0, Math.PI / 2),
        hy,
        [0, 0.29, 0],
      ),
    );
    hat.add(mesh(cyl(0.56, 0.56, 0.04, 32), hy, [0, 0.3, 0.07]));
    hat.add(mesh(box(0.08, 0.1, 0.42), hy, [0, 0.66, 0]));
    head.add(hat);
    head.add(mesh(cyl(0.02, 0.02, 0.2, 8), cream, [0.3, 0.4, -0.1]));
    head.add(mesh(sph(0.05, 10), glow(0xff6a5a), [0.3, 0.52, -0.1]));
    head.add(mesh(box(0.7, 0.05, 0.02), cream, [0, -0.28, 0.33]));
    const arms = [-1, 1].map((s) =>
      limb(
        body,
        [s * 0.44, 0.82, 0],
        [
          mesh(cyl(0.06, 0.06, 0.4, 12), teal, [0, -0.2, 0]),
          mesh(sph(0.1, 16), mat(AMBER), [0, -0.42, 0]),
        ],
      ),
    );
    const costumes = buildCostumes(head, body);
    const mallet = new THREE.Group();
    mallet.position.set(0, -0.45, 0);
    mallet.add(mesh(cyl(0.025, 0.025, 0.4, 8), mat(0x9a6b4f), [0, 0, 0.18]).rotateX(Math.PI / 2));
    mallet.add(mesh(cyl(0.09, 0.09, 0.22, 14), mat(0xf2766b), [0, 0, 0.38]));
    arms[1].add(mallet);
    return { root, body, head, eyes, happy, mouth, hat, arms, legs, costumes, mallet };
  }

  function buildCostumes(head, body) {
    const C = {};
    const g = (parent) => {
      const x = new THREE.Group();
      parent.add(x);
      return x;
    };
    C.space = g(head);
    C.space.add(
      mesh(
        sph(0.66, 32),
        mat(0xbfe8ff, {
          transparent: true,
          opacity: 0.22,
          roughness: 0.05,
          metalness: 0.3,
        }),
        [0, 0.04, 0],
      ),
    );
    const collar = mesh(
      new THREE.TorusGeometry(0.5, 0.06, 10, 40),
      mat(0xe8e8f2),
      [0, -0.38, 0],
    );
    collar.rotation.x = Math.PI / 2;
    C.space.add(collar);
    C.spaceBack = g(body);
    C.spaceBack.add(mesh(box(0.5, 0.5, 0.2), mat(0xe8e8f2), [0, 0.7, -0.36]));
    C.spaceBack.add(mesh(sph(0.07, 12), glow(0xff6a5a), [0, 0.98, -0.42]));
    C.dino = g(body);
    const green = mat(0x86b83a);
    for (let i = 0; i < 6; i++) {
      const sp = mesh(cone(0.09, 0.24, 8), green, [0, 1.55 - i * 0.2, -0.3]);
      sp.rotation.x = -0.5;
      C.dino.add(sp);
    }
    const tail = mesh(cone(0.16, 0.7, 12), green, [0, 0.45, -0.55]);
    tail.rotation.x = -1.95;
    C.dino.add(tail);
    C.sea = g(head);
    C.sea.add(
      mesh(
        box(0.78, 0.3, 0.06),
        mat(0x2ec4d6, { transparent: true, opacity: 0.7, roughness: 0.1 }),
        [0, 0.04, 0.37],
      ),
    );
    C.sea.add(mesh(box(0.84, 0.06, 0.66), mat(0x101820), [0, 0.04, 0]));
    C.sea.add(mesh(cyl(0.035, 0.035, 0.6, 10), mat(AMBER), [0.5, 0.3, 0.1]));
    C.castle = g(head);
    const steel = mat(0xb6bccb, { metalness: 0.7, roughness: 0.28 });
    C.castle.add(
      mesh(
        new THREE.SphereGeometry(0.5, 28, 12, 0, Math.PI * 2, 0, Math.PI / 2),
        steel,
        [0, 0.27, 0],
      ),
    );
    for (let i = 0; i < 6; i++)
      C.castle.add(
        mesh(sph(0.1 - i * 0.008, 12), mat(0xe2574c), [
          0,
          0.8 + i * 0.03,
          -0.1 - i * 0.1,
        ]),
      );
    C.shield = g(body);
    C.shield.add(
      mesh(
        cyl(0.26, 0.26, 0.05, 6),
        mat(0xe2574c, { metalness: 0.3 }),
        [0.6, 0.6, 0.12],
      ).rotateZ(Math.PI / 2),
    );
    C.nature = g(head);
    const leaf = mat(0x5fc26e);
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 2;
      const l = mesh(
        sph(0.11, 12),
        leaf,
        [Math.cos(a) * 0.42, 0.34, Math.sin(a) * 0.36],
        [1.6, 0.45, 0.8],
      );
      l.rotation.y = -a;
      C.nature.add(l);
    }
    C.nature.add(mesh(sph(0.09, 12), mat(0xff7aa8), [0.25, 0.42, 0.3]));
    return C;
  }

  function setCostume(M, c) {
    M.hat.visible = c === "base";
    M.costumes.space.visible = M.costumes.spaceBack.visible = c === "space";
    M.costumes.dino.visible = c === "dino";
    M.costumes.sea.visible = c === "sea";
    M.costumes.castle.visible = M.costumes.shield.visible = c === "castle";
    M.costumes.nature.visible = c === "nature";
  }

  // Limb angles for the current action. Returns [legL, legR, armLx, armRx, armLz, armRz].
  function limbs(s) {
    const w = s.walk;
    if (s.slide) return [-1.4, -1.4, -0.4, -0.4, -0.9, 0.9];
    if (s.swim !== undefined) {
      const k = Math.sin(s.swim * 14) * 0.5;
      return [
        k,
        -k,
        -2.9 + Math.sin(s.swim * 7) * 0.4,
        -2.9 - Math.sin(s.swim * 7) * 0.4,
        -0.3,
        0.3,
      ];
    }
    if (s.climb !== undefined) {
      const k = Math.sin(s.climb * 12);
      return [k * 0.5, -k * 0.5, -2.6 + k * 0.5, -2.6 - k * 0.5, -0.15, 0.15];
    }
    if (s.hang !== undefined) return [0.15, 0.15, -3.0, -3.0, -0.1, 0.1];
    if (s.kick !== undefined) {
      // 0..0.5 wind up (leg back), 0.5..1 strike forward
      const k =
        s.kick < 0.5 ? s.kick * 2 * 0.9 : 0.9 - (s.kick - 0.5) * 2 * 2.2;
      return [0.15, k, 0.5, -0.6, -0.5, 0.5];
    }
    if (s.sit) return [-1.5, -1.5, -1.2, -1.2, -0.12, 0.12];
    if (w !== undefined) {
      const k = Math.sin(w);
      return [k * 0.7, -k * 0.7, -k * 0.6, k * 0.6, -0.12, 0.12];
    }
    return [0, 0, 0, 0, -0.12, 0.12];
  }

  function pose(M, s) {
    M.root.visible = s.visible !== false;
    M.root.position.set(s.x, s.y, s.z);
    M.root.rotation.set(s.rx || 0, s.ry || 0, s.rz || 0, "YXZ");
    const sq = s.sq || 1;
    M.body.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq));
    M.root.scale.setScalar(
      Math.max(0.001, s.scale === undefined ? 1 : s.scale),
    );
    M.eyes.visible = !s.happy;
    M.happy.visible = !!s.happy;
    M.eyes.scale.y = s.blink ? 0.12 : 1;
    M.mouth.scale.set(1, 1 + (s.talk || 0) * 4, 1);
    M.head.rotation.x = s.lookUp ? -0.35 * s.lookUp : 0;
    M.head.rotation.y = s.headY || 0;
    M.body.rotation.x = s.slide ? -0.35 : 0;
    setCostume(M, s.costume || "base");
    const [lL, lR, aLx, aRx, aLz, aRz] = limbs(s);
    const tk = s.tuck || 0;
    M.legs[0].rotation.x = lL - tk * 0.9;
    M.legs[1].rotation.x = lR - tk * 0.9;
    M.arms[0].rotation.set(aLx, 0, aLz);
    M.arms[1].rotation.set(aRx, 0, aRz);
    if (tk) {
      M.arms[0].rotation.set(0, 0, -0.5 - tk * 1.2);
      M.arms[1].rotation.set(0, 0, 0.5 + tk * 1.2);
    }
    if (s.wave)
      M.arms[1].rotation.set(0, 0, 2.4 + Math.sin(s.wave * 18) * 0.35);
    M.mallet.visible = s.hammer !== undefined;
    if (s.hammer !== undefined) {
      M.arms[1].rotation.set(-1.2 - Math.max(0, Math.sin(s.hammer * 16)) * 1.1, 0, 0.1);
      M.head.rotation.x = 0.25;
    }
    if (s.armsUp) {
      M.arms[0].rotation.set(
        0,
        0,
        -2.6 + Math.sin((s.armsUp || 0) * 16) * 0.15,
      );
      M.arms[1].rotation.set(0, 0, 2.6 - Math.sin((s.armsUp || 0) * 16) * 0.15);
    }
  }

  window.Mascot = { build, pose };
})();
