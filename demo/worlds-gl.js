// Drawing layer for the 3D view: a small WebGL2 renderer, with no library, so it also runs from file://.
// It draws three things: lines of constant width, soft points and closed bodies. It knows nothing about recommendations.
(function () {
  "use strict";
  // One organism for every track. th is the angle around it and v runs from its foot (-1) to its top (1).
  // Danceability gives the regular lobes, energy the irregular swelling and its speed. The seed only turns the pattern.
  const COMMON = `#version 300 es
  precision highp float;
  uniform mat4 u_vp; uniform vec3 u_at, u_size, u_eye; uniform int u_mode;
  uniform float u_time, u_energy, u_dance, u_lobes, u_beat, u_seed, u_level;
  float wave(vec3 p) {
    p += u_seed * vec3(1.7, 2.3, .9);
    float a = sin(p.x * 1.7 + 1.3 * sin(p.y * 1.1 + p.z * .7)) + sin(p.y * 2.1 + 1.1 * sin(p.z * 1.5 - p.x * .6)) + sin(p.z * 1.9 + 1.2 * sin(p.x * 1.2 + p.y * .8));
    float b = sin(p.x * 3.7 + p.y * 2.1) * sin(p.z * 3.3 - p.y * 1.9);
    return a * .27 + b * .22;
  }
  vec3 body(float th, float v) {
    float prof = pow(max(1. - v * v, 0.), .43);
    vec3 dir = vec3(cos(th) * prof, v, sin(th) * prof);
    float n = u_energy * u_energy * .4 * wave(dir * (.9 + 1.1 * u_energy) + vec3(0., u_time * u_energy * .55, 0.));
    float lobe = u_dance * .42 * cos(u_lobes * th + v * 2.4) * prof;
    float r = prof * max(.14, .84 + lobe + n);
    return vec3(r * cos(th), v * 1.14 + n * .22, r * sin(th));
  }
  vec3 place(vec4 a) {
    if (u_mode == 1) return body(a.x, a.y);
    if (u_mode == 2) { // energy: a field whose height is the value and whose swell grows with it
      float n = wave(vec3(a.x * (1.1 + 1.6 * u_energy), u_time * (.15 + u_energy * .8), a.z * (1.1 + 1.6 * u_energy)));
      return vec3(a.x, u_level + n * .3 * u_energy, a.z);
    }
    if (u_mode == 3) { // rhythm: a new ring leaves the centre on every beat, with the lobes of danceability
      float r = (a.y + fract(u_time * u_beat)) / 12.;
      float k = r * 1.75 * (1. + u_dance * .42 * cos(u_lobes * a.x) * smoothstep(0., .25, r));
      return vec3(k * cos(a.x), .28 * exp(-r * 5.), k * sin(a.x));
    }
    return a.xyz;
  }
  float beat(vec4 a) { return pow(.5 + .5 * cos(6.2832 * (a.y * 1.1 - u_time * u_beat)), 6.); }
  `;
  const LINE_V = COMMON + `
  layout(location=0) in vec4 a0; layout(location=1) in vec4 b0; layout(location=2) in vec4 a1; layout(location=3) in vec4 b1;
  uniform vec2 u_res; uniform float u_width, u_alpha; uniform vec4 u_tint; uniform vec2 u_mask;
  out vec4 col; out float side;
  float shade(vec4 a, vec3 p) {
    float s = 1.;
    if (u_mode == 1) { vec3 q = p * vec3(1., .55, 1.); s = mix(.13, 1., smoothstep(-.35, .55, dot(normalize(q + 1e-5), normalize(u_eye - u_at)))) * (.62 + .75 * beat(a)); }
    if (u_mode == 3) { float r = (a.y + fract(u_time * u_beat)) / 12.; s = smoothstep(0., .06, r) * (1. - smoothstep(.55, 1., r)); }
    if (u_mode == 4) s = .3 + .7 * smoothstep(.55, 1., fract(a.w * 3. - u_time * .35));
    if (u_mask.x != 0.) s *= (p.x * u_mask.x >= 0. && -p.z * u_mask.y >= 0.) ? 1. : .13;
    return s;
  }
  void main() {
    int id = gl_VertexID; float end = float(id / 2), sd = float(id % 2) * 2. - 1.;
    vec3 p0 = place(a0), p1 = place(a1);
    vec4 c0 = u_vp * vec4(u_at + u_size * p0, 1.), c1 = u_vp * vec4(u_at + u_size * p1, 1.);
    if (b0.a < 0. || c0.w < 1e-4 || c1.w < 1e-4) { gl_Position = vec4(2., 2., 2., 1.); return; }
    vec2 s0 = c0.xy / c0.w * u_res, s1 = c1.xy / c1.w * u_res, d = s1 - s0; float len = length(d);
    vec2 n = len > 1e-4 ? vec2(-d.y, d.x) / len : vec2(0., 1.);
    vec4 c = end < .5 ? c0 : c1;
    c.xy += n * sd * (u_width + 1.) / u_res * c.w;
    gl_Position = c; side = sd * (u_width + 1.);
    vec4 b = end < .5 ? b0 : vec4(b1.rgb, abs(b1.a));
    col = vec4(mix(b.rgb, u_tint.rgb, u_tint.a), b.a * u_alpha * shade(end < .5 ? a0 : a1, end < .5 ? p0 : p1));
  }`;
  const LINE_F = `#version 300 es
  precision highp float; in vec4 col; in float side; uniform float u_width; out vec4 o;
  void main() { float k = clamp(u_width + .5 - abs(side), 0., 1.) * min(1., u_width + .35); o = vec4(col.rgb, col.a * k); }`;
  const FILL_V = COMMON + `
  layout(location=0) in vec4 a0; layout(location=1) in vec4 b0; out vec3 nor; out vec3 pos; out float up;
  void main() {
    vec3 p = place(a0); up = a0.y;
    if (u_mode == 1) { float e = .02; vec3 t = body(a0.x + e, a0.y) - p, s = body(a0.x, a0.y + (a0.y > 0. ? -e : e)) - p; nor = cross(t, s) * (a0.y > 0. ? 1. : -1.); if (dot(nor, p) < 0.) nor = -nor; } else nor = vec3(0., 1., 0.);
    pos = u_at + u_size * p; gl_Position = u_vp * vec4(pos, 1.);
  }`;
  const FILL_F = `#version 300 es
  precision highp float; in vec3 nor; in vec3 pos; in float up; uniform vec3 u_eye; uniform vec4 u_tint; uniform vec3 u_ground; uniform float u_alpha, u_rim; out vec4 o;
  void main() {
    vec3 n = normalize(nor + 1e-6), v = normalize(u_eye - pos); float f = pow(1. - abs(dot(n, v)), 2.2), l = max(0., dot(n, normalize(vec3(-.45, .8, .4))));
    o = vec4(mix(u_ground, u_tint.rgb, u_rim * (.1 + .3 * l * l + .75 * f)), u_alpha);
  }`;
  const DOT_V = COMMON + `
  layout(location=0) in vec4 a0; layout(location=1) in vec4 b0; uniform float u_width, u_alpha; uniform vec4 u_tint; uniform vec2 u_mask; out vec4 col;
  void main() {
    vec3 p = place(a0); gl_Position = u_vp * vec4(u_at + u_size * p, 1.); gl_PointSize = u_width * a0.w + 1.;
    float s = u_mask.x != 0. && !(p.x * u_mask.x >= 0. && -p.z * u_mask.y >= 0.) ? .15 : 1.;
    col = vec4(mix(b0.rgb, u_tint.rgb, u_tint.a), b0.a * u_alpha * s);
  }`;
  const DOT_F = `#version 300 es
  precision highp float; in vec4 col; out vec4 o; void main() { float d = length(gl_PointCoord - .5) * 2.; o = vec4(col.rgb, col.a * (1. - smoothstep(.55, 1., d))); }`;

  function program(gl, vs, fs) {
    const p = gl.createProgram();
    for (const [type, src] of [[gl.VERTEX_SHADER, vs], [gl.FRAGMENT_SHADER, fs]]) {
      const s = gl.createShader(type); gl.shaderSource(s, src); gl.compileShader(s);
      if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(s));
      gl.attachShader(p, s);
    }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p));
    const u = {}, n = gl.getProgramParameter(p, gl.ACTIVE_UNIFORMS);
    for (let i = 0; i < n; i++) { const a = gl.getActiveUniform(p, i); u[a.name] = [gl.getUniformLocation(p, a.name), a.type]; }
    return { p, u };
  }

  // Collects vertices: four numbers for the place and four for the colour.
  function shape() {
    const data = [];
    return {
      data,
      path(points, colour, alpha = 1) { points.forEach((p, i) => data.push(p[0], p[1], p[2], p[3] === undefined ? i / (points.length - 1) : p[3], ...(p[4] || colour), i === points.length - 1 ? -alpha : alpha)); return this; },
      dot(p, size, colour, alpha = 1) { data.push(p[0], p[1], p[2], size, ...colour, alpha); return this; }
    };
  }

  function create(canvas) {
    const gl = canvas.getContext("webgl2", { antialias: true, alpha: false, powerPreference: "high-performance", failIfMajorPerformanceCaveat: !/[?&]view=3d/.test(location.search) });
    if (!gl) return null;
    const line = program(gl, LINE_V, LINE_F), fill = program(gl, FILL_V, FILL_F), dots = program(gl, DOT_V, DOT_F);
    let frame = {}, alive = 0;
    gl.enable(gl.BLEND); gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE); gl.enable(gl.DEPTH_TEST); gl.depthFunc(gl.LEQUAL);

    function mesh(kind, data, index) {
      const vao = gl.createVertexArray(), vbo = gl.createBuffer(), F = new Float32Array(data), n = F.length / 8; let ibo = null;
      gl.bindVertexArray(vao); gl.bindBuffer(gl.ARRAY_BUFFER, vbo); gl.bufferData(gl.ARRAY_BUFFER, F, gl.STATIC_DRAW);
      for (let i = 0; i < (kind === "line" ? 4 : 2); i++) { gl.enableVertexAttribArray(i); gl.vertexAttribPointer(i, 4, gl.FLOAT, false, 32, i * 16); if (kind === "line") gl.vertexAttribDivisor(i, 1); }
      if (index) { ibo = gl.createBuffer(); gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ibo); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint32Array(index), gl.STATIC_DRAW); }
      gl.bindVertexArray(null); alive++;
      return { kind, vao, count: index ? index.length : kind === "line" ? n - 1 : n, index: !!index, free() { gl.deleteVertexArray(vao); gl.deleteBuffer(vbo); if (ibo) gl.deleteBuffer(ibo); alive--; } };
    }
    const DEFAULTS = { u_mode: 0, u_at: [0, 0, 0], u_size: [1, 1, 1], u_energy: 0, u_dance: 0, u_lobes: 5, u_beat: 0, u_seed: 0, u_level: 0, u_alpha: 1, u_width: 1, u_tint: [1, 1, 1, 0], u_mask: [0, 0], u_rim: 1 };
    // One draw call. "set" holds the values that differ from the defaults.
    function draw(m, set, part = 1) {
      if (!m || !m.count || set.u_alpha === 0) return;
      const pr = m.kind === "line" ? line : m.kind === "fill" ? fill : dots, all = { ...DEFAULTS, ...frame, ...set };
      if (m.kind !== "fill") all.u_width *= frame.ratio;
      gl.useProgram(pr.p);
      for (const k in pr.u) {
        const [at, type] = pr.u[k], v = all[k]; if (v === undefined) continue;
        if (type === gl.FLOAT) gl.uniform1f(at, v); else if (type === gl.INT) gl.uniform1i(at, v); else if (type === gl.FLOAT_VEC2) gl.uniform2fv(at, v); else if (type === gl.FLOAT_VEC3) gl.uniform3fv(at, v); else if (type === gl.FLOAT_VEC4) gl.uniform4fv(at, v); else gl.uniformMatrix4fv(at, false, v);
      }
      gl.depthMask(m.kind === "fill" && !set.glass); gl.bindVertexArray(m.vao);
      const count = Math.round(m.count * part);
      if (m.kind === "line") gl.drawArraysInstanced(gl.TRIANGLE_STRIP, 0, 4, count);
      else if (m.kind === "fill") gl.drawElements(gl.TRIANGLES, count, gl.UNSIGNED_INT, 0);
      else gl.drawArrays(gl.POINTS, 0, count);
      api.calls++;
    }
    const api = {
      gl, mesh, draw, calls: 0, get meshes() { return alive; },
      begin(values, ground) {
        frame = { ...values, u_ground: ground, u_res: [canvas.width, canvas.height] }; api.calls = 0;
        gl.viewport(0, 0, canvas.width, canvas.height); gl.depthMask(true); gl.clearColor(...ground, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      }
    };
    return api;
  }

  // Camera: turns around a target. "shift" moves the picture sideways to leave room for the list.
  function camera(target, yaw, pitch, dist, aspect, shift, lift) {
    const cp = Math.cos(pitch), eye = [target[0] + dist * cp * Math.sin(yaw), target[1] + dist * Math.sin(pitch), target[2] + dist * cp * Math.cos(yaw)];
    const norm = v => { const l = Math.hypot(...v) || 1; return v.map(x => x / l); }, cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]], dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
    const z = norm([eye[0] - target[0], eye[1] - target[1], eye[2] - target[2]]), x = norm(cross([0, 1, 0], z)), y = cross(z, x);
    const view = [x[0], y[0], z[0], 0, x[1], y[1], z[1], 0, x[2], y[2], z[2], 0, -dot(x, eye), -dot(y, eye), -dot(z, eye), 1];
    const f = 1 / Math.tan(.36), near = dist * .04, far = dist + 14, P = [f / aspect, 0, 0, 0, 0, f, 0, 0, -shift, -lift, (far + near) / (near - far), -1, 0, 0, 2 * far * near / (near - far), 0];
    const M = new Float32Array(16);
    for (let c = 0; c < 4; c++) for (let r = 0; r < 4; r++) for (let k = 0; k < 4; k++) M[c * 4 + r] += P[k * 4 + r] * view[c * 4 + k];
    return { M, eye };
  }
  window.WorldsGL = { create, shape, camera };
})();
