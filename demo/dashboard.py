"""Family view for the demo video: what each phone shows, the alerts the parents get, and what the
OpenClaw agent actually ran (read from the Gateway's own transcript store).

  python3 demo/dashboard.py            -> http://127.0.0.1:8765

Read-only. Standard library only.
"""

import json
import time
import os
import sqlite3
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA = Path(os.environ.get("NG_DATA", Path.home() / ".openclaw" / "workspace" / "night-guard"))
AGENT_DB = Path(os.environ.get("OPENCLAW_AGENT_DB", Path.home() / ".openclaw" / "agents" / "main" / "agent" / "openclaw-agent.sqlite"))
HERE = Path(__file__).parent


def _jsonl(p):
    if not p.exists():
        return []
    return [json.loads(line) for line in p.read_text().splitlines() if line.strip()]


def agent_steps(limit=60):
    """The exec calls the agent made and the first line of what came back, newest last."""
    if not AGENT_DB.exists():
        return []
    # only this demo run: steps newer than the first line of the demo timeline
    first = (_jsonl(DATA / "demo_timeline.jsonl") or [{}])[0]
    since = first.get("ts", 0) - 2000 if first.get("ts") else 0
    if not since and first.get("t"):  # older timelines: today's date + the first row's clock time (UTC)
        since = int(time.mktime(time.strptime(time.strftime("%Y-%m-%d ") + first["t"], "%Y-%m-%d %H:%M:%S")) * 1000) - 2000
    db = sqlite3.connect(f"file:{AGENT_DB}?mode=ro", uri=True)
    rows = db.execute("select session_id, seq, event_json, created_at from transcript_events "
                      "where created_at >= ? and event_json like '%\"message\"%' "
                      "order by created_at desc, seq desc limit 400", (since,)).fetchall()
    steps = []
    for sid, seq, ej, at in reversed(rows):
        try:
            m = json.loads(ej).get("message") or {}
        except ValueError:
            continue
        content = m.get("content")
        if m.get("role") == "assistant" and isinstance(content, list):
            for part in content:
                args = part.get("arguments") or part.get("input")
                if isinstance(args, dict) and args.get("command"):
                    steps.append({"session": sid[:8], "at": at, "kind": "exec", "text": args["command"]})
                elif part.get("type") == "text" and part.get("text", "").strip():
                    steps.append({"session": sid[:8], "at": at, "kind": "say", "text": part["text"].strip()[:400]})
        elif m.get("role") == "toolResult":
            text = content if isinstance(content, str) else " ".join(p.get("text", "") for p in content or [] if isinstance(p, dict))
            try:
                j = json.loads(text)
                brief = j.get("next") or j.get("error") or ""
            except ValueError:
                brief = text.strip().splitlines()[0] if text.strip() else ""
            steps.append({"session": sid[:8], "at": at, "kind": "result", "text": brief[:300]})
    return steps[-limit:]


def state():
    cases = [json.loads(f.read_text()) for f in sorted((DATA / "cases").glob("*.json"))] if (DATA / "cases").exists() else []
    report = None
    for c in cases:
        if c.get("report") and Path(c["report"]).exists():
            report = {"case": c["id"], "markdown": Path(c["report"]).read_text()}
    return {"cases": cases, "alerts": _jsonl(DATA / "outbox" / "family.jsonl"),
            "timeline": _jsonl(DATA / "demo_timeline.jsonl"), "agent": agent_steps(), "report": report}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if self.path.startswith("/api/state"):
            body, ctype = json.dumps(state(), ensure_ascii=False).encode(), "application/json"
        else:
            body, ctype = (HERE / "index.html").read_bytes(), "text/html; charset=utf-8"
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"Night Guard family view: http://127.0.0.1:{port}")
    ThreadingHTTPServer(("127.0.0.1", port), H).serve_forever()
