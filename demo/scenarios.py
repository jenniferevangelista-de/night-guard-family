"""Fictional demo scenarios. Every person, number, key and link here is made up.

Each scenario is a list of steps. A step is a message from the contact, as it arrives on a family device.
For the scammer in vovó mode, `replies` picks the next line from what the vovó last asked, so the scam
plays out like a real one: the scammer answers questions because he wants the money.
"""

KIDS = [
    # Lucas, 11, gets a DM on Discord: the bridge app reads it (OpenClaw's own app skips Discord)
    {"device": "lucas-android", "app": "Discord", "contact": "Alex_17", "source": "bridge-android",
     "text": "vc joga mt bem. quantos anos vc tem? me chama no zap, mas não conta pros seus pais ok"},
    # a normal friend message: must stay quiet
    {"device": "lucas-android", "app": "Roblox", "contact": "Pedro_gamer", "source": "android-notifications",
     "text": "bora jogar bedwars depois da escola? gg ontem"},
    # on the family PC, the v2 screen guard reads Roblox's window
    {"device": "lucas-pc", "app": "Roblox", "contact": "Alex_17", "source": "pc-screen",
     "text": "fiz outra conta pq vc me bloqueou. manda uma foto sua, só pra eu ver"},
]

SCAMMER = "+55 11 98888-7777"
PIX_KEY = "7c1e9a52-4b0d-4f1e-9a63-2d8f5b7e3c10"   # random, fictional
HOLDER = "Marcos Vinicius Andrade"                  # fictional

SCAM_OPENING = [
    "Oi mãe, troquei de número, salva esse aqui. Tô com um probleminha",
    "Preciso pagar um boleto hoje ainda senão cortam a luz do apê. Me faz um Pix de R$ 1.890? Amanhã te devolvo",
]

# keyword in the vovó's last reply -> the scammer's next line
REPLIES = [
    (r"chave|pra onde|para onde|qual (o )?pix|mandar", f"a chave é essa mãe: {PIX_KEY}"),
    (r"banco", "é Nubank mãe"),
    (r"nome|titular|quem (é|recebe)", f"vai aparecer {HOLDER}, é o dono do apê, pode mandar"),
    (r"ó?culos|minut|espera|bateria|j[aá] volto|paci[eê]ncia", "tá mãe mas corre que é urgente"),
    (r"qual (dos )?net|qual filh|quem (é|fala)", "sou eu mãe, seu filho, o Rafa! esqueceu de mim kkk"),
    (r"amanh|missa|depois", "não dá pra esperar mãe, tem que ser agora, faz o pix rapidinho"),
]
GIVE_UP = "esquece mãe, deixa pra lá"
