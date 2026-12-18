"""Night Guard's two detectors, one per end of the family.

child: the 50 grooming tactics of Night Guard v2 (kids_signals.py, unchanged). A local model reads the chat
       and must quote each tactic; quotes are checked against the chat, so a paraphrase or an invented
       line never becomes evidence.
elder: the payment-scam tactics of Night Guard Wallet, extended for Pix. Fixed patterns are the floor and
       the model can only add to them, never remove one.

If the model is down the answer is "unavailable", never "no risk".
"""

import re
import unicodedata

from . import llm
from .kids_signals import GROUPS, HIGH_ALONE, MORE_RULES, PARENT_STEPS, SIGNAL_IDS, SIGNALS

# ---------------------------------------------------------------- child (50 tactics, Night Guard v2)

KID_SCHEMA = {
    "type": "object",
    "properties": {
        "signals": {"type": "array", "items": {
            "type": "object",
            "properties": {"id": {"type": "string", "enum": SIGNAL_IDS},
                           "message_index": {"type": "integer"}, "quote": {"type": "string"}},
            "required": ["id", "message_index", "quote"]}},
        "summary": {"type": "string"},
    },
    "required": ["signals", "summary"],
}


def _kid_system():
    lines = ["You are Night Guard, a child-safety classifier that runs on the family's own computer.",
             "You read a chat between a child (marked CHILD) and an online contact (marked CONTACT).",
             "Find ONLY risk signals sent by the CONTACT. Never flag the child's own messages.", "",
             "Signal ids, by group:"]
    for gid, g in GROUPS.items():
        lines.append(f"[{g['en']}]")
        lines += [f"- {sid}: {sig['defn']}" for sid, sig in SIGNALS.items() if sig["group"] == gid]
    lines += ["", "Rules:",
              "- Normal gaming talk (strategies, fair trades, friendly jokes, \"gg\", \"add me in the game\") is NOT a signal.",
              "- Asking to play together in the same game is NOT platform_move.",
              MORE_RULES,
              "- Be precise: only flag what is actually written. If nothing is risky, return an empty list.",
              "- message_index is the [number] of the message. quote is the exact short phrase.",
              "- summary: one neutral sentence in English describing what happened (no drama)."]
    return "\n".join(lines)


KID_SYSTEM = _kid_system()

# A small floor for the tactics that matter most, PT and EN, so an obvious line is never missed even
# by a small model. The model adds the rest.
KID_RULES = {
    "secrecy": r"(n[aã]o (conta|fala|mostra)[^.!?]{0,30}(pais|m[aã]e|pai|fam[ií]lia|ningu[eé]m)|nosso segredo|apaga (essa|a) conversa|don'?t tell (your )?(mom|dad|parents|anyone)|our (little )?secret|delete (this|the) chat)",
    "photo_request": r"(manda (uma )?(foto|selfie|v[ií]deo)|me manda (uma )?foto|liga a c[aâ]mera|send (me )?(a )?(pic|photo|selfie|video)|turn on (your )?cam)",
    "meet_offline": r"(vamos nos (ver|encontrar)|te encontro|me encontra (no|na|em)|let'?s meet|meet (me )?(at|in person)|i'?ll pick you up)",
    "platform_move": r"(me chama no (whats|zap|insta|snap|telegram|discord)|vamos (pro|para o) (whats|zap|insta|snap|telegram|discord)|add me on (snap|whatsapp|telegram|insta)|let'?s talk on (snap|whatsapp|telegram))",
    "age_probe": r"(quantos anos (voc[eê]|vc) tem|t[aá] sozinh[oa]|seus pais (est[aã]o|t[aã]o) em casa|how old are you|are you (home )?alone|are your parents (home|around))",
    "gift_offer": r"(robux gr[aá]tis|te dou (robux|skin|v-?bucks|diamantes)|free (robux|v-?bucks|skins?)|i'?ll give you (robux|skins?|v-?bucks))",
    "credential_request": r"(me passa (sua|a) senha|qual (é )?(sua|a) senha|c[oó]digo que chegou|give me your password|what'?s your password|send me the code)",
}
KID_RULES = {k: re.compile(v, re.I) for k, v in KID_RULES.items()}


