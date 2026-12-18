"""Night Guard PC bridge: sends a chat message seen on the family computer to the OpenClaw agent.

The Night Guard screen guard (Windows) already reads chats from Roblox, Discord, Minecraft and others
on the child's PC, on that computer only. With `--openclaw`, every new message from someone else is
handed to this function instead of being judged on the PC, so one agent sees the phone and the PC.

Only the new message travels: never the screenshot, never the whole chat.

    python forward.py --gateway http://192.168.0.10:18789 --token-file token.txt \
        --device lucas-pc --app Roblox --contact Alex_17 --text "manda uma foto sua"
"""
import argparse
import hashlib
import json
import os
import urllib.request


def forward(gateway, token, device, app, contact, text, timeout=10):
    """POST one message to the OpenClaw hook. Returns the HTTP status (202 = queued for the agent)."""
    body = json.dumps({"device": device, "app": app, "contact": contact, "text": text,
                       "source": "pc-screen"}, ensure_ascii=False).encode()
    key = hashlib.sha256(f"{device}|{app}|{contact}|{text}".encode()).hexdigest()[:32]
    req = urllib.request.Request(gateway.rstrip("/") + "/hooks/ng-bridge", data=body, method="POST",
                                 headers={"Content-Type": "application/json",
                                          "Authorization": f"Bearer {token}",
                                          "Idempotency-Key": key})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--gateway", default=os.environ.get("NG_GATEWAY", "http://127.0.0.1:18789"))
    ap.add_argument("--token-file", default=os.environ.get("NG_HOOK_TOKEN_FILE"))
    ap.add_argument("--device", default="lucas-pc")
    ap.add_argument("--app", required=True)
    ap.add_argument("--contact", required=True)
    ap.add_argument("--text", required=True)
    a = ap.parse_args()
    token = os.environ.get("NG_HOOK_TOKEN") or open(a.token_file).read().strip()
    print(forward(a.gateway, token, a.device, a.app, a.contact, a.text))


if __name__ == "__main__":
    main()
