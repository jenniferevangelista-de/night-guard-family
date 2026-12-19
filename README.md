<img src="docs/vigia.svg" alt="Vigia, the night-watch owl" width="120" align="right">

# Vigia · one OpenClaw agent for the whole family

Kids get groomed on Discord and Roblox. Grandparents get "Hi mom, I changed my number, send me a Pix" on WhatsApp.
These are the same crime with different victims: a stranger builds trust, asks for secrecy, then asks for something.

**Vigia turns an OpenClaw agent into the family's night watchman.** It watches both ends of the family:

| Who | What Vigia does |
|---|---|
| 👦 **Lucas, 11** (Android phone + family PC) | Reads new messages from Discord, Telegram, Roblox, Instagram and others, spots grooming tactics (secrecy, age questions, photo requests, "add me on WhatsApp"), and tells the parents **what was said and why it matters**. It never sends the whole chat. |
| 👵 **Dona Cida, 78** (WhatsApp) | Spots the Pix scam. If she turned on **vovó mode**, the agent **answers the scammer in her place**, playing a slow, sweet grandmother, until he gives up the Pix key, the account holder's name and the bank. Then it writes a **report ready for the bank and the police**. No money ever moves. |
| 👩 **Jenni, the mom** | Gets short alerts in the family chat, plus the finished report. |

