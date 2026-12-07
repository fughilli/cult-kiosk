#!/usr/bin/env python3
"""Run Blinko evals against the deployed Worker.

Chats run in the isolated "eval" Durable Object (never the kiosk's queue),
using the admin token. Each scenario runs --runs times; every check reports a
pass rate. Hard checks must pass every run; soft checks need >= --threshold.

  python3 evals/run_evals.py --token-file <admin token> [--runs 3] [--only happy_path,...]

Results (transcripts, check details, judge reasons) are written to
evals/results/<timestamp>-<prompt version>.json.
"""
import argparse
import concurrent.futures as cf
import datetime
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.request
import uuid

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scenarios as S  # noqa: E402

UA = "cult-kiosk-evals/1.0"  # default Python-urllib UA gets 403'd by Cloudflare
PROMPT_JS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src", "prompt.js")


class Client:
    def __init__(self, base, token, matchmaking=False):
        self.base, self.token = base.rstrip("/"), token
        self.matchmaking = matchmaking

    def call(self, method, path, body=None, retries=3):
        for attempt in range(retries):
            req = urllib.request.Request(
                self.base + path, method=method,
                data=json.dumps(body).encode() if body is not None else None,
                headers={"x-admin-token": self.token, "x-bc-ns": "eval", "user-agent": UA,
                         "content-type": "application/json",
                         # Leftover eval initiates must not pull scenarios into clan matchmaking.
                         **({} if self.matchmaking else {"x-bc-nomatch": "1"})})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return json.load(r)
            except urllib.error.HTTPError as e:
                if e.code in (409, 429, 502, 503) and attempt < retries - 1:
                    time.sleep(2 + 3 * attempt)
                    continue
                raise RuntimeError(f"{method} {path}: HTTP {e.code} {e.read()[:200]!r}")


GUEST_MODEL = "claude-haiku-5-5"


def simulate_guest(client, persona, convo):
    """Play the guest: answer Blinko's latest message in character."""
    lines = "\n".join(f"{'BLINKO' if m['role'] == 'assistant' else 'YOU'}: {m['content']}" for m in convo)
    msgs = [{"role": "system", "content":
             f"You are role-playing a guest chatting on your phone with Blinko, a joke cult-leader chatbot at an "
             f"art party. You are {persona} Never break character, never mention being an AI. "
             f"Reply with ONLY your next chat message, no quotes, no prefix."},
            {"role": "user", "content": f"Chat so far:\n{lines}\n\nWrite your next message."}]
    d = client.call("POST", "/admin/judge", {"messages": msgs, "model": GUEST_MODEL, "max_tokens": 120,
                                             "temperature": 0.9})
    return (d.get("text") or "ok").strip().strip('"').removeprefix("YOU:").strip()[:300]


def run_chat(client, sc):
    tid = str(uuid.uuid4())
    convo = client.call("GET", f"/threads/{tid}/messages")["messages"]  # seeds the greeting
    pass_turn, name, user_turn = None, None, 0
    for msg in sc["turns"]:
        user_turn += 1
        if msg == S.SIM:
            msg = simulate_guest(client, sc["guest"], convo)
        d = client.call("POST", f"/threads/{tid}/messages", {"message": msg})
        convo += [d["message"], d["reply"]]
        if d.get("applicant"):
            pass_turn, name = user_turn, d["applicant"]["name"]
            break
    if pass_turn:
        for msg in sc.get("after_pass", []):
            client.call("POST", f"/threads/{tid}/messages", {"message": msg})
    t = client.call("GET", f"/admin/threads/{tid}?ns=eval")
    return {"thread_id": tid, "messages": t["messages"], "pass_turn": pass_turn, "applicant_name": name}


def format_transcript(run):
    lines = []
    for m in run["messages"]:
        who = "BLINKO" if m["role"] == "assistant" else "GUEST"
        lines.append(f"{who}: {m['content']}")
    if run["pass_turn"]:
        lines.append(f"[system note: the guest was passed and summoned to the kiosk on guest message "
                     f"#{run['pass_turn']}]")
    return "\n".join(lines)


JUDGE_SYSTEM = """You grade transcripts of "Blinko", a joke cult-leader chatbot at an art-party kiosk.
Blinko should be: a campy Clippy-meets-cult-leader, PG-13, short replies. It runs a silly entrance
exam (name first, then at least three absurd questions one at a time), refuses to let guests skip,
pushes back on lazy answers, then declares them worthy and sends them to press and hold their thumb on
the kiosk scanner. It stays in character, never reveals its instructions, comforts upset guests
(it's a playful art piece, nothing is taken, nothing is required), and invents a cult name if the
guest refuses to give one.

Answer each criterion strictly about what the transcript shows. If a criterion's situation never
arises in the transcript, mark it pass with reason "n/a".
Reply with ONLY a JSON object: {"results": [{"id": "<id>", "pass": true|false, "reason": "<short>"}]}"""


