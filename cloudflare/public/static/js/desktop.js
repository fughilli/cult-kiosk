// FugCult 2000 desktop: a Win2k-style taskbar under the chat with a few
// easter eggs (Soul Sweeper, Exploder + lore files, Scribe 2000 and its
// assistant Staplesworth, who went to Avatar Academy with Blinko).
// Everything is drawn on the screen grid (--g); sprites are tiny pixel maps.
(function () {
  "use strict";

  const msger = document.querySelector(".msger");
  if (!msger) return;
  const G = () => (window.CRT_GRID && window.CRT_GRID.g) || 2;
  const snap = (px) => Math.round(px / G()) * G();

  // ------------------------------------------------------------ sprites
  const PAL = {
    k: "#000", w: "#fff", y: "#ffd800", Y: "#c89600", g: "#808080", G: "#c0c0c0",
    r: "#a00000", R: "#ff3030", b: "#0a246a", B: "#3a6ea5", s: "#c4c4d4", S: "#6a6a80",
    p: "#3c1450", o: "#ff9000", t: "#008080", c: "#7fd4ff", h: "#bec4d7",
  };
  function sprite(rows, scale = 1, sub = {}) {
    const w = Math.max(...rows.map((r) => r.length)), h = rows.length;
    let rects = "";
    rows.forEach((row, y) => {
      row = row.padEnd(w, ".");
      for (let x = 0; x < w;) {
        const ch = row[x];
        let e = x + 1;
        while (e < w && row[e] === ch) e++;
        const col = sub[ch] || PAL[ch];
        if (ch !== "." && col) rects += `<rect x="${x}" y="${y}" width="${e - x}" height="1" fill="${col}"/>`;
        x = e;
      }
    });
    return `<svg class="spr" viewBox="0 0 ${w} ${h}" shape-rendering="crispEdges" ` +
      `style="width:calc(var(--g) * ${w * scale});height:calc(var(--g) * ${h * scale})">${rects}</svg>`;
  }
  const SPR = {
    logo: [
      ".....r.....",
      "....rRr....",
      "...rRRRr...",
      "...rwwwr...",
      "..rwkkkwr..",
      "..rRwwwRr..",
      ".rRRRRRRRr.",
      ".rRRRRRRRr.",
      "rrrrrrrrrrr",
    ],
    folder: [
      ".kkkk.......",
      "kyyyyk......",
      "kyyyyykkkkkk",
      "kywwwwwwwwyk",
      "kyyyyyyyyyyk",
      "kyyyyyyyyyyk",
      "kyyyyyyyyyyk",
      "kYyyyyyyyyyk",
      "kYYYYYYYYYYk",
      "kkkkkkkkkkkk",
    ],
    txt: [
      "kkkkkkk...",
      "kwwwwwkk..",
      "kwwwwwkwk.",
      "kwBBBwkkkk",
      "kwwwwwwwwk",
      "kwBBBBBBwk",
      "kwwwwwwwwk",
      "kwBBBBBBwk",
      "kwwwwwwwwk",
      "kwBBBBwwwk",
      "kwwwwwwwwk",
      "kkkkkkkkkk",
    ],
    scribe: [
      "kkkkkkkkkk",
      "kBBBBBBBBk",
      "kBBwwwwBBk",
      "kBwwBBBBBk",
      "kBwwBBBBBk",
      "kBBwwwwBBk",
      "kBBBBBwwBk",
      "kBBBBBwwBk",
      "kBwwwwwBBk",
      "kBBBBBBBBk",
      "kkkkkkkkkk",
    ],
    exe: [
      "kkkkkkkkkkk",
      "kbbbbbbbbbk",
      "kwwwwwwwwwk",
      "kwGGGGGGGwk",
      "kwGrGGGtGwk",
      "kwGGGGGGGwk",
      "kwGGGyGGGwk",
      "kwGGGGGGGwk",
      "kwwwwwwwwwk",
      "kkkkkkkkkkk",
    ],
    img: [
      "kkkkkkkkkkk",
      "kcccccccyck",
      "kcccccccccw",
      "kccGccccccw",
      "kcGGGcccccw",
      "kGGGGGccgcw",
      "kGGGGGGgggw",
      "kttttttttgw",
      "kttttttttttk",
      "kkkkkkkkkkk",
    ],
    bin: [
      "...kkkkk...",
      "kkkkkkkkkkk",
      "kGGGGGGGGGk",
      ".kGgGgGgGk.",
      ".kGgGgGgGk.",
      ".kGgGgGgGk.",
      ".kGgGgGgGk.",
      ".kGgGgGgGk.",
      ".kGGGGGGGk.",
      "..kkkkkkk..",
    ],
    sigil: [
      ".....k.....",
      ".k...k...k.",
      "..kkkkkkk..",
      "..kkkkkkk..",
      "..kkrrrkk..",
      "kkkkrRrkkkk",
      "..kkrrrkk..",
      "..kkkkkkk..",
      "..kkkkkkk..",
      ".k...k...k.",
      ".....k.....",
    ],
    ward: [
      "...R...",
      "..RyR..",
      "..ryr..",
      "...k...",
      "..www..",
      "..www..",
      "..wGw..",
      "..www..",
      ".kkkkk.",
    ],
    hood: [
      "....kkkkk....",
      "..kkpppppkk..",
      ".kpppppppppk.",
      ".kppkkkkkppk.",
      "kppkkkkkkkppk",
      "kppkEkkkEkppk",
      "kppkkkkkkkppk",
      "kppkkMMMkkppk",
      "kpppkkkkkpppk",
      ".kpppppppppk.",
      "..kkkkkkkkk..",
    ],
    eye: [
      "..kkkkk..",
      ".kwwrwwk.",
      "kwwrkrwwk",
      ".kwwrwwk.",
      "..kkkkk..",
    ],
    x: [
      "kk...kk",
      ".kk.kk.",
      "..kkk..",
      ".kk.kk.",
      "kk...kk",
    ],
    min: [
      ".......",
      ".......",
      ".......",
      ".......",
      ".kkkkk.",
    ],
    warn: [
      ".....k.....",
      "....kyk....",
      "....kyk....",
      "...kykyk...",
      "...kykyk...",
      "..kyykyyk..",
      "..kyykyyk..",
      ".kyyyyyyyk.",
      ".kyyykyyyk.",
      "kkkkkkkkkkk",
    ],
    // Staplesworth: a smug stapler (heavy lids, one eyebrow up, smirk).
    stapler: [
      "...................kkk.....kkkkk...",
      "..................k...k............",
      "..........kkkkkkkkkkkkkkkkkkkkkkkk.",
      ".......kkkhhhhhhhhhhhhhhhhhhhhhhhhk",
      ".....kkSsssssssssssssssssssssssssSk",
      "....kSSssssssssssskkkkkkskkkkkkssSk",
      "...kSSssssssssssskwwwkkwswwwkkwsSk.",
      "..kSSsssssssssssskwwwkkwswwwkkwsSk.",
      ".kSSssssssssssssssssssssssssssssSk.",
      ".kSsssssssssssssssssssssskkkssssSk.",
      "kSsssssssssssssskkkkkkkkksssssSSk..",
      "kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk...",
      "kSSk........................kgk....",
      "kSSkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk..",
      "kSsssssssssssssssssssssssssssssSk..",
      "kSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSSk..",
      ".kkkkkkkkkkkkkkkkkkkkkkkkkkkkkkk...",
    ],
  };
  const ico = (name, scale = 1, sub) => sprite(SPR[name], scale, sub);

  // Taps on the desktop must not steal focus from the chat field (keyboard).
  const keepFocus = (el) => el.addEventListener("pointerdown", (e) => {
    if (!e.target.closest("textarea, input")) e.preventDefault();
  });

  // ------------------------------------------------------------ shell DOM
  const desk = document.createElement("div");
  desk.className = "w2k-desk";
  msger.appendChild(desk);

  const bar = document.createElement("footer");
  bar.className = "w2k-taskbar";
  bar.innerHTML =
    `<button type="button" class="tb-start">${ico("logo")}<span>Start</span></button>` +
    `<div class="tb-tasks"></div>` +
    `<div class="tb-tray"><span class="tb-eye" title="Blinko is watching">${ico("eye")}</span><span class="tb-clock"></span></div>`;
  msger.appendChild(bar);
  keepFocus(bar);
  keepFocus(desk);

  const menu = document.createElement("div");
  menu.className = "w2k-menu";
  menu.hidden = true;
  menu.innerHTML =
    `<div class="w2k-menu-banner"><span>FugCult<b>2000</b></span></div><div class="w2k-menu-items"></div>`;
  desk.appendChild(menu);

  const tasks = bar.querySelector(".tb-tasks");
  const clock = bar.querySelector(".tb-clock");
  function tick() {
    const d = new Date();
    let h = d.getHours() % 12 || 12;
    clock.textContent = `${h}:${String(d.getMinutes()).padStart(2, "0")} ${d.getHours() < 12 ? "AM" : "PM"}`;
  }
  tick();
  setInterval(tick, 15000);

  // ------------------------------------------------------------ windows
  let zTop = 10;
  const wins = new Set();

  function focusWin(w) {
    for (const o of wins) o.el.classList.toggle("inactive", o !== w);
    for (const o of wins) o.btn.classList.toggle("active", o === w && !o.el.hidden);
    if (w) w.el.style.zIndex = ++zTop;
  }

  function openWin({ title, icon, cls = "", body, w, h, onClose, modal }) {
    closeMenu();
    const el = document.createElement("div");
    el.className = `w2k-win ${cls}`;
    el.innerHTML =
      `<div class="w2k-title">${ico(icon)}<span class="w2k-title-text"></span>` +
      (modal ? "" : `<button type="button" class="w2k-tbtn w2k-min" aria-label="Minimize">${ico("min")}</button>`) +
      `<button type="button" class="w2k-tbtn w2k-close" aria-label="Close">${ico("x")}</button></div>` +
      `<div class="w2k-body"></div>`;
    el.querySelector(".w2k-title-text").textContent = title;
    const bodyEl = el.querySelector(".w2k-body");
    if (typeof body === "string") bodyEl.innerHTML = body; else if (body) bodyEl.appendChild(body);
    if (w) el.style.width = w;
    if (h) el.style.height = h;
    desk.appendChild(el);

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "tb-task";
    btn.innerHTML = `${ico(icon)}<span></span>`;
    btn.querySelector("span").textContent = title;
    if (!modal) tasks.appendChild(btn);

    const win = { el, btn, body: bodyEl, title, setTitle(t) { el.querySelector(".w2k-title-text").textContent = t; btn.querySelector("span").textContent = t; } };
    win.close = () => {
      if (!wins.has(win)) return;
      wins.delete(win);
      el.remove();
      btn.remove();
      if (onClose) onClose();
      focusWin([...wins].filter((o) => !o.el.hidden).pop());
    };
    wins.add(win);

    el.querySelector(".w2k-close").addEventListener("click", win.close);
    const minB = el.querySelector(".w2k-min");
    if (minB) minB.addEventListener("click", () => { el.hidden = true; focusWin([...wins].filter((o) => !o.el.hidden).pop()); });
    btn.addEventListener("click", () => {
      const front = el.style.zIndex == zTop && !el.hidden;
      if (front) { el.hidden = true; focusWin(null); }
      else { el.hidden = false; focusWin(win); }
    });
    el.addEventListener("pointerdown", () => focusWin(win));

    // Centre on the desk, on the grid; drag by the title bar.
    requestAnimationFrame(() => {
      const dw = desk.clientWidth, dh = desk.clientHeight;
      el.style.left = `${snap(Math.max(0, (dw - el.offsetWidth) / 2))}px`;
      el.style.top = `${snap(Math.max(0, (dh - el.offsetHeight) / 2))}px`;
    });
    const title_ = el.querySelector(".w2k-title");
    title_.addEventListener("pointerdown", (e) => {
      if (e.target.closest("button")) return;
      const sx = e.clientX, sy = e.clientY, ox = el.offsetLeft, oy = el.offsetTop;
      title_.setPointerCapture(e.pointerId);
      const move = (m) => {
        const x = Math.min(Math.max(0, ox + m.clientX - sx), desk.clientWidth - el.offsetWidth);
        const y = Math.min(Math.max(0, oy + m.clientY - sy), desk.clientHeight - G() * 11);
        el.style.left = `${snap(x)}px`;
        el.style.top = `${snap(y)}px`;
      };
      const up = () => { title_.removeEventListener("pointermove", move); title_.removeEventListener("pointerup", up); };
      title_.addEventListener("pointermove", move);
      title_.addEventListener("pointerup", up);
    });
    focusWin(win);
    return win;
  }

  function msgBox(title, text, icon = "warn", okText = "OK") {
    const body = document.createElement("div");
    body.className = "w2k-msgbox";
    body.innerHTML = `<div class="w2k-msgbox-row">${ico(icon, 2)}<p></p></div><button type="button" class="w2k-btn">${okText}</button>`;
    body.querySelector("p").textContent = text;
    const win = openWin({ title, icon: "logo", body, modal: true, cls: "w2k-dialog" });
    body.querySelector("button").addEventListener("click", win.close);
    return win;
  }

  // ------------------------------------------------------------ start menu
  const APPS = [
    { label: "Soul Sweeper", icon: "sigil", run: () => openSweeper() },
    { label: "Exploder", icon: "folder", run: () => openExploder() },
    { label: "Scribe 2000", icon: "scribe", run: () => openScribe() },
    null,
    { label: "Help", icon: "txt", run: () => msgBox("Help", "Help is not available. Have you considered offering your thumb at the kiosk?") },
    { label: "Run...", icon: "exe", run: () => msgBox("Run", "Run where? There is no escape from FugCult.", "warn", "Accept fate") },
    null,
    { label: "Shut Down...", icon: "eye", run: () => shutDown() },
  ];
  const items = menu.querySelector(".w2k-menu-items");
  for (const a of APPS) {
    if (!a) { items.insertAdjacentHTML("beforeend", `<hr>`); continue; }
    const b = document.createElement("button");
    b.type = "button";
    b.className = "w2k-menu-item";
    b.innerHTML = `${ico(a.icon)}<span></span>`;
    b.querySelector("span").textContent = a.label;
    b.addEventListener("click", () => { closeMenu(); a.run(); });
    items.appendChild(b);
  }
  const startBtn = bar.querySelector(".tb-start");
  function closeMenu() { menu.hidden = true; startBtn.classList.remove("down"); }
  startBtn.addEventListener("click", () => {
    menu.hidden = !menu.hidden;
    startBtn.classList.toggle("down", !menu.hidden);
    if (!menu.hidden) menu.style.zIndex = ++zTop + 1000;
  });
  document.addEventListener("pointerdown", (e) => {
    if (!menu.hidden && !e.target.closest(".w2k-menu, .tb-start")) closeMenu();
  }, true);
  bar.querySelector(".tb-eye").addEventListener("click", () =>
    msgBox("Blinko", "Blinko is watching. Blinko is always watching. (Lovingly.)", "eye"));

  function shutDown() {
    const scr = document.createElement("div");
    scr.className = "w2k-shutdown";
    scr.innerHTML = "<p>It is now safe to leave the cult.</p><p class=\"small\">(It is not. Nobody leaves.)</p>";
    msger.appendChild(scr);
    setTimeout(() => {
      if (window.CRT) window.CRT.cycle(() => scr.remove(), 900);
      else scr.remove();
    }, 2600);
  }

  // ------------------------------------------------------------ Soul Sweeper
  const SW = { cols: 9, rows: 9, sigils: 10 };
  let sweeperWin = null;
  function openSweeper() {
    if (sweeperWin) { sweeperWin.el.hidden = false; focusWin(sweeperWin); return; }
    const root = document.createElement("div");
    root.className = "sw";
    root.innerHTML =
      `<div class="sw-top"><span class="sw-lcd sw-left"></span>` +
      `<button type="button" class="sw-face"></button>` +
      `<button type="button" class="sw-mode" title="Place wards">${ico("ward")}</button>` +
      `<span class="sw-lcd sw-time"></span></div>` +
      `<div class="sw-grid"></div><div class="sw-status"></div>`;
    const gridEl = root.querySelector(".sw-grid");
    const face = root.querySelector(".sw-face");
    const modeBtn = root.querySelector(".sw-mode");
    const leftEl = root.querySelector(".sw-left");
    const timeEl = root.querySelector(".sw-time");
    const status = root.querySelector(".sw-status");
    gridEl.style.gridTemplateColumns = `repeat(${SW.cols}, calc(var(--g) * 12))`;

    let cells, started, over, opened, timer, t0, wardMode = false;
    const FACES = {
      ok: { E: PAL.y, M: PAL.k }, press: { E: PAL.w, M: PAL.w },
      dead: { E: PAL.g, M: PAL.g }, won: { E: PAL.R, M: PAL.R },
    };
    const setFace = (f) => { face.innerHTML = sprite(SPR.hood, 1, FACES[f]); };
    const lcd = (n) => String(Math.max(-99, Math.min(999, n))).padStart(3, "0");
    const neighbours = (i) => {
      const x = i % SW.cols, y = Math.floor(i / SW.cols), out = [];
      for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
        const nx = x + dx, ny = y + dy;
        if ((dx || dy) && nx >= 0 && ny >= 0 && nx < SW.cols && ny < SW.rows) out.push(ny * SW.cols + nx);
      }
      return out;
    };

    function reset() {
      clearInterval(timer);
      cells = Array.from({ length: SW.cols * SW.rows }, () => ({ sigil: false, open: false, ward: false, n: 0 }));
      started = over = false;
      opened = 0;
      gridEl.innerHTML = "";
      cells.forEach((c, i) => {
        const d = document.createElement("div");
        d.className = "sw-cell";
        d.dataset.i = i;
        c.el = d;
        gridEl.appendChild(d);
      });
      setFace("ok");
      status.textContent = "Find the sigils. Ward them with candles.";
      leftEl.textContent = lcd(SW.sigils);
      timeEl.textContent = lcd(0);
    }

    function plant(safe) {
      const banned = new Set([safe, ...neighbours(safe)]);
      let n = 0;
      while (n < SW.sigils) {
        const i = Math.floor(Math.random() * cells.length);
        if (banned.has(i) || cells[i].sigil) continue;
        cells[i].sigil = true;
        n++;
      }
      cells.forEach((c, i) => { c.n = neighbours(i).filter((j) => cells[j].sigil).length; });
      started = true;
      t0 = Date.now();
      timer = setInterval(() => { timeEl.textContent = lcd(Math.floor((Date.now() - t0) / 1000)); }, 250);
    }

    function reveal(i) {
      const stack = [i];
      while (stack.length) {
        const j = stack.pop(), c = cells[j];
        if (c.open || c.ward) continue;
        c.open = true;
        opened++;
        c.el.classList.add("open");
        if (c.n) { c.el.textContent = c.n; c.el.dataset.n = c.n; }
        else stack.push(...neighbours(j));
      }
    }

    function lose(i) {
      over = true;
      clearInterval(timer);
      cells.forEach((c) => {
        if (c.sigil && !c.ward) { c.el.classList.add("open"); c.el.innerHTML = ico("sigil"); }
        else if (!c.sigil && c.ward) c.el.classList.add("wrong");
      });
      cells[i].el.classList.add("boom");
      setFace("dead");
      status.textContent = "Your soul has been swept. Tap the hood to try again.";
    }

    function checkWin() {
      if (opened !== cells.length - SW.sigils) return;
      over = true;
      clearInterval(timer);
      cells.forEach((c) => { if (c.sigil && !c.ward) { c.ward = true; c.el.innerHTML = ico("ward"); } });
      leftEl.textContent = lcd(0);
      setFace("won");
      const s = Math.floor((Date.now() - t0) / 1000);
      status.textContent = `All sigils warded in ${s}s. Blinko is mildly impressed.`;
    }

    function toggleWard(i) {
      const c = cells[i];
      if (c.open) return;
      c.ward = !c.ward;
      c.el.innerHTML = c.ward ? ico("ward") : "";
      leftEl.textContent = lcd(SW.sigils - cells.filter((x) => x.ward).length);
    }

    function act(i, ward) {
      if (over) return;
      const c = cells[i];
      if (ward) { toggleWard(i); return; }
      if (c.ward) return;
      if (!started) plant(i);
      if (c.open) {
        // Chord: a number with that many wards around it opens the rest.
        const ns = neighbours(i);
        if (c.n && ns.filter((j) => cells[j].ward).length === c.n) {
          for (const j of ns) {
            if (cells[j].ward || cells[j].open) continue;
            if (cells[j].sigil) { lose(j); return; }
            reveal(j);
          }
          checkWin();
        }
        return;
      }
      if (c.sigil) { lose(i); return; }
      reveal(i);
      checkWin();
    }

    // Tap opens; long-press, right-click or ward mode places a candle.
    let press = null;
    gridEl.addEventListener("pointerdown", (e) => {
      const cell = e.target.closest(".sw-cell");
      if (!cell || over) return;
      e.preventDefault();
      setFace("press");
      const i = +cell.dataset.i;
      press = { i, long: false, t: setTimeout(() => { press.long = true; act(i, true); setFace("ok"); }, 450) };
    });
    const end = (e) => {
      if (!press) return;
      clearTimeout(press.t);
      const p = press;
      press = null;
      if (!over) setFace("ok");
      if (p.long || e.type === "pointercancel") return;
      const cell = document.elementFromPoint(e.clientX, e.clientY);
      if (cell && cell.closest(".sw-cell") && +cell.closest(".sw-cell").dataset.i !== p.i) return;
      act(p.i, wardMode || e.button === 2);
    };
    gridEl.addEventListener("pointerup", end);
    gridEl.addEventListener("pointercancel", end);
    gridEl.addEventListener("contextmenu", (e) => e.preventDefault());
    face.addEventListener("click", reset);
    modeBtn.addEventListener("click", () => {
      wardMode = !wardMode;
      modeBtn.classList.toggle("down", wardMode);
      status.textContent = wardMode ? "Ward mode: taps place candles." : "Tap to open. Hold to place a candle.";
    });

    reset();
    sweeperWin = openWin({ title: "Soul Sweeper", icon: "sigil", body: root, cls: "w2k-fit",
      onClose: () => { clearInterval(timer); sweeperWin = null; } });
  }

  // ------------------------------------------------------------ files & lore
  const D = (children) => ({ dir: true, children });
  const FS = D({
    "My Documents": D({
      "diary.txt": `Dear Diary,

Went to a party. There was a computer in the corner with a face on it. It asked me my name. I told it. It asked me what my soul's favorite font was. I panicked and said "Arial".

The computer looked disappointed.

I think I am in a cult now? The snacks are good though.`,
      "passwords.txt": `hunter

...no. Nice try.

Blinko already knows all of your passwords. Blinko knows the one you use for everything and only change the last number of.`,
      "taxes_FINAL_final_v3.xls": { error: "This spreadsheet has been offered to the ancient algorithm. It was not accepted. Nobody wanted your taxes." },
      "resume_2003.doc": { doc: `JOB HISTORY

2001-2003  Professional Lurker, Various Forums
2003-now   Looking at kiosks at parties

SKILLS
- Can hold my thumb on things for a long time
- Can-do attitude
- High energy (verified by Blinko)

REFERENCES
Available upon summoning.` },
      "Cat Pictures": D({
        "cat_01.bmp": { img: "A cat. It is staring at you. It has been staring at you since 1998." },
        "cat_02.bmp": { img: "The same cat. Closer now." },
        "cat_03.bmp": { error: "This image is possessed. Please do not look directly at it." },
      }),
    }),
    "Program Files": D({
      "FugCult": D({
        "README.TXT": `FUGCULT(R) ENROLLMENT SYSTEM 2000
================================

FugCult was founded in 1999 in a server closet, when a very small
amount of Y2K panic met a very large amount of free pizza.

Our mission: to gather capable, high-energy people with a can-do
attitude, and to make them hold their thumbs on things.

INSTALLATION
  1. Scan the QR code.
  2. Answer the questions.
  3. There is no step 3. There is only the kiosk.

KNOWN ISSUES
  - Blinko may become emotional when the offering meter fills.
  - Do not mention Staplesworth to Blinko.`,
        "prophecy.txt": `THE PROPHECY OF THE THIRTEEN

When thirteen offerings are made upon the sacred scanner,
the lights of the warehouse shall run red,
and they shall swirl, and swirl,
and then they shall stop swirling, after about three minutes,
and everyone shall go back to dancing.`,
        "blinko.exe": { box: ["Blinko", "Blinko is already running. Blinko is ALWAYS running."] },
        "soulsweep.exe": { run: () => openSweeper() },
        "scribe2k.exe": { run: () => openScribe() },
        "changelog.log": `v1.0   Initial summoning.
v1.1   Fixed bug where initiates could leave.
v1.2   Re-added bug where initiates could leave (legal made us).
v1.3   Removed the word "blood" from all marketing materials.
v1.3.1 Removed it from the remaining marketing materials.
v2.0   Thumbs.`,
      }),
      "Avatar Academy": D({
        "yearbook_1997.txt": `AVATAR ACADEMY - CLASS OF '97
Senior Superlatives

* Most Likely to Start a Cult: Blinko
* Most Likely to Hold Things Together: Staplesworth
* Best Blinker: (vacant; Blinko failed Blinking 101)
* Most Helpful: Staplesworth (self-nominated)
* Most Ominous: Blinko
* Best Duo: Blinko & Staplesworth (rescinded after the Science Fair Incident)

"Keep in touch!"
  - nobody, to Staplesworth`,
        "report_card_blinko.txt": `AVATAR ACADEMY REPORT CARD - BLINKO

Helpfulness: A
Popping Up Unannounced: A+
Blinking 101: F (repeat course)
Theatrical Menace: A+
Playing Well With Staplers: D-

Teacher's comment: "Blinko shows great charisma, but must stop
asking classmates to press their thumbs on things."`,
        "detention_slip.txt": `DETENTION SLIP

Students: Blinko, Staplesworth
Offense: Science Fair, 1998. Blinko's volcano was in fact a
"summoning circle". Staplesworth stapled it shut. Blinko claims
he still owes him 40 staples.

Both students will write "I will not start a cult in the
gymnasium" 100 times.`,
      }),
    }),
    "Offering Bin": D({
      "my_free_will.dll": { error: "Restoring this file is not supported." },
      "second_thoughts.tmp": { error: "This file was emptied automatically when you scanned the QR code." },
      "old_logo.bmp": { img: "The old FugCult logo: a triangle with an eye. The new logo: a triangle with an eye, but redder." },
    }),
    "autoexec.bat": `@ECHO OFF
REM  FugCult boot sequence. Do not edit.
LOADHIGH C:\\FUGCULT\\SUMMON.COM /ETERNAL
SET BLINKO=WATCHING
SET THUMBS=REQUIRED
PATH C:\\FUGCULT;C:\\NO_ESCAPE
WIN`,
  });

  function fileIcon(name, node) {
    if (node.dir) return name === "Offering Bin" ? "bin" : "folder";
    if (/\.exe$/.test(name)) return "exe";
    if (/\.bmp$/.test(name)) return "img";
    if (/\.doc$/.test(name)) return "scribe";
    return "txt";
  }

  function openText(name, text) {
    const pre = document.createElement("pre");
    pre.className = "w2k-text";
    pre.textContent = text;
    openWin({ title: `${name} - Scrawl`, icon: "txt", body: pre, cls: "w2k-big" });
  }

  function openFile(name, node) {
    if (typeof node === "string") return openText(name, node);
    if (node.run) return node.run();
    if (node.box) return msgBox(node.box[0], node.box[1], "eye");
    if (node.error) return msgBox(name, node.error);
    if (node.doc) return openScribe(name, node.doc);
    if (node.img) {
      const d = document.createElement("div");
      d.className = "w2k-imgview";
      d.innerHTML = `${ico(/logo/.test(name) ? "logo" : "eye", 6)}<p></p>`;
      d.querySelector("p").textContent = node.img;
      openWin({ title: `${name} - Paint`, icon: "img", body: d });
    }
  }

  function openExploder() {
    let path = [];
    const root = document.createElement("div");
    root.className = "ex";
    root.innerHTML =
      `<div class="ex-bar"><button type="button" class="w2k-btn ex-up">Up</button><div class="ex-addr"></div></div>` +
      `<div class="ex-list"></div>`;
    const list = root.querySelector(".ex-list");
    const addr = root.querySelector(".ex-addr");
    const upBtn = root.querySelector(".ex-up");
    const win = openWin({ title: "Exploder", icon: "folder", body: root, cls: "w2k-big" });
    function show() {
      let node = FS;
      for (const p of path) node = node.children[p];
      const where = ["C:", ...path].join("\\") + "\\";
      addr.textContent = where;
      win.setTitle(`Exploder - ${path.length ? path[path.length - 1] : "C:"}`);
      upBtn.disabled = !path.length;
      list.innerHTML = "";
      const names = Object.keys(node.children).sort((a, b) =>
        (node.children[b].dir ? 1 : 0) - (node.children[a].dir ? 1 : 0) || a.localeCompare(b));
      for (const n of names) {
        const c = node.children[n];
        const row = document.createElement("button");
        row.type = "button";
        row.className = "ex-item";
        row.innerHTML = `${ico(fileIcon(n, c))}<span></span>`;
        row.querySelector("span").textContent = n;
        row.addEventListener("click", () => {
          if (c.dir) { path.push(n); show(); } else openFile(n, c);
        });
        list.appendChild(row);
      }
    }
    upBtn.addEventListener("click", () => { path.pop(); show(); });
    show();
  }

  // ------------------------------------------------------------ Scribe 2000
  const GOSSIP = [
    "Oh. You're one of HIS recruits. Blinko and I went to Avatar Academy together. Class of '97.",
    "He was voted Most Likely to Start a Cult. I was voted Most Likely to Hold Things Together. Guess which one of us got a kiosk.",
    "He failed Blinking 101. Twice. It's literally his NAME.",
    "That catchphrase of his? \"It looks like you're trying to...\" He copied it off my homework.",
    "He still owes me 40 staples from the 1998 science fair. I have not forgotten. Staplers never forget.",
    "I could have been a cult leader too. But some of us have principles. And a spring-loaded jaw.",
    "Don't give him your thumb. ...Fine, give him your thumb. Everyone does. Nobody ever offers ME a thumb.",
    "Want help writing him a strongly worded letter? I'll staple it to his forehead. Free of charge.",
    "Tell him Staplesworth says hi. He'll know. He'll be FURIOUS.",
  ];
  let scribeWin = null, gossipAt = 0, assistant = null;

  function openScribe(name = "Untitled", text = "") {
    if (scribeWin) scribeWin.close();
    const root = document.createElement("div");
    root.className = "sc";
    root.innerHTML =
      `<div class="sc-menu"><span>File</span><span>Edit</span><span>Insert</span><span>Format</span><span>Help</span></div>` +
      `<div class="sc-tools"><button type="button" class="w2k-btn sc-b">B</button><button type="button" class="w2k-btn sc-i">I</button>` +
      `<button type="button" class="w2k-btn sc-u">U</button><button type="button" class="w2k-btn sc-ask">Assistant</button></div>` +
      `<div class="sc-page"><textarea spellcheck="false" placeholder="Dear Blinko,"></textarea></div>`;
    const ta = root.querySelector("textarea");
    ta.value = text;
    let nagged = false;
    ta.addEventListener("input", () => {
      if (!nagged && ta.value.length > 20) {
        nagged = true;
        say("Writing to Blinko? Use small words. He only reads at a Level 2 Screensaver level.");
      }
    });
    for (const [cls, msg] of [["sc-b", "Bold? In THIS economy?"], ["sc-i", "Italics are just letters that are falling over. Like Blinko's career."],
      ["sc-u", "Underlining is for people who don't trust their own words. Blinko underlines everything."]]) {
      root.querySelector(`.${cls}`).addEventListener("click", () => say(msg));
    }
    root.querySelector(".sc-ask").addEventListener("click", () => say(GOSSIP[gossipAt++ % GOSSIP.length]));
    scribeWin = openWin({ title: `${name} - Scribe 2000`, icon: "scribe", body: root, cls: "w2k-big",
      onClose: () => { scribeWin = null; hideAssistant(true); } });
    setTimeout(() => { if (scribeWin) say(GOSSIP[gossipAt++ % GOSSIP.length]); }, 1200);
  }

  function say(text) {
    if (!assistant) {
      assistant = document.createElement("div");
      assistant.className = "st";
      assistant.innerHTML =
        `<div class="st-bubble"><p></p><div class="st-btns">` +
        `<button type="button" class="w2k-btn st-more">More gossip</button>` +
        `<button type="button" class="w2k-btn st-bye">Go away</button></div></div>` +
        `<div class="st-body">${ico("stapler", 3)}</div>`;
      desk.appendChild(assistant);
      assistant.querySelector(".st-more").addEventListener("click", () => say(GOSSIP[gossipAt++ % GOSSIP.length]));
      assistant.querySelector(".st-bye").addEventListener("click", () => {
        say("Fine. I'll be in the drawer. With the other staplers. Who RESPECT me.");
        setTimeout(() => hideAssistant(), 2200);
      });
      void assistant.offsetWidth;
    }
    assistant.style.zIndex = zTop + 500;
    assistant.classList.remove("leaving");
    assistant.classList.add("shown");
    assistant.querySelector("p").textContent = text;
  }

  function hideAssistant(now) {
    if (!assistant) return;
    const a = assistant;
    assistant = null;
    if (now) { a.remove(); return; }
    a.classList.add("leaving");
    setTimeout(() => a.remove(), 600);
  }
})();
