// Blood cult kiosk backend on Cloudflare Workers.
//
// Replaces the old Flask + OpenAI Assistants server. All state (chat threads
// and the applicant queue the kiosk polls) lives in a single SQLite-backed
// Durable Object, so the kiosk's /passed -> /accept handshake stays consistent.
//
// Kiosk-facing endpoints are kept compatible with backend.py:
//   GET /passed          -> {uuid: {name, uuid}} of applicants awaiting a thumb
//   GET /accept?uuid=... -> {success}
//   GET /accepted, /accepted_count
// If the KIOSK_TOKEN secret is set, those require header X-Kiosk-Token.

import { DurableObject } from "cloudflare:workers";
import { SYSTEM_PROMPT, GREETING } from "./prompt.js";

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
const PASSED_TTL_MS = 20 * 60 * 1000; // stale applicants drop off the kiosk queue
const MAX_USER_MSG_CHARS = 500;
const MAX_MSGS_PER_THREAD = 80;
const PER_IP_PER_MIN = 20;
// The model signals acceptance with this marker; it is stripped before display.
const PASS_RE = /<<\s*OFFERING\s*:\s*([^>]{1,60})>>/i;

const json = (obj, status = 200) =>
  new Response(JSON.stringify(obj), {
    status,
    headers: { "content-type": "application/json", "cache-control": "no-store" },
  });

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const path = url.pathname;
    const store = env.STORE.get(env.STORE.idFromName("main"));

    if (path === "/" && request.method === "GET") {
      return Response.redirect(`${url.origin}/${crypto.randomUUID()}`, 302);
    }
    if (path === "/healthz") return json({ ok: true, model: modelName(env) });

    // Kiosk endpoints.
    if (["/passed", "/accept", "/accepted", "/accepted_count"].includes(path)) {
      if (env.KIOSK_TOKEN && request.headers.get("x-kiosk-token") !== env.KIOSK_TOKEN) {
        return json({ error: "unauthorized" }, 401);
      }
      return store.fetch(request);
    }

    // Chat API.
    let m = path.match(/^\/threads\/([0-9a-f-]{36})\/(messages|status)$/);
    if (m && UUID_RE.test(m[1])) return store.fetch(request);

    // Chat page: /<thread uuid>
    m = path.match(/^\/([0-9a-f-]{36})$/);
    if (m && UUID_RE.test(m[1]) && request.method === "GET") {
      const page = await env.ASSETS.fetch(new URL("/chat.html", url.origin));
      return new Response(page.body, {
        headers: { "content-type": "text/html; charset=utf-8", "cache-control": "no-store" },
      });
    }
    return env.ASSETS.fetch(request);
  },
};

function modelName(env) {
  return env.OPENROUTER_API_KEY
    ? `openrouter:${env.OPENROUTER_MODEL || "google/gemini-2.5-flash-lite"}`
    : `workers-ai:${env.AI_MODEL}`;
}

async function chatComplete(env, messages) {
  if (env.OPENROUTER_API_KEY) {
    const r = await fetch("https://openrouter.ai/api/v1/chat/completions", {
      method: "POST",
      headers: {
        authorization: `Bearer ${env.OPENROUTER_API_KEY}`,
        "content-type": "application/json",
      },
      body: JSON.stringify({
        model: env.OPENROUTER_MODEL || "google/gemini-2.5-flash-lite",
        messages,
        max_tokens: 300,
        temperature: 0.9,
      }),
    });
    if (!r.ok) throw new Error(`openrouter ${r.status}: ${(await r.text()).slice(0, 200)}`);
    const d = await r.json();
    return d.choices?.[0]?.message?.content ?? "";
  }
  const out = await env.AI.run(env.AI_MODEL, { messages, max_tokens: 300, temperature: 0.9 });
  const resp = out?.response ?? out?.choices?.[0]?.message?.content ?? "";
  return typeof resp === "string" ? resp : JSON.stringify(resp);
}

export class Store extends DurableObject {
  constructor(ctx, env) {
    super(ctx, env);
    this.sql = ctx.storage.sql;
    this.sql.exec(`
      CREATE TABLE IF NOT EXISTS messages (
        id TEXT PRIMARY KEY, thread_id TEXT NOT NULL, role TEXT NOT NULL,
        content TEXT NOT NULL, created_at REAL NOT NULL);
      CREATE INDEX IF NOT EXISTS messages_thread ON messages(thread_id, created_at);
      CREATE TABLE IF NOT EXISTS applicants (
        uuid TEXT PRIMARY KEY, name TEXT NOT NULL, thread_id TEXT NOT NULL,
        status TEXT NOT NULL, created_at REAL NOT NULL, accepted_at REAL);
    `);
    this.ipHits = new Map();
    this.busy = new Set(); // threads with a model call in flight
  }

