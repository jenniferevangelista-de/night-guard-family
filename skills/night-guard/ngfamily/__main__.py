"""`ng`: the Night Guard tool the OpenClaw agent runs. Every command prints one JSON object.

  ng event   --device D --app A --contact C --text T   a message seen on a family device
  ng vovo-start  --case ID                            Night Guard starts answering in the elder's place
  ng vovo-reply  --case ID --text T                   record (and check) the reply Night Guard sends
  ng alert   --case ID                                the family alert text (never the whole chat)
  ng report  --case ID                                bank / police report with every quote and Pix key
  ng cases                                            open cases
"""

import argparse
import json
import sys

from . import cases, detect, evidence, family, report, vovo


def out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=1))


def _next_step(case, member):
    v = case["verdict"]
    sev = v["severity"]
    if case["mode"] == "vovo":
        b = vovo.brief(case)
        if b["stop"]:
            return f"Pare de responder ({b['stop']}). Rode: ng report --case {case['id']}  e depois  ng alert --case {case['id']}"
        return (f"Escreva a próxima resposta como a vovó ({member['name']}) e envie com: "
                f"ng vovo-reply --case {case['id']} --text \"...\"")
    if sev in ("none", "low"):
        return "Nada a fazer. Não avise a família."
    if case["audience"] == "elder" and v.get("takeover_suggested") and member.get("vovo_mode"):
        return (f"Golpe contra {member['name']}. Rode: ng alert --case {case['id']}  e depois  "
                f"ng vovo-start --case {case['id']}")
    if sev == "medium":
        return f"Risco médio: registre e observe. Só avise a família se piorar (ng alert --case {case['id']})."
    return f"Avise a família agora: ng alert --case {case['id']}"


def cmd_event(a):
    member = family.member_for(device=a.device, name=a.member)
    if not member:
        return out({"ok": False, "error": f"device '{a.device}' is not in family.json"})
    case = cases.open_case(a.app, a.contact, member["name"], member["role"])
    added = cases.add_message(case, a.text, "contact", via=a.source)
    case["verdict"] = detect.check(case["messages"], member["role"], use_model=not a.no_model)
    case["evidence"] = evidence.extract(case["messages"])
    cases.save(case)
    v = case["verdict"]
    res = {"ok": True, "case": case["id"], "member": member["name"], "audience": member["role"],
           "new_message": added, "severity": v["severity"], "analysis_status": v["analysis_status"],
           "tactics": [f"{s.get('label', s['id'])}: \"{s['quote']}\"" for s in v["signals"]],
           "mode": case["mode"], "next": _next_step(case, member)}
    if case["mode"] == "vovo":
        res["vovo"] = vovo.brief(case)
        res["last_messages"] = [f"{'GOLPISTA' if m['from'] == 'contact' else 'VOVÓ'}: {m['text']}" for m in case["messages"][-6:]]
    out(res)


def _case(cid):
    c = cases.load(cid)
    if not c:
        out({"ok": False, "error": f"no case {cid}"})
        sys.exit(1)
    return c


def cmd_vovo_start(a):
    c = _case(a.case)
    member = family.member_for(name=c["member"]) or {}
    if not member.get("vovo_mode"):
        return out({"ok": False, "error": f"{c['member']} did not turn on vovó mode in family.json"})
    c["mode"] = "vovo"
    cases.save(c)
    out({"ok": True, "case": c["id"], "mode": "vovo", "vovo": vovo.brief(c),
         "last_messages": [f"{'GOLPISTA' if m['from'] == 'contact' else 'VOVÓ'}: {m['text']}" for m in c["messages"][-6:]],
         "next": f"Escreva a primeira resposta da vovó e envie com: ng vovo-reply --case {c['id']} --text \"...\""})


def cmd_vovo_reply(a):
    c = _case(a.case)
    if c["mode"] != "vovo":
        return out({"ok": False, "error": "vovó mode is off for this case"})
    problems = vovo.check_reply(a.text)
    if problems:
        return out({"ok": False, "blocked": problems, "next": "Reescreva a resposta sem isso e envie de novo."})
    cases.add_message(c, a.text, "vovo")
    cases.save(c)
    out({"ok": True, "send_to_contact": a.text, "case": c["id"], "vovo": vovo.brief(c),
         "next": "Envie esse texto ao contato e espere a próxima mensagem dele."})


def cmd_alert(a):
    c = _case(a.case)
    text = report.family_alert(c)
    fam = family.load()
    c.setdefault("alerts_sent", []).append({"text": text})
    cases.save(c)
    with open(cases._dir("outbox") / "family.jsonl", "a") as f:
        f.write(json.dumps({"case": c["id"], "to": [g["name"] for g in fam["guardians"]], "text": text}, ensure_ascii=False) + "\n")
    out({"ok": True, "to": fam["guardians"], "text": text,
         "next": "Mande esse texto para os responsáveis pelo canal da família (ferramenta message). Já ficou registrado."})


def cmd_report(a):
    c = _case(a.case)
    c["evidence"] = evidence.extract(c["messages"])
    path = report.write_report(c)
    c["report"] = str(path)
    cases.save(c)
    out({"ok": True, "report": str(path), "evidence": [f"{i['kind']}: {i['value']}" for i in c["evidence"]],
         "next": "Avise a família que o relatório está pronto (ng alert) e encerre."})


def cmd_cases(a):
    out({"cases": [{"case": c["id"], "member": c["member"], "app": c["app"], "severity": (c.get("verdict") or {}).get("severity"),
                    "mode": c["mode"], "messages": len(c["messages"])} for c in cases.all_cases()]})


def main(argv=None):
    p = argparse.ArgumentParser(prog="ng")
    sub = p.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("event")
    # small models sometimes drop the flags: `ng event DEVICE APP CONTACT TEXT` works too
    e.add_argument("pos", nargs="*", help=argparse.SUPPRESS)
    e.add_argument("--device", default=None)
    e.add_argument("--member", default=None)
    e.add_argument("--app", default=None)
    e.add_argument("--contact", default=None)
    e.add_argument("--text", default=None)
    e.add_argument("--source", default=None, help="android-notifications | bridge | pc-screen | whatsapp")
    e.add_argument("--no-model", action="store_true", help="fixed rules only (tests)")
    for name in ("vovo-start", "alert", "report"):
        sub.add_parser(name).add_argument("--case", required=True)
    r = sub.add_parser("vovo-reply")
    r.add_argument("--case", required=True)
    r.add_argument("--text", required=True)
    sub.add_parser("cases")
    a = p.parse_args(argv)
    if a.cmd == "event":
        pos = list(a.pos)
        for f in ("device", "app", "contact", "text"):
            if getattr(a, f) is None and pos:
                setattr(a, f, pos.pop(0) if f != "text" else " ".join(pos))
        if not (a.app and a.contact and a.text):
            p.error("event needs --app, --contact and --text")
    {"event": cmd_event, "vovo-start": cmd_vovo_start, "vovo-reply": cmd_vovo_reply, "alert": cmd_alert,
     "report": cmd_report, "cases": cmd_cases}[a.cmd](a)


if __name__ == "__main__":
    main()