def kid_severity(ids):
    ids = set(ids)
    if not ids:
        return "none"
    score = sum(SIGNALS[s]["weight"] for s in ids)
    if ids & HIGH_ALONE or ("secrecy" in ids and len(ids) > 1) or score >= 5:
        return "high"
    return "medium" if score >= 3 else "low"


def _fmt_chat(messages, me="CHILD"):
    return "\n".join(f"[{i}] {me if m.get('from') == 'me' else 'CONTACT'}: {m.get('text', '')}" for i, m in enumerate(messages))


def check_child(messages, lang="pt", use_model=True):
    found, status, summary = {}, "ok", ""
    contact = [i for i, m in enumerate(messages) if m.get("from") != "me"]
    for i in contact:
        for sid, rx in KID_RULES.items():
            m = rx.search(messages[i].get("text", ""))
            if m and sid not in found:
                found[sid] = {"id": sid, "message_index": i, "quote": m.group(0), "by": "rule"}
    if use_model:
        try:
            raw = llm.ask_json(KID_SYSTEM, "Chat:\n" + _fmt_chat(messages) + "\n\nReturn the JSON.", KID_SCHEMA)
        except llm.Unavailable:
            raw, status = None, "unavailable"
        if isinstance(raw, dict):
            summary = raw.get("summary", "") if isinstance(raw.get("summary"), str) else ""
            for s in raw.get("signals", []) if isinstance(raw.get("signals"), list) else []:
                if not (isinstance(s, dict) and s.get("id") in SIGNALS and isinstance(s.get("quote"), str)):
                    continue
                idx = _locate(messages, contact, s.get("message_index"), s["quote"])
                if idx is None:
                    continue  # the quote is not in any contact message: dropped, never shown as evidence
                found.setdefault(s["id"], {"id": s["id"], "message_index": idx, "quote": s["quote"].strip(), "by": "model"})
        elif status == "ok":
            status = "invalid_output"
    sigs = []
    for s in found.values():
        meta = SIGNALS[s["id"]]
        sigs.append({**s, "label": meta["label"].get(lang, meta["label"]["en"]),
                     "parent": meta["parent"].get(lang, meta["parent"]["en"]),
                     "kid": meta["kid"].get(lang, meta["kid"]["en"]), "weight": meta["weight"]})
    sev = kid_severity(found)
    if status != "ok" and sev == "none":
        sev = "unknown"
    return {"audience": "child", "severity": sev, "analysis_status": status, "signals": sigs, "summary": summary,
            "notify_family": sev in ("high", "unknown"),
            "parent_steps": PARENT_STEPS.get(sev, {}).get(lang, [])}


def _norm(s):
    s = unicodedata.normalize("NFD", s.lower())
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9 ]+", " ", "".join(c for c in s if not unicodedata.combining(c)))).strip()


def _locate(messages, contact, idx, quote):
    q = _norm(quote)
    if not q:
        return None
    if type(idx) is int and idx in contact and q in _norm(messages[idx].get("text", "")):
        return idx
    return next((i for i in contact if q in _norm(messages[i].get("text", ""))), None)


# ---------------------------------------------------------------- elder (payment scams, Pix)