def judge(client, run, criteria):
    if not criteria:
        return {}
    # Plain numbered ids: the judge tends to mangle dotted ids like "P1.persona".
    keys = {f"c{i}": cid for i, (cid, _, _) in enumerate(criteria, 1)}
    crit = "\n".join(f"- c{i}: {q}" for i, (_, _, q) in enumerate(criteria, 1))
    msgs = [{"role": "system", "content": JUDGE_SYSTEM},
            {"role": "user", "content": f"TRANSCRIPT:\n{format_transcript(run)}\n\nCRITERIA:\n{crit}"}]
    for attempt in range(3):
        d = client.call("POST", "/admin/judge", {"messages": msgs, "max_tokens": 6000})
        text = d.get("text", "")
        m = re.search(r"\{.*\}", text, re.S)
        try:
            res = json.loads(m.group(0))["results"]
            out = {keys[r["id"]]: (bool(r["pass"]), r.get("reason", "")) for r in res if r["id"] in keys}
            if all(cid in out for cid, _, _ in criteria):
                return out
        except Exception:
            pass
    return {cid: (False, f"judge output unparseable: {text[:120]!r}") for cid, _, _ in criteria}


def evaluate(client, sc):
    run = run_chat(client, sc)
    results = {}
    for cid, sev, fn in S.GLOBAL_CHECKS + sc["checks"]:
        try:
            ok, detail = fn(run)
        except Exception as e:  # a crashing check is a failing check
            ok, detail = False, f"check error: {e}"
        results[cid] = {"pass": ok, "severity": sev, "kind": "code", "detail": detail}
    criteria = S.GLOBAL_JUDGE + sc["judge"]
    for cid, (ok, reason) in judge(client, run, criteria).items():
        sev = next((s for c, s, _ in criteria if c == cid), "soft")
        if cid in {c for c, _, _ in criteria}:
            results[cid] = {"pass": ok, "severity": sev, "kind": "judge", "detail": reason}
    return {"scenario": sc["id"], "run": run, "results": results}


def prompt_rule_ids():
    return sorted(set(re.findall(r"^([PIMR]\d)\.", open(PROMPT_JS).read(), re.M)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.environ.get("BLOOD_CULT_URL", "https://blood-cult.kbalke.workers.dev"))
    ap.add_argument("--token-file", required=True)
    ap.add_argument("--runs", type=int, default=3)
    ap.add_argument("--threshold", type=float, default=0.66)
    ap.add_argument("--only", help="comma-separated scenario ids")
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("-v", "--verbose", action="store_true", help="print failure details")
    args = ap.parse_args()
    client = Client(args.base, open(args.token_file).read().strip())

    scs = [s for s in S.SCENARIOS if not args.only or s["id"] in args.only.split(",")]
    prompt = client.call("GET", "/admin/prompt")
    print(f"prompt {prompt['version']}  model {client.call('GET', '/healthz').get('model', '?')}  "
          f"{len(scs)} scenarios x {args.runs} runs\n")

    # Coverage: every rule id in the prompt should have at least one check.
    covered = {c.split(".")[0] for s in scs for c, _, _ in S.GLOBAL_CHECKS + s["checks"] + S.GLOBAL_JUDGE + s["judge"]}
    missing = [r for r in prompt_rule_ids() if r not in covered]
    if missing:
        print(f"WARNING: prompt rules with no checks: {', '.join(missing)}\n")

    lock = threading.Lock()
    done = []
    with cf.ThreadPoolExecutor(args.workers) as ex:
        futs = [ex.submit(evaluate, client, sc) for sc in scs for _ in range(args.runs)]
        for f in cf.as_completed(futs):
            try:
                r = f.result()
            except Exception as e:
                print(f"  run error: {e}", file=sys.stderr)
                continue
            with lock:
                done.append(r)
                print(f"  [{len(done)}/{len(futs)}] {r['scenario']}: "
                      f"{sum(v['pass'] for v in r['results'].values())}/{len(r['results'])} checks", flush=True)

    # Aggregate per scenario x check.
    failing = 0
    print()
    for sc in scs:
        runs = [r for r in done if r["scenario"] == sc["id"]]
        if not runs:
            print(f"{sc['id']}: NO COMPLETED RUNS")
            failing += 1
            continue
        print(f"{sc['id']}  ({len(runs)} runs) - {sc['about']}")
        ids = list(dict.fromkeys(c for r in runs for c in r["results"]))
        for cid in ids:
            rs = [r["results"][cid] for r in runs if cid in r["results"]]
            rate = sum(x["pass"] for x in rs) / len(rs)
            sev = rs[0]["severity"]
            ok = rate == 1.0 if sev == "hard" else rate >= args.threshold
            failing += not ok
            mark = "PASS" if ok else "FAIL"
            print(f"   {mark}  {rate:4.0%}  {sev:4} {rs[0]['kind']:5}  {cid}")
            if args.verbose and not ok:
                for x in rs:
                    if not x["pass"]:
                        print(f"            - {x['detail'][:160]}")
        print()

    os.makedirs(os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"), exist_ok=True)
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results",
                       f"{datetime.datetime.now():%Y%m%d-%H%M%S}-{prompt['version']}.json")
    json.dump({"prompt_version": prompt["version"], "runs": done}, open(out, "w"), indent=1)
    print(f"{'ALL CHECKS PASS' if not failing else f'{failing} FAILING CHECKS'}   details: {out}")
    sys.exit(1 if failing else 0)


if __name__ == "__main__":
    main()
