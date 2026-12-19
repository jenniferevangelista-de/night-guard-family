"""Hands a message to OpenClaw's own channels, so it really reaches WhatsApp, Telegram, Signal or SMS.

VIGIA_DELIVER=openclaw  sends with `openclaw message send` (the channel must be paired in OpenClaw).
anything else        keeps it in the local outbox only (tests and the demo, where the chats are fictional).
"""
import os
import re
import subprocess

CHANNEL_OF_APP = {"whatsapp": "whatsapp", "telegram": "telegram", "signal": "signal", "sms": "sms",
                  "mensagens": "sms", "messages": "sms"}


def channel_for(app):
    return CHANNEL_OF_APP.get((app or "").strip().lower())


def e164(number):
    digits = re.sub(r"\D", "", number or "")
    return "+" + digits if digits else ""


def send(channel, target, text):
    """Returns {"via": ..., "ok": bool, "error"?: str}. Never raises: a failed send is reported, not hidden."""
    if os.environ.get("VIGIA_DELIVER") != "openclaw":
        return {"via": "outbox", "ok": True}
    if not channel or not target:
        return {"via": "openclaw", "ok": False, "error": "no channel or target for this chat"}
    if channel in ("whatsapp", "signal", "sms"):
        target = e164(target)
    cmd = [os.environ.get("VIGIA_OPENCLAW", "openclaw"), "message", "send", "--channel", channel,
           "--target", target, "-m", text, "--json"]
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=90)
    except (OSError, subprocess.TimeoutExpired) as e:
        return {"via": "openclaw", "ok": False, "error": str(e)[:200]}
    if r.returncode != 0 or '"ok": false' in r.stdout:
        return {"via": "openclaw", "ok": False, "error": (r.stdout or r.stderr).strip()[-200:]}
    return {"via": "openclaw", "ok": True}