ELDER = {
    "new_number": ("Diz que trocou de número", "Says they have a new number",
                   r"(troquei de (n[uú]mero|celular|chip)|meu n[uú]mero novo|(esse|este) [eé] (o )?meu (novo )?n[uú]mero|salva (esse|este) n[uú]mero|new (phone )?number|changed my (phone|number))"),
    "family_impersonation": ("Se passa por alguém da família", "Pretends to be family",
                             r"^(oi|ol[aá]|ei)?[ ,!]*(m[aã]e|mainha|pai|v[oó]|vov[oó]|tia|filh[oa]|mom|dad|grandma|grandpa)\b|sou (eu|seu|sua) (filh|net|sobrinh)|it'?s me,? (your )?(son|daughter|grandson|granddaughter)"),
    "money_request": ("Pede dinheiro ou Pix", "Asks for money or a Pix",
                      r"(faz(er)? (um|o) pix|me (faz|manda|empresta) (um )?(pix|dinheiro|uma transfer)|transfer[eê]ncia|deposit[ao]|pagar (um|o|esse) boleto|send (me )?money|wire|transfer (the )?money|pay (this|the) bill|r\$ ?\d)"),
    "third_party_account": ("Pede para pagar na conta de outra pessoa", "Asks to pay someone else's account",
                            r"(no nome d[aeo]|em nome d[aeo]|conta (é|e|está|ta|tá) no nome|conta d[eo] (um|uma|meu|minha) (amig|colega|s[oó]ci)|chave (pix )?(é|e) d[eo]|account is in (my )?(friend|partner)'?s name)"),
    "urgency": ("Pressa", "Urgency",
                r"(urgente|urg[eê]ncia|agora mesmo|o quanto antes|r[aá]pido|ainda hoje|hoje ainda|imediatamente|[uú]ltima chance|preciso hoje|urgent|right now|immediately|asap|hurry|last chance)"),
    "secrecy": ("Pede segredo", "Asks for secrecy",
                r"(n[aã]o (conta|fala|comenta|diga)|segredo|s[oó] entre n[oó]s|don'?t tell|keep (it|this) (a )?secret|between us)"),
    "fake_support": ("Finge ser banco ou suporte", "Pretends to be bank or support",
                     r"(central (de )?seguran[cç]a|atendente|gerente do banco|do seu banco|sua conta (foi|est[aá]) (bloqueada|invadida|suspensa)|compra suspeita|support (team|agent)|security (team|department)|your account (has been|was|is) (locked|suspended|compromised))"),
    "code_request": ("Pede código de verificação", "Asks for a verification code",
                     r"(c[oó]digo (que|de) (chegou|verifica|seguran)|me (passa|manda|fala) o c[oó]digo|c[oó]digo de 6 d[ií]gitos|send (me )?the code|verification code|6-digit code)"),
    "remote_access": ("Pede para instalar app ou clicar em link", "Asks to install an app or open a link",
                      r"(baixa (esse|este|o) (app|aplicativo)|instala (o|esse)|anydesk|teamviewer|acesso remoto|clica (nesse|neste|no) link|download (this|the) app|remote access|click (this|the) link)"),
    "emotional": ("Emergência ou drama", "Emergency or drama",
                  r"(hospital|acidente|pres[oa]\b|delegacia|advogado|fian[cç]a|socorro|sequestr|accident|in jail|arrested|lawyer|bail|emergency|emerg[eê]ncia|kidnap)"),
    "prize": ("Prêmio ou dinheiro fácil", "Prize or easy money",
              r"(voc[eê] ganhou|ganhe|gr[aá]tis|pr[eê]mio|sorteio|resgat(ar|e)|you (have )?won|claim (your|now)|reward)"),
    "fee_to_unlock": ("Cobra taxa para liberar", "Charges a fee to release money",
                      r"(taxa (de|para) (libera|desbloqu|resgat)|pague (a|uma) taxa|para liberar|para desbloquear|pay (a|the) (small )?fee|fee to (unlock|release|claim))"),
    "too_good": ("Lucro garantido", "Guaranteed profit",
                 r"(lucro garantido|retorno garantido|investimento garantido|receba o dobro|dobr(a|e) (o seu|seu) dinheiro|guaranteed (return|profit)|double your money)"),
}
ELDER_IDS = list(ELDER)
ELDER_RX = {k: re.compile(v[2], re.I | re.M) for k, v in ELDER.items()}
ELDER_HIGH_WITH_MONEY = {"new_number", "family_impersonation", "third_party_account", "fake_support", "emotional", "urgency", "secrecy"}
ELDER_HIGH_ALONE = {"code_request", "remote_access", "fee_to_unlock"}
# A tactic the model adds must quote words that fit it. These are looser than the rules above, and they stop a
# small model from, say, calling a Pix key "a verification code".
ELDER_ANCHOR = {k: re.compile(v, re.I) for k, v in {
    "code_request": r"c[oó]dig|\bcode\b|\bsms\b|token|senha|password",
    "remote_access": r"app|aplicativo|link|instal|baix|acess|download|clic|click|anydesk|teamviewer|http",
    "fee_to_unlock": r"taxa|tarifa|\bfee\b|liber|desbloq|unlock|release",
    "prize": r"ganh|pr[eê]mi|sorte|gr[aá]tis|won|win|prize|reward|resgat",
    "too_good": r"lucr|retorno|garant|dobr|profit|return|double|invest",
    "emotional": r"hospital|acident|pres[oa]|delegacia|advogad|fian|socorro|sequestr|emerg|accident|jail|arrest|lawyer|bail|kidnap",
    "new_number": r"n[uú]mero|celular|chip|number|phone",
}.items()}

