// Late-90s CRT overlay for the chat page.
//
// Geometry (shared by the shader mask and the content warp, so they line up):
//   c  = screen position, -1..1 on each axis
//   cc = c * (1 + CURVE*|c|^2) / (1 + CURVE)   position on the curved tube
// Normalising by (1 + CURVE) keeps the middle of every edge exactly at the
// viewport edge (no wasted border); only the corners curve away. The visible
// glass is |cc| <= 1 with rounded corners of radius CORNER (in half-heights).
//
// Content warp: #crt-screen (the whole chat UI) is run through an SVG
// feDisplacementMap so each screen pixel c shows the page at cc. In layout
// space the glass is therefore just the viewport with rounded corners, so the
// chat window only needs to clear --crt-corner (set below) to sit inside it.
// (Taps aren't warped; the offsets are a few px where the controls are.)
//
// A browser can't run live HTML through a WebGL shader, so the rest of the
// effect is an overlay ON TOP of the page:
//   #crt-mask  WebGL canvas, mix-blend-mode: multiply. Its colour is a
//              per-pixel multiplier for the page beneath: white = untouched,
//              darker = shaded. Draws scanlines, an RGB aperture grille,
//              vignette, the curved bezel edge, faint noise and flicker.
//   #crt-glow  CSS layer, mix-blend-mode: screen: rolling refresh band +
//              glass glare (see style.css).
// Both are pointer-events: none, so the chat stays fully usable.
// Falls back to a CSS-only mask (.crt-fallback) if WebGL is unavailable.
(function () {
  const CURVE = 0.035; // tube bulge; negative values would pincushion instead
  const CORNER = 0.09; // glass corner radius, in units of half the viewport height
  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  const VS = `
    attribute vec2 aPos;
    void main() { gl_Position = vec4(aPos, 0.0, 1.0); }
  `;

  const FS = `
    // Phones often give only mediump (fp16: max ~65504). Keep every value
    // small: the noise hash once overflowed there and blacked out the screen.
    #ifdef GL_FRAGMENT_PRECISION_HIGH
    precision highp float;
    #else
    precision mediump float;
    #endif
    uniform vec2 uRes;      // canvas size in device pixels
    uniform float uDpr;     // device pixels per CSS pixel (as rendered)
    uniform float uTime;
    uniform float uMotion;  // 0 when the user prefers reduced motion
    uniform float uCurve;
    uniform float uGrid;    // screen grid pixel in CSS px (one scanline per row)
    uniform float uCorner;

    float hash(vec2 p) {
      p = mod(p, 64.0);                         // keeps dot() < ~6000
      return fract(sin(dot(p, vec2(12.9898, 78.233))) * 437.585);
    }

    void main() {
      vec2 uv = gl_FragCoord.xy / uRes;
      vec2 css = gl_FragCoord.xy / uDpr;       // position in CSS pixels

      // Curved glass: bend the coordinates used for the bezel edge so the
      // screen boundary bulges like a tube, and darken outside it.
      vec2 c = uv * 2.0 - 1.0;
      c *= (1.0 + uCurve * dot(c, c)) / (1.0 + uCurve); // see geometry note at top
      vec2 aspect = vec2(uRes.x / uRes.y, 1.0);
      vec2 p = c * aspect;                     // so corner rounding is circular
      float px = 2.0 / uRes.y;                 // ~1 device px in p units
      vec2 halfSize = aspect + 2.0 * px;       // flush with the viewport edges
      float r = uCorner;
      vec2 q = abs(p) - halfSize + r;
      float sd = length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; // <0 inside the glass
      float screen = 1.0 - smoothstep(-1.5 * px, 1.5 * px, sd);

      // Scanlines: one per 3px grid row (counted from the top, like the page),
      // lit in the middle of the row and dark at the boundary between rows.
      float rowY = (uRes.y - gl_FragCoord.y) / uDpr;
      float scan = 0.5 + 0.5 * cos((rowY - 0.5 * uGrid) * 6.2831853 / uGrid);
      float scanMul = mix(0.78, 1.0, scan);

      // Aperture grille: R, G, B stripes 1 CSS px wide.
      float col = mod(floor(css.x), 3.0);
      vec3 grille = vec3(col == 0.0 ? 1.0 : 0.87,
                         col == 1.0 ? 1.0 : 0.87,
                         col == 2.0 ? 1.0 : 0.87);

      // Vignette.
      float vig = smoothstep(1.55, 0.35, length(c * vec2(0.9, 1.0)));
      vig = mix(0.55, 1.0, vig);

      // Flicker + fine noise (frozen when motion is reduced).
      float t = uTime * uMotion;
      float flicker = 1.0 - 0.025 * uMotion * (0.5 + 0.5 * sin(t * 60.0));
      float noise = 1.0 - 0.06 * hash(floor(css) + vec2(floor(t * 24.0), floor(t * 24.0) * 7.0));

      vec3 m = grille * scanMul * vig * flicker * noise * screen;
      gl_FragColor = vec4(m, 1.0);
    }
  `;

  function compile(gl, type, src) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) {
      console.warn("CRT shader compile failed:", gl.getShaderInfoLog(s));
      return null;
    }
    return s;
  }

  function startWebGL(canvas) {
    const gl = canvas.getContext("webgl", { alpha: false, antialias: false, premultipliedAlpha: false });
    if (!gl) return false;
    const vs = compile(gl, gl.VERTEX_SHADER, VS);
    const fs = compile(gl, gl.FRAGMENT_SHADER, FS);
    if (!vs || !fs) return false;
    const prog = gl.createProgram();
    gl.attachShader(prog, vs);
    gl.attachShader(prog, fs);
    gl.linkProgram(prog);
    if (!gl.getProgramParameter(prog, gl.LINK_STATUS)) {
      console.warn("CRT shader link failed:", gl.getProgramInfoLog(prog));
      return false;
    }
    gl.useProgram(prog);

    const buf = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, buf);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const aPos = gl.getAttribLocation(prog, "aPos");
    gl.enableVertexAttribArray(aPos);
    gl.vertexAttribPointer(aPos, 2, gl.FLOAT, false, 0, 0);

    const uRes = gl.getUniformLocation(prog, "uRes");
    const uDpr = gl.getUniformLocation(prog, "uDpr");
    const uTime = gl.getUniformLocation(prog, "uTime");
    const uMotion = gl.getUniformLocation(prog, "uMotion");
    gl.uniform1f(uMotion, reduceMotion ? 0 : 1);
    gl.uniform1f(gl.getUniformLocation(prog, "uCurve"), CURVE);
    gl.uniform1f(gl.getUniformLocation(prog, "uGrid"), (window.CRT_GRID && window.CRT_GRID.g) || 3);
    gl.uniform1f(gl.getUniformLocation(prog, "uCorner"), CORNER);

    // Size the drawing buffer to the element (the old bug: it stayed 300x150).
    // Cap at 2x DPR: the pattern is in CSS pixels, so more resolution only costs battery.
    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const w = Math.round(canvas.clientWidth * dpr);
      const h = Math.round(canvas.clientHeight * dpr);
      if (canvas.width !== w || canvas.height !== h) {
        canvas.width = w;
        canvas.height = h;
      }
      gl.viewport(0, 0, w, h);
      gl.uniform2f(uRes, w, h);
      gl.uniform1f(uDpr, dpr);
    }
    window.addEventListener("resize", resize);
    if (window.ResizeObserver) new ResizeObserver(() => { resize(); if (reduceMotion) gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4); }).observe(canvas);
    resize();

    const t0 = performance.now();
    let last = 0;
    function frame(now) {
      // ~30 fps is plenty for flicker/noise.
      if (now - last >= 33) {
        last = now;
        gl.uniform1f(uTime, ((now - t0) / 1000) % 20.94395); // wrap (20/3 * pi) so time stays small
        gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      }
      if (!reduceMotion) requestAnimationFrame(frame);
    }
    if (reduceMotion) {
      gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
      window.addEventListener("resize", () => gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4));
    } else {
      requestAnimationFrame(frame);
    }
    return true;
  }

  // Displacement map for the content warp. R/G encode the x/y offset from each
  // screen pixel to the page point it should show: offset = scale * (v - 0.5).
  function buildWarp() {
    const screenEl = document.getElementById("crt-screen");
    const img = document.getElementById("crt-warp-map");
    const disp = document.getElementById("crt-warp-disp");
    const filter = document.getElementById("crt-warp");
    if (!screenEl || !img || !disp || !filter) return;
    const box = screenEl.getBoundingClientRect();
    const W = Math.round(box.width), H = Math.round(box.height);
    if (W < 2 || H < 2) return;
    document.documentElement.style.setProperty("--crt-corner", `${(CORNER * H) / 2}px`);
    const wq = new URLSearchParams(location.search).get("warp");
    const webkit = window.CRT_GRID && window.CRT_GRID.webkit;
    if (wq === "0" || (webkit && wq !== "1")) {
      screenEl.style.filter = "";
      return;
    }

    const mw = Math.max(2, Math.round(W / 4)), mh = Math.max(2, Math.round(H / 4));
    const offsets = new Float32Array(mw * mh * 2);
    let maxOff = 0;
    for (let j = 0; j < mh; j++) {
      for (let i = 0; i < mw; i++) {
        const cx = ((i + 0.5) / mw) * 2 - 1, cy = ((j + 0.5) / mh) * 2 - 1;
        const f = (1 + CURVE * (cx * cx + cy * cy)) / (1 + CURVE);
        const dx = (cx * f - cx) * (W / 2), dy = (cy * f - cy) * (H / 2);
        offsets[(j * mw + i) * 2] = dx;
        offsets[(j * mw + i) * 2 + 1] = dy;
        maxOff = Math.max(maxOff, Math.abs(dx), Math.abs(dy));
      }
    }
    const scale = 2 * maxOff + 2;
    const cv = document.createElement("canvas");
    cv.width = mw;
    cv.height = mh;
    const ctx = cv.getContext("2d");
    const data = ctx.createImageData(mw, mh);
    for (let k = 0; k < mw * mh; k++) {
      data.data[k * 4] = Math.round((0.5 + offsets[k * 2] / scale) * 255);
      data.data[k * 4 + 1] = Math.round((0.5 + offsets[k * 2 + 1] / scale) * 255);
      data.data[k * 4 + 2] = 128;
      data.data[k * 4 + 3] = 255;
    }
    ctx.putImageData(data, 0, 0);
    const url = cv.toDataURL("image/png");
    for (const el of [filter, img]) {
      el.setAttribute("width", W);
      el.setAttribute("height", H);
    }
    img.setAttribute("href", url);
    img.setAttributeNS("http://www.w3.org/1999/xlink", "xlink:href", url); // older Safari
    disp.setAttribute("scale", scale.toFixed(2));
    screenEl.style.filter = "url(#crt-warp)";
  }

  const root = document.documentElement;
  let starting = false; // powering on from standby (going fullscreen resizes the page)

  // iOS doesn't resize the page for the keyboard (it ignores
  // interactive-widget), so there the fixed layers follow the visual viewport.
  // Everywhere else the page itself resizes and CSS inset:0 is exact; Android
  // Chrome's visualViewport is even ~100px short in fullscreen with the keyboard up.
  const isIOS = /iPhone|iPad|iPod/.test(navigator.userAgent) ||
    (navigator.platform === "MacIntel" && navigator.maxTouchPoints > 1);

  function useVisualViewport() {
    const vv = window.visualViewport;
    return isIOS && vv && vv.scale <= 1.01;
  }

  // Chrome on Android: the VirtualKeyboard API lets the keyboard overlay the
  // page and reports its exact rectangle, so the tube ends right at its top edge.
  // (Letting Chrome resize the page left a ~100px gap in fullscreen.)
  const vk = navigator.virtualKeyboard;
  if (vk && !isIOS) {
    try { vk.overlaysContent = true; } catch (e) { /* unsupported */ }
  }
  const useVK = () => vk && !isIOS && vk.overlaysContent;

  function syncViewport() {
    const vv = window.visualViewport;
    // Keyboard up (a hook for styling; the taskbar stays put).
    const kb = useVK() ? !!(vk.boundingRect && vk.boundingRect.height > 0)
      : isIOS && vv ? vv.height < window.innerHeight * 0.75 : false;
    root.classList.toggle("kb-open", kb);
    if (useVK()) {
      const r = vk.boundingRect;
      const h = r && r.height > 0 ? Math.min(window.innerHeight, r.y) : window.innerHeight;
      root.style.setProperty("--vv-h", `${h}px`);
      root.style.setProperty("--vv-top", "0px");
      return;
    }
    if (!useVisualViewport()) { // pinch-zoomed: leave the layout alone
      root.style.removeProperty("--vv-h");
      root.style.removeProperty("--vv-top");
      return;
    }
    root.style.setProperty("--vv-h", `${vv.height}px`);
    root.style.setProperty("--vv-top", `${vv.offsetTop}px`);
  }

  function viewportSize() {
    const vv = window.visualViewport;
    if (useVK()) {
      const r = vk.boundingRect;
      return [window.innerWidth, r && r.height > 0 ? Math.min(window.innerHeight, r.y) : window.innerHeight];
    }
    return useVisualViewport() ? [vv.width, vv.height] : [window.innerWidth, window.innerHeight];
  }

  // When the screen changes shape (keyboard opens/closes, rotation, going
  // fullscreen), switch the tube off, re-fit while it's dark, and power back on.
  // Small changes (the URL bar sliding) just re-fit silently.
  function setupPowerCycle(rewarp) {
    const offMs = () => parseFloat(getComputedStyle(root).getPropertyValue("--crt-off-ms")) || 350;
    let [lastW, lastH] = viewportSize();
    let cycling = false, offAt = 0, settle = 0, stickToBottom = false;
    const chat = () => document.querySelector(".msger-chat");

    function powerOn() {
      const wait = offMs() - (performance.now() - offAt);
      if (wait > 0) { settle = setTimeout(powerOn, wait); return; }
      try { buildWarp(); } catch (e) { console.warn("CRT warp error:", e); }
      const c = chat();
      if (c && stickToBottom) c.scrollTop = c.scrollHeight;
      root.classList.remove("crt-off");
      void root.offsetWidth; // restart the power-on animations
      root.classList.add("crt-on");
      cycling = false;
    }

    function onChange() {
      syncViewport();
      const [w, h] = viewportSize();
      if (starting) {
        // Not a reason to power-cycle: just re-fit quietly.
        lastW = w; lastH = h;
        rewarp();
        return;
      }
      const big = Math.abs(w - lastW) > 2 || Math.abs(h - lastH) > 100;
      if (!big && !cycling) { rewarp(); return; }
      if (big) { lastW = w; lastH = h; }
      if (reduceMotion) { rewarp(); return; }
      if (!cycling) {
        cycling = true;
        offAt = performance.now();
        const c = chat();
        stickToBottom = !c || c.scrollHeight - c.scrollTop - c.clientHeight < 40;
        root.classList.remove("crt-on");
        root.classList.add("crt-off");
      }
      clearTimeout(settle);
      settle = setTimeout(powerOn, 200); // wait for the keyboard animation to finish
    }

    // Desktop "Shut Down": switch off, run onDark while the tube is dark, back on.
    window.CRT = {
      cycle(onDark, darkMs = 700) {
        if (reduceMotion) { if (onDark) onDark(); return; }
        cycling = true;
        offAt = performance.now();
        root.classList.remove("crt-on");
        root.classList.add("crt-off");
        clearTimeout(settle);
        settle = setTimeout(() => { if (onDark) onDark(); powerOn(); }, offMs() + darkMs);
      },
    };

    window.addEventListener("resize", onChange);
    if (useVK()) vk.addEventListener("geometrychange", onChange);
    if (window.visualViewport) {
      visualViewport.addEventListener("resize", onChange);
      visualViewport.addEventListener("scroll", syncViewport);
    }
  }

  // Phones: the first tap anywhere goes fullscreen (browsers only allow it from
  // a gesture; touch grants it on release). Android then shows an unavoidable
  // "swipe to exit" toast at the bottom, over the taskbar rather than the input.
  // That resize re-fits quietly instead of power-cycling.
  // (iPhone Safari can't go fullscreen; theme-color makes its bars black.)
  function setupFullscreen() {
    const touch = window.matchMedia && matchMedia("(pointer: coarse)").matches;
    if (!touch || !document.fullscreenEnabled || !root.requestFullscreen) return;
    if (new URLSearchParams(location.search).get("fullscreen") === "0") return;
    let done = false;
    const go = () => {
      if (done || document.fullscreenElement) return;
      done = true;
      starting = true;
      setTimeout(() => { starting = false; }, 1500);
      root.requestFullscreen({ navigationUI: "hide" }).catch(() => { done = false; starting = false; });
    };
    document.addEventListener("pointerup", go, { capture: true });
    document.addEventListener("touchend", go, { capture: true });
  }

  // ?debug=1: live readout of the viewport numbers, for phone troubleshooting.
  function setupDebug() {
    if (new URLSearchParams(location.search).get("debug") !== "1") return;
    const el = document.createElement("pre");
    el.style.cssText = "position:fixed;left:4px;top:4px;z-index:3000;margin:0;padding:4px;" +
      "font:11px/1.3 monospace;color:#0f0;background:rgba(0,0,0,.75);pointer-events:none";
    document.body.appendChild(el);
    const show = () => {
      const vv = window.visualViewport, r = vk && vk.boundingRect;
      const box = document.getElementById("crt-screen").getBoundingClientRect();
      el.textContent = [
        `inner ${innerWidth}x${innerHeight}  client ${root.clientWidth}x${root.clientHeight}`,
        `screen ${screen.width}x${screen.height}  dpr ${devicePixelRatio}`,
        vv ? `vv ${vv.width.toFixed(1)}x${vv.height.toFixed(1)} top ${vv.offsetTop.toFixed(1)} scale ${vv.scale.toFixed(2)}` : "vv -",
        vk ? `vk overlay ${vk.overlaysContent} rect y${r.y} h${r.height}` : "vk -",
        `crt-screen top ${box.top.toFixed(1)} h ${box.height.toFixed(1)}  --vv-h ${root.style.getPropertyValue("--vv-h") || "-"}`,
        `fullscreen ${!!document.fullscreenElement}  scrollY ${scrollY}  ios ${isIOS}`,
      ].join("\n");
    };
    for (const t of [window, window.visualViewport].filter(Boolean)) t.addEventListener("resize", show);
    if (vk) vk.addEventListener("geometrychange", () => setTimeout(show, 50));
    setInterval(show, 500);
    show();
  }

  // Size the pixelate filter in exact device pixels: keep one sample device
  // pixel per cell (index r), then dilate it by r to cover cells 0..2r. An odd
  // cell (2r + 1) is then full; an even one (2r + 2) is one device pixel short
  // on the right and bottom, so merge in copies shifted by one device pixel.
  function setupPixelate() {
    const G = window.CRT_GRID;
    const f = document.getElementById("crt-pixelate");
    if (!G || !f) return;
    const NS = "http://www.w3.org/2000/svg";
    const dev = 1 / G.dpr, r = Math.floor((G.cell - 1) / 2), at = r * dev;
    const [flood, comp, , , morph] = f.children;
    for (const [k, v] of [["x", at], ["y", at], ["width", dev], ["height", dev]]) flood.setAttribute(k, v);
    comp.setAttribute("width", G.g);
    comp.setAttribute("height", G.g);
    morph.setAttribute("radius", at);
    if (G.cell % 2) return;
    morph.setAttribute("result", "cells");
    const add = (tag, attrs, kids) => {
      const el = document.createElementNS(NS, tag);
      for (const k in attrs) el.setAttribute(k, attrs[k]);
      for (const n of kids || []) {
        const m = document.createElementNS(NS, "feMergeNode");
        m.setAttribute("in", n);
        el.appendChild(m);
      }
      f.appendChild(el);
    };
    add("feOffset", { in: "cells", dx: dev, dy: 0, result: "cx" });
    add("feMerge", { result: "row" }, ["cx", "cells"]);
    add("feOffset", { in: "row", dx: 0, dy: dev, result: "cy" });
    add("feMerge", {}, ["cy", "row"]);
  }

  function init() {
    setupDebug();
    setupPixelate();
    // ?pixel=0 turns off the grid quantisation (for comparison).
    if (new URLSearchParams(location.search).get("pixel") === "0") root.classList.add("crt-nopixel");
    // ?power=<ms> slows the power-on animation down, for tuning.
    const power = Number(new URLSearchParams(location.search).get("power"));
    if (power > 0) document.documentElement.style.setProperty("--crt-power-ms", `${power}ms`);
    // ?powerat=<0..1> freezes the power-on at that fraction, for screenshots.
    const at = new URLSearchParams(location.search).get("powerat");
    if (at !== null && document.getAnimations) {
      requestAnimationFrame(() => {
        for (const a of document.getAnimations()) {
          if (!/^crt-(power|glow-on)/.test(String(a.animationName || ""))) continue;
          a.pause();
          a.currentTime = Number(at) * a.effect.getComputedTiming().duration;
        }
      });
    }
    let pending = 0;
    const rewarp = () => { clearTimeout(pending); pending = setTimeout(buildWarp, 150); };
    syncViewport();
    try { buildWarp(); } catch (e) { console.warn("CRT warp error:", e); }
    window.addEventListener("resize", rewarp);
    setupPowerCycle(rewarp);
    setupFullscreen();
    const screenEl = document.getElementById("crt-screen");
    if (screenEl && window.ResizeObserver) new ResizeObserver(rewarp).observe(screenEl);

    const canvas = document.getElementById("crt-mask");
    if (!canvas) return;
    let ok = false;
    try { ok = startWebGL(canvas); } catch (e) { console.warn("CRT WebGL error:", e); }
    if (!ok) document.documentElement.classList.add("crt-fallback");
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", init);
  else init();
})();
