// Old-computer scrolling for the chat: whole text lines at a time, no momentum,
// no overscroll stretch, and a Win2k scrollbar. Positions stay on the 3px grid
// so the pixelated text never lands between grid pixels.
(function () {
  const GRID = (window.CRT_GRID && window.CRT_GRID.g) || 3; // screen grid pixel (chat.html)
  const LINE = 9 * GRID; // one text line (style.css)
  const chat = document.querySelector(".msger-chat");
  const sb = document.querySelector(".w2k-sb");
  if (!chat || !sb) return;
  const up = sb.querySelector(".w2k-sb-up");
  const down = sb.querySelector(".w2k-sb-down");
  const track = sb.querySelector(".w2k-sb-track");
  const thumb = sb.querySelector(".w2k-sb-thumb");

  let stick = true; // pinned to the newest message
  const maxTop = () => Math.max(0, chat.scrollHeight - chat.clientHeight);
  const r3 = (v) => Math.round(v / GRID) * GRID;

  function setTop(v) {
    const m = maxTop();
    v = Math.max(0, Math.min(m, v));
    if (v < m) v = r3(v);
    if (chat.scrollTop !== v) chat.scrollTop = v;
    stick = v >= m - 1;
    draw();
  }

  // Line stops: 0, 27, 54, ... plus the very bottom.
  function snapLine(v) {
    const m = maxTop();
    if (v >= m - LINE / 2) return m;
    return Math.max(0, Math.round(v / LINE) * LINE);
  }
  function step(dir) {
    const cur = chat.scrollTop, m = maxTop();
    if (dir > 0) return setTop(Math.min(m, (Math.floor(cur / LINE) + 1) * LINE));
    const v = cur >= m - 1 && m % LINE ? Math.floor(m / LINE) * LINE : (Math.ceil(cur / LINE) - 1) * LINE;
    setTop(Math.max(0, v));
  }
  function by(lines) {
    for (let i = 0; i < Math.abs(lines); i++) step(Math.sign(lines));
  }

  function draw() {
    const m = maxTop();
    up.classList.toggle("disabled", chat.scrollTop <= 0);
    down.classList.toggle("disabled", chat.scrollTop >= m - 1);
    if (m <= 0) { thumb.style.display = "none"; return; }
    const th = track.clientHeight;
    const h = Math.max(8 * GRID, Math.min(th, r3((th * chat.clientHeight) / chat.scrollHeight)));
    thumb.style.display = "block";
    thumb.style.height = `${h}px`;
    thumb.style.top = `${r3(((th - h) * chat.scrollTop) / m)}px`;
  }

  // Keep the text field focused (and the phone keyboard up) while scrolling.
  for (const el of [chat, sb]) {
    el.addEventListener("touchstart", (e) => { if (e.cancelable) e.preventDefault(); }, { passive: false });
    el.addEventListener("mousedown", (e) => e.preventDefault());
  }

  // Touch drag: content follows the finger in whole lines, stops dead on release.
  let drag = null;
  chat.addEventListener("pointerdown", (e) => {
    if (e.pointerType === "mouse") return;
    // Touches are cancelled above (keeps the keyboard up), which also cancels
    // taps on buttons in the chat ("Summon me again"): press those ourselves.
    const btn = e.target.closest && e.target.closest("button");
    drag = { id: e.pointerId, y: e.clientY, top: chat.scrollTop, btn, moved: false };
    chat.setPointerCapture(e.pointerId);
  });
  chat.addEventListener("pointermove", (e) => {
    if (!drag || e.pointerId !== drag.id) return;
    if (Math.abs(e.clientY - drag.y) > LINE / 2) drag.moved = true;
    setTop(snapLine(drag.top - (e.clientY - drag.y)));
  });
  const endDrag = (e) => {
    const d = drag;
    drag = null;
    if (!d || e.type !== "pointerup" || d.moved || !d.btn || d.btn.disabled) return;
    const r = d.btn.getBoundingClientRect();
    if (e.clientX >= r.left && e.clientX <= r.right && e.clientY >= r.top && e.clientY <= r.bottom) d.btn.click();
  };
  chat.addEventListener("pointerup", endDrag);
  chat.addEventListener("pointercancel", endDrag);

  // Wheel / trackpad: one line per 27px of travel (a mouse notch is ~3 lines).
  let acc = 0, accTimer = 0;
  chat.addEventListener("wheel", (e) => {
    e.preventDefault();
    acc += e.deltaMode === 1 ? e.deltaY * LINE : e.deltaMode === 2 ? e.deltaY * chat.clientHeight : e.deltaY;
    while (acc >= LINE) { step(1); acc -= LINE; }
    while (acc <= -LINE) { step(-1); acc += LINE; }
    clearTimeout(accTimer);
    accTimer = setTimeout(() => { acc = 0; }, 250);
  }, { passive: false });

  // Press-and-hold auto-repeat, like the real thing.
  function repeat(el, fn, onEnd) {
    let t1 = 0, t2 = 0;
    const stop = () => { clearTimeout(t1); clearInterval(t2); onEnd && onEnd(); };
    el.addEventListener("pointerdown", (e) => {
      e.preventDefault();
      el.setPointerCapture(e.pointerId);
      if (fn(e) === false) return;
      t1 = setTimeout(() => { t2 = setInterval(() => { if (fn(e) === false) stop(); }, 60); }, 350);
    });
    el.addEventListener("pointerup", stop);
    el.addEventListener("pointercancel", stop);
  }
  for (const [btn, dir] of [[up, -1], [down, 1]]) {
    repeat(btn, () => { btn.classList.add("pressed"); by(dir); }, () => btn.classList.remove("pressed"));
  }
  repeat(track, (e) => {
    if (e.target === thumb) return false;
    const y = e.clientY - track.getBoundingClientRect().top;
    const t = thumb.offsetTop, h = thumb.offsetHeight;
    if (y >= t && y <= t + h) return false; // thumb reached the pointer
    track.classList.add("paging");
    by((y < t ? -1 : 1) * Math.max(1, Math.floor(chat.clientHeight / LINE) - 1));
  }, () => track.classList.remove("paging"));

  let tdrag = null;
  thumb.addEventListener("pointerdown", (e) => {
    e.preventDefault();
    e.stopPropagation();
    tdrag = { id: e.pointerId, y: e.clientY, top: chat.scrollTop };
    thumb.setPointerCapture(e.pointerId);
  });
  thumb.addEventListener("pointermove", (e) => {
    if (!tdrag || e.pointerId !== tdrag.id) return;
    const span = track.clientHeight - thumb.offsetHeight;
    if (span > 0) setTop(snapLine(tdrag.top + ((e.clientY - tdrag.y) * maxTop()) / span));
  });
  thumb.addEventListener("pointerup", () => { tdrag = null; });
  thumb.addEventListener("pointercancel", () => { tdrag = null; });

  // Anything else that scrolls (keyboard, focus) gets snapped back to the grid.
  chat.addEventListener("scroll", () => {
    const m = maxTop();
    if (chat.scrollTop < m && chat.scrollTop % GRID) chat.scrollTop = r3(chat.scrollTop);
    stick = chat.scrollTop >= m - 1;
    draw();
  });

  // New message: jump (not glide) to the bottom, and stay there if the content
  // or the window changes size afterwards (font load, keyboard, power cycle).
  function toBottom() {
    stick = true;
    setTop(maxTop());
  }
  const ro = window.ResizeObserver ? new ResizeObserver(() => { if (stick) setTop(maxTop()); else draw(); }) : null;
  if (ro) {
    ro.observe(chat);
    ro.observe(track);
    new MutationObserver((recs) => {
      for (const r of recs) for (const n of r.addedNodes) if (n.nodeType === 1) ro.observe(n);
    }).observe(chat, { childList: true });
  }
  if (document.fonts) document.fonts.ready.then(() => { if (stick) toBottom(); });

  window.RetroScroll = { toBottom, by };
  draw();
})();
