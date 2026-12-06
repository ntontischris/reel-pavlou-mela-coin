// Road roller that drives the street left to right laying fresh asphalt (the Μάστορας rides it). Pure in t.
// Local frame: +z is forward, the Μάστορας sits at z=-0.4 on the deck (see mascotpath.js), the whole model is
// scaled by SCALE. Drum, wheels and hubs spin by distance / world radius, so nothing slips.
(function () {
  const { mat, mesh, cyl, box, roundBox, seg, smooth, easeOutBack } =
    window.KIT;
  const YAW = Math.PI / 2; // local +z forward -> world +x
  const SCALE = 1.15;
  const DRUM_R = 0.38,
    WHEEL_R = 0.3;
  const STACK = [0.34, 1.32, 0.06]; // exhaust tip, local

  // A part that spins about the x axis: group at the axle, children are built around the origin.
  function spinner(x, y, z) {
    const g = new THREE.Group();
    g.position.set(x, y, z);
    return g;
  }
  const alongX = (m) => {
    m.rotation.z = Math.PI / 2;
    return m;
  };

  function drum(body) {
    const s = spinner(0, DRUM_R, 0.55);
    const steel = mat(0xd8cfc6, { metalness: 0.4, roughness: 0.35 });
    s.add(alongX(mesh(cyl(DRUM_R, DRUM_R, 1.0, 28), steel)));
    const dark = mat(0x8f867e, { metalness: 0.4, roughness: 0.45 });
    // raised cleats around the drum so the spin reads
    for (let i = 0; i < 10; i++) {
      const a = (i / 10) * Math.PI * 2;
      const c = mesh(box(0.96, 0.03, 0.06), dark, [
        0,
        Math.cos(a) * (DRUM_R + 0.005),
        Math.sin(a) * (DRUM_R + 0.005),
      ]);
      c.rotation.x = a;
      s.add(c);
    }
    [-1, 1].forEach((k) =>
      s.add(alongX(mesh(cyl(0.2, 0.2, 0.04, 18), body, [k * 0.51, 0, 0]))),
    );
    return s;
  }

  function wheel(x) {
    const s = spinner(x, WHEEL_R, -0.5);
    s.add(
      alongX(
        mesh(
          cyl(WHEEL_R, WHEEL_R, 0.16, 22),
          mat(0x4b2a23, { roughness: 0.9 }),
        ),
      ),
    );
    const hub = alongX(
      mesh(cyl(0.17, 0.17, 0.18, 16), mat(0xfff4e2, { roughness: 0.5 })),
    );
    s.add(hub);
    // wheel nuts, offset from the axle, show the rotation
    const side = Math.sign(x);
    for (let i = 0; i < 5; i++) {
      const a = (i / 5) * Math.PI * 2;
      s.add(
        mesh(cyl(0.022, 0.022, 0.03, 8), mat(0x6e5a54), [
          side * 0.095,
          Math.cos(a) * 0.1,
          Math.sin(a) * 0.1,
        ]).rotateZ(Math.PI / 2),
      );
    }
    s.add(alongX(mesh(cyl(0.045, 0.045, 0.2, 10), mat(0xf2766b), [0, 0, 0])));
    return s;
  }

  function model() {
    const g = new THREE.Group();
    const body = mat(0xf2766b, { roughness: 0.45 });
    const cream = mat(0xfff4e2),
      dark = mat(0x4b3f45, { roughness: 0.6 }),
      gold = mat(0xf7b955, { roughness: 0.4 });
    g.add(mesh(roundBox(0.92, 0.5, 0.9, 0.18), body, [0, 0.34, -0.3]));
    g.add(
      mesh(roundBox(0.86, 0.06, 0.82, 0.12), mat(0xd9584d), [0, 0.2, -0.3]),
    ); // skirt
    // seat deck, seat and roll bar for the Μάστορας
    g.add(mesh(roundBox(0.7, 0.06, 0.62, 0.1), dark, [0, 0.84, -0.4]));
    g.add(
      mesh(roundBox(0.44, 0.1, 0.34, 0.06), mat(0x6e5a54), [0, 0.88, -0.42]),
    );
    g.add(
      mesh(roundBox(0.44, 0.34, 0.07, 0.05), mat(0x6e5a54), [0, 0.9, -0.64]),
    );
    [-1, 1].forEach((s) => {
      g.add(mesh(cyl(0.025, 0.025, 0.72, 8), cream, [s * 0.34, 1.2, -0.66]));
      g.add(
        mesh(cyl(0.025, 0.025, 0.3, 8), cream, [s * 0.34, 0.88, -0.5]).rotateX(
          Math.PI / 2,
        ),
      );
    });
    g.add(
      mesh(cyl(0.03, 0.03, 0.72, 8), cream, [0, 1.56, -0.66]).rotateZ(
        Math.PI / 2,
      ),
    );
    g.add(mesh(cyl(0.055, 0.045, 0.06, 10), gold, [0.0, 1.62, -0.66])); // beacon
    // steering column + wheel
    g.add(mesh(cyl(0.025, 0.025, 0.3, 8), dark, [0, 1.0, -0.12]).rotateX(-0.5));
    g.add(
      mesh(
        new THREE.TorusGeometry(0.1, 0.018, 8, 18),
        dark,
        [0, 1.13, -0.03],
      ).rotateX(1.0),
    );
    // hinge block and front yoke joining the body to the drum
    g.add(mesh(roundBox(0.5, 0.34, 0.34, 0.08), body, [0, 0.5, 0.26]));
    g.add(mesh(roundBox(1.24, 0.14, 0.3, 0.06), body, [0, 0.82, 0.55]));
    [-1, 1].forEach((s) => {
      g.add(
        mesh(roundBox(0.08, 0.78, 0.26, 0.04), body, [s * 0.585, 0.1, 0.55]),
      );
      g.add(
        alongX(mesh(cyl(0.07, 0.07, 0.05, 12), cream, [s * 0.64, 0.38, 0.55])),
      );
    });
    g.add(mesh(roundBox(0.5, 0.12, 0.1, 0.04), cream, [0, 0.84, 0.72])); // front lamp bar
    [-1, 1].forEach((s) =>
      g.add(
        mesh(cyl(0.035, 0.035, 0.05, 8), gold, [s * 0.18, 0.84, 0.78]).rotateX(
          Math.PI / 2,
        ),
      ),
    );
    // fenders over the rear wheels
    [-1, 1].forEach((s) =>
      g.add(
        mesh(roundBox(0.2, 0.05, 0.62, 0.05), body, [s * 0.55, 0.64, -0.5]),
      ),
    );
    // exhaust stack
    g.add(
      mesh(cyl(0.045, 0.05, 0.5, 10), mat(0x6e5a54), [
        STACK[0],
        1.07,
        STACK[2],
      ]),
    );
    g.add(
      mesh(cyl(0.065, 0.05, 0.05, 10), dark, [
        STACK[0],
        STACK[1] - 0.02,
        STACK[2],
      ]),
    );
    const dr = drum(body);
    g.add(dr);
    const wheels = [-1, 1].map((s) => {
      const w = wheel(s * 0.55);
      g.add(w);
      return w;
    });
    return { g, drum: dr, wheels };
  }

  const posAt = (t) => [window.Story.rollerX(t), 0, 0];

  function build(scene) {
    const R = model();
    R.g.scale.setScalar(SCALE);
    R.g.rotation.y = YAW;
    scene.add(R.g);
    const S = window.Story.ROLL;
    function update(t) {
      const p = posAt(t);
      R.g.visible = t > S.t0 - 0.2;
      R.g.position.set(p[0], 0.025, p[2]);
      const roll = p[0] - S.x0;
      R.drum.rotation.x = roll / (DRUM_R * SCALE);
      R.wheels.forEach((w) => (w.rotation.x = roll / (WHEEL_R * SCALE)));
    }
    return { update, model: R };
  }

  // Exhaust tip in world space for FX smoke.
  const exhaust = (t) => {
    const p = posAt(t);
    const [lx, ly, lz] = STACK;
    return [p[0] + lz * SCALE, ly * SCALE + 0.05, p[2] - lx * SCALE];
  };

  window.Roller = { build, posAt, exhaust, YAW, SCALE };
})();
