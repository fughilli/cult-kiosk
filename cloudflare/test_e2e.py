#!/usr/bin/env python3
"""Smoke test: chat through an initiation, then check the kiosk queue.

usage: test_e2e.py BASE_URL KIOSK_TOKEN_FILE [--accept]
"""
import json
import sys
import urllib.request

base, token_file = sys.argv[1].rstrip("/"), sys.argv[2]
token = open(token_file).read().strip()
UA = {"user-agent": "cult-kiosk-e2e/1.0"}


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def call(method, path, body=None, headers=None):
    req = urllib.request.Request(base + path, method=method, headers={**UA, **(headers or {})},
                                 data=json.dumps(body).encode() if body else None)
    if body:
        req.add_header("content-type", "application/json")
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


try:
    urllib.request.build_opener(NoRedirect).open(urllib.request.Request(base + "/", headers=UA))
    sys.exit("expected redirect")
except urllib.error.HTTPError as e:
    tid = e.headers["location"].rsplit("/", 1)[1]
print("thread", tid)
with urllib.request.urlopen(urllib.request.Request(f"{base}/{tid}", headers=UA)) as r:
    print("page", r.status, r.headers["content-type"])

for m in call("GET", f"/threads/{tid}/messages")["messages"]:
    print("BOT:", m["content"])

applicant = None
for msg in ["I'm Morgan", "Comic Sans, obviously", "I'd sacrifice my roommate's leftovers",
            "I love group chants, sign me up", "ok what now?", "where do I go?"]:
    print("YOU:", msg)
    d = call("POST", f"/threads/{tid}/messages", {"message": msg})
    print("BOT:", d["reply"]["content"])
    if d.get("applicant"):
        applicant = d["applicant"]
        print("   >>> applicant queued:", applicant)
        break

kh = {"x-kiosk-token": token}
print("kiosk /passed:", call("GET", "/passed", headers=kh))
if applicant and "--accept" in sys.argv:
    print("kiosk /accept:", call("GET", f"/accept?uuid={applicant['uuid']}", headers=kh))
    print("chat status:", call("GET", f"/threads/{tid}/status"))
sys.exit(0 if applicant else 1)
