// GLSL for the self-contained post pipeline (js/post.js): bloom chain, depth-of-field + tilt-shift,
// sun shafts and the final grade. Fullscreen-quad passes, linear HDR in, display-referred out.
(function () {
  const VS = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }`;

  // Shared: linear view depth and circle of confusion in full-res pixels.
  const COC = `
    uniform sampler2D tDepth; uniform float uNear, uFar, uFocus, uAperture, uTilt, uTiltY;
    float viewZ(vec2 uv){ float d = texture2D(tDepth, uv).r; float z = d * 2.0 - 1.0;
      return 2.0 * uNear * uFar / (uFar + uNear - z * (uFar - uNear)); }
    float cocAt(vec2 uv){ float z = viewZ(uv);
      float c = uAperture * clamp(abs(1.0 - uFocus / z), 0.0, 1.0);
      float band = smoothstep(0.10, 0.42, abs(uv.y - uTiltY));
      return max(c, uTilt * 14.0 * band); }`;

  const PREFILTER = `
    uniform sampler2D tColor; uniform vec2 uTexel; uniform float uThreshold, uKnee; varying vec2 vUv;
    void main(){
      vec3 c = 0.25 * (texture2D(tColor, vUv + uTexel * vec2(-1.0,-1.0)).rgb + texture2D(tColor, vUv + uTexel * vec2(1.0,-1.0)).rgb
        + texture2D(tColor, vUv + uTexel * vec2(-1.0,1.0)).rgb + texture2D(tColor, vUv + uTexel * vec2(1.0,1.0)).rgb);
      c = min(c, vec3(40.0));
      float br = max(c.r, max(c.g, c.b));
      float soft = clamp(br - uThreshold + uKnee, 0.0, 2.0 * uKnee);
      soft = soft * soft / (4.0 * uKnee + 1e-4);
      gl_FragColor = vec4(c * max(soft, br - uThreshold) / max(br, 1e-4), 1.0);
    }`;

  const BLUR = `
    uniform sampler2D tColor; uniform vec2 uDir; varying vec2 vUv;
    void main(){
      vec3 s = texture2D(tColor, vUv).rgb * 0.2270270270;
      s += (texture2D(tColor, vUv + uDir * 1.3846153846).rgb + texture2D(tColor, vUv - uDir * 1.3846153846).rgb) * 0.3162162162;
      s += (texture2D(tColor, vUv + uDir * 3.2307692308).rgb + texture2D(tColor, vUv - uDir * 3.2307692308).rgb) * 0.0702702703;
      gl_FragColor = vec4(s, 1.0);
    }`;

  // Gather bokeh at half res: golden-angle spiral, samples only count if their own blur reaches this pixel.
  const DOF = `
    uniform sampler2D tColor; uniform vec2 uTexel; varying vec2 vUv;
    ${COC}
    void main(){
      float R = cocAt(vUv);
      vec3 acc = texture2D(tColor, vUv).rgb; float wsum = 1.0;
      if (R > 0.75) {
        for (int i = 0; i < 22; i++) {
          float fi = float(i) + 0.5;
          float r = sqrt(fi / 22.0) * R;
          float a = fi * 2.39996323;
          vec2 uv = vUv + vec2(cos(a), sin(a)) * r * uTexel;
          float cr = cocAt(uv);
          float w = smoothstep(r - 1.5, r + 0.5, cr) + 0.02;
          acc += texture2D(tColor, uv).rgb * w; wsum += w;
        }
      }
      gl_FragColor = vec4(acc / wsum, R);
    }`;

  // Sun shafts: radial blur of bright sky pixels (depth = far plane) towards the sun's screen position.
  const SHAFTS = `
    uniform sampler2D tColor; uniform sampler2D tDepth; uniform vec2 uSun; uniform float uAspect; varying vec2 vUv;
    void main(){
      vec2 d = (uSun - vUv) / 40.0; vec2 uv = vUv; float decay = 1.0; vec3 acc = vec3(0.0);
      for (int i = 0; i < 40; i++) {
        uv += d;
        float sky = step(0.99999, texture2D(tDepth, uv).r);
        vec3 c = texture2D(tColor, uv).rgb;
        acc += max(c - 0.9, 0.0) * sky * decay;
        decay *= 0.955;
      }
      vec2 q = (vUv - uSun) * vec2(uAspect, 1.0);
      gl_FragColor = vec4(acc / 40.0 * exp(-dot(q, q) * 2.0), 1.0);
    }`;


  // ---- Ambient occlusion (half-res): hemisphere samples around the depth-reconstructed normal, then a
  // depth-aware blur, then a warm-tinted multiply on the scene colour before bloom. ----
  const VPOS = `
    uniform sampler2D tDepth; uniform mat4 uProj, uInvProj;
    vec3 viewPos(vec2 uv){ float d = texture2D(tDepth, uv).r;
      vec4 p = uInvProj * vec4(uv * 2.0 - 1.0, d * 2.0 - 1.0, 1.0); return p.xyz / p.w; }`;

  const AO = `
    ${VPOS}
    uniform vec2 uTexel; uniform float uRadius, uStrength; varying vec2 vUv;
    float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
    void main(){
      float d0 = texture2D(tDepth, vUv).r;
      if (d0 > 0.99999) { gl_FragColor = vec4(1.0); return; }
      vec3 P = viewPos(vUv);
      vec3 pl = viewPos(vUv - vec2(uTexel.x, 0.0)), pr = viewPos(vUv + vec2(uTexel.x, 0.0));
      vec3 pd = viewPos(vUv - vec2(0.0, uTexel.y)), pu = viewPos(vUv + vec2(0.0, uTexel.y));
      vec3 dx = abs(pl.z - P.z) < abs(pr.z - P.z) ? P - pl : pr - P;
      vec3 dy = abs(pd.z - P.z) < abs(pu.z - P.z) ? P - pd : pu - P;
      vec3 N = normalize(cross(dx, dy));
      if (dot(N, P) > 0.0) N = -N;
      vec3 T = normalize(abs(N.y) < 0.9 ? cross(N, vec3(0.0, 1.0, 0.0)) : cross(N, vec3(1.0, 0.0, 0.0)));
      vec3 B = cross(N, T);
      float rot = ign(gl_FragCoord.xy) * 6.2831853;
      float occ = 0.0;
      for (int i = 0; i < 12; i++) {
        float u = (float(i) + 0.5) / 12.0;
        float phi = float(i) * 2.39996323 + rot;
        float sinT = sqrt(u);
        vec3 dir = T * cos(phi) * sinT + B * sin(phi) * sinT + N * sqrt(1.0 - u);
        vec3 S = P + N * 0.07 + dir * uRadius * mix(0.25, 1.0, u);
        vec4 cs = uProj * vec4(S, 1.0);
        vec2 suv = cs.xy / cs.w * 0.5 + 0.5;
        float sz = viewPos(suv).z;
        float inRange = smoothstep(0.0, 1.0, uRadius / max(abs(P.z - sz), 1e-3));
        occ += (sz >= S.z + 0.06 ? 1.0 : 0.0) * inRange;
      }
      float fade = 1.0 - smoothstep(35.0, 80.0, -P.z);
      gl_FragColor = vec4(clamp(1.0 - uStrength * fade * occ / 12.0, 0.0, 1.0), 0.0, 0.0, 1.0);
    }`;

  const AOBLUR = `
    ${VPOS}
    uniform sampler2D tAo; uniform vec2 uDir; varying vec2 vUv;
    void main(){
      float zc = viewPos(vUv).z; float acc = 0.0, ws = 0.0;
      for (int i = -3; i <= 3; i++) {
        vec2 uv = vUv + uDir * float(i);
        float w = exp(-abs(viewPos(uv).z - zc) * 6.0) * (1.0 - abs(float(i)) * 0.18);
        acc += texture2D(tAo, uv).r * w; ws += w;
      }
      gl_FragColor = vec4(acc / max(ws, 1e-4), 0.0, 0.0, 1.0);
    }`;

  // Depth-aware upsample of the half-res AO: the four nearest AO texels are weighted by bilinear distance and by
  // how close their depth is to this pixel's, so occlusion never smears across silhouettes (no stair-steps).
  const AOAPPLY = `
    ${VPOS}
    uniform sampler2D tColor, tAo; uniform vec2 uAoTexel; varying vec2 vUv;
    void main(){
      vec3 c = texture2D(tColor, vUv).rgb;
      float z0 = viewPos(vUv).z;
      vec2 p = vUv / uAoTexel - 0.5; vec2 b = floor(p), f = p - b;
      float acc = 0.0, ws = 0.0;
      for (int i = 0; i < 4; i++) {
        vec2 o = vec2(float(i - (i / 2) * 2), float(i / 2));
        vec2 uv = (b + o + 0.5) * uAoTexel;
        float w = (o.x > 0.5 ? f.x : 1.0 - f.x) * (o.y > 0.5 ? f.y : 1.0 - f.y);
        w *= exp(-abs(viewPos(uv).z - z0) * 10.0 / max(-z0, 1.0) * 4.0) + 1e-3;
        acc += texture2D(tAo, uv).r * w; ws += w;
      }
      float ao = acc / ws;
      gl_FragColor = vec4(c * pow(vec3(clamp(ao, 0.02, 1.0)), vec3(1.0, 1.1, 1.22)), 1.0);
    }`;

  // Sub-frame accumulation for motion blur: adds colour * uW (alpha carries the weight through additive blend).
  const ACCUM = `
    uniform sampler2D tColor; uniform float uW; varying vec2 vUv;
    void main(){ gl_FragColor = vec4(texture2D(tColor, vUv).rgb, uW); }`;

  const COMPOSITE = `
    uniform sampler2D tColor, tDof, tB1, tB2, tB3, tShafts;
    uniform float uBloom, uShafts, uExposure, uFlash, uSeed, uSat, uContrast, uVignette;
    varying vec2 vUv;
    ${COC}
    float shoulder(float x){ const float k = 0.72; return x < k ? x : k + (1.0 - k) * (1.0 - exp(-(x - k) / (1.0 - k))); }
    float hash(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + uSeed) * 43758.5453); }
    void main(){
      vec3 sharp = texture2D(tColor, vUv).rgb;
      vec4 dof = texture2D(tDof, vUv);
      float coc = cocAt(vUv);
      vec3 c = mix(sharp, dof.rgb, smoothstep(0.6, 2.2, coc));
      vec3 bloom = texture2D(tB1, vUv).rgb * 0.5 + texture2D(tB2, vUv).rgb * 0.8 + texture2D(tB3, vUv).rgb * 1.1;
      c += bloom * uBloom + texture2D(tShafts, vUv).rgb * uShafts;
      c *= uExposure * (1.0 + uFlash * 0.4);
      c = vec3(shoulder(c.r), shoulder(c.g), shoulder(c.b));
      c = pow(max(c, 0.0), vec3(1.0 / 2.2));
      c = max(c - 0.07, 0.0) / 0.93;
      float l = dot(c, vec3(0.2126, 0.7152, 0.0722));
      c = mix(vec3(l), c, uSat);
      c = mix(c, c * c * (3.0 - 2.0 * c), uContrast);
      // greens: olive -> sage (cooler, a touch greyer), so the ground sits in the peach/sage palette
      float gd = smoothstep(0.0, 0.14, c.g - max(c.r * 0.97, c.b));
      c += vec3(-0.045, -0.008, 0.03) * gd;
      c = mix(c, vec3(dot(c, vec3(0.2126, 0.7152, 0.0722))), gd * 0.14);
      c += vec3(0.025, 0.006, -0.012) * (1.0 - l) * (1.0 - l);
      c *= mix(vec3(1.0), vec3(1.03, 1.0, 0.95), smoothstep(0.5, 1.0, l));
      vec2 v = (vUv - vec2(0.5, 0.52)) * vec2(0.95, 1.15);
      c *= mix(vec3(0.74, 0.62, 0.58), vec3(1.0), mix(1.0, smoothstep(0.92, 0.32, length(v)), uVignette));
      c = mix(c, vec3(1.0, 0.97, 0.9), uFlash * 0.28);
      c += (hash(gl_FragCoord.xy) - 0.5) * 0.028;
      gl_FragColor = vec4(clamp(c, 0.0, 1.0), 1.0);
    }`;

  window.POST_SHADERS = { VS, PREFILTER, BLUR, DOF, SHAFTS, AO, AOBLUR, AOAPPLY, ACCUM, COMPOSITE };
})();
