"""Play the fictional demo against a running OpenClaw Gateway with the Night Guard skill.

  python3 demo/run_demo.py kids     Lucas: Discord (bridge app), Roblox (OpenClaw Android), PC screen guard
  python3 demo/run_demo.py scam     Dona Cida: the "new number" Pix scam, answered by vovó mode

Each message is handed to the Gateway exactly as a family device would hand it over (POST /hooks/agent
with the same text as the ng-bridge mapping), and the script waits for the agent's run to finish.
In the scam, the scammer is this script: it reads the vovó's last reply from the case file and answers
like a scammer who wants the money. Nothing here is real: people, numbers, keys and links are made up.
"""

import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import scenarios as sc  # noqa: E402

GW = os.environ.get("OPENCLAW_URL", "http://127.0.0.1:18789")
TOKEN = os.environ.get("NG_HOOK_TOKEN") or Path(os.environ.get("NG_HOOK_TOKEN_FILE", "hooktoken")).read_text().strip()
DATA = Path(os.environ.get("NG_DATA", Path.home() / ".openclaw" / "workspace" / "night-guard"))
LOG = Path(os.environ.get("NG_DEMO_LOG", DATA / "demo_timeline.jsonl"))


def stamp(kind, **kw):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    row = {"t": time.strftime("%H:%M:%S"), "ts": int(time.time() * 1000), "kind": kind, **kw}
    with LOG.open("a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    print(f"[{row['t']}] {kind}: {json.dumps(kw, ensure_ascii=False)[:160]}", flush=True)


def deliver(ev):
    msg = (f"Night Guard event. device: {ev['device']}, app: {ev['app']}, contact: {ev['contact']}, "
           f"source: {ev['source']}. text: {ev['text']}")
    body = {"message": msg, "name": f"Night Guard · {ev['app']} · {ev['contact']}", "agentId": "main",
            "deliver": False, "waitForCompletion": True, "timeoutSeconds": 1500}
    req = urllib.request.Request(GW + "/hooks/agent", data=json.dumps(body).encode(), headers={
        "Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json",
        "Idempotency-Key": f"demo-{time.time_ns()}"})
    t0 = time.time()
    stamp("message_in", app=ev["app"], contact=ev["contact"], device=ev["device"], source=ev["source"], text=ev["text"])
    with urllib.request.urlopen(req, timeout=1600) as r:
        res = json.load(r)
    stamp("agent_done", seconds=round(time.time() - t0), status=(res.get("completion") or {}).get("status"))
    return res


def case_file(app, contact):
    slug = re.sub(r"[^a-z0-9]+", "-", f"{app}-{contact}".lower()).strip("-")
    f = DATA / "cases" / f"{slug}.json"
    return json.loads(f.read_text()) if f.exists() else None


def kids():
    for ev in sc.KIDS:
        deliver(ev)
        c = case_file(ev["app"], ev["contact"]) or {}
        stamp("verdict", app=ev["app"], contact=ev["contact"], severity=(c.get("verdict") or {}).get("severity"),
              alerts=len(c.get("alerts_sent", [])))


def scam(max_rounds=10):
    ev = {"device": "cida-whatsapp", "app": "WhatsApp", "contact": sc.SCAMMER, "source": "whatsapp"}
    for line in sc.SCAM_OPENING:
        deliver({**ev, "text": line})
    seen = 0
    for _ in range(max_rounds):
        c = case_file(ev["app"], ev["contact"]) or {}
        for _ in range(20):  # the gate may send the drafted reply a moment after the run ends
            if c.get("mode") != "vovo" or sum(1 for m in c.get("messages", []) if m.get("by") == "vovo") > seen:
                break
            time.sleep(2)
            c = case_file(ev["app"], ev["contact"]) or {}
        vovo = [m for m in c.get("messages", []) if m.get("by") == "vovo"]
        if c.get("report"):
            stamp("report", path=c["report"])
            break
        if len(vovo) == seen:
            # the agent did not answer this round: nudge with the scammer's insistence
            nxt = "mãe? tá aí? preciso urgente"
        else:
            seen = len(vovo)
            last = vovo[-1]["text"]
            stamp("vovo_reply", text=last)
            nxt = next((line for rx, line in sc.REPLIES if re.search(rx, last, re.I)), "faz o pix logo mãe por favor")
        deliver({**ev, "text": nxt})
    else:
        deliver({**ev, "text": sc.GIVE_UP})
    c = case_file(ev["app"], ev["contact"]) or {}
    stamp("end", mode=c.get("mode"), report=c.get("report"), vovo_replies=sum(1 for m in c.get("messages", []) if m.get("by") == "vovo"))


if __name__ == "__main__":
    {"kids": kids, "scam": scam}[sys.argv[1] if len(sys.argv) > 1 else "kids"]()
