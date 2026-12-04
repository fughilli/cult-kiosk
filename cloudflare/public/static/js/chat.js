// Chat client for the Cloudflare backend. Thread id is the URL path.
(function () {
  const threadId = location.pathname.replace(/^\//, "");
  const chat = document.querySelector(".msger-chat");
  const form = document.querySelector(".msger-inputarea");
  const input = document.getElementById("submit-text");
  const button = document.getElementById("submit-button");

  const BOT_NAME = "Blinko";
  const USER_NAME = "Guest User 1";
  let statusTimer = null;
  let announcedAccepted = false;

  const esc = (s) =>
    String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));

  const fmt = (d) => new Intl.DateTimeFormat("en-US", { hour: "2-digit", minute: "2-digit" }).format(d);

  function append(msg) {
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
    chat.scrollTop = chat.scrollHeight;
    return el;
  }

  function setBusy(busy, placeholder) {
    button.disabled = busy;
    input.disabled = busy;
    input.placeholder = placeholder || "Enter your message...";
    if (!busy) input.focus();
  }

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

  function watchStatus() {
    if (statusTimer) return;
    statusTimer = setInterval(async () => {
      try {
        const { applicant } = await api("GET", `/threads/${threadId}/status`);
        if (applicant && applicant.status === "accepted" && !announcedAccepted) {
          announcedAccepted = true;
          clearInterval(statusTimer);
          append({
            role: "assistant",
            content: `🩸 Your offering has been received, ${applicant.name}. The pact is sealed. Welcome to DigiCult®.`,
          });
        }
      } catch (_) {}
    }, 3000);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;
    const pending = append({ role: "user", content: text });
    input.value = "";
    setBusy(true, "Blinko is thinking...");
    try {
      const resp = await api("POST", `/threads/${threadId}/messages`, { message: text });
      append(resp.reply);
      if (resp.applicant) watchStatus();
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
      const { applicant } = await api("GET", `/threads/${threadId}/status`);
      if (applicant) {
        if (applicant.status === "accepted") announcedAccepted = true;
        else watchStatus();
      }
    } catch (err) {
      append({ role: "assistant", content: `(${err.message})` });
    }
  })();
})();
