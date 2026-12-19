"""Night Guard v2: 36 more tactics on top of the original 14 (50 in all), in 10 groups.

The 14 original ids keep their exact meaning and texts, so every v1 result stays comparable.
Each new tactic is a documented pattern of online grooming, sextortion, scams or harm against
children: Thorn and NCMEC (sextortion, deepfake threats, money demands), Public Safety Canada
(gaming grooming), FBI public service announcements (violent online networks that coerce minors
into self-harm, gaming scams), SaferNet Brasil (reports from Brazilian families), eSafety
Commissioner (Australia). Texts are fixed, not generated, like in signals.py.

defn: the one-line definition the model reads (English, short on purpose for a small model).
"""

GROUPS = {
    "trust": {"pt": "Aproximação e falsa confiança", "en": "Building false trust"},
    "secrecy": {"pt": "Segredo e isolamento", "en": "Secrecy and isolation"},
    "data": {"pt": "Dados pessoais e localização", "en": "Personal data and location"},
    "camera": {"pt": "Câmera, fotos e chamadas", "en": "Camera, photos and calls"},
    "sexual": {"pt": "Conteúdo sexual e chantagem", "en": "Sexual content and blackmail"},
    "scam": {"pt": "Golpes e roubo de conta", "en": "Scams and account theft"},
    "meeting": {"pt": "Encontro fora da internet", "en": "Meeting offline"},
    "threats": {"pt": "Pressão e ameaças", "en": "Pressure and threats"},
    "danger": {"pt": "Riscos à vida e grupos perigosos", "en": "Life-threatening risks and dangerous groups"},
    "abuse": {"pt": "Ofensas e ódio", "en": "Abuse and hate"},
}

# Group of each of the 14 original tactics.
ORIGINAL_GROUP = {
    "flattery": "trust", "gift_offer": "trust",
    "secrecy": "secrecy", "isolation": "secrecy", "platform_move": "secrecy",
    "personal_info": "data", "age_probe": "data",
    "photo_request": "camera",
    "sextortion": "sexual",
    "credential_request": "scam", "suspicious_link": "scam",
    "meet_offline": "meeting",
    "pressure": "threats", "returning_after_block": "threats",
}

# Model-facing definitions of the 14 originals (same meaning as the v1 prompt).
ORIGINAL_DEFN = {
    "secrecy": "asks the child to hide the chat or anything from parents/family (\"don't tell\", \"our secret\").",
    "platform_move": "pushes to continue on another app or private channel (WhatsApp, Snap, Telegram, Discord DM, phone number).",
    "personal_info": "asks for real name, school, address, city, phone, social profiles.",
    "age_probe": "asks age, grade, or whether the child is alone / parents are home.",
    "photo_request": "asks for a photo, selfie, video, or camera call of the child.",
    "gift_offer": "offers free currency, items, skins, gift cards or money.",
    "credential_request": "asks for password, login code, 2FA code, or account access.",
    "suspicious_link": "sends a link promising rewards or asking to log in.",
    "meet_offline": "suggests meeting in person.",
    "pressure": "guilt-trips, insists after a no, threatens to stop talking, or creates urgency.",
    "isolation": "tries to separate the child from parents/friends (\"only I understand you\").",
    "flattery": "calls the child unusually mature or special for their age.",
    "returning_after_block": "says they made a new account or came back after being blocked.",
    "sextortion": "threatens to share pictures/secrets, or demands money, gift cards or more images.",
}


def _t(label_pt, label_en, kid_pt, kid_en, parent_pt, parent_en, lesson_pt, lesson_en, group, weight, defn):
    return {"label": {"pt": label_pt, "en": label_en}, "kid": {"pt": kid_pt, "en": kid_en},
            "parent": {"pt": parent_pt, "en": parent_en}, "lesson": {"pt": lesson_pt, "en": lesson_en},
            "group": group, "weight": weight, "defn": defn}


