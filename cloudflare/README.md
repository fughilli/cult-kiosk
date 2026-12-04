# Cloudflare backend

Replaces the Flask/OpenAI-Assistants server (Heroku is gone). A Worker serves the
chat page and API; one SQLite Durable Object holds chat threads and the
applicant queue the kiosk polls.

- Live: https://blood-cult.kbalke.workers.dev (QR on the kiosk points here)
- Model: Workers AI `AI_MODEL` in wrangler.toml (default Llama 3.3 70B fast).
  To use OpenRouter instead: `npx wrangler secret put OPENROUTER_API_KEY`
  and optionally set the `OPENROUTER_MODEL` var.
- Cult leader prompt: `src/prompt.js`. The model appends `<<OFFERING:Name>>`
  when the initiate passes; the Worker strips it and queues the applicant.
- Kiosk endpoints (`/passed`, `/accept`, `/accepted`, `/accepted_count`) require
  header `X-Kiosk-Token` = the `KIOSK_TOKEN` secret. The Pi reads it from
  `~/.kiosk.env`.

Deploy: `npm install && CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=... npx wrangler deploy`
Smoke test: `python3 test_e2e.py https://blood-cult.kbalke.workers.dev <token file> [--accept]`
