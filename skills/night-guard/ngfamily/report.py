"""The family's paperwork: alert text, and the report a bank or the police can act on.

Fixed templates only: the model never writes a report, so nothing in it is invented. Every quote and
every Pix key below comes from the case file, with the time it arrived.
"""

import time

from . import cases

SEV_PT = {"high": "ALTO", "medium": "MÉDIO", "low": "BAIXO", "none": "nenhum", "unknown": "não deu para analisar"}
KIND_PT = {"pix_random_key": "Chave Pix aleatória", "cpf": "CPF (chave Pix?)", "cnpj": "CNPJ (chave Pix?)",
           "email": "E-mail (chave Pix?)", "phone": "Telefone citado", "link": "Link", "amount": "Valor pedido",
           "bank": "Banco citado", "account_holder": "Nome do titular da conta"}


def _labels(case):
    v = case.get("verdict") or {}
    return [f"{s.get('label', s['id'])}: \"{s['quote']}\"" for s in v.get("signals", [])]


def family_alert(case):
    """What the family receives. Never the whole chat: the flagged phrases, the app and the contact."""
    v = case.get("verdict") or {}
    who, app, contact = case.get("member", "?"), case.get("app", "?"), case.get("contact", "?")
    lines = [f"🛡️ Night Guard: risco {SEV_PT.get(v.get('severity'), '?')} com {who}",
             f"App: {app} · Contato: {contact}"]
    lines += [f"• {t}" for t in _labels(case)[:4]]
    if v.get("analysis_status") not in (None, "ok"):
        lines.append("⚠️ A IA de casa não respondeu: só as regras fixas checaram esta conversa.")
    if case.get("audience") == "elder" and case.get("mode") == "closed":
        ev = {i["kind"]: i["value"] for i in case.get("evidence", [])}
        lines = [f"✅ Night Guard: caso encerrado com {who} ({case.get('closed_reason', 'fim da conversa')})",
                 f"App: {app} · Contato: {contact}",
                 f"O golpista perdeu ~{_minutes(case)} min com o Night Guard. Nenhum dinheiro saiu."]
        for kind, label in (("pix_random_key", "Chave Pix"), ("account_holder", "Titular"), ("bank", "Banco"),
                            ("amount", "Valor pedido")):
            if kind in ev:
                lines.append(f"• {label}: {ev[kind]}")
        lines.append("Relatório pronto para o banco e o boletim de ocorrência.")
        return "\n".join(lines)
    if case.get("audience") == "elder":
        if case.get("mode") == "vovo":
            lines.append(f"{who} não precisa responder: o Night Guard assumiu a conversa e está juntando provas.")
        else:
            lines.append(f"Ligue para {who} no número de sempre antes de qualquer Pix.")
    else:
        lines += [f"→ {s}" for s in (v.get("parent_steps") or [])[:2]]
    return "\n".join(lines)


def _minutes(case):
    times = [m["at"] for m in case["messages"] if m.get("at")]
    if len(times) < 2:
        return 0
    h1, m1 = map(int, times[0].split(":"))
    h2, m2 = map(int, times[-1].split(":"))
    return max(0, (h2 * 60 + m2) - (h1 * 60 + m1))


def write_report(case):
    ev = case.get("evidence", [])
    v = case.get("verdict") or {}
    contact_msgs = [m for m in case["messages"] if m["from"] == "contact"]
    lines = [f"# Relatório Night Guard: tentativa de golpe contra {case.get('member', '?')}",
             "",
             f"- Gerado em: {time.strftime('%d/%m/%Y %H:%M')}",
             f"- App: {case.get('app')} · Contato: **{case.get('contact')}**",
             f"- Risco: **{SEV_PT.get(v.get('severity'), '?')}**",
             f"- Mensagens do contato: {len(contact_msgs)} · Respostas do Night Guard no lugar de {case.get('member')}: "
             f"{sum(1 for m in case['messages'] if m.get('by') == 'vovo')}",
             f"- Tempo que o golpista gastou com o Night Guard: ~{_minutes(case)} min",
             "- Dinheiro enviado: **nenhum**", "",
             "## Táticas usadas (com as palavras exatas)", ""]
    lines += [f"- {t}" for t in _labels(case)] or ["- (nenhuma)"]
    lines += ["", "## Provas para o banco e a polícia", "", "| O quê | Valor | Na mensagem das |", "|---|---|---|"]
    for it in ev:
        at = case["messages"][it["message_index"]].get("at", "?") if it["message_index"] < len(case["messages"]) else "?"
        lines.append(f"| {KIND_PT.get(it['kind'], it['kind'])} | `{it['value']}` | {at} |")
    if not ev:
        lines.append("| (nenhuma ainda) | | |")
    keys = [it["value"] for it in ev if it["kind"] in ("pix_random_key", "cpf", "cnpj", "email")]
    holder = next((it["value"] for it in ev if it["kind"] == "account_holder"), None)
    lines += ["", "## Textos prontos", "",
              "**1. Para o banco de quem recebeu o golpe** (app do banco → ajuda → golpe/fraude):", "",
              f"> Recebi uma tentativa de golpe pelo {case.get('app')} do número {case.get('contact')}, que se passou por "
              f"familiar e pediu um Pix{' para a chave ' + ', '.join(keys) if keys else ''}"
              f"{' em nome de ' + holder if holder else ''}. Não fiz o pagamento. Peço o registro da tentativa e a "
              "análise da chave/conta para marcação de fraude.", "",
              "**2. Boletim de ocorrência** (delegacia eletrônica do seu estado, tentativa de estelionato):", "",
              f"> No dia {time.strftime('%d/%m/%Y')}, {case.get('member')} recebeu mensagens do número {case.get('contact')} "
              f"pelo {case.get('app')}. A pessoa se passou por familiar e pediu dinheiro por Pix"
              f"{' para a chave ' + ', '.join(keys) if keys else ''}{' em nome de ' + holder if holder else ''}. "
              "Nenhum valor foi pago. As mensagens e os horários estão listados neste relatório.", "",
              f"**3. No {case.get('app')}:** abra a conversa → toque no nome do contato → Denunciar → Bloquear.", "",
              "_Se alguém da família já tiver pago: avise o banco na hora e peça o MED (Mecanismo Especial de "
              "Devolução do Pix), que pode ser pedido em até 80 dias._", "",
              "## Mensagens do contato", ""]
    lines += [f"- [{m.get('at', '?')}] {m['text']}" for m in contact_msgs]
    out = cases._dir("reports") / f"{case['id']}.md"
    out.write_text("\n".join(lines) + "\n")
    return out