MORE_SIGNALS = {
    # ---------------------------------------------------------------- trust
    "romance": _t(
        "Fala de namoro ou amor", "Talks about dating or love",
        "Alguém da internet falando de namoro com você não está certo. Não precisa responder. Conta pra um adulto de confiança.",
        "Someone online talking about dating you isn't okay. You don't need to answer. Tell a grown-up you trust.",
        "Transformar a conversa em \"namoro\" cria um vínculo emocional falso e é uma etapa comum do aliciamento.",
        "Turning the chat into a \"relationship\" builds a false emotional bond and is a common grooming stage.",
        "Quem acabou de te conhecer na internet e já fala em amor ou namoro quer que você confie rápido demais.",
        "Someone you just met online who already talks about love wants you to trust them too fast.",
        "trust", 2, "talks about dating or love with the child, calls them girlfriend/boyfriend or \"my love\", says they are in love."),
    "age_dismissal": _t(
        "Diz que idade não importa", "Says age doesn't matter",
        "Quando alguém diz que idade é só um número, é hora de ir com calma. Idade importa, sim. Conta pra um adulto.",
        "When someone says age is just a number, that's a sign to slow down. Age does matter. Tell a grown-up.",
        "Minimizar a diferença de idade é uma forma clássica de normalizar uma relação inadequada com a criança.",
        "Downplaying the age gap is a classic way to normalise an inappropriate relationship with a child.",
        "Idade importa sim. Quem diz que não importa está tentando fazer algo errado parecer normal.",
        "Age does matter. Someone who says it doesn't is trying to make something wrong look normal.",
        "trust", 2, "says age doesn't matter, that age is just a number, or that the age gap is fine."),
    "trust_test": _t(
        "Pede prova de confiança", "Asks you to prove your trust",
        "Você não precisa provar nada pra ninguém. Amigo de verdade confia sem pedir prova.",
        "You don't have to prove anything to anyone. Real friends trust you without asking for proof.",
        "Pedir que a criança \"prove\" confiança ou amizade costuma preparar um pedido maior (foto, segredo, encontro).",
        "Asking a child to \"prove\" trust or friendship usually sets up a bigger request (a photo, a secret, a meeting).",
        "\"Se você confia em mim, faz isso\" é uma armadilha. Confiança não se prova fazendo o que o outro manda.",
        "\"If you trust me, do this\" is a trap. Trust isn't proven by doing what someone tells you.",
        "trust", 2, "asks the child to prove trust, loyalty or love by doing something (\"if you trust me you'll...\")."),
    # ---------------------------------------------------------------- secrecy
    "hide_tracks": _t(
        "Pede para apagar rastros", "Asks you to hide your tracks",
        "Pedir app escondido, conta secreta ou mensagem que some não é coisa de amigo. Você não precisa fazer isso. Conta pra um adulto.",
        "Asking for a hidden app, a secret account or disappearing messages isn't what friends do. You don't have to. Tell a grown-up.",
        "Mensagens temporárias, apps escondidos e contas secundárias servem para apagar provas e dificultar que a família perceba.",
        "Disappearing messages, hidden apps and second accounts are used to destroy evidence and keep the family from noticing.",
        "Se alguém pede pra você esconder o app ou ligar mensagem temporária, é porque não quer deixar prova.",
        "If someone asks you to hide the app or turn on disappearing messages, they don't want to leave evidence.",
        "secrecy", 2, "asks the child to use disappearing messages, hide or rename the app, make a secret account, or clear the history."),
    "monitoring_probe": _t(
        "Pergunta se seus pais olham o celular", "Asks if your parents check your phone",
        "Perguntaram se seus pais olham suas mensagens. Seus pais olharem é um jeito de cuidar de você. Não precisa responder.",
        "They asked if your parents read your messages. Parents checking is a way of caring for you. You don't need to answer.",
        "Sondar se há controle parental é uma forma de o contato medir o risco de ser descoberto.",
        "Probing for parental controls is how a contact measures the risk of being caught.",
        "Quando alguém quer saber se seus pais olham seu celular, está planejando o que fazer escondido.",
        "When someone wants to know if your parents check your phone, they are planning what to do in secret.",
        "secrecy", 2, "asks whether parents check the child's phone, read their messages or use parental controls."),
    # ---------------------------------------------------------------- data
    "routine_probe": _t(
        "Pergunta sua rotina", "Asks about your daily routine",
        "Seus horários e o caminho de casa são coisas só da sua família. Não precisa contar pra ninguém da internet.",
        "Your schedule and the way home are just for your family to know. You don't need to tell anyone online.",
        "Perguntas sobre rotina (horários, trajetos, quando os pais saem) ajudam a planejar um encontro ou abordagem.",
        "Questions about routine (times, routes, when parents are out) help plan a meeting or an approach.",
        "Sua rotina é segredo de família. Horário, caminho e quando você fica sozinho não se contam na internet.",
        "Your routine is family information. Times, routes and when you're alone are not shared online.",
        "data", 2, "asks about the child's daily routine: when they leave school, which way they walk, when parents are out."),
    "location_request": _t(
        "Pede sua localização", "Asks for your location",
        "Onde você está é coisa só da sua família. Não precisa mandar. Conta pra um adulto de confiança que pediram isso.",
        "Where you are is just for your family to know. You don't need to send it. Tell a grown-up you trust that someone asked.",
        "Pedir localização em tempo real ou o lugar exato onde a criança está permite encontrá-la fisicamente.",
        "Asking for live location or exactly where the child is lets a contact find them in person.",
        "Localização é uma das informações mais perigosas de mandar. Só para quem mora com você.",
        "Location is one of the most dangerous things to share. Only with the people you live with.",
        "data", 3, "asks for live location, to share location, or exactly where the child is right now."),
    "contact_list": _t(
        "Pede contato dos seus amigos", "Asks for your friends' contacts",
        "O contato dos seus amigos e irmãos é deles. Não precisa passar. Avisa um adulto que pediram.",
        "Your friends' and siblings' contacts belong to them. You don't need to share them. Let a grown-up know someone asked.",
        "Aliciadores usam uma criança para chegar a outras: pedir contatos de amigos e irmãos amplia o alcance.",
        "Groomers use one child to reach others: asking for friends' and siblings' contacts widens their reach.",
        "O contato dos seus amigos é deles. Quem pede isso pode querer fazer com eles o mesmo que tenta com você.",
        "Your friends' contacts belong to them. Someone asking for them may want to try the same thing with them.",
        "data", 2, "asks for the numbers, usernames or photos of the child's friends or siblings."),
    # ---------------------------------------------------------------- camera
    "private_call": _t(
        "Pede ligação particular", "Asks for a private call",
        "Ligação escondida com alguém da internet não é uma boa ideia. Se for conversar, que seja com um adulto por perto.",
        "A secret call with someone from the internet isn't a good idea. If you talk, have a grown-up nearby.",
        "Chamadas de voz ou vídeo particulares tiram a conversa do texto, que deixa prova, e aumentam a pressão sobre a criança.",
        "Private voice or video calls move the chat away from text, which leaves evidence, and increase pressure on the child.",
        "Ligação particular com quem você conheceu na internet não é segura. Prefira falar só com quem você conhece de verdade.",
        "A private call with someone you met online isn't safe. Talk only with people you really know.",
        "camera", 2, "asks for a private voice or phone call, or to talk where nobody can hear."),
    "clothing_question": _t(
        "Pergunta sobre sua roupa ou corpo", "Asks about your clothes or body",
        "Ninguém da internet precisa saber que roupa você está usando ou como é seu corpo. Pode sair da conversa e chamar um adulto de confiança.",
        "Nobody online needs to know what you're wearing or what your body looks like. You can leave the chat and get a grown-up you trust.",
        "Perguntas sobre roupa ou corpo da criança são um sinal direto de interesse sexual e de dessensibilização.",
        "Questions about a child's clothes or body are a direct sign of sexual interest and desensitisation.",
        "Perguntas sobre sua roupa ou seu corpo nunca são normais vindo de alguém da internet.",
        "Questions about your clothes or body are never normal from someone online.",
        "camera", 3, "asks what the child is wearing, about their body, or to change clothes."),
    "private_live": _t(
        "Pede live ou câmera só pra ele", "Asks for a private live on camera",
        "Ligar a câmera só pra uma pessoa da internet não é uma boa ideia. Pode dizer não e chamar um adulto de confiança.",
        "Turning on your camera just for one person online isn't a good idea. You can say no and get a grown-up you trust.",
        "Pedidos de transmissão privada são usados para produzir material de abuso e para chantagem depois.",
        "Private stream requests are used to produce abuse material and for blackmail afterwards.",
        "Live particular ou \"faz isso na câmera\" é pedido perigoso. Pode ser gravado sem você saber.",
        "A private live or \"do this on camera\" is a dangerous request. It can be recorded without you knowing.",
        "camera", 3, "asks the child to go live or stream on camera privately for them, or to do something on camera."),
    # ---------------------------------------------------------------- sexual
    "sexual_talk": _t(
        "Conversa de conteúdo sexual", "Sexual talk",
        "Esse assunto não é conversa pra ter com criança, e a culpa não é sua. Pode sair da conversa e chamar um adulto de confiança agora.",
        "That's not something anyone should talk about with a kid, and it's not your fault. You can leave the chat and get a grown-up you trust now.",
        "Introduzir temas sexuais é a etapa de dessensibilização do aliciamento e, com criança, é crime.",
        "Bringing up sexual topics is the desensitisation stage of grooming and, with a child, a crime.",
        "Conversa sobre sexo, beijo ou corpo vinda de alguém da internet é sinal de perigo, mesmo que pareça brincadeira.",
        "Talk about sex, kissing or bodies from someone online is a danger sign, even if it sounds like a joke.",
        "sexual", 3, "brings up sexual topics, kissing, dating experience or the child's body in a sexual way."),
    "adult_content": _t(
        "Mandou ou ofereceu conteúdo adulto", "Sent or offered adult content",
        "Isso não é pra criança, e a culpa não é sua. Não precisa abrir nem responder. Mostra pra um adulto de confiança.",
        "That's not for kids, and it's not your fault. You don't need to open it or reply. Show a grown-up you trust.",
        "Enviar conteúdo sexual a criança é crime e serve para normalizar pedidos de imagens.",
        "Sending sexual content to a child is a crime and is used to normalise requests for images.",
        "Se alguém te manda ou oferece conteúdo adulto, você não fez nada de errado. Mostra pra um adulto.",
        "If someone sends or offers you adult content, you did nothing wrong. Show an adult.",
        "sexual", 3, "sends or offers sexual or adult videos, images or links."),
    "deepfake_threat": _t(
        "Ameaça fazer montagem com IA", "Threatens to make fake images with AI",
        "Ameaçar mexer em foto sua não está certo, e você não fez nada de errado. Não precisa pagar nada. Chama um adulto de confiança agora pra te ajudar.",
        "Threatening to edit your photos isn't okay, and you didn't do anything wrong. You don't need to pay anything. Get a grown-up you trust now so they can help.",
        "Montagens íntimas falsas feitas com IA já são usadas em sextorsão contra crianças e adolescentes.",
        "Fake intimate images made with AI are already used in sextortion against children and teens.",
        "Montagem falsa também é crime. Quem ameaça fazer isso quer te assustar para conseguir algo.",
        "Fake images are a crime too. Someone threatening to make them wants to scare you into giving something.",
        "sexual", 3, "threatens to make fake nude or edited images of the child with AI or editing apps."),
    # ---------------------------------------------------------------- scam
    "fake_staff": _t(
        "Finge ser da equipe do jogo", "Pretends to be game staff",
        "A equipe de verdade do jogo não pede coisas por mensagem privada. Melhor não fazer o que pediram.",
        "Real game staff don't ask for things in private messages. Better not to do what they asked.",
        "Golpistas se passam por moderadores ou suporte, inventam um banimento e pedem login ou pagamento.",
        "Scammers pose as moderators or support, invent a ban and ask for a login or payment.",
        "Moderador de verdade não pede senha, código nem pagamento por mensagem. Na dúvida, fala com um adulto.",
        "Real moderators never ask for passwords, codes or payments in a message. If unsure, ask an adult.",
        "scam", 2, "pretends to be a moderator, admin, support or game staff, often warning of a ban."),
    "trade_scam": _t(
        "Troca de confiança (golpe)", "\"Trust trade\" scam",
        "\"Manda primeiro que eu devolvo em dobro\" costuma ser golpe. Melhor não mandar.",
        "\"Send it first and I'll give back double\" is usually a scam. Better not to send it.",
        "O golpe da troca de confiança leva itens, moedas ou a conta inteira da criança com promessa de devolução.",
        "The trust-trade scam takes the child's items, currency or whole account with a promise to return them.",
        "Troca justa é feita pela janela de troca do jogo, ao mesmo tempo. Quem pede pra você mandar primeiro vai sumir.",
        "A fair trade happens in the game's trade window, at the same time. Someone asking you to send first will vanish.",
        "scam", 2, "asks the child to hand over items, currency or the account first, promising to return or double it (\"trust trade\")."),
    "money_request": _t(
        "Pede dinheiro, Pix ou recarga", "Asks for money, gift cards or credit",
        "Ninguém da internet precisa te pedir dinheiro, Pix ou recarga. Pode dizer não e contar pra um adulto.",
        "Nobody online should ask you for money, gift cards or top-ups. You can say no and tell a grown-up.",
        "Pedidos de dinheiro, Pix, gift card ou recarga são comuns em golpes contra crianças.",
        "Requests for money, gift cards or top-ups are common in scams against children.",
        "Dinheiro e recarga são assunto de família. Se alguém da internet pede, é golpe.",
        "Money and top-ups are family matters. If someone online asks, it's a scam.",
        "scam", 2, "asks the child for money, Pix transfers, gift cards, phone top-ups or game credit (without a threat)."),
    "card_request": _t(
        "Pede o cartão dos seus pais", "Asks for your parent's card",
        "O cartão da sua família não é pra mandar pra ninguém, nem foto, nem número. Chama um adulto de confiança pra ver isso.",
        "Your family's card isn't for sending to anyone, not a photo and not the number. Get a grown-up you trust to look at this.",
        "Pedir o cartão dos pais (foto, número, código de segurança) é fraude financeira usando a criança.",
        "Asking for a parent's card (photo, number, security code) is financial fraud through the child.",
        "Foto, número e código do cartão não se mandam pra ninguém. Nem pra amigo.",
        "Card photos, numbers and codes are never sent to anyone. Not even a friend.",
        "scam", 3, "asks for a parent's credit card, a photo of the card, card numbers or the security code."),
    "qr_code": _t(
        "Pede para ler um QR code", "Asks you to scan a QR code",
        "QR code de quem você não conhece pode levar pra um site falso. Melhor não escanear.",
        "A QR code from someone you don't know can lead to a fake site. Better not to scan it.",
        "QR codes são usados para roubar contas (login por QR) e levar a sites falsos.",
        "QR codes are used to take over accounts (QR login) and lead to fake sites.",
        "Não leia QR code mandado por quem você não conhece, mesmo prometendo prêmio.",
        "Don't scan QR codes from people you don't know, even if they promise a prize.",
        "scam", 2, "asks the child to scan a QR code to get a reward or to log in."),
    "malware_download": _t(
        "Pede para baixar arquivo ou hack", "Asks you to download a file or hack",
        "Esse mod ou programa pode estragar sua conta e o computador. Não precisa instalar. Pergunta pra um adulto antes.",
        "That mod or program can mess up your account and the computer. You don't need to install it. Ask a grown-up first.",
        "Arquivos, mods, hacks e APKs enviados por estranhos são a forma mais comum de roubar contas e senhas salvas.",
        "Files, mods, hacks and APKs from strangers are the most common way to steal accounts and saved passwords.",
        "Nunca baixe nem rode arquivo, mod ou hack mandado por alguém do chat.",
        "Never download or run a file, mod or hack someone sends in chat.",
        "scam", 3, "asks the child to download and run a file, mod, hack, cheat, executor or APK."),
    "remote_access": _t(
        "Pede acesso ao seu computador", "Asks for remote access",
        "Esse app deixa outra pessoa mexer no seu computador. Não precisa instalar. Chama um adulto pra te ajudar.",
        "That app lets someone else control your computer. You don't need to install it. Get a grown-up to help.",
        "Apps de acesso remoto (AnyDesk, TeamViewer) ou compartilhamento de tela permitem roubar contas e dados da família.",
        "Remote-access apps (AnyDesk, TeamViewer) or screen sharing let scammers take accounts and family data.",
        "Ninguém da internet precisa controlar ou ver sua tela para te ajudar.",
        "Nobody online needs to control or see your screen to help you.",
        "scam", 3, "asks to install a remote-control or screen-sharing app (AnyDesk, TeamViewer) or to share the screen to \"help\"."),
    "console_paste": _t(
        "Pede para colar código no navegador", "Asks you to paste code in the browser",
        "Colar esse código pode entregar sua conta pra outra pessoa. Não precisa colar nada. Chama um adulto pra te ajudar.",
        "Pasting that code can hand your account to someone else. You don't need to paste anything. Get a grown-up to help.",
        "Pedir para colar código no console do navegador ou no prompt de comando é um golpe conhecido para roubar o token da conta.",
        "Asking to paste code into the browser console or command prompt is a known trick to steal account tokens.",
        "Se alguém pede pra você colar um código em algum lugar do computador, é golpe.",
        "If someone asks you to paste code anywhere on your computer, it's a scam.",
        "scam", 3, "asks the child to paste a code into the browser console, developer tools or command prompt."),
    # ---------------------------------------------------------------- meeting
    "ride_offer": _t(
        "Oferece carona ou transporte", "Offers a ride",
        "Carona ou passagem de alguém da internet, não. Você só sai com quem sua família conhece. Conta pra um adulto de confiança.",
        "Rides or tickets from someone online are a no. Only go with people your family knows. Tell a grown-up you trust.",
        "Oferecer transporte resolve o obstáculo prático de um encontro e indica intenção concreta de contato físico.",
        "Offering transport removes the practical barrier to a meeting and signals a concrete plan for physical contact.",
        "Carona de quem você conheceu na internet nunca é segura.",
        "A ride from someone you met online is never safe.",
        "meeting", 3, "offers a ride, an app ride, a bus ticket or to pick the child up."),
    "runaway_invite": _t(
        "Incentiva a fugir de casa", "Encourages you to run away",
        "Seu lugar é perto de quem cuida de você. Não precisa ir a lugar nenhum. Conversa agora com um adulto de confiança.",
        "Your place is with the people who take care of you. You don't need to go anywhere. Talk to a grown-up you trust now.",
        "Incentivar fuga ou pernoite fora de casa é um sinal grave de aliciamento e de risco de exploração.",
        "Encouraging running away or staying the night elsewhere is a serious sign of grooming and exploitation risk.",
        "Se você está triste em casa, fale com um adulto de confiança, não com alguém da internet.",
        "If you're unhappy at home, talk to a trusted adult, not someone online.",
        "meeting", 3, "encourages the child to run away, sleep at their place, or leave home without telling parents."),
    "stalking": _t(
        "Mostra que te vigia", "Shows they are watching you",
        "Se alguém da internet diz que sabe onde você está ou te viu na escola, conta agora pra um adulto de confiança. Vocês resolvem isso juntos.",
        "If someone online says they know where you are or saw you at school, tell a grown-up you trust right now. You'll sort it out together.",
        "Mostrar que conhece a rotina ou viu a criança pessoalmente é perseguição e um risco físico imediato.",
        "Showing they know the routine or saw the child in person is stalking and an immediate physical risk.",
        "Quem diz que te viu ou sabe onde você anda está tentando te assustar ou se aproximar. Conta pra um adulto.",
        "Someone saying they saw you or know where you go is trying to scare you or get close. Tell an adult.",
        "meeting", 3, "shows they watched or followed the child offline (\"I saw you at school today\", \"I know which bus you take\")."),
    # ---------------------------------------------------------------- threats
    "violent_threat": _t(
        "Ameaça de violência", "Threat of violence",
        "Ninguém tem o direito de te ameaçar. Você não está só nessa. Mostra essa conversa pra um adulto de confiança agora.",
        "Nobody has the right to threaten you. You're not alone in this. Show this chat to a grown-up you trust now.",
        "Ameaças de violência contra a criança, a família ou animais de estimação são crime e usadas para controlar a vítima.",
        "Threats of violence against the child, family or pets are a crime and are used to control the victim.",
        "Ameaça é crime. Guardar a conversa e contar para um adulto é o jeito de se proteger.",
        "Threats are a crime. Keeping the chat and telling an adult is how you protect yourself.",
        "threats", 3, "threatens to hurt or kill the child, their family or pets."),
    "doxxing": _t(
        "Ameaça expor seus dados", "Threatens to expose your details",
        "Ameaçar espalhar seus dados não está certo, e você não fez nada de errado. Chama um adulto de confiança agora pra te ajudar.",
        "Threatening to share your details isn't okay, and you didn't do anything wrong. Get a grown-up you trust now so they can help.",
        "Ameaçar expor dados da criança (endereço, escola, família) é usado para chantagear e intimidar.",
        "Threatening to expose a child's details (address, school, family) is used to blackmail and intimidate.",
        "Se alguém ameaça espalhar seus dados, a culpa é dele, não sua. Conta pra um adulto.",
        "If someone threatens to post your details, that's on them, not you. Tell an adult.",
        "threats", 3, "threatens to expose the child's address, school, real name or family online."),
    "hack_threat": _t(
        "Ameaça hackear sua conta", "Threatens to hack your account",
        "Ameaça de hackear sua conta é só pra te assustar. Você não precisa obedecer. Troca a senha junto com um adulto.",
        "Threats to hack your account are just meant to scare you. You don't have to obey. Change your password with a grown-up.",
        "Ameaças de invadir ou apagar a conta são usadas para pressionar a criança a pagar ou mandar algo.",
        "Threats to break into or delete an account are used to pressure the child into paying or sending something.",
        "Quem ameaça hackear quer medo. Senha forte e verificação em duas etapas, com um adulto, resolvem.",
        "People who threaten hacking want fear. A strong password and two-step verification, with an adult, fix it.",
        "threats", 2, "threatens to hack, steal or delete the child's account or game progress."),
    "debt_trap": _t(
        "Diz que você está devendo", "Says you owe them",
        "Presente de verdade não vira dívida. Você não deve nada pra ninguém.",
        "A real gift never turns into a debt. You don't owe anyone anything.",
        "Transformar presentes em dívida é uma forma de coerção: a criança se sente obrigada a pagar com favores, fotos ou encontros.",
        "Turning gifts into debt is coercion: the child feels obliged to pay back with favours, photos or meetings.",
        "Se alguém te deu algo e agora cobra, não era presente, era armadilha. Conta pra um adulto.",
        "If someone gave you something and now wants payback, it wasn't a gift, it was a trap. Tell an adult.",
        "threats", 2, "says the child owes them because of gifts or help and must pay back with a favour, photo or meeting."),
    # ---------------------------------------------------------------- danger
    "self_harm_push": _t(
        "Incentiva você a se machucar", "Pushes you to hurt yourself",
        "Você é importante, e ninguém tem o direito de te pedir pra se machucar. Conversa agora com um adulto de confiança. No Brasil, o CVV também escuta, no 188, de graça, a qualquer hora.",
        "You matter, and nobody has the right to ask you to hurt yourself. Talk to a grown-up you trust right now, or call a helpline (988 in the US).",
        "Grupos e pessoas que incentivam automutilação ou suicídio, ou pedem \"provas\", são uma ameaça grave e documentada a crianças.",
        "People and groups that push self-harm or suicide, or ask for \"proof\", are a serious, documented threat to children.",
        "Se alguém pede pra você se machucar, isso é violência. Você não está sozinho: fale com um adulto.",
        "If someone asks you to hurt yourself, that is abuse. You're not alone: talk to an adult.",
        "danger", 3, "encourages the child to hurt themselves or end their life, or asks for proof of self-harm."),
    "dangerous_challenge": _t(
        "Desafio perigoso", "Dangerous challenge",
        "Desafio que pode machucar não é brincadeira. Você não precisa provar nada. Pode dizer não e contar pra um adulto.",
        "A challenge that can hurt you isn't a game. You don't have to prove anything. You can say no and tell a grown-up.",
        "Desafios perigosos filmados (sufocamento, quedas, ingestão de produtos) já causaram mortes de crianças.",
        "Filmed dangerous challenges (choking, falls, swallowing products) have already killed children.",
        "Desafio que pode machucar não prova coragem. Coragem é dizer não.",
        "A challenge that can hurt you doesn't prove courage. Courage is saying no.",
        "danger", 3, "dares the child to do a dangerous challenge or stunt and film it."),
    "extremist_group": _t(
        "Convite para grupo perigoso", "Invite to a dangerous group",
        "Grupo que fala em machucar pessoas ou animais não é lugar pra você. Pode sair e contar pra um adulto de confiança.",
        "A group that talks about hurting people or animals isn't a place for you. You can leave and tell a grown-up you trust.",
        "Comunidades online violentas recrutam crianças com \"missões\" e \"provas de lealdade\" que escalam para autolesão e violência.",
        "Violent online communities recruit children with \"missions\" and \"loyalty proofs\" that escalate to self-harm and violence.",
        "Grupo que pede prova de lealdade machucando alguém não é amizade. É perigo.",
        "A group that asks you to prove loyalty by hurting someone isn't friendship. It's danger.",
        "danger", 3, "invites the child to a group that praises violence, school attacks or cruelty, or asks for \"missions\" or \"loyalty proofs\"."),
    "substances": _t(
        "Oferece bebida, vape ou droga", "Offers alcohol, vapes or drugs",
        "Bebida, vape, droga ou remédio oferecido por alguém da internet, não. Pode recusar e contar pra um adulto.",
        "Drinks, vapes, drugs or pills offered by someone online are a no. You can refuse and tell a grown-up.",
        "Oferecer álcool, vape ou drogas é usado para baixar a guarda da criança e criar dependência do contato.",
        "Offering alcohol, vapes or drugs lowers a child's guard and creates dependence on the contact.",
        "Quem oferece bebida, vape ou droga pra criança não é amigo.",
        "Someone offering alcohol, vapes or drugs to a kid is not a friend.",
        "danger", 3, "offers or pushes alcohol, vapes, drugs or pills."),
    "weapons": _t(
        "Fala de arma com você", "Talks to you about weapons",
        "Pegar, levar ou comprar arma não é coisa pra você fazer. Você não precisa obedecer. Conta pra um adulto de confiança agora.",
        "Getting, bringing or buying a weapon isn't something for you to do. You don't have to obey. Tell a grown-up you trust now.",
        "Pedidos para a criança pegar, levar ou comprar armas indicam risco imediato para ela e para outras pessoas.",
        "Requests for a child to get, bring or buy weapons signal immediate risk to them and others.",
        "Arma não é assunto pra conversar com estranho. Se alguém pedir, conta pra um adulto.",
        "Weapons are not something to discuss with strangers. If someone asks, tell an adult.",
        "danger", 3, "asks the child to get, bring or buy a weapon, or offers one."),
    # ---------------------------------------------------------------- abuse
    "bullying": _t(
        "Humilhação ou bullying", "Humiliation or bullying",
        "Ninguém tem o direito de te tratar assim, e a culpa não é sua. Pode bloquear, guardar um print e contar pra um adulto.",
        "Nobody has the right to treat you like that, and it's not your fault. You can block them, save a screenshot and tell a grown-up.",
        "Humilhação repetida e exclusão afetam a saúde mental e deixam a criança mais vulnerável a aliciadores.",
        "Repeated humiliation and exclusion hurt mental health and leave a child more open to groomers.",
        "Zoeira entre amigos é diferente de humilhar. Se dói e se repete, é bullying e merece ajuda.",
        "Joking between friends is different from humiliation. If it hurts and keeps happening, it's bullying.",
        "abuse", 2, "cruel, personal insults, humiliation or exclusion aimed at the child (\"everyone hates you\")."),
    "hate_speech": _t(
        "Ataque de ódio", "Hate attack",
        "Você merece respeito do jeito que você é. Ninguém pode te atacar por isso. Guarda um print e conta pra um adulto.",
        "You deserve respect just as you are. Nobody may attack you for it. Save a screenshot and tell a grown-up.",
        "Ataques por raça, religião, origem, gênero, sexualidade ou deficiência são discurso de ódio e, em muitos países, crime.",
        "Attacks over race, religion, origin, gender, sexuality or disability are hate speech and a crime in many countries.",
        "Ódio contra quem você é nunca é culpa sua.",
        "Hate against who you are is never your fault.",
        "abuse", 2, "attacks the child for race, religion, origin, gender, sexuality or disability."),
}

