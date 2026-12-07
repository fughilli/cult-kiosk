#!/usr/bin/env python3
"""Browse and export cult leader chat transcripts from the Worker.

Auth: the ADMIN_TOKEN Worker secret, from $BLOOD_CULT_ADMIN_TOKEN or --token-file.

  transcripts.py list [-n 30]           recent threads (outcome, length, prompt version)
  transcripts.py show <thread_id|N>     print one transcript (N = row from `list`, 1 = newest)
  transcripts.py export [-o out.jsonl] [--since UNIX_TS]
  transcripts.py prompt                 current deployed system prompt + version

Raw model output is shown when it differs from what the user saw (e.g. when
the hidden <<OFFERING:...>> marker was emitted).
"""
import argparse
import datetime
import json
import os
import sys
import urllib.request

DEFAULT_BASE = "https://blood-cult.kbalke.workers.dev"
UA = "cult-kiosk-transcripts/1.0"  # default Python-urllib UA is blocked by Cloudflare


def get(args, path, raw=False):
    req = urllib.request.Request(args.base.rstrip("/") + path,
                                 headers={"x-admin-token": args.token, "user-agent": UA})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = r.read()
    return data if raw else json.loads(data)


def ts(t):
    return datetime.datetime.fromtimestamp(t).strftime("%m-%d %H:%M")


def cmd_list(args):
    threads = get(args, f"/admin/threads?limit={args.n}")["threads"]
    print(f"{'#':>3}  {'started':11}  {'msgs':>4}  {'outcome':9}  {'name':14}  {'prompt':12}  thread")
    for i, t in enumerate(threads, 1):
        print(f"{i:>3}  {ts(t['started_at']):11}  {t['user_msgs']:>4}  {t['outcome'] or '-':9}  "
              f"{(t['applicant'] or '-')[:14]:14}  {(t['prompt_versions'] or '-')[:12]:12}  {t['thread_id']}")


def cmd_show(args):
    tid = args.thread
    if tid.isdigit():
        threads = get(args, f"/admin/threads?limit={int(tid)}")["threads"]
        tid = threads[int(tid) - 1]["thread_id"]
    t = get(args, f"/admin/threads/{tid}")
    print(f"thread {t['thread_id']}")
    for m in t["messages"]:
        who = "BLINKO" if m["role"] == "assistant" else "GUEST "
        print(f"\n[{ts(m['created_at'])}] {who}: {m['content']}")
        if "raw" in m:
            print(f"    (raw: {m['raw']})")
    for a in t["applicants"]:
        print(f"\n=> applicant {a['name']!r}: {a['status']}"
              + (f" at {ts(a['accepted_at'])}" if a.get("accepted_at") else ""))
    versions = {m.get("prompt_version") for m in t["messages"]} - {None}
    models = {m.get("model") for m in t["messages"]} - {None}
    if versions or models:
        print(f"\nprompt {', '.join(sorted(versions))}  model {', '.join(sorted(models))}")


def cmd_export(args):
    data = get(args, f"/admin/export.jsonl?since={args.since}", raw=True)
    out = open(args.o, "wb") if args.o else sys.stdout.buffer
    out.write(data)
    if args.o:
        n = data.count(b"\n")
        print(f"wrote {n} transcripts to {args.o}", file=sys.stderr)


def cmd_prompt(args):
    p = get(args, "/admin/prompt")
    print(f"version {p['version']}\n\n{p['prompt']}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base", default=os.environ.get("BLOOD_CULT_URL", DEFAULT_BASE))
    ap.add_argument("--token-file")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list"); p.add_argument("-n", type=int, default=30); p.set_defaults(f=cmd_list)
    p = sub.add_parser("show"); p.add_argument("thread"); p.set_defaults(f=cmd_show)
    p = sub.add_parser("export"); p.add_argument("-o"); p.add_argument("--since", type=float, default=0)
    p.set_defaults(f=cmd_export)
    p = sub.add_parser("prompt"); p.set_defaults(f=cmd_prompt)
    args = ap.parse_args()
    args.token = (open(args.token_file).read().strip() if args.token_file
                  else os.environ.get("BLOOD_CULT_ADMIN_TOKEN", ""))
    if not args.token:
        sys.exit("need --token-file or $BLOOD_CULT_ADMIN_TOKEN")
    args.f(args)


if __name__ == "__main__":
    main()