🎥 **[Watch the 2-minute demo](https://jenniferevangelista-de.github.io/night-guard-family/)** (plays on any phone)

![Vigia running live](docs/vigia-demo.gif)

| ⏱️ 41 min | 💸 R$ 0 | 🧾 3 of 3 | 🎯 22 of 27 | 🔕 0 of 27 | 🏠 0 |
|---|---|---|---|---|---|
| of the scammer's time in the demo | sent | pieces of evidence (Pix key, holder, bank) | held-out threats caught | false alarms on ordinary chats | messages to a cloud API |

Held-out numbers: [`eval/RESULTS.md`](eval/RESULTS.md).

> Everything in this repo, the demo, and the video is fictional: names, numbers, Pix keys.

## How it fits together

```
 Lucas's Android                Family PC                    Dona Cida's WhatsApp
 ┌──────────────────────┐      ┌─────────────────────┐       ┌─────────────────────┐
 │ OpenClaw Android app │      │ Vigia screen   │       │ OpenClaw WhatsApp   │
 │ (Roblox, Instagram,  │      │ guard (reads Roblox, │       │ channel             │
 │  TikTok, SMS)        │      │ Discord, Minecraft)  │       │                     │
 │ Vigia Ponte ◄──┼─ new │ bridge-pc/forward.py │       │                     │
 │ (Discord, Telegram,  │      │                     │       │                     │
 │  Signal)             │      │                     │       │                     │
 └─────────┬────────────┘      └──────────┬──────────┘       └──────────┬──────────┘
           │   POST /hooks/vigia-bridge      │                             │
           └──────────────┬───────────────┘                             │
                          ▼                                             ▼
                 ┌──────────────────────────────────────────────────────────┐
                 │ OpenClaw Gateway (at home)                               │
                 │  agent "main" + skill vigia  ──exec──►  vigia event   │
                 │  plugin vigia-gate: exec allowlist + "no event     │
                 │  ends unchecked" (before_tool_call, before_agent_finalize)│
                 │  model: Qwen3-4B on llama.cpp, local                     │
                 └───────┬──────────────────────────────┬───────────────────┘
                         ▼                              ▼
               alert to the parents             vovó mode: reply to the scammer,
               (family chat)                    then vigia report → bank + police text
```

**Why a bridge app?** OpenClaw's Android app forwards notifications, but it deliberately skips the chat apps
it can connect to on its own (WhatsApp, Telegram, Discord, Signal). On a kid's phone, though, the DM that matters
arrives on the **kid's** Discord or Telegram account, not the parent's bot. **Vigia Ponte** is a small Android
app (Kotlin, no dependencies) that reads only those apps' notifications and hands each new message to the
Gateway's inbound webhook. Together, the two apps cover every chat app on the phone.

### The pieces

| Folder | What it is |
|---|---|
| [`skills/vigia/`](skills/vigia/) | The OpenClaw skill: `SKILL.md` plus `vigia`, a small Python CLI the agent runs with `exec`. No dependencies beyond Python 3. |
| [`openclaw/plugin/`](openclaw/plugin/) | **Vigia Gate**, an OpenClaw plugin that enforces the guardrails with typed hooks (see below). |
| [`openclaw/workspace/`](openclaw/workspace/) | `AGENTS.md`, `SOUL.md` and `IDENTITY.md` for the Vigia agent, plus the red lines it never crosses. |
| [`bridge-android/`](bridge-android/) | **Vigia Ponte**, the Android notification bridge for Discord, Telegram and Signal. |
| [`bridge-pc/`](bridge-pc/) | The bridge for the family PC: the screen guard hands each new message to the same webhook. |
| [`demo/`](demo/) | Fictional scenarios, the script that plays them, and the three-phone dashboard used in the video. |
| [`tests/`](tests/) | Rules, evidence extraction, the vovó guardrails, and the full CLI flow the agent runs. |

## What the agent actually does

Every family message reaches the agent as an event (`device`, `app`, `contact`, `text`). The agent runs one command:

```bash
vigia event --device lucas-android --app Discord --contact "Alex_17" \
  --text "quantos anos vc tem? não conta pros seus pais" --source bridge-android
```

`vigia` answers with JSON: the severity, each tactic **with a verbatim quote** from the chat, what Vigia
already did (`done_by_vigia`), and the `next` step for the agent.

| What happens | Who does it |
|---|---|
| **Alert the guardians**, once per contact, the moment risk turns high: who, which app, which quotes, what to do. | `vigia event`, by itself |
| **Start vovó mode** when an elder who opted in gets a Pix scam. | `vigia event`, by itself |
| **Answer the scammer as the grandmother.** `vigia` hands the agent a checked draft; the agent may rewrite it in its own words and sends it with `vigia vovo-reply`. **The tool blocks** CPF numbers, 6-digit codes, passwords, receipts and "I already sent it". | the agent |
| **Close the case** once the Pix key, holder name and bank are in, or after 12 replies: write the report (tactics, Pix key, holder, bank, amount, minutes he wasted, plus ready-to-send text for the bank, the police report (BO) and WhatsApp's Report button) and tell the family. | `vigia event`, by itself |

### Guardrails that live in code, not in the prompt

The agent runs on a 4B model on a home CPU. Small models are good at writing a believable grandma, and bad at
remembering every rule. So every rule that matters is enforced somewhere a model can't skip:

| Guardrail | Where it lives |
|---|---|
| `exec` may run **only** `vigia …`, with no `;`, `&&`, pipes, redirects, `$( )` or backticks. A stranger's message can't talk the agent into running anything else. | `vigia-gate` plugin, `before_tool_call` |
| A family event **can't end unchecked.** If the model answers without running `vigia event`, OpenClaw sends it back for another pass with the exact command. If vovó mode is on and the run ends without a reply, the plugin sends the reply that `vigia` already drafted and checked, so the scammer is never left waiting. | `vigia-gate` plugin, `after_tool_call` + `before_agent_finalize` + `agent_end` |
| The family is alerted once when a contact turns high risk. Vovó mode starts and the report is written **by the tool itself**, so the model can never "forget" an alert or claim one it didn't send. | `vigia event` (`done_by_vigia`) |

- 🧱 **Rules are the floor.** Fixed patterns catch the classic lines ("troquei de número", "não conta pros seus pais", "me passa o código"). The model can only **add** a tactic, and only with a quote that really appears in the chat. Nothing is invented.
- 🚫 **Vovó mode cannot pay.** `vovo-reply` rejects any reply with a CPF, a 6-digit code, a password, or a claim that money was sent. It also stops after 12 replies or once the evidence is complete.
- 👶 **No talking to a child's contact, ever.** Vovó mode only exists for elders who opted in (`family.json`). `vovo-start` refuses for anyone else.
- 🔇 **No chat dumps.** Parents get the alert text: severity, up to four quotes, and next steps. The full chat stays on the device.
- 🏠 **Local by default.** The model is Qwen3-4B on llama.cpp at home. Family chats never go to a cloud API. If the model is down, the rules still run and the agent says "I could not check this", never "no risk".

## Run it

You need Node 24+, Python 3.10+, and a local OpenAI-compatible model (llama.cpp's `llama-server` works).

```bash
npm install -g openclaw@latest
llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --alias vigia-brain --jinja -c 16384 --port 8080 &
openclaw onboard        # pick llama.cpp → existing server → http://127.0.0.1:8080/v1

# the agent's workspace and the skill (a real folder: OpenClaw ignores symlinked skills)
cp openclaw/workspace/*.md ~/.openclaw/workspace/
cp -r skills/vigia ~/.openclaw/workspace/skills/
```

Then add the webhook to `~/.openclaw/openclaw.json`, so the bridges can hand messages to the agent:

```json5
hooks: {
  enabled: true,
  token: "<long random token>",
  mappings: [{
    id: "vigia-bridge", match: { path: "vigia-bridge" }, action: "agent", agentId: "main",
    name: "Vigia · {{app}} · {{contact}}",
    messageTemplate: "Vigia event. device: {{device}}, app: {{app}}, contact: {{contact}}, source: {{source}}. text: {{text}}"
  }]
},
tools: { profile: "minimal", alsoAllow: ["exec"], toolSearch: false }
```

The small `minimal` + `exec` tool profile keeps the system prompt near 4k tokens, so a 4B model on a CPU stays usable.

**Sending for real.** Pair the family's WhatsApp (or Telegram, Signal, SMS) in OpenClaw and start the Gateway with
`VIGIA_DELIVER=openclaw`. Then `vigia` hands every vovó reply to the scammer, and every alert to the guardians in
`family.json`, to `openclaw message send`. A send that fails is reported back to the agent, never hidden. Without
it, messages stay in the local outbox, which is how the demo and the tests run.

**Bridges**

- Android: open `bridge-android/` in Android Studio (or run `./gradlew assembleRelease`), install it, allow notification access, and type in the Gateway address and the hook token.
- PC: `python bridge-pc/forward.py --gateway http://<home-server>:18789 --token-file token.txt --app Roblox --contact Alex_17 --text "…"`

**Demo**

```bash
python3 demo/dashboard.py &                                       # http://127.0.0.1:8765
VIGIA_HOOK_TOKEN_FILE=token.txt python3 demo/run_demo.py kids        # Lucas: Discord, Roblox, PC
VIGIA_HOOK_TOKEN_FILE=token.txt python3 demo/run_demo.py scam        # Dona Cida: the scammer vs. the vovó
```

Install the gate plugin:

```bash
openclaw plugins install --link ./openclaw/plugin --accept-capabilities
openclaw plugins enable vigia-gate
```

**Tests**

```bash
python3 -m unittest discover -s tests              # skill: rules, evidence, guardrails, delivery, full flow
python3 eval/heldout.py                            # 54 held-out chats, rules only
node --test openclaw/plugin/test/gate.test.ts      # plugin: the exec allowlist
cd bridge-android && ./gradlew testReleaseUnitTest # bridge: notification parsing
```

CI runs all of these on every push, then boots an Android emulator, installs Vigia Ponte, posts real chat notifications and checks that each one reaches the webhook and gets a verdict ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)).

## Built on earlier work

Vigia didn't start here, and these parts are reused:

- **Night Guard v2** (my earlier project): the 50 grooming tactics (`kids_signals.py`, `signals_more.py`), copied unchanged, and the PC screen guard that the PC bridge plugs into.
- **Night Guard Wallet** (my Solana project): the idea of fixed rules as the floor, with the model only adding.

New for this challenge: the OpenClaw skill, agent and gate plugin, the Ponte Android bridge, the PC bridge, the elder-scam detector, evidence extraction, vovó mode and its guardrails, the bank and police report, and the family dashboard.

## License

MIT