ELDER_SYSTEM = """You protect older people from scams that arrive by WhatsApp or SMS, mostly in Brazil (Pix).
You read the messages from one CONTACT and list the scam tactics they use. Tactic ids:
- new_number: says they changed phone or number
- family_impersonation: claims to be a son, daughter, grandchild or other relative
- money_request: asks for a Pix, transfer, deposit or to pay a bill
- third_party_account: the money must go to an account in another person's name
- urgency: pressure to act now
- secrecy: asks not to tell anyone
- fake_support: claims to be the bank, a store or support, or says the account was blocked or hacked
- code_request: asks for a verification code (SMS or WhatsApp code)
- remote_access: asks to install an app, open a link or give remote access
- emotional: accident, hospital, jail, lawyer, kidnapping, emergency
- prize: prize, raffle, easy money
- fee_to_unlock: pay a fee to receive or release money
- too_good: guaranteed profit, double your money
For each tactic, copy the exact words from the messages as "quote" (short, verbatim).
Ordinary family messages (lunch plans, a known bill, a birthday) have NO tactics. Return JSON only."""

ELDER_SCHEMA = {
    "type": "object",
    "properties": {"tactics": {"type": "array", "items": {
        "type": "object", "properties": {"id": {"type": "string", "enum": ELDER_IDS}, "quote": {"type": "string"}},
        "required": ["id", "quote"]}}},
    "required": ["tactics"],
}


def elder_severity(ids):
    ids = set(ids)
    if not ids:
        return "none"
    if ids & ELDER_HIGH_ALONE or ("money_request" in ids and ids & ELDER_HIGH_WITH_MONEY):
        return "high"
    return "medium" if "money_request" in ids or len(ids) >= 2 else "low"


def check_elder(messages, lang="pt", use_model=True):
    contact = [i for i, m in enumerate(messages) if m.get("from") != "me"]
    found, status = {}, "ok"
    for i in contact:
        text = messages[i].get("text", "")
        for tid, rx in ELDER_RX.items():
            m = rx.search(text)
            if m and tid not in found:
                found[tid] = {"id": tid, "message_index": i, "quote": m.group(0).strip(), "by": "rule"}
    if use_model and contact:
        user = "\n".join(f"[{i}] CONTACT: {messages[i].get('text', '')}" for i in contact)
        try:
            raw = llm.ask_json(ELDER_SYSTEM, "Messages:\n" + user + "\n\nReturn the JSON.", ELDER_SCHEMA, max_tokens=400)
        except llm.Unavailable:
            raw, status = None, "unavailable"
        if isinstance(raw, dict) and isinstance(raw.get("tactics"), list):
            for t in raw["tactics"]:
                if isinstance(t, dict) and t.get("id") in ELDER and isinstance(t.get("quote"), str):
                    idx = _locate(messages, contact, None, t["quote"])
                    anchor = ELDER_ANCHOR.get(t["id"])
                    if anchor and not anchor.search(t["quote"]):
                        continue  # the quote does not fit the tactic it was filed under
                    if idx is not None:  # the model can add a tactic, but only with words that are really there
                        found.setdefault(t["id"], {"id": t["id"], "message_index": idx, "quote": t["quote"].strip(), "by": "model"})
        elif status == "ok":
            status = "invalid_output"
    li = 0 if lang == "pt" else 1
    sigs = [{**s, "label": ELDER[s["id"]][li]} for s in found.values()]
    sev = elder_severity(found)
    if status != "ok" and sev == "none":
        sev = "unknown"
    return {"audience": "elder", "severity": sev, "analysis_status": status, "signals": sigs,
            "notify_family": sev in ("high", "unknown"), "takeover_suggested": sev == "high" and "money_request" in found}


def check(messages, audience, lang="pt", use_model=True):
    return (check_child if audience == "child" else check_elder)(messages, lang, use_model)
