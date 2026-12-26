/* hl-nd.js: your posts as a landscape (window.HLand), built on the New Dawn stage (nd-stage.js, three.js r158).
   One hill per post: left to right = time, front to back = topic lane, height = a number you measured (views, engagement
   rate or comments; straight scale from zero), colour = topic. A thin gold line runs round every hill at each step of
   the scale, like the contour lines on a map. The three highest carry a flag. Posts without that number lie flat.
     HLand.show(el, json, onPick) -> handle {select(i), measure(key), dispose()}
     json = {posts: [{i, t (ms), lane, v: {views, rate, comments}, h}], lanes: [{name, color}], measure, from, to}
   The still version (an SVG with the same hills) is always drawn first, and stays when there is no WebGL. */
(function () {
  'use strict';
  if (window.HLand) return;
  var LANE = 2.15, TOP = 3.5, SX = 0.34, SZ = 0.5;
  function css(el, name, fb) { return getComputedStyle(el).getPropertyValue(name).trim() || fb; }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function nice(max) {   // a round step that gives 4 to 8 lines
    if (!(max > 0)) return 1;
    var s = Math.pow(10, Math.floor(Math.log10(max / 4))); return [1, 2, 2.5, 5, 10].map(function (k) { return k * s; }).filter(function (x) { return max / x <= 7; })[0] || 10 * s;
  }
  function months(d) {
    var out = [], a = new Date(d.from), m = new Date(a.getFullYear(), a.getMonth() + 1, 1), n = 0;
    while (+m < d.to && n++ < 24) { out.push({ t: +m, l: m.toLocaleDateString(undefined, { month: 'short' }) }); m = new Date(m.getFullYear(), m.getMonth() + 1, 1); }
    return out;
  }
  function val(p, k) { var x = p.v && p.v[k]; return typeof x === 'number' && x > 0 ? x : 0; }
  function peak(d) { return Math.max.apply(null, d.posts.map(function (p) { return val(p, d.measure); }).concat([0])); }
  function tx(d, t) { return (t - d.from) / Math.max(1, d.to - d.from); }

  /* ---------------------------------------------------------------- the still version: ridge lines, one row per topic */
  function still(d, el) {
    var w = 1000, h = 420, max = peak(d) || 1, n = d.lanes.length, s = '', ink = css(el, '--c-muted', '#667');
    months(d).forEach(function (m) { var x = 40 + tx(d, m.t) * 920; s += '<text x="' + x.toFixed(0) + '" y="' + (h - 6) + '" fill="' + ink + '" font-size="16" text-anchor="middle">' + esc(m.l) + '</text>'; });
    for (var l = n - 1; l >= 0; l--) {
      var y0 = h - 40 - l * (170 / Math.max(1, n)), pts = [], ps = d.posts.filter(function (p) { return p.lane === l; });
      for (var i = 0; i <= 230; i++) {
        var u = i / 230, v = 0; ps.forEach(function (p) { var k = (u - tx(d, p.t)) * 15 / SX; v = Math.max(v, val(p, d.measure) / max * Math.exp(-k * k / 2)); });
        pts.push((40 + u * 920).toFixed(1) + ',' + (y0 - v * 190).toFixed(1));
      }
      s += '<path d="M40,' + y0 + ' L' + pts.join(' L') + ' L960,' + y0 + 'Z" fill="' + esc(d.lanes[l].color) + '" fill-opacity=".82" stroke="' + css(el, '--c-surface', '#fff') + '" stroke-width="2"/>';
    }
    return '<svg viewBox="0 0 ' + w + ' ' + h + '" preserveAspectRatio="xMidYMax meet" width="100%" height="100%" aria-hidden="true">' + s + '</svg>';
  }

  /* ---------------------------------------------------------------- the 3D scene */
  function build(d, onPick, h) {
    return function (ctx) {
      var W = ctx.small ? 9.2 : 15, sx = ctx.small ? 0.25 : SX, T = ctx.THREE, scene = ctx.scene, n = Math.max(1, d.lanes.length), D = n * LANE + 0.9, dark = document.documentElement.getAttribute('data-theme') === 'dark' ||
        (document.documentElement.getAttribute('data-theme') !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
      var gold = ctx.color('--c-gold', '#c9a227'), paper = new T.Color(dark ? '#22314f' : '#f4efe2'), edge = new T.Color(dark ? '#0f1a30' : '#1e3a5f');
      var world = new T.Group(); scene.add(world);
      function laneZ(l) { return D / 2 - 0.45 - LANE / 2 - l * LANE; }
      function px(p) { return -W / 2 + 0.55 + tx(d, p.t) * (W - 1.1); }

      /* the board the landscape stands on: a rounded slab with a gold rim */
      function rounded(w, dp, r) {
        var s = new T.Shape(), x = w / 2, y = dp / 2;
        s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.quadraticCurveTo(x, -y, x, -y + r); s.lineTo(x, y - r); s.quadraticCurveTo(x, y, x - r, y);
        s.lineTo(-x + r, y); s.quadraticCurveTo(-x, y, -x, y - r); s.lineTo(-x, -y + r); s.quadraticCurveTo(-x, -y, -x + r, -y); return s;
      }
      var slab = new T.Mesh(new T.ExtrudeGeometry(rounded(W + 0.7, D + 1.5, 0.45), { depth: 0.42, bevelEnabled: true, bevelSize: 0.07, bevelThickness: 0.07, bevelSegments: 4, curveSegments: 10 }),
        new T.MeshStandardMaterial({ color: edge, roughness: 0.42, metalness: 0.12 }));
      slab.rotation.x = -Math.PI / 2; slab.position.set(0, -0.53, 0.4); slab.receiveShadow = true; world.add(slab);
      var rim = new T.Mesh(new T.ExtrudeGeometry(rounded(W + 0.16, D + 0.16, 0.2), { depth: 0.03, bevelEnabled: false }), new T.MeshStandardMaterial({ color: gold, roughness: 0.35, metalness: 0.65 }));
      rim.rotation.x = -Math.PI / 2; rim.position.y = -0.035; world.add(rim);

      /* the ground: a fine grid lifted by the posts. max(), not a sum, so every top stands at its own true height */
      var nx = ctx.small ? 210 : 340, nz = Math.min(ctx.small ? 120 : 180, n * 34 + 12), geo = new T.PlaneGeometry(W, D, nx, nz); geo.rotateX(-Math.PI / 2);
      var pos = geo.attributes.position, count = pos.count, from = new Float32Array(count), to = new Float32Array(count), col = new Float32Array(count * 3);
      geo.setAttribute('color', new T.BufferAttribute(col, 3));
      var laneCol = d.lanes.map(function (l) { return new T.Color(l.color); });
      laneCol.forEach(function (c) { var q = {}; c.getHSL(q); c.setHSL(q.h, Math.min(0.75, q.s + 0.05), Math.max(dark ? 0.52 : 0.15, q.l)); });
      var tops = [], step = 1, uni = { uStep: { value: 1 }, uGold: { value: gold }, uRise: { value: 1 }, uLine: { value: dark ? 0.75 : 0.85 } };
      function shape() {
        var max = peak(d); step = nice(max); uni.uStep.value = max ? TOP * step / max : 99;
        tops = d.posts.map(function (p) { return { p: p, x: px(p), z: laneZ(p.lane), y: max ? val(p, d.measure) / max * TOP : 0, c: laneCol[p.lane] }; });
        var c = new T.Color(), byX = tops.slice().sort(function (a, b) { return a.x - b.x; });
        for (var i = 0; i < count; i++) {
          var x = pos.getX(i), z = pos.getZ(i), y = 0, who = null;
          for (var k = 0; k < byX.length; k++) {
            var o = byX[k], dx = o.x - x; if (dx < -2.2) continue; if (dx > 2.2) break;
            var dz = o.z - z, q = (dx * dx) / (2 * sx * sx) + (dz * dz) / (2 * SZ * SZ), v = o.y * (0.8 * Math.exp(-q) + 0.2 * Math.exp(-q / 5)); if (v > y) { y = v; who = o; }
          }
          var rimD = Math.min(W / 2 - Math.abs(x), D / 2 - Math.abs(z)); y *= Math.min(1, rimD / 0.5); to[i] = y; c.copy(paper);
          if (who) { var a = Math.max(0, Math.min(1, (y - 0.1) / 0.16)); c.lerp(who.c, a * a * (3 - 2 * a) * 0.95); if (y > TOP * 0.55) c.lerp(new T.Color('#ffffff'), 0.22 * (y / TOP - 0.55) / 0.45); }
          col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
        }
        geo.attributes.color.needsUpdate = true;
      }
      function lift(k) { for (var i = 0; i < count; i++) pos.setY(i, from[i] + (to[i] - from[i]) * k); pos.needsUpdate = true; geo.computeVertexNormals(); geo.computeBoundingSphere(); }
      var mat = new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.78, metalness: 0.02 });
      mat.onBeforeCompile = function (s) {
        Object.keys(uni).forEach(function (k) { s.uniforms[k] = uni[k]; });
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying float vH;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvH = position.y;');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying float vH; uniform float uStep, uLine; uniform vec3 uGold;')
          .replace('#include <color_fragment>', '#include <color_fragment>\nfloat q = vH / uStep, w = fwidth(q); float ln = 1.0 - smoothstep(0.7, 1.7, abs(fract(q + 0.5) - 0.5) / max(w, 1e-5)); ln *= step(0.5, q) * (1.0 - smoothstep(0.25, 0.6, w)); diffuseColor.rgb = mix(diffuseColor.rgb, uGold, ln * uLine);');
      };
      mat.extensions = { derivatives: true };
      var ground = new T.Mesh(geo, mat); ground.castShadow = ground.receiveShadow = true; world.add(ground); ctx.pickables.push(ground);

      /* month names on the front lip of the board */
      var texs = [];
      months(d).forEach(function (m) {
        var c = document.createElement('canvas'); c.width = 192; c.height = 72; var g = c.getContext('2d');
        g.fillStyle = dark ? '#c9d4ea' : '#ffffff'; g.font = '600 46px "DM Sans", system-ui, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText(m.l, 96, 38);
        var t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; texs.push(t);
        var x = -W / 2 + 0.55 + tx(d, m.t) * (W - 1.1), big = ctx.small ? 1.75 : 1.15;
        var pl = new T.Mesh(new T.PlaneGeometry(big, big * 0.375), new T.MeshBasicMaterial({ map: t, transparent: true })); pl.rotation.x = -Math.PI / 2; pl.position.set(x, 0.0, D / 2 + 0.56); world.add(pl);
        var tk = new T.Mesh(new T.BoxGeometry(0.03, 0.03, 0.2), new T.MeshStandardMaterial({ color: gold, metalness: 0.6, roughness: 0.4 })); tk.position.set(x, -0.01, D / 2 + 0.16); world.add(tk);
      });

      /* flags on the three highest, small stones for posts without a number, a ring and a pin for the chosen one */
      var flags = new T.Group(), stones = new T.Group(); world.add(flags); world.add(stones);
      var poleG = new T.CylinderGeometry(0.018, 0.018, 0.8, 8), knobG = new T.SphereGeometry(0.045, 12, 10), goldM = new T.MeshStandardMaterial({ color: gold, metalness: 0.6, roughness: 0.35 });
      var fs = new T.Shape(); fs.moveTo(0, 0); fs.quadraticCurveTo(0.24, 0.07, 0.46, -0.13); fs.quadraticCurveTo(0.22, -0.16, 0, -0.28); fs.closePath();
      var flagG = new T.ExtrudeGeometry(fs, { depth: 0.014, bevelEnabled: false, curveSegments: 8 }), stoneG = new T.SphereGeometry(0.11, 14, 10); stoneG.scale(1, 0.45, 1);
      function marks() {
        flags.clear(); stones.clear();
        tops.filter(function (o) { return o.y > 0; }).sort(function (a, b) { return b.y - a.y; }).slice(0, 3).forEach(function (o, i) {
          var g = new T.Group(), pole = new T.Mesh(poleG, goldM), knob = new T.Mesh(knobG, goldM), f = new T.Mesh(flagG, goldM);
          pole.position.y = 0.4; knob.position.y = 0.82; f.position.set(0.015, 0.76, -0.007); pole.castShadow = f.castShadow = true; g.add(pole, knob, f); g.position.set(o.x, o.y - 0.03, o.z); g.userData = { y: o.y, f: f, s: i * 1.7 }; flags.add(g);
        });
        tops.filter(function (o) { return !o.y; }).slice(0, 60).forEach(function (o) {
          var s = new T.Mesh(stoneG, new T.MeshStandardMaterial({ color: o.c, roughness: 0.6 })); s.position.set(o.x, 0.03, o.z); s.castShadow = true; stones.add(s);
        });
      }
      var ring = new T.Mesh(new T.TorusGeometry(0.3, 0.035, 10, 40), new T.MeshStandardMaterial({ color: gold, metalness: 0.5, roughness: 0.3, emissive: gold, emissiveIntensity: 0.35 }));
      ring.rotation.x = Math.PI / 2; ring.visible = false; world.add(ring);
      var pin = new T.Mesh(new T.OctahedronGeometry(0.17, 0), ring.material); pin.scale.y = 1.5; pin.visible = false; world.add(pin);

      /* light: a warm key from the left, a cool fill, a rim from behind */
      var key = new T.DirectionalLight('#fff1d6', dark ? 2.5 : 2.7); key.position.set(-8, 11, 7); key.castShadow = true;
      key.shadow.mapSize.set(ctx.small ? 1024 : 2048, ctx.small ? 1024 : 2048); key.shadow.camera.left = -10; key.shadow.camera.right = 10; key.shadow.camera.top = 9; key.shadow.camera.bottom = -9; key.shadow.camera.far = 40; key.shadow.bias = -0.0006; key.shadow.normalBias = 0.03; key.shadow.radius = 5;
      var rimL = new T.DirectionalLight('#9fc0ff', dark ? 1.3 : 0.8); rimL.position.set(7, 6, -9);
      scene.add(key, rimL, new T.HemisphereLight(dark ? '#8fa9d8' : '#ffffff', dark ? '#141c2e' : '#cbbf9f', dark ? 0.9 : 1.25));
      ctx.renderer.shadowMap.enabled = true; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap; ctx.renderer.shadowMap.autoUpdate = false;
      ctx.renderer.toneMapping = T.ACESFilmicToneMapping; ctx.renderer.toneMappingExposure = 1.08;

      var rise = ctx.still ? 1 : 0, sel = -1, base = -0.2, turn = 0;
      shape(); lift(rise); marks();
      function place() {
        var o = tops.filter(function (q) { return q.p.i === sel; })[0], k = ease(rise);
        ring.visible = pin.visible = !!o; if (!o) return;
        ring.position.set(o.x, Math.max(0.05, o.y * k * 0.86), o.z); var r = 0.55 + 0.35 * (o.y ? 1 : 0); ring.scale.set(r, r * 1.5, 1); pin.position.set(o.x, o.y * k + (o.y > TOP * 0.6 ? 1.15 : 0.55), o.z);
      }
      function ease(k) { return 1 - Math.pow(1 - k, 3); }
      function settle() { var k = ease(rise); lift(k); flags.children.forEach(function (g) { g.position.y = g.userData.y * k - 0.03; }); place(); ctx.renderer.shadowMap.needsUpdate = true; }
      settle();
      h.pickIn = function (i) { sel = i; settle(); };
      h.measureIn = function (key2) { for (var i = 0; i < count; i++) from[i] = pos.getY(i); d.measure = key2; shape(); marks(); rise = ctx.still ? 1 : 0; settle(); };
      return {
        frame: function (t, dt) {
          if (rise < 1) { rise = Math.min(1, rise + dt / 1.1); settle(); }
          turn = Math.sin(t * 0.16) * 0.05; world.rotation.y = base + turn;
          if (pin.visible) pin.rotation.y = t * 1.2;
          flags.children.forEach(function (g) { g.userData.f.rotation.y = Math.sin(t * 1.5 + g.userData.s) * 0.16; });
        },
        pick: function (obj, hit) {
          var p = world.worldToLocal(hit.point.clone()), best = null, bd = 1.3;
          tops.forEach(function (o) { var dx = (o.x - p.x) / 0.8, dz = (o.z - p.z) / 1.3, q = Math.sqrt(dx * dx + dz * dz); if (q < bd) { bd = q; best = o; } });
          if (best && onPick) onPick(best.p.i);
        },
        resize: function (w, hh) {
          var a = w / hh, cam = ctx.camera, dist = Math.max((W / 2 + 0.75) / (a * 0.268) + D * 0.42 + 2.7, 6.4 / 0.268 * 0.62);
          cam.position.set(0, dist * 0.5, dist * 0.87); cam.lookAt(0, -0.15, 0.2); cam.updateProjectionMatrix();
        },
        dispose: function () { texs.forEach(function (t) { t.dispose(); }); }
      };
    };
  }

  window.HLand = {
    show: function (el, json, onPick) {
      var d = JSON.parse(json), h = { sel: -1 }, st = null, box = el.querySelector('.nd-still');
      if (el.__land) el.__land.dispose();
      function draw() {
        if (box) box.innerHTML = still(d, el);
        h.pickIn = h.measureIn = null;
        if (window.ND) st = window.ND.stage(el, { fov: 30, camera: [0, 8, 13], look: [0, 1, 0], build: function (ctx) { var api = build(d, onPick, h)(ctx); if (h.sel >= 0) h.pickIn(h.sel); return api; } });
      }
      var mo = new MutationObserver(function () { if (!el.isConnected) return mo.disconnect(); if (st) st.dispose(); draw(); });
      mo.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
      h.select = function (i) { h.sel = i; if (h.pickIn) { h.pickIn(i); if (st) st.redraw(); } };
      h.measure = function (k) { if (h.measureIn) { h.measureIn(k); d.measure = k; if (st) st.redraw(); } else d.measure = k; if (box) box.innerHTML = still(d, el); };
      h.dispose = function () { mo.disconnect(); if (st) st.dispose(); el.__land = null; };
      h.step = function () { return nice(peak(d)); };
      el.__land = h; draw();
      return h;
    },
    step: function (json) { return nice(peak(JSON.parse(json))); }
  };
})();
