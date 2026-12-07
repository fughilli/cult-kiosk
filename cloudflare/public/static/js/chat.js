// Chat client for the Cloudflare backend. Thread id is the URL path.
(function () {
  const threadId = location.pathname.replace(/^\//, "");
  const chat = document.querySelector(".msger-chat");
  const form = document.querySelector(".msger-inputarea");
  const input = document.getElementById("submit-text");
  const button = document.getElementById("submit-button");

  const BOT_NAME = "Blinko";
  const USER_NAME = "You";
  let announcedAccepted = false;
  let announcedExpired = false;
  const shown = new Set(); // message ids already on screen
  let lastAt = 0;           // created_at of the newest message shown
  const meterEl = document.querySelector(".msger-header-meter");

  const esc = (s) =>
    String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const fmt = (d) => new Intl.DateTimeFormat("en-US", { hour: "2-digit", minute: "2-digit" }).format(d);

  function append(msg) {
    if (msg.id) {
      if (shown.has(msg.id)) return null;
      shown.add(msg.id);
    }
    if (msg.created_at) lastAt = Math.max(lastAt, msg.created_at);
    const user = msg.role === "user";
    const el = document.createElement("div");
    el.className = `msg ${user ? "right" : "left"}-msg`;
    el.innerHTML = `
      <div class="msg-img ${user ? "msg-img-user" : "msg-img-bot"}"></div>
      <div class="msg-bubble">
        <div class="msg-info">
          <div class="msg-info-name">${user ? USER_NAME : BOT_NAME}</div>
          <div class="msg-info-time">${fmt(new Date((msg.created_at || Date.now() / 1000) * 1000))}</div>
        </div>
        <div class="msg-text">${esc(msg.content)}</div>
      </div>`;
    chat.appendChild(el);
    // Pop the new message into view instantly (retro-scroll.js keeps it there).
    if (window.RetroScroll) window.RetroScroll.toBottom();
    else chat.scrollTop = chat.scrollHeight;
    return el;
  }

  // While Blinko replies the field stays fully editable (the guest can type the
  // next answer); only sending is blocked. Making a focused field disabled OR
  // read-only makes phone keyboards close (and power-cycles the CRT).
  let busyNow = false;
  function setBusy(busy, placeholder) {
    busyNow = busy;
    button.disabled = busy;
    if (typeof placeCaret === "function") setTimeout(placeCaret);
    input.placeholder = placeholder || "Speak, mortal...";
    if (!busy && document.activeElement !== input && input.dataset.touched) input.focus();
  }

  // Tapping Send must not move focus off the text field (that closes the keyboard).
  button.addEventListener("pointerdown", (e) => e.preventDefault());
  button.addEventListener("mousedown", (e) => e.preventDefault());
  input.addEventListener("focus", () => { input.dataset.touched = "1"; });

  // Text cursor drawn as a one-grid-pixel bar (a native caret is too thin to
  // survive the pixelation filter).
  const caret = document.createElement("span");
  caret.className = "msger-caret";
  caret.hidden = true;
  form.appendChild(caret);
  // Where the cursor is: lay the text out in a hidden copy of the field (same
  // font, width and wrapping) and find a marker after the text before it.
  const mirror = document.createElement("div");
  mirror.className = "msger-input msger-input-mirror";
  mirror.setAttribute("aria-hidden", "true");
  form.appendChild(mirror);
  const marker = document.createElement("span");
  function placeCaret() {
    if (document.activeElement !== input) { caret.hidden = true; return; }
    const g = (window.CRT_GRID && window.CRT_GRID.g) || 3;
    const pos = input.selectionStart == null ? input.value.length : input.selectionStart;
    mirror.style.width = `${input.offsetWidth}px`;
    mirror.textContent = input.value.slice(0, pos);
    marker.textContent = "\u200b";
    mirror.appendChild(marker);
    const x = Math.round(marker.offsetLeft / g) * g;
    // The marker's box is the font's full height; centre it on its 9g line.
    const lineTop = marker.offsetTop + (marker.offsetHeight - 9 * g) / 2;
    // Scroll by whole lines (two visible), keeping the cursor's line in view.
    const LH = 9 * g, line = Math.max(0, Math.round(lineTop / LH));
    let first = Math.round(input.scrollTop / LH);
    if (line < first) first = line;
    if (line > first + 1) first = line - 1;
    if (Math.abs(input.scrollTop - first * LH) > 0.5) input.scrollTop = first * LH;
    const y = Math.round((lineTop + g - first * LH) / g) * g;
    caret.style.left = `${input.offsetLeft + x}px`;
    caret.style.top = `${input.offsetTop + y}px`;
    caret.hidden = y < 0 || y + 8 * g > input.clientHeight + g / 2;
    if (caret.hidden) return;
    caret.style.animation = "none";
    void caret.offsetWidth; // restart the blink so it's solid while typing
    caret.style.animation = "";
  }
  for (const ev of ["focus", "blur", "input", "keyup", "click", "select", "scroll"]) input.addEventListener(ev, placeCaret);
  // Enter sends (the phone keyboard's key says "Send"); Shift+Enter is a new line.
  input.addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
      e.preventDefault();
      form.requestSubmit();
    }
  });
  document.addEventListener("selectionchange", placeCaret);
  window.addEventListener("resize", placeCaret);

  async function api(method, path, body) {
    const r = await fetch(path, {
      method,
      headers: body ? { "content-type": "application/json" } : {},
      body: body ? JSON.stringify(body) : undefined,
    });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(data.error || `HTTP ${r.status}`);
    return data;
  }

  // Local-only Blinko line with an action button (not stored on the server).
  function appendAction(text, label, onClick) {
    const el = append({ role: "assistant", content: text });
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "msg-action";
    btn.textContent = label;
    btn.addEventListener("click", () => onClick(btn));
    el.querySelector(".msg-bubble").appendChild(btn);
    if (window.RetroScroll) window.RetroScroll.toBottom();
  }

  function showMeter(m) {
    if (!meterEl || !m) return;
    const vortex = !!m.vortex_until;
    meterEl.textContent = vortex ? `${m.size}/${m.size}` : `${m.count}/${m.size}`;
    meterEl.classList.toggle("vortex", vortex);
  }

  // One poll loop: messages Blinko sends on his own (vetting requests, a
  // clan member vouching), the kiosk accepting the offering, an expired
  // summons, and the offering meter.
  async function poll() {
    if (document.hidden || busyNow) return;
    try {
      const { messages } = await api("GET", `/threads/${threadId}/messages?after=${lastAt}`);
      for (const m of messages) if (m.role === "assistant") append(m);
      const { applicant, meter } = await api("GET", `/threads/${threadId}/status`);
      showMeter(meter);
      if (!applicant) return;
      if (applicant.status === "accepted" && !announcedAccepted) {
        announcedAccepted = true;
        append({
          role: "assistant",
          content: `Your offering has been received, ${applicant.name}. The pact is sealed. Welcome to FugCult®.`,
        });
      }
      if (applicant.status === "expired" && !announcedExpired) {
        announcedExpired = true;
        appendAction("⌛ Your summons expired before you reached the kiosk. Stand before it and I shall call you again.",
          "Summon me again", async (btn) => {
            btn.disabled = true;
            try {
              const r = await api("POST", `/threads/${threadId}/resummon`, {});
              if (r.success) {
                announcedExpired = false;
                append({ role: "assistant", content: `Your name glows upon the kiosk once more, ${applicant.name}. Hurry, and HOLD your thumb on the scanner!` });
              } else btn.disabled = false;
            } catch (_) { btn.disabled = false; }
          });
      }
      if (applicant.status === "passed") announcedExpired = false;
    } catch (_) {}
  }
  setInterval(poll, 4000);

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    if (busyNow) return; // one message at a time; keep what they typed
    const text = input.value.trim();
    if (!text) return;
    const pending = append({ role: "user", content: text });
    input.value = "";
    setBusy(true, "Blinko is thinking...");
    try {
      const resp = await api("POST", `/threads/${threadId}/messages`, { message: text });
      append(resp.reply);
    } catch (err) {
      pending.remove();
      input.value = text;
      append({ role: "assistant", content: `(${err.message})` });
    } finally {
      setBusy(false);
    }
  });

  (async () => {
    try {
      const { messages } = await api("GET", `/threads/${threadId}/messages`);
      messages.forEach(append);
      const { applicant, meter } = await api("GET", `/threads/${threadId}/status`);
      showMeter(meter);
      if (applicant && applicant.status === "accepted") announcedAccepted = true;
    } catch (err) {
      append({ role: "assistant", content: `(${err.message})` });
    }
  })();
})();
