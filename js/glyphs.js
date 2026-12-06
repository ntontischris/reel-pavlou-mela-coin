// Hand-built extruded Greek capitals (three r160 ships no TextGeometry). Glyphs live on a 7-unit cap height.
(function () {
  const P = (pts) => {
    const s = new THREE.Shape();
    pts.forEach(([x, y], i) => (i ? s.lineTo(x, y) : s.moveTo(x, y)));
    s.closePath();
    return s;
  };
  const H = (pts) => {
    const h = new THREE.Path();
    pts.forEach(([x, y], i) => (i ? h.lineTo(x, y) : h.moveTo(x, y)));
    h.closePath();
    return h;
  };
  const ring = (cx, cy, rx, ry, Ctor) => {
    const s = new Ctor();
    s.absellipse(cx, cy, rx, ry, 0, Math.PI * 2, false, 0);
    return s;
  };

  function glyph(ch) {
    switch (ch) {
      case "Δ": {
        const s = P([
          [0, 0],
          [5, 0],
          [2.5, 7],
        ]);
        s.holes.push(
          H([
            [1.55, 1.15],
            [3.45, 1.15],
            [2.5, 4.55],
          ]),
        );
        return [s, 5];
      }
      case "Α": {
        const s = P([
          [0, 0],
          [1.4, 0],
          [1.85, 1.6],
          [3.15, 1.6],
          [3.6, 0],
          [5, 0],
          [3.2, 7],
          [1.8, 7],
        ]);
        s.holes.push(
          H([
            [2.18, 2.8],
            [2.82, 2.8],
            [2.5, 4.5],
          ]),
        );
        return [s, 5];
      }
      case "Ν":
        return [
          P([
            [0, 0],
            [1.3, 0],
            [1.3, 4.5],
            [3.7, 0],
            [5, 0],
            [5, 7],
            [3.7, 7],
            [3.7, 2.5],
            [1.3, 7],
            [0, 7],
          ]),
          5,
        ];
      case "Ε":
        return [
          P([
            [0, 0],
            [4.6, 0],
            [4.6, 1.3],
            [1.4, 1.3],
            [1.4, 2.9],
            [4.1, 2.9],
            [4.1, 4.1],
            [1.4, 4.1],
            [1.4, 5.7],
            [4.6, 5.7],
            [4.6, 7],
            [0, 7],
          ]),
          4.6,
        ];
      case "Ι":
        return [
          P([
            [0, 0],
            [1.4, 0],
            [1.4, 7],
            [0, 7],
          ]),
          1.4,
        ];
      case "Γ":
        return [
          P([
            [0, 0],
            [1.4, 0],
            [1.4, 5.7],
            [4.4, 5.7],
            [4.4, 7],
            [0, 7],
          ]),
          4.4,
        ];
      case "Ο": {
        const s = ring(2.6, 3.5, 2.6, 3.5, THREE.Shape);
        s.holes.push(ring(2.6, 3.5, 1.25, 2.15, THREE.Path));
        return [s, 5.2];
      }
      case "Ρ": {
        const s = new THREE.Shape();
        s.moveTo(0, 0);
        s.lineTo(1.4, 0);
        s.lineTo(1.4, 2.6);
        s.lineTo(2.9, 2.6);
        s.bezierCurveTo(5.3, 2.6, 5.3, 7, 2.9, 7);
        s.lineTo(0, 7);
        s.closePath();
        const h = new THREE.Path();
        h.moveTo(1.4, 3.8);
        h.lineTo(2.8, 3.8);
        h.bezierCurveTo(3.95, 3.8, 3.95, 5.8, 2.8, 5.8);
        h.lineTo(1.4, 5.8);
        h.closePath();
        s.holes.push(h);
        return [s, 4.6];
      }
      default:
        return [null, 2.6];
    }
  }

  // A word as a group of letter meshes, centred on x, standing on y = 0, front face at +z.
  // Returns { g, letters: [{ m, x }] }; o: { cap (height), depth, mat, gap }
  function word(text, o) {
    const k = o.cap / 7;
    const gap = (o.gap === undefined ? 0.9 : o.gap) * k;
    const g = new THREE.Group();
    const letters = [];
    let x = 0;
    for (const ch of text) {
      const [shape, w] = glyph(ch);
      if (shape) {
        const geo = new THREE.ExtrudeGeometry(shape, {
          depth: o.depth / k,
          bevelEnabled: true,
          bevelThickness: 0.22,
          bevelSize: 0.16,
          bevelSegments: 3,
          curveSegments: 18,
        });
        geo.translate(-w / 2, 0, -o.depth / k / 2);
        geo.scale(k, k, k);
        const m = new THREE.Mesh(geo, o.mat);
        m.castShadow = m.receiveShadow = true;
        const pivot = new THREE.Group();
        pivot.add(m);
        pivot.position.x = x + (w * k) / 2;
        g.add(pivot);
        letters.push({ m: pivot, x: pivot.position.x, w: w * k });
      }
      x += w * k + gap;
    }
    const width = x - gap;
    letters.forEach((l) => {
      l.m.position.x -= width / 2;
      l.x -= width / 2;
    });
    return { g, letters, width };
  }

  window.Glyphs = { word };
})();
