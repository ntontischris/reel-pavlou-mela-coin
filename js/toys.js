// Shared toy props in the lakkouba look (vinyl plastic, rounded boxes, red roofs). Every factory returns a
// THREE.Group (or Mesh) positioned at o.p = [x,y,z] with optional o.ry (yaw) and o.s (uniform scale).
(function () {
  const {
    mat,
    mesh,
    box,
    cyl,
    sph,
    cone,
    roundBox,
    mulberry32,
    asphalt,
    grass,
    matte,
    glow,
    glowSprite,
  } = window.KIT;
  const HOUSE_COLS = [
    0xf2766b, 0xfff4e2, 0xf7b955, 0x6e9c78, 0xf4a988, 0xfde3c4,
  ];
  const GREY = {
    house: 0xb7b4b0,
    roof: 0x8d8a88,
    tree: 0x8f9a92,
    road: 0x6c6a6a,
  };

  function place(g, o) {
    o = o || {};
    if (o.p) g.position.set(o.p[0], o.p[1], o.p[2]);
    if (o.ry) g.rotation.y = o.ry;
    if (o.s) g.scale.setScalar(o.s);
    return g;
  }
  // Blender export: the first mesh carries the prop's parameters (userData.proto) and is swapped for a detailed
  // model there; the other meshes are skipped. Harmless in the web render.
  function tag(g, proto) {
    g.children.forEach((m, i) => {
      if (i === 0)
        m.userData.proto = { ...proto, local: m.matrix.elements.slice() };
      else m.userData.skip = true;
    });
    return g;
  }
  const group = (...kids) => {
    const g = new THREE.Group();
    kids.forEach((k) => g.add(k));
    return g;
  };

  // ---- ground & roads ----
  const ground = (w, d, o) =>
    place(
      group(
        mesh(box(w, 0.2, d), grass((o && o.color) || 0x7fa77f), [0, -0.1, 0]),
      ),
      o,
    );
  const pad = (w, d, color, o) =>
    place(
      group(
        mesh(
          roundBox(w, 0.12, d, 0.3),
          mat(color, { kind: "paving" }),
          [0, 0, 0],
        ),
      ),
      o,
    );

  // Road along local x. o.state: "worn" (patches + cracks), "fresh" (dark + white dashes), "grey".
  function road(len, o) {
    o = o || {};
    const st = o.state || "worn";
    const g = new THREE.Group();
    const col =
      st === "fresh" ? 0x3b3537 : st === "grey" ? GREY.road : 0x7a726b;
    g.add(
      mesh(
        box(len, 0.2, 4.4),
        st === "fresh"
          ? mat(col, { kind: "asphalt", roughness: 0.6, clearcoat: 0.25 })
          : asphalt(col),
        [0, -0.08, 0],
      ),
    );
    const rnd = mulberry32(o.seed || 11);
    if (st !== "fresh")
      for (let i = 0; i < len / 3; i++) {
        const p = mesh(
          box(0.7 + rnd() * 1.1, 0.01, 0.5 + rnd() * 0.8),
          asphalt(0x5f5853),
          [-len / 2 + 1 + rnd() * (len - 2), 0.025, (rnd() - 0.5) * 2.6],
        );
        p.rotation.y = (rnd() - 0.5) * 0.4;
        g.add(p);
      }
    if (st === "worn" || st === "grey")
      g.add(
        crack({ p: [(rnd() - 0.5) * len * 0.5, 0.03, 0.4], seed: o.seed || 3 }),
      );
    for (let x = -len / 2 + 1; x <= len / 2 - 1; x += 2)
      g.add(
        mesh(
          box(0.9, 0.01, 0.12),
          matte(st === "fresh" ? 0xfff4e2 : 0xcfc5b6),
          [x, 0.03, 0],
        ),
      );
    [-1, 1].forEach((s) => {
      g.add(
        mesh(roundBox(len, 0.2, 0.32, 0.08), matte(0xfff4e2), [
          0,
          -0.02,
          s * 2.36,
        ]),
      );
      if (o.sidewalk !== false)
        g.add(
          mesh(
            box(len, 0.16, 2.1),
            mat(st === "grey" ? 0xbab4ae : 0xf3c9a8, { kind: "paving" }),
            [0, 0, s * 3.57],
          ),
        );
    });
    return place(g, o);
  }
  function crack(o) {
    const g = new THREE.Group();
    const rnd = mulberry32((o && o.seed) || 5);
    let x = -1.2,
      z = 0;
    for (let i = 0; i < 7; i++) {
      const nx = x + 0.3 + rnd() * 0.4,
        nz = z + (rnd() - 0.5) * 0.6;
      const L = Math.hypot(nx - x, nz - z);
      const m = mesh(box(L, 0.02, 0.07), matte(0x1d1a1a), [
        (x + nx) / 2,
        0,
        (z + nz) / 2,
      ]);
      m.rotation.y = -Math.atan2(nz - z, nx - x);
      g.add(m);
      x = nx;
      z = nz;
    }
    g.add(
      mesh(
        cyl(0.5, 0.45, 0.04, 18),
        matte(0x2a2626),
        [0.2, -0.01, 0.1],
        [1.4, 1, 0.9],
      ),
    );
    return place(g, o);
  }

  // ---- buildings & nature ----
  function house(o) {
    o = o || {};
    const h = o.h || 2.6,
      w = o.w || 2.5,
      grey = o.grey;
    const g = new THREE.Group();
    g.add(
      mesh(
        roundBox(w, h, 2.6, 0.16),
        mat(grey ? GREY.house : o.col || HOUSE_COLS[(o.i || 0) % 6]),
        [0, 0, 0],
      ),
    );
    const roof = mesh(
      cone(w * 0.78, 1.1, 4),
      matte(grey ? GREY.roof : 0xd9584d),
      [0, h + 0.55, 0],
    );
    roof.rotation.y = Math.PI / 4;
    roof.scale.z = 0.8;
    g.add(roof);
    const win = grey
      ? matte(0x9a9fa6)
      : mat(0xfff1c8, {
          emissive: o.lit ? 0xffb35a : 0x7a5530,
          emissiveIntensity: o.lit ? 1.4 : 0.3,
        });
    for (let f = 0; f < Math.floor(h / 1.2); f++)
      [-0.55, 0.55].forEach((wx) =>
        g.add(
          mesh(roundBox(0.5, 0.55, 0.06, 0.05), win, [
            wx,
            0.5 + f * 1.15,
            1.31,
          ]),
        ),
      );
    g.add(
      mesh(
        roundBox(0.55, 0.95, 0.06, 0.05),
        mat(grey ? 0x7d7a78 : 0x8a5a3c),
        [0, 0, 1.31],
      ),
    );
    g.children.forEach((m) => m.updateMatrix());
    tag(g, {
      type: "house",
      w,
      h,
      d: 2.6,
      col: grey ? GREY.house : o.col || HOUSE_COLS[(o.i || 0) % 6],
      grey: !!grey,
      lit: !!o.lit,
      seed: o.i || 0,
    });
    return place(g, o);
  }
  function tree(o) {
    o = o || {};
    const c = o.grey ? GREY.tree : 0x6e9c78,
      c2 = o.grey ? 0x7f8a82 : 0x5e8c68;
    const g = group(
      mesh(cyl(0.08, 0.11, 0.9, 10), mat(0x8a5a3c), [0, 0.45, 0]),
      mesh(sph(0.62, 18), matte(c), [0, 1.25, 0]),
      mesh(sph(0.42, 16), matte(c2), [0.3, 1.55, 0.1]),
    );
    g.children.forEach((m) => m.updateMatrix());
    tag(g, {
      type: "tree",
      grey: !!o.grey,
      seed: Math.round((o.p ? o.p[0] * 7 + o.p[2] * 13 : 0) * 10),
    });
    return place(g, o);
  }
  function lamp(o) {
    const on = o && o.on;
    const g = tag(
      group(
        mesh(cyl(0.04, 0.05, 2.4, 8), mat(0x4b3f45), [0, 1.2, 0]),
        mesh(roundBox(0.5, 0.1, 0.18, 0.04), mat(0x4b3f45), [0.18, 2.4, 0]),
        mesh(
          sph(0.09, 10),
          on
            ? glow(0xffe3a8)
            : mat(0xfff1c8, { emissive: 0xffc27a, emissiveIntensity: 0.6 }),
          [0.36, 2.33, 0],
        ),
      ),
      { type: "lamp" },
    );
    if (on) {
      const s = glowSprite(0xffc27a, 2.2);
      s.position.set(0.36, 2.3, 0);
      g.add(s);
    }
    return place(g, o);
  }
  // Town hall: wide cream block, columns, pediment, flag.
  function townHall(o) {
    o = o || {};
    const g = new THREE.Group();
    g.add(mesh(roundBox(5, 0.3, 3.4, 0.1), matte(0xe9dccb), [0, 0, 0]));
    g.add(mesh(roundBox(4.4, 2.6, 2.6, 0.12), mat(0xfff4e2), [0, 0.3, -0.2]));
    for (let i = 0; i < 5; i++)
      g.add(
        mesh(cyl(0.14, 0.16, 2.3, 14), mat(0xffffff), [
          -1.6 + i * 0.8,
          1.45,
          1.25,
        ]),
      );
    const ped = mesh(cone(2.7, 0.9, 4), mat(0xf7b955), [0, 3.35, 0.2]);
    ped.rotation.y = Math.PI / 4;
    ped.scale.set(1, 1, 0.55);
    g.add(ped);
    g.add(mesh(roundBox(4.8, 0.25, 2.9, 0.08), mat(0xfff4e2), [0, 2.75, 0]));
    g.add(mesh(cyl(0.03, 0.03, 1.6, 8), mat(0x4b3f45), [0, 4.3, 0]));
    g.add(mesh(box(0.7, 0.4, 0.03), mat(0x2f6fd0), [0.36, 4.85, 0]));
    g.children.forEach((m) => m.updateMatrix());
    tag(g, { type: "hall" });
    return place(g, o);
  }

  // ---- money ----
  let euroTex = null;
  function euroTexture() {
    if (euroTex) return euroTex;
    const c = document.createElement("canvas");
    c.width = c.height = 256;
    const x = c.getContext("2d");
    x.fillStyle = "#fff";
    x.fillRect(0, 0, 256, 256);
    x.strokeStyle = "rgba(0,0,0,0.22)";
    x.lineWidth = 10;
    x.beginPath();
    x.arc(128, 128, 104, 0, Math.PI * 2);
    x.stroke();
    x.fillStyle = "rgba(0,0,0,0.3)";
    x.font = "900 150px FiraXC, sans-serif";
    x.textAlign = "center";
    x.textBaseline = "middle";
    x.fillText("€", 128, 138);
    euroTex = new THREE.CanvasTexture(c);
    euroTex.colorSpace = THREE.SRGBColorSpace;
    return euroTex;
  }
  // Coin standing upright facing +z by default; o.flat lays it down. o.gold / grey.
  function coin(o) {
    o = o || {};
    const r = o.r || 0.5,
      col = o.gold === false ? 0xa3a7ad : 0xf2b53c;
    const metal = {
      metalness: 0.85,
      roughness: o.gold === false ? 0.45 : 0.28,
      envMapIntensity: 1.2,
    };
    const face = new THREE.MeshStandardMaterial({
      color: col,
      map: euroTexture(),
      ...metal,
    });
    const m = new THREE.Mesh(cyl(r, r, r * 0.18, 40), [
      new THREE.MeshStandardMaterial({ color: col, ...metal }),
      face,
      face,
    ]);
    m.castShadow = m.receiveShadow = true;
    // Blender swaps in the embossed coin, built in the cylinder's own space (identity local); not tag():
    // the glow sprite must survive. Clones (plaza stacks) inherit it.
    m.userData.proto = {
      type: "coin",
      r,
      local: new THREE.Matrix4().elements.slice(),
    };
    if (!o.flat) m.rotation.x = Math.PI / 2;
    const g = group(m);
    if (o.glow) {
      const s = glowSprite(0xffc566, r * 6);
      g.add(s);
    }
    return place(g, o);
  }
  function coinStack(n, o) {
    o = o || {};
    const g = new THREE.Group();
    const rnd = mulberry32(o.seed || 9);
    for (let i = 0; i < n; i++) {
      const c = coin({
        flat: true,
        r: o.r || 0.4,
        gold: o.gold,
        p: [
          (rnd() - 0.5) * 0.05,
          0.04 + i * (o.r || 0.4) * 0.19,
          (rnd() - 0.5) * 0.05,
        ],
      });
      c.rotation.y = rnd() * 6;
      g.add(c);
    }
    return place(g, o);
  }
  // Paper bill / envelope with grey lines (the "λογαριασμός").
  function bill(o) {
    o = o || {};
    const g = group(
      mesh(box(1.0, 0.02, 1.35), mat(0xffffff, { roughness: 0.9 }), [0, 0, 0]),
    );
    for (let i = 0; i < 5; i++)
      g.add(
        mesh(
          box(i === 0 ? 0.5 : 0.75, 0.025, 0.06),
          matte(i === 0 ? 0xf2766b : 0xb9b2aa),
          [i === 0 ? -0.12 : 0, 0.005, -0.45 + i * 0.22],
        ),
      );
    return place(g, o);
  }

  // ---- people & projects ----
  // Toy figure (Playmobil-ish): body capsule, head, arms. o.col body color, o.skin.
  function person(o) {
    o = o || {};
    const g = new THREE.Group();
    const body = o.col || 0x5c8fd6;
    g.add(mesh(cyl(0.2, 0.26, 0.6, 16), mat(body), [0, 0.5, 0]));
    g.add(mesh(cyl(0.09, 0.09, 0.32, 10), mat(0x4b3f45), [-0.1, 0.16, 0]));
    g.add(mesh(cyl(0.09, 0.09, 0.32, 10), mat(0x4b3f45), [0.1, 0.16, 0]));
    g.add(mesh(sph(0.2, 20), mat(o.skin || 0xf6c9a5), [0, 1.0, 0]));
    g.add(
      mesh(
        sph(0.21, 20),
        mat(o.hair || 0x5a3a2a),
        [0, 1.07, -0.04],
        [1, 0.75, 1],
      ),
    );
    [-1, 1].forEach((s) => {
      const a = mesh(cyl(0.06, 0.06, 0.45, 10), mat(body), [s * 0.27, 0.55, 0]);
      a.rotation.z = s * (o.wave ? -2.4 : 0.15);
      if (o.wave && s < 0) a.rotation.z = 0.15;
      if (o.wave) a.position.y = s > 0 ? 0.85 : 0.55;
      g.add(a);
    });
    g.children.forEach((m) => m.updateMatrix());
    tag(g, {
      type: "person",
      col: body,
      skin: o.skin || null,
      hair: o.hair || null,
      kid: !!o.kid,
      wave: !!o.wave,
      seed: personSeed++,
    });
    const sc = o.kid ? 0.7 : 1;
    g.scale.setScalar(sc);
    return place(group(g), o);
  }
  let personSeed = 0; // creation order is deterministic, so each figure keeps its look
  // Playgrounds and courts are built from tagged sub-groups, one per piece with its origin at the piece's spot,
  // so the web build-up drops each piece in on its own and Blender swaps each for its detailed model
  // (blender/scene/assets/playground.py / court.py: their ORIGIN tables match the positions below).
  function piece(proto, at, ...kids) {
    const g = group(...kids);
    g.children.forEach((m) => m.updateMatrix());
    tag(g, proto);
    g.position.set(at[0], at[1], at[2]);
    return g;
  }
  // Child order matters: hoods.js rocks children[10] (the see-saw plank, origin at its pivot).
  function playground(o) {
    const red = mat(0xf2766b),
      sun = mat(0xf7b955),
      sky = mat(0x5c8fd6),
      leaf = mat(0x6e9c78),
      dark = mat(0x4b3f45);
    const P = (part, at, ...kids) =>
      piece({ type: "playground", part }, at, ...kids);
    const rail = ([x, z, w, d]) => mesh(box(w, 0.05, d), leaf, [x, 0.5, z]);
    const seat = (part, x, col) =>
      P(
        part,
        [x, 0, -1.1],
        mesh(roundBox(0.3, 0.06, 0.2, 0.04), col, [0, 0.55, 0]),
        ...[-0.2, 0.2].map((cx) =>
          mesh(cyl(0.012, 0.012, 1.35, 6), dark, [cx, 1.27, 0]),
        ),
      );
    const chute = mesh(roundBox(0.6, 0.08, 1.9, 0.06), sky, [0, 0.55, 1.25]);
    chute.rotation.x = 0.55;
    const arches = [0, 1, 2].map((k) =>
      mesh(
        new THREE.TorusGeometry(0.72, 0.04, 6, 24, Math.PI),
        [red, sun, sky][k],
        [0, 0, 0],
      ).rotateY((k * Math.PI) / 3),
    );
    const g = group(
      P(
        "pad",
        [0, 0, 0],
        mesh(roundBox(5, 0.1, 4, 0.5), matte(0x5cb3a8), [0, 0, 0]),
      ),
      P(
        "fence",
        [0, 0, 0],
        ...[
          [0, 1.92, 5, 0.04],
          [0, -1.92, 5, 0.04],
          [-2.42, 0, 0.04, 3.84],
          [2.42, 0, 0.04, 3.84],
        ].map(rail),
      ),
      P(
        "swing",
        [-1.2, 0, -1.1],
        mesh(cyl(0.06, 0.06, 2.1, 10), red, [0, 2.02, 0]).rotateZ(Math.PI / 2),
        ...[-1, 1].map((s) => mesh(cyl(0.055, 0.055, 2, 10), sky, [s, 1.0, 0])),
      ),
      seat("seat_a", -1.65, red),
      seat("seat_b", -0.75, sun),
      P(
        "slide",
        [1.55, 0, -1.0],
        mesh(roundBox(0.9, 1.15, 0.9, 0.1), red, [0, 0, 0]),
        mesh(cone(0.75, 0.5, 4), sun, [0, 2.25, 0]).rotateY(Math.PI / 4),
        chute,
      ),
      P("climber", [0.25, 0, 0.05], ...arches),
      P(
        "rider",
        [0.55, 0, 1.3],
        mesh(sph(0.25, 12), sun, [0, 0.5, 0]),
        mesh(cyl(0.1, 0.1, 0.3, 8), dark, [0, 0.18, 0]),
      ),
      P(
        "bench",
        [1.85, 0, 1.62],
        mesh(roundBox(1.0, 0.06, 0.32, 0.03), wood0(), [0, 0.38, 0]),
        mesh(roundBox(1.0, 0.28, 0.05, 0.02), wood0(), [0, 0.45, 0.17]),
      ),
      P(
        "tree",
        [0.42, 0, -1.52],
        mesh(cyl(0.06, 0.07, 1.4, 8), mat(0x7a5236), [0, 0.7, 0]),
        mesh(sph(0.45, 12), leaf, [0, 1.75, 0]),
      ),
      P(
        "seesaw",
        [-1.2, 0.45, 1.15],
        mesh(roundBox(2.2, 0.06, 0.24, 0.04), leaf, [0, 0, 0]),
      ),
      P(
        "seesaw_base",
        [-1.2, 0, 1.15],
        mesh(cyl(0.15, 0.2, 0.45, 12), dark, [0, 0.22, 0]),
      ),
    );
    return place(g, o);
  }
  // Basketball court (length along x), two hoops, optional floodlights (o.lights) whose glow sprites stay
  // direct children (hoods.js switches them on).
  function court(o) {
    o = o || {};
    const dark = mat(0x4b3f45);
    const C = (part, at, ...kids) =>
      piece({ type: "court", part }, at, ...kids);
    const hoop = (part, s) => {
      const h = C(
        part,
        [s * 3.1, 0, 0],
        mesh(cyl(0.06, 0.06, 2.3, 8), mat(0x33507a), [0, 1.15, 0]),
        mesh(box(0.05, 0.6, 0.95), mat(0xffffff), [0.12, 2.2, 0]),
        mesh(
          new THREE.TorusGeometry(0.18, 0.02, 8, 20),
          mat(0xf28a3c),
          [0.33, 2.0, 0],
        ).rotateX(Math.PI / 2),
      );
      h.rotation.y = s > 0 ? Math.PI : 0; // backboards face the court
      return h;
    };
    const g = group(
      C(
        "surface",
        [0, 0, 0],
        mesh(roundBox(7, 0.1, 4.4, 0.2), matte(0xd66e52), [0, 0, 0]),
        mesh(roundBox(6.3, 0.11, 3.7, 0.1), matte(0x4c9473), [0, 0.005, 0]),
        mesh(box(0.06, 0.12, 3.6), matte(0xffffff), [0, 0.01, 0]),
        mesh(
          new THREE.TorusGeometry(0.55, 0.03, 6, 40),
          matte(0xffffff),
          [0, 0.11, 0],
        ).rotateX(Math.PI / 2),
      ),
      C(
        "fence",
        [0, 0, 0],
        ...[
          [0, 2.12, 6.84, 0.04],
          [0, -2.12, 6.84, 0.04],
          [-3.42, 0, 0.04, 4.24],
          [3.42, 0, 0.04, 4.24],
        ].map(([x, z, w, d]) =>
          mesh(box(w, 0.05, d), mat(0x44805c), [x, 0.62, z]),
        ),
      ),
      hoop("hoop_a", -1),
      hoop("hoop_b", 1),
    );
    if (o.lights)
      [
        ["light_a", -3.6],
        ["light_b", 3.6],
      ].forEach(([part, x]) => {
        g.add(
          piece(
            { type: "court", part, lit: true },
            [x, 0, -2.4],
            mesh(cyl(0.06, 0.08, 4.2, 8), dark, [0, 2.1, 0]),
            mesh(box(0.7, 0.6, 0.15), dark, [0, 4.4, 0]),
            mesh(box(0.6, 0.5, 0.05), glow(0xfff6dd), [0, 4.4, 0.09]),
          ),
        );
        const s = glowSprite(0xffe6b0, 3.5);
        s.position.set(x, 4.4, -2.1);
        g.add(s);
      });
    return place(g, o);
  }
  function bench(o) {
    return place(
      tag(
        group(
          mesh(roundBox(1.4, 0.08, 0.4, 0.04), wood0(), [0, 0.42, 0]),
          mesh(roundBox(1.4, 0.35, 0.06, 0.03), wood0(), [0, 0.5, -0.18]),
          mesh(
            box(0.08, 0.42, 0.35),
            mat(0x4b3f45),
            [-0.55, 0.0, 0],
          ).translateY(0.21),
          mesh(box(0.08, 0.42, 0.35), mat(0x4b3f45), [0.55, 0.0, 0]).translateY(
            0.21,
          ),
        ),
        { type: "bench" },
      ),
      o,
    );
  }
  const wood0 = () => mat(0xb77a4c, { kind: "wood" });
  function trafficCone(o) {
    return place(
      group(
        mesh(cone(0.22, 0.6, 16), mat(0xf28a3c), [0, 0.32, 0]),
        mesh(cyl(0.155, 0.13, 0.08, 16), mat(0xffffff), [0, 0.36, 0]),
        mesh(box(0.5, 0.05, 0.5), mat(0x4b3f45), [0, 0.025, 0]),
      ),
      o,
    );
  }
  // The lakkouba mascot (Μάστορας). s = pose state per Mascot.pose ({walk, wave, armsUp, happy, hammer, ...}).
  function mascot(o) {
    o = o || {};
    const M = window.Mascot.build();
    window.Mascot.pose(M, { x: 0, y: 0, z: 0, ...(o.pose || {}) });
    return place(group(M.root), o);
  }
  function roller(scene, o) {
    const R = window.Roller.build(scene);
    R.update(0);
    const g = R.model.g;
    g.visible = true;
    g.position.set(...(o.p || [0, 0.025, 0]));
    if (o.ry !== undefined) g.rotation.y = o.ry;
    return g;
  }

  // A ready street: road + houses behind + trees + lamps. o.grey, o.state, o.len.
  function street(scene, o) {
    o = o || {};
    const len = o.len || 30;
    const g = new THREE.Group();
    g.add(road(len, { state: o.state || (o.grey ? "grey" : "worn") }));
    g.add(
      ground(len, 9, { p: [0, 0, -8.6], color: o.grey ? 0x8f968f : 0x7fa77f }),
    );
    g.add(
      ground(len, 9, { p: [0, 0, 8.6], color: o.grey ? 0x8f968f : 0x7fa77f }),
    );
    const rnd = mulberry32(o.seed || 5);
    let i = 0;
    for (let x = -len / 2 + 1; x <= len / 2 - 1; x += 3.3, i++)
      g.add(
        house({
          p: [x, 0, -7.2],
          h: 2.2 + rnd() * 1.8,
          i,
          grey: o.grey,
          lit: o.lit,
        }),
      );
    for (let x = -len / 2 + 2; x <= len / 2 - 2; x += 4.6)
      g.add(
        tree({
          p: [x + rnd() * 0.6, 0.08, -4.1],
          s: 0.9 + rnd() * 0.25,
          grey: o.grey,
        }),
      );
    for (let x = -len / 2 + 3; x <= len / 2 - 2; x += 6.5)
      g.add(lamp({ p: [x, 0.08, 4.3], on: o.lit }));
    scene.add(place(g, o));
    return g;
  }

  window.TOYS = {
    HOUSE_COLS,
    GREY,
    place,
    group,
    ground,
    pad,
    road,
    crack,
    house,
    tree,
    lamp,
    townHall,
    coin,
    coinStack,
    bill,
    person,
    playground,
    court,
    bench,
    trafficCone,
    mascot,
    roller,
    street,
    tag,
  };
})();
