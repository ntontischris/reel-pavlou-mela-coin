// The three neighbourhoods (Σταυρούπολη, Πολίχνη, Ευκαρπία) as building sites seen from above: houses line the
// edges, the middle is grey lots that turn into the narrated works (playgrounds, freshly laid roads, floodlit
// courts) piece by piece while the colour paints outwards, then the works come alive.
(function () {
  const { seg, smooth, mulberry32, lerp, mesh, roundBox, cyl, mat } =
    window.KIT;
  const TY = window.TOYS;
  const SI = () => window.Sites;

  // A road piece in two states. set(fresh) swaps them; grow(p) lays the fresh one from its start end.
  function roadPair(len, p, ry) {
    const worn = TY.road(len, { state: "worn", sidewalk: true });
    const fresh = TY.road(len, { state: "fresh", sidewalk: true });
    const g = TY.group(worn, fresh);
    g.position.set(p[0], 0, p[2]);
    g.rotation.y = ry || 0;
    fresh.visible = false;
    return {
      g,
      x: p[0],
      z: p[2],
      set(on) {
        fresh.visible = on;
        worn.visible = !on;
        fresh.scale.x = 1;
        fresh.position.set(0, 0, 0);
      },
      grow(k) {
        fresh.visible = k > 0;
        worn.visible = k < 1;
        fresh.scale.x = Math.max(0.001, k);
        fresh.position.set((-len / 2) * (1 - k), k < 1 ? 0.012 : 0, 0);
      },
    };
  }

  // houses in two columns on each side, facing the middle
  function edges(g, seed, xs) {
    const rnd = mulberry32(seed);
    let i = seed;
    for (const x of xs)
      for (let z = -11.2; z <= 11.3; z += 3.2, i++) {
        if (rnd() < 0.15) {
          g.add(TY.tree({ p: [x, 0.05, z], s: 1 + rnd() * 0.3 }));
          continue;
        }
        const ry = x > 0 ? -Math.PI / 2 : Math.PI / 2;
        g.add(TY.house({ p: [x, 0, z], h: 2.1 + rnd() * 2.2, i, ry }));
      }
  }
  function rowRoads(g, c, zs, xs, len, ry) {
    return zs.flatMap((zo) =>
      xs.map((xo) => {
        const r = ry
          ? roadPair(len, [zo, 0, xo], ry)
          : roadPair(len, [xo, 0, zo]);
        g.add(r.g);
        return { ...r, x: c[0] + r.x, z: c[2] + r.z, lx: r.x, lz: r.z };
      }),
    );
  }

  function hood(scene, c, seed, xs) {
    const g = new THREE.Group();
    g.position.set(c[0], 0, c[2]);
    edges(g, seed, xs);
    scene.add(g);
    return { g, c };
  }

  const FOOT = { play: [5, 4], court: [4.4, 7] };
  function makeToy(type) {
    if (type === "play") return TY.playground({});
    const c = TY.court({ lights: true });
    c.rotation.y = Math.PI / 2;
    return c;
  }
  // one work on its own lot: a playground (with two kids) or a floodlit court (with a ball)
  function work(H, type, x, z, n) {
    const l = SI().lot(...FOOT[type]);
    l.g.position.set(x, 0, z);
    const toy = makeToy(type);
    toy.position.set(x, 0.02, z);
    H.g.add(l.g, toy);
    const w = { type, lot: l, k: SI().rig(toy), toy, c: [x, 0, z] };
    if (type === "play") {
      w.kids = [0, 1].map((j) => SI().kid(n * 2 + j));
      w.kids.forEach((k) => H.g.add(k));
    } else {
      w.lamps = toy.children.filter((m) => m.isSprite);
      w.ball = SI().ball();
      toy.add(w.ball);
    }
    return w;
  }

  function paver() {
    return TY.group(
      mesh(roundBox(1.6, 1.2, 4.2, 0.2), mat(0xf7b955), [0, 0, 0]),
      mesh(cyl(0.55, 0.55, 4.4, 16), mat(0x4b3f45), [1.0, 0.55, 0]).rotateX(
        Math.PI / 2,
      ),
    );
  }

  // Every neighbourhood gets all three kinds of work, each in its own mix and street plan.
  // rows: streets along x laid by a paver; cols: streets along z; items: [type, x, z]
  const S4 = [-10.5, -3.5, 3.5, 10.5],
    S3 = [-7, 0, 7];
  const PLAN = {
    S: {
      houses: [-16.8, -13.4, 13.4, 16.8],
      rows: [
        [-18, S4],
        [0, S3],
        [18, S4],
      ],
      cols: [],
      items: [
        ["play", -6, -9],
        ["play", 0, -9],
        ["play", 6, -9],
        ["court", -6, 9],
        ["play", 0, 9],
        ["court", 6, 9],
      ],
    },
    P: {
      houses: [27.6, 31],
      rows: [
        [-18, S4],
        [0, S4],
        [18, S4],
      ],
      cols: [
        [-20, [-14.4, -4.8, 4.8, 14.4]],
        [20, [-14.4, -4.8, 4.8, 14.4]],
      ],
      items: [
        ["play", -9, -9],
        ["court", 0, -9],
        ["play", 9, -9],
        ["court", -9, 9],
        ["play", 0, 9],
        ["court", 9, 9],
      ],
    },
    E: {
      houses: [-16.8, -13.4, 13.4, 16.8],
      rows: [
        [-18, S4],
        [18, S4],
      ],
      cols: [[0, [-9.6, 0, 9.6]]],
      items: [
        ["court", -7.3, -8.5],
        ["court", 7.3, -8.5],
        ["play", -7.6, 0],
        ["play", 7.6, 0],
        ["court", -7.3, 8.5],
        ["court", 7.3, 8.5],
      ],
    },
  };
  // Per-hood build clocks [first start, step]: each neighbourhood gets its roads, playgrounds and courts while the
  // camera is over it (S 28–30.6 s, P 31.6–34.2 s, E 35.2–37.8 s), its lead kind on its own narration beat.
  const CLOCK = (B) => ({
    S: {
      play: [B.play + 0.45, 0.2],
      row: [B.play + 1.1, 0.18],
      cross: [B.play + 1.1, 0.1],
      court: [B.play + 1.4, 0.25],
    },
    P: {
      row: [B.roads + 0.75, 0.3],
      cross: [B.roads + 1.45, 0.1],
      play: [B.asphalt, 0.2],
      court: [B.asphalt + 0.35, 0.2],
    },
    E: {
      row: [B.courts - 0.7, 0.2],
      cross: [B.courts - 0.55, 0.12],
      play: [B.courts - 0.4, 0.2],
      court: [B.courts - 0.35, 0.1],
    },
  });
  const DUR = { play: 0.95, court: 0.9, row: 0.88, cross: 0.5 };
  const startOf = (B, h, kind, i) =>
    CLOCK(B)[h][kind][0] + i * CLOCK(B)[h][kind][1];
  const firstOf = (B, h) =>
    Math.min(...Object.values(CLOCK(B)[h]).map((c) => c[0]));
  const ORDER = ["S", "P", "E"];
  const ROW = 0.88;

  // hands out start times per kind in one hood and records when each kind (road / play / court) is done there
  function stamper(B, h, ticks) {
    const n = {};
    ticks[h] = { from: firstOf(B, h) - 0.3, road: 0, play: 0, court: 0 };
    return (kind) => {
      const i = n[kind] || 0;
      n[kind] = i + 1;
      const t0 = startOf(B, h, kind, i);
      const key = kind === "row" || kind === "cross" ? "road" : kind;
      ticks[h][key] = Math.max(ticks[h][key], t0 + DUR[kind]);
      return t0;
    };
  }

  function build(scene) {
    const L = window.Story.L.hoods,
      B = window.Story.B,
      ticks = {};
    const H = {},
      plays = [],
      courts = [],
      rows = [],
      cross = [],
      lanes = [];
    ORDER.forEach((h, hi) => {
      const pl = PLAN[h];
      const next = stamper(B, h, ticks);
      H[h] = hood(scene, L[h], 11 + hi * 13, pl.houses);
      pl.items.forEach(([type, x, z]) => {
        const w = work(H[h], type, x, z, plays.length + courts.length);
        w.t0 = next(type);
        (type === "play" ? plays : courts).push(w);
      });
      pl.rows.forEach(([z, xs]) => {
        const pav = paver();
        H[h].g.add(pav);
        const x0 = xs[0] - 3.5,
          x1 = xs[xs.length - 1] + 3.5;
        const segs = rowRoads(H[h].g, L[h], [z], xs, 7);
        rows.push({ z, x0, x1, pav, segs, t0: next("row") });
        [1, -1].forEach((dir, j) =>
          lanes.push({
            g: H[h].g,
            x0,
            x1,
            z: z + dir * 1.1,
            dir,
            speed: 3,
            phase: rows.length * 5 + j * 11,
            row: rows.length - 1,
          }),
        );
      });
      pl.cols.forEach(([x, zs]) =>
        cross.push(
          ...rowRoads(H[h].g, L[h], [x], zs, 9.6, Math.PI / 2).map((s) => ({
            ...s,
            t0: next("cross"),
          })),
        ),
      );
    });
    const cars = lanes.map((ln, i) => {
      const c = SI().car(i);
      ln.g.add(c);
      return { c, ln };
    });
    window.Town.filler(scene);
    const signs = window.Town.signs(scene);
    return { H, plays, courts, rows, cross, cars, signs, ticks };
  }

  function update(st, t) {
    const Si = SI();
    st.plays.forEach((p, i) => {
      const t0 = p.t0;
      Si.clearLot(p.lot, t, t0);
      Si.assemble(p.k, t, t0, 0.95);
      const seesaw = p.k.parts[9];
      if (t > t0 + 0.95) seesaw.m.rotation.z = 0.28 * Math.sin(t * 3 + i);
      p.kids.forEach((k, j) =>
        Si.run(k, t, p.c, i * 2 + j, t0 + 0.95 + j * 0.15),
      );
    });
    st.courts.forEach((c, i) => {
      const t0 = c.t0;
      Si.clearLot(c.lot, t, t0);
      Si.assemble(c.k, t, t0, 0.9);
      c.lamps.forEach((s) => (s.visible = t >= t0 + 0.9));
      Si.bounce(c.ball, t, i, t0 + 0.9);
    });
    st.rows.forEach((r, k) => {
      const r0 = r.t0,
        n = r.segs.length;
      r.segs.forEach((s, j) =>
        s.grow(seg(t, r0 + (j * ROW) / n, r0 + ((j + 1) * ROW) / n)),
      );
      const p = seg(t, r0, r0 + ROW);
      r.pav.visible = p > 0 && p < 1;
      r.pav.position.set(r.x0 + (r.x1 - r.x0) * p + 0.8, 0, r.z);
    });
    st.cross.forEach((s) => s.grow(smooth(seg(t, s.t0, s.t0 + DUR.cross))));
    window.Town.updateSigns(st.signs, t, st.ticks);
    st.cars.forEach(({ c, ln }) =>
      Si.drive(c, t, { ...ln, from: st.rows[ln.row].t0 + ROW + 0.2 }),
    );
  }

  // colour paints outwards from each hood's centre while it is being built: [x, z, r]
  function reveals(t) {
    const B = window.Story.B,
      L = window.Story.L.hoods;
    const r = (a, b, R) => lerp(0, R, smooth(seg(t, a, b)));
    const f = (h) => firstOf(B, h) - 0.3;
    return [
      [L.S[0], L.S[2], r(f("S"), f("S") + 2.5, 34)],
      [L.P[0], L.P[2], r(B.roads, B.roads + 3.6, 40)],
      [L.E[0], L.E[2], r(f("E"), f("E") + 1.4, 34)],
    ];
  }

  window.Hoods = { build, update, reveals, roadPair };
})();
