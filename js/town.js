// The rest of the municipality around the three neighbourhoods (instanced city blocks, so the high drone shot is
// city to the frame edges, not empty grass), and a big 3D name sign for each neighbourhood.
(function () {
  const { seg, easeOutBack, mulberry32, mesh, roundBox, cyl, mat } = window.KIT;

  // areas the story already fills: [x0, x1, z0, z1]
  const BUSY = [
    [14, 66, -66, -9], // Σταυρούπολη
    [14, 66, 9, 64], // Ευκαρπία
    [68, 130, -30, 25], // Πολίχνη
    [42, 88, -24, 24], // plaza, town hall, park
    [-24, 68, -13, 13], // main street
  ];
  const CELL = 22;
  const isBusy = (x, z) =>
    BUSY.some(
      ([x0, x1, z0, z1]) =>
        x + CELL / 2 > x0 &&
        x - CELL / 2 < x1 &&
        z + CELL / 2 > z0 &&
        z - CELL / 2 < z1,
    );

  const WALLS = [0xf2766b, 0xfff4e2, 0xf7b955, 0xf4a988, 0xfde3c4, 0x9cc3a4];
  const ROOFS = [0xd9534a, 0xc8643f, 0x8a5a4a];

  // one instanced mesh per part; each lot is a block ringed by street with houses and trees on it
  function filler(scene) {
    const rnd = mulberry32(91);
    const houses = [],
      trees = [],
      blocks = [];
    for (let x = -14; x <= 160; x += CELL)
      for (let z = -210; z <= 130; z += CELL) {
        if (isBusy(x, z)) continue;
        blocks.push([x, z]);
        for (const dx of [-6, 0, 6])
          for (const dz of [-6, 0, 6]) {
            const p = [x + dx + (rnd() - 0.5), z + dz + (rnd() - 0.5)];
            if (rnd() < 0.22) trees.push([...p, 0.8 + rnd() * 0.5]);
            else houses.push([...p, 2 + rnd() * 3.2, rnd()]);
          }
      }
    const M = new THREE.Matrix4(),
      Q = new THREE.Quaternion(),
      C = new THREE.Color();
    const inst = (geo, m, n, f) => {
      const im = new THREE.InstancedMesh(geo, m, n);
      for (let i = 0; i < n; i++) f(i, im);
      im.instanceMatrix.needsUpdate = true;
      if (im.instanceColor) im.instanceColor.needsUpdate = true;
      scene.add(im);
      return im;
    };
    const at = (x, y, z, sx, sy, sz, ry) =>
      M.compose(
        new THREE.Vector3(x, y, z),
        Q.setFromAxisAngle(new THREE.Vector3(0, 1, 0), ry || 0),
        new THREE.Vector3(sx, sy, sz),
      );
    const white = mat(0xffffff);
    inst(
      new THREE.BoxGeometry(1, 0.12, 1),
      mat(0x4b4448),
      blocks.length,
      (i, im) =>
        im.setMatrixAt(i, at(blocks[i][0], -0.02, blocks[i][1], CELL, 1, CELL)),
    );
    inst(
      new THREE.BoxGeometry(1, 0.2, 1),
      mat(0xf3d2a4, { kind: "paving" }),
      blocks.length,
      (i, im) =>
        im.setMatrixAt(
          i,
          at(blocks[i][0], 0, blocks[i][1], CELL - 3.6, 1, CELL - 3.6),
        ),
    );
    inst(
      new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0),
      white,
      houses.length,
      (i, im) => {
        const [x, z, h, c] = houses[i];
        im.setMatrixAt(i, at(x, 0.1, z, 3.2, h, 3.2));
        im.setColorAt(i, C.setHex(WALLS[Math.floor(c * WALLS.length)]));
      },
    ).userData.proto = { type: "town_house" }; // Blender: detailed model per instance
    inst(
      new THREE.ConeGeometry(2.5, 1.5, 4).translate(0, 0.75, 0),
      white,
      houses.length,
      (i, im) => {
        const [x, z, h, c] = houses[i];
        im.setMatrixAt(i, at(x, 0.1 + h, z, 1, 1, 1, Math.PI / 4));
        im.setColorAt(i, C.setHex(ROOFS[Math.floor(c * 7) % ROOFS.length]));
      },
    ).userData.proto = { type: "town_roof" }; // Blender: dropped, the house model has its own roof
    inst(
      new THREE.SphereGeometry(1.3, 12, 9),
      mat(0x5f9a5c),
      trees.length,
      (i, im) => {
        const [x, z, s] = trees[i];
        im.setMatrixAt(i, at(x, 1.4 * s, z, s, s, s));
      },
    ).userData.proto = { type: "town_tree" }; // Blender: detailed model per instance
  }

  // the three kinds of work as round icons (road / slide / ball); "on" adds colour and a green tick
  const ICONS = {
    road(g) {
      g.fillStyle = "#3B3537";
      g.beginPath();
      [[104, 34], [152, 34], [214, 222], [42, 222]].forEach(([x, y]) => g.lineTo(x, y));
      g.fill();
      g.fillStyle = "#FFF4E2";
      [48, 104, 164].forEach((y, i) => g.fillRect(122 - i * 2, y, 12 + i * 4, 34 + i * 6));
    },
    play(g) {
      g.lineWidth = 18;
      g.lineCap = "round";
      g.strokeStyle = "#33507A";
      [62, 96].forEach((x) => (g.beginPath(), g.moveTo(x, 214), g.lineTo(x, 66), g.stroke()));
      [104, 142, 180].forEach((y) => (g.beginPath(), g.moveTo(62, y), g.lineTo(96, y), g.stroke()));
      g.lineWidth = 34;
      g.strokeStyle = "#F2766B";
      g.beginPath();
      g.moveTo(96, 70);
      g.bezierCurveTo(150, 80, 150, 200, 214, 206);
      g.stroke();
    },
    court(g) {
      g.fillStyle = "#F28A3C";
      g.beginPath();
      g.arc(128, 128, 86, 0, Math.PI * 2);
      g.fill();
      g.lineWidth = 9;
      g.strokeStyle = "#3B3537";
      g.beginPath();
      g.moveTo(42, 128);
      g.lineTo(214, 128);
      g.moveTo(128, 42);
      g.lineTo(128, 214);
      g.moveTo(70, 64);
      g.quadraticCurveTo(116, 128, 70, 192);
      g.moveTo(186, 64);
      g.quadraticCurveTo(140, 128, 186, 192);
      g.stroke();
    },
  };
  function iconTex(kind, on) {
    const cv = document.createElement("canvas");
    cv.width = cv.height = 256;
    const g = cv.getContext("2d");
    g.fillStyle = on ? "#FFF4E2" : "#D9D2C8";
    g.fillRect(0, 0, 256, 256);
    g.filter = on ? "none" : "grayscale(1) opacity(0.35)";
    ICONS[kind](g);
    g.filter = "none";
    if (on) {
      g.fillStyle = "#4E9A5C";
      g.beginPath();
      g.arc(196, 196, 52, 0, Math.PI * 2);
      g.fill();
      g.lineWidth = 16;
      g.lineCap = g.lineJoin = "round";
      g.strokeStyle = "#FFFFFF";
      g.beginPath();
      g.moveTo(170, 198);
      g.lineTo(190, 218);
      g.lineTo(224, 176);
      g.stroke();
    }
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    return tex;
  }
  const iconFace = (kind, on, z) => {
    const m = new THREE.MeshBasicMaterial({ map: iconTex(kind, on) });
    m.userData.noGrey = true;
    const f = new THREE.Mesh(new THREE.CircleGeometry(1.62, 40), m);
    f.position.z = z;
    return f;
  };
  // three badges sitting on the board's top edge, one per kind of work
  function badges(W, H) {
    return ["road", "play", "court"].map((kind, i) => {
      const b = new THREE.Group();
      const disc = mesh(cyl(1.9, 1.9, 0.3, 32), mat(0xf7b955), [0, 0, 0.2]);
      disc.rotation.x = Math.PI / 2;
      const on = iconFace(kind, true, 0.4);
      b.add(disc, iconFace(kind, false, 0.37), on);
      b.position.set((i - 1) * 4.4, H + 1.3, 0);
      return { kind, b, on };
    });
  }

  // big billboard on two posts, leaning back so the overhead camera reads it
  function sign(text, p) {
    const W = 19,
      H = 5.2;
    const cv = document.createElement("canvas");
    cv.width = 2048;
    cv.height = Math.round((2048 * H) / W);
    const tex = new THREE.CanvasTexture(cv);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 8;
    const draw = () => {
      const g = cv.getContext("2d");
      g.fillStyle = "#4B2A23";
      g.fillRect(0, 0, cv.width, cv.height);
      g.fillStyle = "#FFF4E2";
      g.font = "800 300px FiraXC, sans-serif";
      g.textAlign = "center";
      g.textBaseline = "middle";
      g.fillText(text, cv.width / 2, cv.height / 2 + 14, cv.width - 160);
      tex.needsUpdate = true;
    };
    draw();
    const face = new THREE.Mesh(
      new THREE.PlaneGeometry(W - 0.9, H - 0.9),
      new THREE.MeshBasicMaterial({ map: tex }),
    );
    face.material.userData.noGrey = true;
    face.position.set(0, H / 2, 0.5);
    const board = new THREE.Group();
    const icons = badges(W, H);
    board.add(
      mesh(roundBox(W, H, 0.6, 0.25), mat(0xf7b955), [0, 0, 0]),
      face,
      ...icons.map((x) => x.b),
    );
    board.position.y = 3.4;
    board.rotation.x = -0.6;
    const posts = [-W / 3, W / 3].map((x) =>
      mesh(cyl(0.4, 0.4, 5.6, 12), mat(0x4b2a23), [x, 2.8, 0.2]),
    );
    const g = new THREE.Group();
    g.add(board, ...posts);
    g.position.set(...p);
    return { g, draw, text, icons, fresh: false };
  }

  const NAMES = { S: "ΣΤΑΥΡΟΥΠΟΛΗ", P: "ΠΟΛΙΧΝΗ", E: "ΕΥΚΑΡΠΙΑ" };
  function signs(scene) {
    const L = window.Story.L.hoods;
    return ["S", "P", "E"].map((h) => {
      // right of centre, clear of the stat pills top-left in the hood shots
      const s = sign(NAMES[h], [L[h][0] + 12, 0, L[h][2] - 24]);
      scene.add(s.g);
      if (document.fonts) document.fonts.load("800 300px FiraXC", NAMES[h]);
      return { ...s, h };
    });
  }

  // each sign springs up when its neighbourhood starts being built and stays to the end; its road / slide / ball
  // badge ticks on when that kind of work is done there. ticks: { S: { from, road, play, court }, ... }
  function updateSigns(list, t, ticks) {
    const B = window.Story.B;
    list.forEach((s) => {
      s.icons.forEach(({ kind, on }) => {
        const k = easeOutBack(seg(t, ticks[s.h][kind], ticks[s.h][kind] + 0.35));
        on.visible = k > 0.001;
        on.scale.setScalar(Math.max(0.001, k));
      });
      if (
        !s.fresh &&
        document.fonts &&
        document.fonts.check("800 300px FiraXC", s.text)
      ) {
        s.draw();
        s.fresh = true;
      }
      // grows on the finale so the names still read from the drone
      const grow = 1 + 0.5 * seg(t, B.finale, B.goldWord + 1);
      const k = easeOutBack(seg(t, ticks[s.h].from, ticks[s.h].from + 0.5)) * grow;
      s.g.visible = k > 0.001;
      s.g.scale.setScalar(Math.max(0.001, k));
    });
  }

  window.Town = { filler, signs, updateSigns };
})();
