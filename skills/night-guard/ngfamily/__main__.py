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
import re
import sys

from . import cases, deliver, detect, evidence, family, report, vovo


def out(obj):
    print(json.dumps(obj, ensure_ascii=False, indent=1))


def _send_alert(case):
    """Record the family alert (the outbox is what the family channel sends). Returns its text."""
    text = report.family_alert(case)
    fam = family.load()
    sent = [{"to": g.get("name"), **deliver.send(g.get("channel"), g.get("to"), text)} for g in fam["guardians"]]
    case.setdefault("alerts_sent", []).append({"text": text, "delivery": sent})
    with open(cases._dir("outbox") / "family.jsonl", "a") as f:
        f.write(json.dumps({"case": case["id"], "to": [g["name"] for g in fam["guardians"]], "text": text},
                           ensure_ascii=False) + "\n")
    return text


def _escalate(case, member, before):
    """What happens on its own, in code, so a small model can never skip it.

    - risk became high: the family is alerted once;
    - a Pix scam against an elder who opted in: vovó mode starts;
    - vovó mode is done (scammer gave up, evidence complete, or reply limit): report + final alert.
    """
    done = []
    sev = case["verdict"]["severity"]
    if case["mode"] == "vovo":
        why = vovo.should_stop(case)
        if why and not case.get("report"):
            case["closed_reason"] = why
            case["evidence"] = evidence.extract(case["messages"])
            case["report"] = str(report.write_report(case))
            case["mode"] = "closed"
            done.append("report")
            done.append(("alert", _send_alert(case)))
        return done
    if sev == "high" and before != "high":
        done.append(("alert", _send_alert(case)))
    if (case["audience"] == "elder" and sev == "high" and case["verdict"].get("takeover_suggested")
            and member.get("vovo_mode") and case["mode"] == "watch"):
        case["mode"] = "vovo"
        done.append("vovo_started")
    return done


def _next_step(case, member, done):
    sev = case["verdict"]["severity"]
    alert = next((d[1] for d in done if isinstance(d, tuple)), None)
    tell = "O Night Guard já avisou a família (alerta enviado). " if alert else ""
    if case["mode"] == "closed":
        return tell + f"Caso encerrado. Relatório pronto em {case['report']}. Não responda mais ao contato."
    if case["mode"] == "vovo":
        return (tell + f"MODO VOVÓ: responda o golpista como {member['name']}. Rode agora: "
                f"ng vovo-reply --case {case['id']} --text {json.dumps(case['draft_reply'], ensure_ascii=False)}  "
                f"(pode reescrever o texto, curto e no jeito da vovó)")
    if sev in ("none", "low"):
        return "Nada a fazer. Não avise a família."
    if sev == "medium":
        return "Risco médio: ficou registrado. Não avise a família ainda; o Night Guard avisa se piorar."
    return tell or "A família já foi avisada sobre este contato. Nada mais a fazer."


def _clean(text):
    """Keep only the message: models sometimes copy OpenClaw's untrusted-content marker and run notes too."""
    return re.split(r"\n?<<<\s*(?:END_)?EXTERNAL_UNTRUSTED_CONTENT", text or "")[0].strip()


def cmd_event(a):
    member = family.member_for(device=a.device, name=a.member)
    if not member:
        return out({"ok": False, "error": f"device '{a.device}' is not in family.json"})
    case = cases.open_case(a.app, a.contact, member["name"], member["role"])
    before = (case.get("verdict") or {}).get("severity")
    added = cases.add_message(case, _clean(a.text), "contact", via=a.source)
    case["verdict"] = detect.check(case["messages"], member["role"], use_model=not a.no_model)
    case["evidence"] = evidence.extract(case["messages"])
    done = _escalate(case, member, before)
    if case["mode"] == "vovo":
        case["draft_reply"] = vovo.draft(case, member, use_model=not a.no_model)
    cases.save(case)
    v = case["verdict"]
    res = {"ok": True, "case": case["id"], "member": member["name"], "audience": member["role"],
           "new_message": added, "severity": v["severity"], "analysis_status": v["analysis_status"],
           "tactics": [f"{s.get('label', s['id'])}: \"{s['quote']}\"" for s in v["signals"]],
           "done_by_night_guard": [d if isinstance(d, str) else "family_alert" for d in done],
           "mode": case["mode"], "next": _next_step(case, member, done)}
    if case["mode"] == "vovo":
        res["vovo"] = vovo.brief(case)
        res["draft_reply"] = case["draft_reply"]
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
    last = next((m for m in reversed(c["messages"]) if m.get("by") == "vovo"), None)
    later = last is not None and any(m.get("from") == "contact" for m in c["messages"][c["messages"].index(last) + 1:])
    if last and not later and last["text"] == a.text and (last.get("delivery") or {}).get("ok", True):
        # a retry of a reply that already went out: never send the same line twice
        return out({"ok": True, "sent_to_contact": a.text, "already_sent": True, "case": c["id"],
                    "next": "Essa resposta já tinha sido enviada. Espere a próxima mensagem do contato."})
    sent = deliver.send(deliver.channel_for(c.get("app")), c.get("contact"), a.text)
    cases.add_message(c, a.text, "vovo")
    c["messages"][-1]["delivery"] = sent
    cases.save(c)
    if not sent["ok"]:
        return out({"ok": False, "case": c["id"], "delivery": sent,
                    "next": "A resposta não chegou ao contato. Avise a família que o envio falhou."})
    out({"ok": True, "sent_to_contact": a.text, "delivery": sent["via"], "case": c["id"], "vovo": vovo.brief(c),
         "next": "Resposta enviada. Espere a próxima mensagem do contato."})


def cmd_alert(a):
    c = _case(a.case)
    text = _send_alert(c)
    cases.save(c)
    out({"ok": True, "to": family.load()["guardians"], "text": text,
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
