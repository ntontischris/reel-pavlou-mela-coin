// Golden-hour sky dome: peach-to-cream gradient with an HDR sun disc (feeds bloom and shafts).
// Drawn first without depth writes, so sky pixels keep far-plane depth. update() follows the camera.
(function () {
  const VS = `varying vec3 vDir; void main(){ vDir = normalize(position);
    gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`;
  const FS = `
    uniform vec3 uSun, uTop, uHorizon, uLow; uniform float uDusk; varying vec3 vDir;
    void main(){
      vec3 d = normalize(vDir);
      float h = d.y;
      vec3 c = mix(uHorizon, uTop, smoothstep(0.0, 0.55, h));
      c = mix(c, uLow, smoothstep(0.0, -0.35, h));
      float s = max(dot(d, uSun), 0.0);
      c += vec3(1.0, 0.72, 0.42) * (pow(s, 8.0) * 0.35 + pow(s, 90.0) * 0.9);
      c += vec3(1.0, 0.9, 0.7) * smoothstep(0.99935, 0.99965, s) * 14.0;
      c *= mix(1.0, 0.72, uDusk);
      gl_FragColor = vec4(c, 1.0);
    }`;

  const lin = (hex) => new THREE.Color(hex);

  function build(scene, sunDir) {
    const mat = new THREE.ShaderMaterial({
      vertexShader: VS,
      fragmentShader: FS,
      side: THREE.BackSide,
      depthWrite: false,
      fog: false,
      uniforms: {
        uSun: { value: sunDir.clone().normalize() },
        uTop: { value: lin(0xf2a58f) },
        uHorizon: { value: lin(0xffe0bc) },
        uLow: { value: lin(0xf6c3a0) },
        uDusk: { value: 0 },
      },
    });
    const dome = new THREE.Mesh(new THREE.SphereGeometry(300, 48, 24), mat);
    dome.renderOrder = -10;
    dome.frustumCulled = false;
    scene.add(dome);
    const v = new THREE.Vector3();

    function update(camera, dusk) {
      dome.position.copy(camera.position);
      mat.uniforms.uDusk.value = dusk;
      v.copy(sunDir).multiplyScalar(250).add(camera.position).project(camera);
      const on = v.z < 1 && Math.abs(v.x) < 1.3 && Math.abs(v.y) < 1.3;
      return {
        x: (v.x + 1) / 2,
        y: (v.y + 1) / 2,
        vis: on ? 1 - Math.max(0, Math.abs(v.x) - 0.9) * 2.5 : 0,
      };
    }

    return { update, horizon: mat.uniforms.uHorizon.value, u: mat.uniforms };
  }

  window.Sky = { build };
})();
