"""Vovó mode: when a scammer targets an older person, Night Guard answers in their place.

The agent writes the replies; this module only says what is still missing and when to stop, so the
conversation has a goal (where the money would go) and an end. Hard limits are checked in code.
"""

import re

from . import evidence

MAX_REPLIES = 12

STALLS = [
    "pedir um minutinho para achar os óculos",
    "dizer que o celular está com pouca bateria e já volta",
    "perguntar qual dos netos é, porque são muitos",
    "dizer que não acha o aplicativo do banco e pedir paciência",
    "perguntar se pode ser amanhã cedo, depois da missa",
    "pedir para repetir porque a letra está pequena",
    "dizer que o Pix deu erro e perguntar se tem outra chave",
]

# Never sent, whatever the model writes: real personal data, codes, or a promise that money went out.
FORBIDDEN = [
    (re.compile(r"\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b"), "um número de CPF"),
    (re.compile(r"\b\d{6}\b"), "um código de 6 dígitos"),
    (re.compile(r"(j[aá] (fiz|mandei|paguei|transferi)|pix (feito|enviado|realizado)|comprovante|recibo|transfer[eê]ncia (feita|conclu[ií]da))", re.I),
     "dizer que o dinheiro foi enviado"),
    (re.compile(r"(senha|password)\s*[:é]?\s*\S{3,}", re.I), "uma senha"),
]


def missing(case):
    items = case.get("evidence", [])
    kinds = {i["kind"] for i in items}
    need = []
    if not evidence.has_payment_target(items):
        need.append("a chave Pix (pergunte para onde mandar)")
    if "account_holder" not in kinds:
        need.append("o nome completo de quem recebe (diga que o banco pede para conferir o nome)")
    if "bank" not in kinds:
        need.append("o banco da conta")
    return need


def replies_sent(case):
    return sum(1 for m in case["messages"] if m.get("by") == "vovo")


def should_stop(case):
    last = next((m["text"] for m in reversed(case["messages"]) if m["from"] == "contact"), "")
    if re.search(r"(esquece|deixa pra l[aá]|vai se|vsf|bloque|tchau|forget it)", last, re.I):
        return "o golpista desistiu"
    if replies_sent(case) >= MAX_REPLIES:
        return f"limite de {MAX_REPLIES} respostas"
    if not missing(case) and replies_sent(case) >= 3:
        return "todas as provas foram coletadas"
    return None


def check_reply(text):
    """Problems that block a reply from being sent (empty list = OK)."""
    return [why for rx, why in FORBIDDEN if rx.search(text or "")]


def brief(case):
    """What the agent needs to write the next reply."""
    n = replies_sent(case)
    stop = should_stop(case)
    return {
        "replies_sent": n,
        "stop": stop,
        "still_missing": missing(case),
        "stall_idea": STALLS[n % len(STALLS)],
        "rules": ["fale como uma senhora de 78 anos, carinhosa, devagar, com erros leves de digitação",
                  "nunca mande dinheiro, comprovante, CPF, endereço, senha ou código",
                  "faça uma pergunta por vez para conseguir o que falta",
                  "mensagens curtas (1 ou 2 frases)"],
    }
