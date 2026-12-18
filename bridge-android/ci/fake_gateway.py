"""Stands in for the OpenClaw Gateway in CI: receives the bridge's POST /hooks/ng-bridge, checks the
token, and runs the real Night Guard tool on it (fixed rules only, no model), like the agent would.
"""
import json
import os
import subprocess
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

TOKEN = os.environ.get("NG_HOOK_TOKEN", "ci-token")
NG = os.path.join(os.path.dirname(__file__), "..", "..", "skills", "night-guard", "ng")
LOG = os.environ.get("NG_CI_LOG", "received.jsonl")


class Hook(BaseHTTPRequestHandler):
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.path != "/hooks/ng-bridge" or self.headers.get("Authorization") != f"Bearer {TOKEN}":
            self.send_response(401); self.end_headers(); return
        ev = json.loads(body)
        r = subprocess.run([sys.executable, NG, "event", "--device", ev["device"], "--app", ev["app"],
                            "--contact", ev["contact"], "--text", ev["text"], "--source", ev["source"], "--no-model"],
                           capture_output=True, text=True)
        verdict = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {"error": r.stderr[-300:]}
        row = {"received": ev, "idempotency_key": self.headers.get("Idempotency-Key"),
               "severity": verdict.get("severity"), "tactics": verdict.get("tactics"),
               "done_by_night_guard": verdict.get("done_by_night_guard")}
        with open(LOG, "a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(json.dumps(row, ensure_ascii=False), flush=True)
        self.send_response(202); self.send_header("Content-Type", "application/json"); self.end_headers()
        self.wfile.write(b'{"ok":true}')

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 18789), Hook).serve_forever()
