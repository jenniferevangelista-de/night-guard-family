"""Cases: one file per contact, so the agent remembers a scammer or a stranger across days.

Stored under NG_DATA (default: the OpenClaw workspace's night-guard/ folder), on the family's machine.
A case keeps the contact's messages, the replies sent while Night Guard was talking for the person,
the latest verdict and the evidence. Nothing here leaves the machine.
"""

import json
import os
import re
import time
from pathlib import Path

DATA = Path(os.environ.get("NG_DATA", Path.home() / ".openclaw" / "workspace" / "night-guard"))


def _dir(name):
    p = DATA / name
    p.mkdir(parents=True, exist_ok=True)
    return p


def case_id(app, contact):
    slug = re.sub(r"[^a-z0-9]+", "-", f"{app}-{contact}".lower()).strip("-")
    return slug[:80] or "unknown"


def load(cid):
    f = _dir("cases") / f"{cid}.json"
    return json.loads(f.read_text()) if f.exists() else None


def save(case):
    case["updated_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
    f = _dir("cases") / f"{case['id']}.json"
    tmp = f.with_suffix(".tmp")
    tmp.write_text(json.dumps(case, ensure_ascii=False, indent=1))
    tmp.replace(f)  # atomic: a crash never leaves half a case
    return case


def open_case(app, contact, member, audience):
    cid = case_id(app, contact)
    case = load(cid) or {"id": cid, "app": app, "contact": contact, "member": member, "audience": audience,
                         "messages": [], "verdict": None, "evidence": [], "mode": "watch",
                         "alerts_sent": [], "created_at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
    return case


def add_message(case, text, sender="contact", via=None):
    text = (text or "").strip()
    if not text:
        return False
    frm = "me" if sender in ("me", "vovo", "night-guard") else "contact"
    last = case["messages"][-1] if case["messages"] else None
    if last and last["text"] == text and last["from"] == frm:
        return False  # the same notification forwarded twice
    case["messages"].append({"from": frm, "text": text, "at": time.strftime("%H:%M"),
                             **({"by": sender} if frm == "me" and sender != "me" else {}),
                             **({"via": via} if via else {})})
    return True


def all_cases():
    return sorted((json.loads(f.read_text()) for f in _dir("cases").glob("*.json")),
                  key=lambda c: c.get("updated_at", ""), reverse=True)
