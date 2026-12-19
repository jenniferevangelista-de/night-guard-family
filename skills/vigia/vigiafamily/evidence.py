"""Pull what a bank or the police can act on out of a scammer's messages.

Fixed patterns only, no model: a Pix key, a link or a phone number is either written in the message or
it is not, and nothing here is guessed. Every item keeps the exact message it came from.
"""

import re

PATTERNS = [
    # Pix random key (EVP) is a UUID
    ("pix_random_key", re.compile(r"\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b", re.I)),
    ("cnpj", re.compile(r"\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b")),
    ("cpf", re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b|\b(?<![\d.])\d{11}(?![\d.])\b")),
    ("email", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")),
    ("phone", re.compile(r"(?:\+?55\s?)?\(?\b\d{2}\)?\s?9\d{4}[-\s]?\d{4}\b")),
    ("link", re.compile(r"(?:https?://|www\.)\S+|\b[\w-]+(?:\.[\w-]+)*\.(?:com|net|org|xyz|top|site|online|live|shop|info|app|io|me|link|click|com\.br|net\.br)\b(?:/\S*)?", re.I)),
    ("amount", re.compile(r"R\$\s?\d{1,3}(?:\.\d{3})*(?:,\d{2})?|\b\d+(?:,\d{2})? ?reais\b|\$\s?\d+(?:[.,]\d+)?", re.I)),
]
BANKS = re.compile(r"\b(nubank|ita[uú]|bradesco|santander|caixa|banco do brasil|inter|c6|picpay|mercado ?pago|pagbank|neon|sicoob|sicredi|bb)\b", re.I)
NAME_HINT = re.compile(r"(?:no nome d[aeo]|em nome d[aeo]|titular:?|favorecid[oa]:?|benefici[aá]ri[oa]:?|(?:vai\s+)?aparece(?:r)?(?:\s+o\s+nome(?:\s+d[aeo])?)?:?|o\s+nome\s+(?:é|e|eh):?)\s+([A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÁÉÍÓÚÂÊÔÃÕÇáéíóúâêôãõç]+(?:\s+(?:d[aeo]s?\s+)?[A-ZÁÉÍÓÚÂÊÔÃÕÇ][\wÁÉÍÓÚÂÊÔÃÕÇáéíóúâêôãõç]+){0,4})")


def extract(messages):
    """Items found in the CONTACT's messages, deduplicated, each with the index of its message."""
    items, seen = [], set()

    def add(kind, value, i):
        key = (kind, re.sub(r"\W", "", value.lower()))
        if key not in seen:
            seen.add(key)
            items.append({"kind": kind, "value": value.strip(" .,;"), "message_index": i})

    for i, m in enumerate(messages):
        if m.get("from") == "me":
            continue
        text = m.get("text", "")
        taken = []
        for kind, rx in PATTERNS:
            for mt in rx.finditer(text):
                span = mt.span()
                if any(a <= span[0] < b for a, b in taken):
                    continue  # a CPF inside a phone, a domain inside an e-mail: count it once
                taken.append(span)
                add(kind, mt.group(0), i)
        for mt in BANKS.finditer(text):
            add("bank", mt.group(1), i)
        for mt in NAME_HINT.finditer(text):
            add("account_holder", mt.group(1), i)
    return items


def has_payment_target(items):
    """True once the scammer has revealed where the money should go."""
    return any(it["kind"] in ("pix_random_key", "cpf", "cnpj", "email", "phone", "account_holder") for it in items)
