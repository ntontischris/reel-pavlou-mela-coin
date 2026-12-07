// Colour-wave shader patch: every lit material renders desaturated except inside the colour regions —
// a wave sphere from the flipping coin (limited to the main-street band), three radial hood reveals,
// and a global amount for the finale. Materials flagged userData.noGrey keep their colour.
(function () {
  const U = {
    uColAll: { value: 0 },
    uWave: { value: new THREE.Vector4(0, 0, 0, 0) },
    uBand: { value: 11 },
    uRev: {
      value: [new THREE.Vector4(), new THREE.Vector4(), new THREE.Vector4()],
    },
    uRing: { value: 0 },
    uNight: { value: 0 },
  };

  const VERT_HEAD = "varying vec3 vWPos;\n";
  const VERT_BODY = `
    #ifdef USE_INSTANCING
      vWPos = (modelMatrix * instanceMatrix * vec4(transformed, 1.0)).xyz;
    #else
      vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
    #endif
  `;
  const FRAG_HEAD = `
    varying vec3 vWPos;
    uniform float uColAll;
    uniform vec4 uWave;
    uniform float uBand;
    uniform vec4 uRev[3];
    uniform float uRing;
    uniform float uNight;
  `;
  const FRAG_BODY = `
    {
      float d0 = distance(vWPos, uWave.xyz);
      float band = 1.0 - smoothstep(uBand, uBand + 3.0, abs(vWPos.z));
      float col = max(uColAll, (1.0 - smoothstep(uWave.w - 2.5, uWave.w, d0)) * band * step(0.01, uWave.w));
      for (int i = 0; i < 3; i++) {
        float d = distance(vWPos.xz, uRev[i].xy);
        col = max(col, (1.0 - smoothstep(uRev[i].z - 4.0, uRev[i].z, d)) * step(0.01, uRev[i].z));
      }
      // blue hour: lit windows and lamps keep their warm emissive colour inside the grey world
      vec3 glow = totalEmissiveRadiance * uNight;
      vec3 base = max(gl_FragColor.rgb - glow, 0.0);
      float l = dot(base, vec3(0.299, 0.587, 0.114));
      vec3 grey = vec3(l) * mix(vec3(0.93, 0.97, 1.05), vec3(0.6, 0.76, 1.3), uNight);
      gl_FragColor.rgb = mix(grey, base, col) + glow;
      float ring = exp(-pow((d0 - uWave.w) / 1.4, 2.0)) * band * step(0.01, uWave.w);
      gl_FragColor.rgb += vec3(1.0, 0.72, 0.3) * ring * uRing;
    }
  `;

  function patch(m) {
    if (m.userData.noGrey || m.userData.tinted) return;
    if (!m.isMeshStandardMaterial) return;
    m.userData.tinted = true;
    m.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, U);
      sh.vertexShader =
        VERT_HEAD +
        sh.vertexShader.replace(
          "#include <project_vertex>",
          "#include <project_vertex>\n" + VERT_BODY,
        );
      sh.fragmentShader =
        FRAG_HEAD +
        sh.fragmentShader.replace(
          "#include <opaque_fragment>",
          "#include <opaque_fragment>\n" + FRAG_BODY,
        );
    };
    m.customProgramCacheKey = () => "tint";
    m.needsUpdate = true;
  }

  function apply(scene) {
    scene.traverse((o) => {
      if (!o.isMesh) return;
      [].concat(o.material).forEach(patch);
    });
  }

  // c: { all, wave: [x, y, z, r], ring, rev: [[x, z, r] x3] }
  function set(c) {
    U.uColAll.value = c.all;
    U.uWave.value.set(...c.wave);
    U.uRing.value = c.ring;
    U.uNight.value = c.night || 0;
    c.rev.forEach((r, i) => U.uRev.value[i].set(r[0], r[1], r[2], 0));
  }

  window.Tint = { apply, set, patch };
})();
