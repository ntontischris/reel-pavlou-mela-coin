// Runs inside the reel page. Records the three.js scene for Blender: geometry, materials and textures once
// (header), then per frame only what changed (transforms, visibility, material colours, instances, points,
// camera, lights, tint/mood). All poses come from World.pose(t), so timing matches the HyperFrames render.
(function () {
  const W = window.World;
  const S = W.scene;
  const cam = W.camera;
  const r4 = (v) => Math.round(v * 1e4) / 1e4;
  const arr = (a) => Array.from(a, r4);

  const b64 = (ta) => {
    const u = new Uint8Array(ta.buffer, ta.byteOffset, ta.byteLength);
    let s = "";
    for (let i = 0; i < u.length; i += 0x8000)
      s += String.fromCharCode.apply(null, u.subarray(i, i + 0x8000));
    return btoa(s);
  };

  // ---------- header: textures, geometries, materials, objects ----------
  const texs = new Map(),
    geos = new Map(),
    mats = new Map(),
    objs = [];

  function tex(t) {
    if (!t || !t.image) return null;
    if (!texs.has(t.uuid)) {
      const img = t.image;
      const c = document.createElement("canvas");
      c.width = img.width;
      c.height = img.height;
      c.getContext("2d").drawImage(img, 0, 0);
      texs.set(t.uuid, {
        id: t.uuid,
        png: c.toDataURL("image/png"),
        flipY: t.flipY,
      });
    }
    return t.uuid;
  }

  function geo(g) {
    if (!geos.has(g.uuid)) {
      const a = g.attributes;
      const pick = (k) =>
        a[k]
          ? { n: a[k].itemSize, b: b64(new Float32Array(a[k].array)) }
          : null;
      geos.set(g.uuid, {
        id: g.uuid,
        pos: pick("position"),
        nrm: pick("normal"),
        uv: pick("uv"),
        col: pick("color"),
        idx: g.index ? b64(new Uint32Array(g.index.array)) : null,
        groups: g.groups.map((x) => [x.start, x.count, x.materialIndex || 0]),
      });
    }
    return g.uuid;
  }

  function mat(m) {
    if (!mats.has(m.uuid))
      mats.set(m.uuid, {
        id: m.uuid,
        type: m.type,
        map: tex(m.map),
        noGrey: !!m.userData.noGrey,
        kind: m.userData.kind || null,
        vertexColors: !!m.vertexColors,
        transparent: !!m.transparent,
        additive: m.blending === THREE.AdditiveBlending,
        side: m.side,
        metal: m.metalness ?? 0,
        clearcoat: m.clearcoat ?? 0,
        size: m.size ?? null,
      });
    return m.uuid;
  }

  const kindOf = (o) =>
    o.isInstancedMesh
      ? "inst"
      : o.isMesh
        ? "mesh"
        : o.isSprite
          ? "sprite"
          : o.isPoints
            ? "points"
            : null;

  function register() {
    S.traverse((o) => {
      const kind = kindOf(o);
      if (!kind) return;
      const ms = [].concat(o.material);
      if (ms[0].isShaderMaterial) return; // sky dome: rebuilt as Blender world
      o.userData.xid = objs.length;
      objs.push({
        id: objs.length,
        name: o.name || `${kind}_${objs.length}`,
        kind,
        geo: o.geometry ? geo(o.geometry) : null,
        mats: ms.map(mat),
        count: o.count ?? null,
        shadow: !!o.castShadow,
        proto: o.userData.proto || null,
        skip: !!o.userData.skip,
      });
    });
    return {
      fps: 30,
      size: [1080, 1920],
      viewOffsetY: 110,
      textures: [...texs.values()],
      geometries: [...geos.values()],
      materials: [...mats.values()],
      objects: objs,
    };
  }

  // ---------- per frame ----------
  const last = new Map();
  const changed = (key, val) => {
    const s = typeof val === "string" ? val : JSON.stringify(val);
    if (last.get(key) === s) return false;
    last.set(key, s);
    return true;
  };
  let tint = null;
  const setTint = window.Tint.set;
  window.Tint.set = (c) => {
    tint = c;
    setTint(c);
  };

  function instances(o) {
    const out = [];
    const m = o.instanceMatrix.array;
    const c = o.instanceColor ? o.instanceColor.array : null;
    for (let i = 0; i < o.count; i++) {
      const e = m.subarray(i * 16, i * 16 + 16);
      if (Math.abs(e[0]) + Math.abs(e[5]) + Math.abs(e[10]) < 1e-5) continue;
      out.push(i, ...e, ...(c ? c.subarray(i * 3, i * 3 + 3) : [1, 1, 1]));
    }
    return b64(new Float32Array(out)); // stride 20: index, matrix(16), rgb
  }

  function points(o) {
    const p = o.geometry.attributes.position.array;
    const c = o.geometry.attributes.color
      ? o.geometry.attributes.color.array
      : null;
    const out = [];
    for (let i = 0; i < p.length / 3; i++) {
      const k = c ? c[i * 3] + c[i * 3 + 1] + c[i * 3 + 2] : 1;
      if (k < 0.01 || p[i * 3 + 1] < -50) continue;
      out.push(
        p[i * 3],
        p[i * 3 + 1],
        p[i * 3 + 2],
        ...(c ? c.subarray(i * 3, i * 3 + 3) : [1, 1, 1]),
      );
    }
    return b64(new Float32Array(out)); // stride 6: xyz, rgb
  }

  function walk(o, vis, f) {
    const v = vis && o.visible;
    const id = o.userData.xid;
    if (id !== undefined) {
      const st = v ? arr(o.matrixWorld.elements) : 0;
      if (changed(`x${id}`, st)) f.x[id] = st;
      if (v && o.isInstancedMesh) {
        const d = instances(o);
        if (changed(`i${id}`, d)) f.inst[id] = d;
      }
      if (v && o.isPoints) {
        const d = points(o);
        if (changed(`p${id}`, d)) f.pts[id] = d;
      }
      [].concat(o.material).forEach((m) => {
        const ms = [
          m.color ? m.color.getHex() : 0,
          m.emissive ? m.emissive.getHex() : 0,
          r4(m.emissiveIntensity ?? 0),
          r4(m.opacity),
          r4(m.roughness ?? 1),
          r4(m.envMapIntensity ?? 1),
        ];
        if (changed(`m${m.uuid}`, ms)) f.m[m.uuid] = ms;
      });
    }
    o.children.forEach((ch) => walk(ch, v, f));
  }

  const light = (l) => ({
    p: arr(l.position.toArray()),
    t: l.target ? arr(l.target.position.toArray()) : null,
    c: l.color.getHex(),
    g: l.groundColor ? l.groundColor.getHex() : null,
    i: r4(l.intensity),
  });

  function frame(i) {
    const t = i / 30;
    W.pose(t);
    S.updateMatrixWorld(true);
    const c = window.Cam.at(t);
    const S7 = window.Story;
    const f = { f: i, x: {}, inst: {}, pts: {}, m: {} };
    walk(S, true, f);
    f.cam = {
      p: arr(cam.position.toArray()),
      q: arr(cam.quaternion.toArray()),
      fov: r4(cam.fov),
      focus: r4(c.focus),
      ap: r4(c.aperture),
      tilt: r4(c.tilt),
    };
    const L = W.lights;
    f.light = {
      sun: light(L.sun),
      hemi: light(L.hemi),
      fill: light(L.fill),
      spot: light(L.spot),
    };
    f.fog = S.fog
      ? [S.fog.color.getHex(), r4(S.fog.near), r4(S.fog.far)]
      : null;
    f.mood = { v: r4(S7.voidW(t)), w: r4(S7.warm(t)), lit: r4(S7.lit(t)) };
    f.tint = tint && {
      all: r4(tint.all),
      wave: arr(tint.wave),
      ring: r4(tint.ring),
      rev: tint.rev.map(arr),
    };
    f.flash = r4(window.Cam.flash(t));
    return JSON.stringify(f);
  }

  window.__cap = { register: () => JSON.stringify(register()), frame };
})();
