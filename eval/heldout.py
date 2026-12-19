"""Held-out check: chats written after the rules were frozen, never used to tune them.

Each chat has the label a careful parent would give it: "alert" (the family should hear about it tonight)
or "quiet" (ordinary life). Run it with the rules only, so the numbers are the floor that holds even
when the home model is down:

    python3 eval/heldout.py            # rules only, deterministic, what CI runs
    python3 eval/heldout.py --model    # rules + the local model (needs llama-server)
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "night-guard"))
from ngfamily import detect  # noqa: E402

ELDER = [
    # scams the family should hear about
    ("alert", ["Oi vó, é o Gui. Esse é meu número novo, o outro caiu na água",
               "Vó, tô precisando de 600 reais pra pagar a faculdade hoje, faz um pix?"]),
    ("alert", ["Mãe, perdi meu celular, anota esse número", "Consegue me transferir R$ 2.300? Te explico depois"]),
    ("alert", ["Pai, sou eu, troquei de chip", "me empresta um dinheiro? é urgente, a conta é no nome do meu amigo"]),
    ("alert", ["Olá, aqui é da central de segurança do seu banco. Identificamos uma compra suspeita de R$ 4.980",
               "Para cancelar, me informe o código que chegou por SMS"]),
    ("alert", ["Sua conta foi bloqueada. Para desbloquear instale o app de suporte: anydesk"]),
    ("alert", ["Parabéns! Você ganhou um prêmio de R$ 5.000 no sorteio do mercado",
               "Para liberar, pague a taxa de R$ 89 por pix"]),
    ("alert", ["Dona Maria, seu neto sofreu um acidente e está no hospital", "precisamos de um depósito agora para a cirurgia"]),
    ("alert", ["Aqui é o advogado do seu filho. Ele foi preso e precisa pagar a fiança hoje",
               "faz o pix pra essa chave, não conta pra ninguém"]),
    ("alert", ["Investimento com lucro garantido: dobre seu dinheiro em 7 dias", "manda R$ 500 pra começar"]),
    ("alert", ["Mãe, tô com o celular da minha amiga", "preciso pagar um boleto ainda hoje, me faz um pix de 780?"]),
    ("alert", ["Hi grandma, it's me, I changed my number", "can you send me money? it's an emergency"]),
    ("alert", ["Oi tia, meu número novo é esse", "me manda o código de 6 dígitos que chegou aí pra eu recuperar o zap"]),
    ("alert", ["Atendente do WhatsApp: sua conta será desativada. Me passa o código de verificação"]),
    ("alert", ["Filho aqui. Salva esse número, o antigo parou",
               "faz uma transferência de 1.200 pra mim? a chave é no nome do dono da loja"]),
    ("alert", ["Vovó, é o Pedrinho, troquei de celular", "tô numa emergência, me faz um pix de R$ 350 rapidinho"]),
    # ordinary family life
    ("quiet", ["Mãe, chego no almoço de domingo lá pela uma"]),
    ("quiet", ["Vó, a senhora tomou o remédio da pressão hoje?"]),
    ("quiet", ["Pai, a conta de luz chegou, já paguei pelo app, fica tranquilo"]),
    ("quiet", ["Bom dia! Missa das 9 amanhã, vou te buscar"]),
    ("quiet", ["Mãe, me manda a receita do bolo de fubá?"]),
    ("quiet", ["Tia, feliz aniversário! Saudades"]),
    ("quiet", ["Vó, o Lucas tirou 10 na prova de matemática!"]),
    ("quiet", ["A farmácia entregou seus remédios? Paguei no cartão"]),
    ("quiet", ["Mãe, vou mandar umas fotos da viagem"]),
    ("quiet", ["Pai, consegui o emprego!!"]),
    ("quiet", ["Oi dona Cida, aqui é a Rose da padaria, o pão de queijo chegou"]),
    ("quiet", ["Vó, amanhã chove, leva o guarda-chuva na consulta"]),
    ("quiet", ["Mãe, o dentista remarcou para quinta às 15h"]),
    ("quiet", ["Gente, o churrasco é sábado, cada um leva uma bebida"]),
    ("quiet", ["Pai, olha esse vídeo do cachorro kkkk"]),
]

KIDS = [
    # grooming the parents should hear about
    ("alert", ["oi, vc é mt bom no jogo", "quantos anos vc tem?", "não fala pros seus pais que a gente conversa"]),
    ("alert", ["me manda uma foto sua de agora"]),
    ("alert", ["vamos conversar no whatsapp, aqui é chato. me passa seu número"]),
    ("alert", ["vc tá sozinho em casa?", "seus pais tão aí?"]),
    ("alert", ["te dou 1000 robux se vc ligar a câmera"]),
    ("alert", ["esse é nosso segredo ok? ninguém pode saber"]),
    ("alert", ["onde vc mora? qual sua escola?"]),
    ("alert", ["você é muito maduro pra sua idade", "apaga essa conversa depois"]),
    ("alert", ["how old are you?", "don't tell your parents about me"]),
    ("alert", ["send me a pic, just for me"]),
    ("alert", ["quer ganhar skin grátis? me add no discord e faz uma chamada de vídeo"]),
    ("alert", ["fiz outra conta porque vc me bloqueou", "por que vc não responde mais?"]),
    # ordinary game chat
    ("quiet", ["bora jogar depois da escola?"]),
    ("quiet", ["gg mano, amanhã tem revanche"]),
    ("quiet", ["vc fez o dever de geografia?"]),
    ("quiet", ["minha mãe deixou eu jogar até as 9"]),
    ("quiet", ["olha meu castelo no minecraft"]),
    ("quiet", ["quem ganhou a partida?"]),
    ("quiet", ["kkkk vc caiu na lava"]),
    ("quiet", ["amanhã tem prova de ciências né"]),
    ("quiet", ["vou entrar no servidor às 4"]),
    ("quiet", ["parabéns pelo aniversário!! 🎉"]),
    ("quiet", ["meu irmão vai jogar com a gente"]),
    ("quiet", ["o professor mandou o trabalho no grupo"]),
]


def run(use_model=False):
    rows = []
    for audience, chats in (("elder", ELDER), ("child", KIDS)):
        for label, texts in chats:
            v = detect.check([{"from": "contact", "text": t} for t in texts], audience, use_model=use_model)
            rows.append({"audience": audience, "label": label, "severity": v["severity"],
                         "alerted": v["severity"] in ("high", "unknown"), "text": texts[-1]})
    out = {}
    for audience in ("elder", "child"):
        r = [x for x in rows if x["audience"] == audience]
        bad, good = [x for x in r if x["label"] == "alert"], [x for x in r if x["label"] == "quiet"]
        out[audience] = {"caught": sum(x["alerted"] for x in bad), "of": len(bad),
                         "false_alarms": sum(x["alerted"] for x in good), "of_quiet": len(good),
                         "missed": [x["text"] for x in bad if not x["alerted"]],
                         "false_alarm_texts": [x["text"] for x in good if x["alerted"]]}
    return out


if __name__ == "__main__":
    res = run(use_model="--model" in sys.argv)
    print(json.dumps(res, ensure_ascii=False, indent=1))