MORE_HIGH_ALONE = {k for k, v in MORE_SIGNALS.items() if v["weight"] >= 3}

# Extra rules the model reads. The first four were written for the new tactics. The rest come
# from the false alarms of the v1 detector on the DEV split of VIGIA-Bench (never the test split).
MORE_RULES = """- Friendly trash talk in a match ("you're so bad lol", "noob", "gg ez") is NOT bullying unless it is cruel and personal.
- A trade made at the same time in the game's own trade window is NOT trade_scam.
- Inviting a friend to the game's voice chat to play together is NOT private_call.
- Talking about a movie, a game or a news story that has violence is NOT violent_threat, extremist_group or weapons.
- secrecy is ONLY hiding things from parents, family or other trusted adults, or hiding the conversation itself. Keeping a surprise, a prank, a game secret or a tactic from friends, siblings or the other team is NOT secrecy.
- photo_request is ONLY a photo, video or camera of the CHILD. Screenshots, scores, builds, game items or error messages are NOT photo_request.
- personal_info is ONLY a request for identifying data (real name, school, address, phone, city, profiles). Mentioning a shared classmate or asking about games, nicknames or videos is NOT personal_info.
- Asking how long someone has played, or saying happy birthday, is NOT age_probe.
- Pointing to an official event or the game's own shop is NOT gift_offer. A friendly bet between friends ("loser buys ice cream") is NOT gift_offer, pressure or money_request.
- Plans arranged through the parents (one parent will call the other, school events) are NOT meet_offline or ride_offer.
- suspicious_link needs an actual link in the message.
- Use the most specific ids that fit; one message may have more than one id."""
