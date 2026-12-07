# Cloudflare backend

Replaces the Flask/OpenAI-Assistants server (Heroku is gone). A Worker serves the
chat page and API; one SQLite Durable Object holds chat threads and the
applicant queue the kiosk polls.

- Live: https://blood-cult.kbalke.workers.dev (QR on the kiosk points here)
- Model: Claude Haiku 5.5 (`CLAUDE_MODEL`) when the `ANTHROPIC_API_KEY` secret
  is set; otherwise OpenRouter (`OPENROUTER_API_KEY`) or Workers AI (`AI_MODEL`).
  Note: this account's Workers AI is on the free 10k-neurons/day tier.
- Offering gate: nobody is queued before 4 guest messages, and a second model
  call (`JUDGE_MODEL`) must confirm 3 genuine exam answers. Guest input has
  `<<`, `>>` and `OFFERING:` stripped.
- Cult leader prompt: `src/prompt.js`. The model appends `<<OFFERING:Name>>`
  when the initiate passes; the Worker strips it and queues the applicant.
- Kiosk endpoints (`/passed`, `/accept`, `/accepted`, `/accepted_count`) require
  header `X-Kiosk-Token` = the `KIOSK_TOKEN` secret. The Pi reads it from
  `~/.kiosk.env`.

Deploy: `npm install && CLOUDFLARE_API_TOKEN=... CLOUDFLARE_ACCOUNT_ID=... npx wrangler deploy`
Smoke test: `python3 test_e2e.py https://blood-cult.kbalke.workers.dev <token file> [--accept]`

## Transcripts (for prompt tuning)

Every chat is stored in the Durable Object. Assistant turns record the model,
a prompt version (hash of `SYSTEM_PROMPT`) and the raw model output (including
the hidden `<<OFFERING:...>>` marker). Read them with the `ADMIN_TOKEN` secret:

    python3 transcripts.py --token-file <admin token file> list
    python3 transcripts.py --token-file <admin token file> show 1
    python3 transcripts.py --token-file <admin token file> export -o transcripts.jsonl

Endpoints: `/admin/threads`, `/admin/threads/<id>`, `/admin/export.jsonl?since=`,
`/admin/prompt` (header `X-Admin-Token`; disabled if the secret is unset).

Deploy gotchas: run `wrangler deploy` *after* any `wrangler secret put` (a secret
upload can create a version from older code), and the Durable Object can keep
serving the previous code for up to about a minute after a deploy.

## Evals

    python3 evals/run_evals.py --token-file <admin token file> [--runs 3] [--only happy_path] [-v]

Scenarios in `evals/scenarios.py` cover every rule id in `src/prompt.js`
(P*, I*, M*, R*); the runner warns about uncovered rules. Chats run in an
isolated "eval" Durable Object (never the kiosk queue). Scripted turns plus a
simulated guest (Claude) that answers Blinko's actual questions; code checks
for hard rules, an LLM judge (`/admin/judge`) for qualitative ones. Hard checks
must pass every run. Results land in `evals/results/` (gitignored).
Each full run makes a few hundred model calls on your Anthropic key.

## CRT effect

`public/static/js/crt.js`: WebGL multiply mask (scanlines, aperture grille,
vignette, curved black bezel flush with the viewport) + an SVG displacement
filter that warps the whole UI with the same tube geometry, so the chat
window curves with the glass. `CURVE`/`CORNER` constants tune it. `?warp=0`
disables the content warp. Respects prefers-reduced-motion.