  async fetch(request) {
    const url = new URL(request.url);
    const path = url.pathname;
    const now = Date.now();

    if (path === "/passed") {
      const rows = this.sql
        .exec("SELECT uuid, name FROM applicants WHERE status='passed' AND created_at > ? ORDER BY created_at",
          now - PASSED_TTL_MS)
        .toArray();
      return json(Object.fromEntries(rows.map((r) => [r.uuid, { name: r.name, uuid: r.uuid }])));
    }
    if (path === "/accept") {
      const uuid = url.searchParams.get("uuid") || "";
      const c = this.sql.exec(
        "UPDATE applicants SET status='accepted', accepted_at=? WHERE uuid=? AND status='passed'", now, uuid);
      return json({ success: c.rowsWritten > 0 });
    }
    if (path === "/accepted") {
      const rows = this.sql.exec("SELECT uuid, name FROM applicants WHERE status='accepted'").toArray();
      return json(Object.fromEntries(rows.map((r) => [r.uuid, { name: r.name, uuid: r.uuid }])));
    }
    if (path === "/accepted_count") {
      const n = this.sql.exec("SELECT COUNT(*) AS n FROM applicants WHERE status='accepted'").one().n;
      return json({ count: n, success: true });
    }

    const [, , threadId, kind] = path.split("/");

    if (kind === "status") {
      const row = this.sql
        .exec("SELECT name, status FROM applicants WHERE thread_id=? ORDER BY created_at DESC LIMIT 1", threadId)
        .toArray()[0];
      return json({ applicant: row || null });
    }

    if (request.method === "GET") return json({ messages: this.history(threadId) });

    if (request.method === "POST") {
      const ip = request.headers.get("cf-connecting-ip") || "?";
      if (!this.allowIp(ip, now)) return json({ error: "The spirits grow weary. Slow down." }, 429);

      let body;
      try { body = await request.json(); } catch { return json({ error: "bad json" }, 400); }
      const text = String(body?.message ?? "").trim().slice(0, MAX_USER_MSG_CHARS);
      if (!text) return json({ error: "message is required" }, 400);

      if (this.busy.has(threadId)) return json({ error: "Patience. Blinko is still speaking." }, 409);
      const hist = this.history(threadId);
      if (hist.length >= MAX_MSGS_PER_THREAD) {
        return json({ error: "This audience has ended. Scan the kiosk again to begin anew." }, 429);
      }

      const userMsg = this.insert(threadId, "user", text);
      this.busy.add(threadId);
      let raw;
      try {
        const msgs = [
          { role: "system", content: SYSTEM_PROMPT },
          ...[...hist, userMsg].map((x) => ({ role: x.role, content: x.content })),
        ];
        raw = await chatComplete(this.env, msgs);
      } catch (e) {
        console.error("model error", e);
        this.sql.exec("DELETE FROM messages WHERE id=?", userMsg.id);
        return json({ error: "The connection to the beyond flickered. Try again." }, 502);
      } finally {
        this.busy.delete(threadId);
      }

      let passed = null;
      const mm = raw.match(PASS_RE);
      let content = raw.replace(PASS_RE, "").replace(/<<[^>]*>>/g, "").trim();
      if (mm) {
        const name = mm[1].replace(/[^\p{L}\p{N} '\-.]/gu, "").trim().slice(0, 40) || "INITIATE";
        const existing = this.sql
          .exec("SELECT uuid, name, status FROM applicants WHERE thread_id=? AND status IN ('passed','accepted') AND created_at > ?",
            threadId, now - PASSED_TTL_MS)
          .toArray()[0];
        if (existing) {
          passed = existing;
        } else {
          const uuid = crypto.randomUUID();
          this.sql.exec("INSERT INTO applicants VALUES (?, ?, ?, 'passed', ?, NULL)", uuid, name, threadId, now);
          passed = { uuid, name, status: "passed" };
          console.log("applicant passed", name, uuid);
        }
      }
      if (!content) content = "...";
      const botMsg = this.insert(threadId, "assistant", content);
      return json({ message: userMsg, reply: botMsg, applicant: passed });
    }
    return json({ error: "not found" }, 404);
  }

  history(threadId) {
    const rows = this.sql
      .exec("SELECT id, role, content, created_at FROM messages WHERE thread_id=? ORDER BY created_at", threadId)
      .toArray();
    if (rows.length) return rows;
    return [this.insert(threadId, "assistant", GREETING)];
  }

  insert(threadId, role, content) {
    const m = { id: crypto.randomUUID(), role, content, created_at: Date.now() / 1000 };
    this.sql.exec("INSERT INTO messages VALUES (?, ?, ?, ?, ?)", m.id, threadId, role, content, m.created_at);
    return m;
  }

  allowIp(ip, now) {
    const minute = Math.floor(now / 60000);
    const e = this.ipHits.get(ip);
    if (!e || e.minute !== minute) {
      if (this.ipHits.size > 5000) this.ipHits.clear();
      this.ipHits.set(ip, { minute, n: 1 });
      return true;
    }
    return ++e.n <= PER_IP_PER_MIN;
  }
}
