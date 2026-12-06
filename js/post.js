// Post pipeline (no EffectComposer): scene -> MSAA half-float target with depth, then bloom (3 levels),
// half-res bokeh DOF + tilt-shift, quarter-res sun shafts, and a graded composite to the canvas.
(function () {
  const S = window.POST_SHADERS;

  function target(w, h, o) {
    return new THREE.WebGLRenderTarget(w, h, {
      type: THREE.HalfFloatType,
      minFilter: THREE.LinearFilter,
      magFilter: THREE.LinearFilter,
      depthBuffer: false,
      ...(o || {}),
    });
  }

  function pass(fs, uniforms) {
    return new THREE.ShaderMaterial({
      vertexShader: S.VS,
      fragmentShader: fs,
      uniforms,
      depthTest: false,
      depthWrite: false,
    });
  }

  const cocUniforms = () => ({
    tDepth: { value: null },
    uNear: { value: 0.1 },
    uFar: { value: 400 },
    uFocus: { value: 10 },
    uAperture: { value: 0 },
    uTilt: { value: 0 },
    uTiltY: { value: 0.45 },
  });

  function create(renderer, W, H) {
    const scene = target(W, H, { samples: 4, depthBuffer: true });
    scene.depthTexture = new THREE.DepthTexture(W, H, THREE.UnsignedIntType);
    scene.ignoreDepthForMultisampleCopy = false;
    const dof = target(W / 2, H / 2);
    const lv = [4, 8, 16].map((d) => [
      target(Math.round(W / d), Math.round(H / d)),
      target(Math.round(W / d), Math.round(H / d)),
    ]);
    const shafts = target(W / 4, H / 4);
    // lit: scene colour after ambient occlusion (and sub-frame accumulation); every later pass reads it.
    const lit = target(W, H);
    const accum = target(W, H);
    const aoA = target(W / 2, H / 2, { type: THREE.HalfFloatType });
    const aoB = target(W / 2, H / 2, { type: THREE.HalfFloatType });

    const prefilter = pass(S.PREFILTER, {
      tColor: { value: null },
      uTexel: { value: new THREE.Vector2(1 / W, 1 / H) },
      uThreshold: { value: 2.4 },
      uKnee: { value: 0.5 },
    });
    const blur = pass(S.BLUR, {
      tColor: { value: null },
      uDir: { value: new THREE.Vector2() },
    });
    const dofM = pass(S.DOF, {
      ...cocUniforms(),
      tColor: { value: lit.texture },
      uTexel: { value: new THREE.Vector2(1 / W, 1 / H) },
    });
    const shaftM = pass(S.SHAFTS, {
      tColor: { value: lit.texture },
      tDepth: { value: scene.depthTexture },
      uSun: { value: new THREE.Vector2(0.2, 0.8) },
      uAspect: { value: W / H },
    });
    const aoUniforms = () => ({
      tDepth: { value: scene.depthTexture },
      uProj: { value: new THREE.Matrix4() },
      uInvProj: { value: new THREE.Matrix4() },
    });
    const aoM = pass(S.AO, {
      ...aoUniforms(),
      uTexel: { value: new THREE.Vector2(1 / W, 1 / H) },
      uRadius: { value: 0.6 },
      uStrength: { value: 0.9 },
    });
    const aoBlur = pass(S.AOBLUR, {
      ...aoUniforms(),
      tAo: { value: null },
      uDir: { value: new THREE.Vector2() },
    });
    const aoApply = pass(S.AOAPPLY, {
      ...aoUniforms(),
      tColor: { value: null },
      tAo: { value: aoA.texture },
      uAoTexel: { value: new THREE.Vector2(2 / W, 2 / H) },
    });
    const accumM = pass(S.ACCUM, {
      tColor: { value: scene.texture },
      uW: { value: 1 },
    });
    accumM.blending = THREE.AdditiveBlending;
    accumM.transparent = true;
    const comp = pass(S.COMPOSITE, {
      ...cocUniforms(),
      tColor: { value: lit.texture },
      tDof: { value: dof.texture },
      tB1: { value: lv[0][0].texture },
      tB2: { value: lv[1][0].texture },
      tB3: { value: lv[2][0].texture },
      tShafts: { value: shafts.texture },
      uBloom: { value: 0.3 },
      uShafts: { value: 0 },
      uExposure: { value: 1 },
      uFlash: { value: 0 },
      uSeed: { value: 0 },
      uSat: { value: 1.22 },
      uContrast: { value: 0.5 },
      uVignette: { value: 0.8 },
    });

    const quadScene = new THREE.Scene();
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), comp);
    quad.frustumCulled = false;
    quadScene.add(quad);
    const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);

    function draw(mat, rt) {
      quad.material = mat;
      renderer.setRenderTarget(rt);
      renderer.render(quadScene, ortho);
    }

    function blurPair(pair) {
      const [a, b] = pair;
      blur.uniforms.tColor.value = a.texture;
      blur.uniforms.uDir.value.set(1 / a.width, 0);
      draw(blur, b);
      blur.uniforms.tColor.value = b.texture;
      blur.uniforms.uDir.value.set(0, 1 / a.height);
      draw(blur, a);
    }

    function bloomChain() {
      prefilter.uniforms.tColor.value = lit.texture;
      draw(prefilter, lv[0][0]);
      blurPair(lv[0]);
      for (let i = 1; i < lv.length; i++) {
        blur.uniforms.tColor.value = lv[i - 1][0].texture;
        blur.uniforms.uDir.value.set(
          0.5 / lv[i - 1][0].width,
          0.5 / lv[i - 1][0].height,
        );
        draw(blur, lv[i][0]);
        blurPair(lv[i]);
      }
    }

    function setCoc(mat, cam, p) {
      const u = mat.uniforms;
      u.tDepth.value = scene.depthTexture;
      u.uNear.value = cam.near;
      u.uFar.value = cam.far;
      u.uFocus.value = p.focus;
      u.uAperture.value = p.aperture;
      u.uTilt.value = p.tilt;
    }

    function ambientOcclusion(cam, src) {
      for (const m of [aoM, aoBlur, aoApply]) {
        m.uniforms.uProj.value.copy(cam.projectionMatrix);
        m.uniforms.uInvProj.value.copy(cam.projectionMatrixInverse);
      }
      draw(aoM, aoA);
      aoBlur.uniforms.tAo.value = aoA.texture;
      aoBlur.uniforms.uDir.value.set(2.0 / aoA.width, 0);
      draw(aoBlur, aoB);
      aoBlur.uniforms.tAo.value = aoB.texture;
      aoBlur.uniforms.uDir.value.set(0, 2.0 / aoA.height);
      draw(aoBlur, aoA);
      aoApply.uniforms.tColor.value = src;
      aoApply.uniforms.tAo.value = aoA.texture;
      draw(aoApply, lit);
    }

    // Motion blur: renderSub() draws one shutter sample into the scene target and adds it (weight w) to the
    // accumulator; the last sample drawn (the shutter centre) also supplies depth for AO and DOF.
    function renderSub(world, cam, w, first) {
      renderer.setRenderTarget(scene);
      renderer.render(world, cam);
      accumM.uniforms.uW.value = w;
      renderer.autoClear = false;
      if (first) {
        renderer.setRenderTarget(accum);
        renderer.clear();
      }
      draw(accumM, accum);
      renderer.autoClear = true;
    }

    // p: { focus, aperture, tilt, sun: {x, y, vis}, flash, exposure, t, fps }
    // accumulated: true when renderSub() filled `accum`; otherwise renders `world` straight into the scene target.
    function render(world, cam, p, accumulated) {
      if (!accumulated) {
        renderer.setRenderTarget(scene);
        renderer.render(world, cam);
      }
      ambientOcclusion(cam, accumulated ? accum.texture : scene.texture);
      bloomChain();
      setCoc(dofM, cam, p);
      const needDof = p.aperture > 0.5 || p.tilt > 0.02;
      if (needDof) draw(dofM, dof);
      const u = comp.uniforms;
      u.uShafts.value = p.sun && p.sun.vis > 0.01 ? 0.9 * p.sun.vis : 0;
      if (u.uShafts.value > 0) {
        shaftM.uniforms.uSun.value.set(p.sun.x, p.sun.y);
        draw(shaftM, shafts);
      }
      setCoc(comp, cam, needDof ? p : { ...p, aperture: 0, tilt: 0 });
      u.uExposure.value = p.exposure;
      u.uFlash.value = p.flash;
      u.uSat.value = p.sat === undefined ? 1.22 : p.sat;
      u.uContrast.value = p.contrast === undefined ? 0.5 : p.contrast;
      if (p.vignette !== undefined) u.uVignette.value = p.vignette;
      u.uSeed.value = Math.floor(p.t * (p.fps || 24)) * 0.618;
      draw(comp, null);
    }

    return { render, renderSub };
  }

  window.Post = { create };
})();
