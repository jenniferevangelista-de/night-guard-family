---
title: My grandma's new bodyguard is an OpenClaw agent that answers the scammer for her
published: false
tags: devchallenge, openclawchallenge, ai, security
cover_image: https://raw.githubusercontent.com/jenniferevangelista-de/vigia/main/docs/vigia-cover.png
---

*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

![Vigia running live: Lucas's alerts, Dona Cida's chat where the agent answers the scammer, and Mom's alerts with the report](https://raw.githubusercontent.com/jenniferevangelista-de/vigia/main/docs/vigia-demo.gif)

| ⏱️ **54 min** | 💸 **R$ 0** | 🧾 **3 of 3** | 🎯 **22 of 27** | 🔕 **0 of 27** | 🏠 **0** |
|---|---|---|---|---|---|
| of a scammer's evening, spent on a grandma who doesn't exist | sent: vovó mode can't pay, by design | pieces of evidence he gave up: Pix key, holder, bank | held-out threats caught, in chats written after the rules were frozen | false alarms on ordinary family chats | messages sent to a cloud API: a 4B model on a CPU at home |

## What it does

Two messages arrive in the same family on the same night:

- 👦 **Lucas, 11**, gets a Discord DM: *"quantos anos vc tem? não conta pros seus pais"* ("how old are you? don't tell your parents").
- 👵 **Dona Cida, 78**, gets a WhatsApp: *"Oi mãe, troquei de número… me faz um Pix de R$ 1.890?"* ("Hi mom, I changed my number… can you send me a Pix of R$ 1,890?").

It's the same crime with different victims. A stranger builds trust, asks for secrecy or hurry, then asks for something. In Brazil it happens about **2 million times a year, one fraud every 16 seconds** ([Brazilian Public Security Forum yearbook](https://www.correiobraziliense.com.br/brasil/2024/07/6901255-uma-pessoa-cai-em-golpe-a-cada-16-segundos-aponta-anuario-da-seguranca.html)), and "Hi mom, new number" is one of the classics.

<img src="https://raw.githubusercontent.com/jenniferevangelista-de/vigia/main/docs/vigia.png" alt="Vigia, the night-watch owl, holding a lantern" width="140" align="right">

Meet **Vigia** ("night watchman" in Portuguese), the owl who never sleeps.

On the family dashboard, Vigia narrates what the agent is doing, in plain words. It looks at the phone where something is happening, frowns at a scam, says *"Peguei a chave Pix! 🔑"* ("Got the Pix key!") the moment the scammer gives it up, and closes its eyes, happy, when the case is closed.

Vigia is one OpenClaw agent, running at home, that watches both ends of the family:

| Who | What happens |
|---|---|
| 👦 Lucas (Android + family PC) | Every new message on Discord, Telegram, Roblox, Instagram… is checked against 50 grooming tactics. If the risk is high, the parents get a short alert: **who, which app, the exact words, and what to do**. Never the whole chat. |
| 👵 Dona Cida (WhatsApp) | The agent spots the Pix scam, alerts the family and, because she turned on **vovó mode**, **answers the scammer in her place**. It plays a slow, sweet grandmother who can't find her glasses, and keeps him busy until he hands over the **Pix key, the account holder and the bank**. Then it writes a **report ready for the bank and the police**. No money ever moves. |
| 👩 Mom | Gets two messages: "risk is high, call grandma", and later "case closed, here's the report". |

The scammer wastes his evening on a grandma who doesn't exist, and the family ends up with exactly what the bank needs to flag his account.

## How it works

```
 Lucas's Android                 Family PC                 Dona Cida's WhatsApp
 OpenClaw Android app            screen guard              OpenClaw WhatsApp channel
 + Vigia Ponte (new)       bridge-pc/forward.py
          └──── POST /hooks/vigia-bridge ────┘                          │
                         ▼                                           ▼
          OpenClaw Gateway at home: agent + skill "vigia" + plugin "vigia-gate"
          model: Qwen3-4B on llama.cpp, on a CPU, no cloud
                 ▼                                          ▼
       alert to the parents                 vovó mode: replies to the scammer → report
```

**Where OpenClaw does the work:**

1. **Channels and inbound webhooks.** OpenClaw's own Android app forwards notifications, but it deliberately skips the chat apps OpenClaw can connect to as a bot (WhatsApp, Telegram, Discord, Signal). On a kid's phone, though, the DM that matters arrives on the **kid's** Discord account, not a bot's. So I built **Vigia Ponte** ("bridge"), a small Kotlin app that reads only those apps' notifications and posts each new message to the Gateway's `/hooks/vigia-bridge` mapping. The family PC does the same through a 60-line Python bridge. Every source ends up as the same agent event.
2. **A skill with a real tool.** `skills/vigia` gives the agent one command, `vigia`, run through `exec`. `vigia event` stores the case per contact, runs the rules, asks the local model for extra tactics, extracts evidence (Pix key, holder, bank, amount) and returns JSON: severity, each tactic **with a verbatim quote**, what Vigia already did, and the `next` step.
3. **State across turns.** Each contact is a case file. The scammer's fifth message is judged with the first four in view, and vovó mode knows which evidence is still missing, so every reply asks for the next missing piece.
4. **A plugin that enforces the guardrails with typed hooks.** A 4B model on a CPU writes a believable grandma, but it doesn't reliably follow ten rules. So **Vigia Gate** puts every rule that matters in code:

| Hook | What it guarantees |
|---|---|
| `before_tool_call` | `exec` may run **only** `vigia …`: no `;`, pipes, redirects, `$( )` or backticks. A stranger's message can't talk the agent into running anything else. |
| `after_tool_call` | Reads `vigia`'s JSON to track the run: was the event checked, is vovó mode on, was the reply sent. |
| `before_agent_finalize` | A family event **can't end unchecked.** If the model answers without running `vigia event`, OpenClaw sends it back for another pass with the exact command. |
| `agent_end` | If vovó mode is on and the run ended without a reply, the plugin sends the reply `vigia` already drafted and checked, so the scammer is never left waiting. |

Replies and alerts leave through OpenClaw itself: with `VIGIA_DELIVER=openclaw`, `vigia` hands each vovó reply to the scammer, and each alert to the guardians, to `openclaw message send` on the paired channel. A send that fails comes back to the agent as a failure.

Inside the tool, the family alert, the start of vovó mode, the report and the closing alert happen **in code**. The model can't forget an alert or claim one it never sent. `vigia vovo-reply` rejects any reply containing a CPF number, a 6-digit code, a password, a receipt or "I already sent it". Vovó mode cannot pay, and it only exists for elders who opted in. It never talks to a child's contacts.

### Tested on chats it never saw

Last month, AI judges at another hackathon told me my detectors "were tuned on the same inputs used for evaluation". Fair. So this time I froze the rules first, then wrote **54 new chats** (27 threats, 27 ordinary family messages) and ran them once:

| | Elder scams | Grooming | False alarms |
|---|---|---|---|
| Rules only (what CI checks on every push) | 13 / 15 | 4 / 12 | **0 / 27** |
| Rules + Qwen3-4B, local | **14 / 15** | **8 / 12** | **0 / 27** |

What it still misses: single-line kid chats with one soft signal, like *"onde vc mora? qual sua escola?"* ("where do you live? what's your school?"). Those are logged as medium, and the case stays open, so the next red flag from the same contact is judged together with it. [Full results](https://github.com/jenniferevangelista-de/vigia/blob/main/eval/RESULTS.md).

### What my last judges taught me, applied here

| Their feedback (Agentware 2026) | What Vigia does now |
|---|---|
| "All the tools are simulated: connect one to a real system." | Replies and alerts go out through `openclaw message send` on the paired channel, and a failed send is reported, never hidden. |
| "Tuned on the same inputs used for evaluation." | A held-out set, written after the rules were frozen, runs in CI. |
| "Add idempotency keys for retries." | Both bridges send an `Idempotency-Key`, a repeated notification is stored once, and a retried vovó reply is never sent twice. |
| "Tell verified findings apart from checks that were skipped." | If the home model is down, the alert says so: *"only the fixed rules checked this chat."* It never says "no risk". |
| "Make the numbers match across documents." | One source for every number: the test run and [`eval/RESULTS.md`](https://github.com/jenniferevangelista-de/vigia/blob/main/eval/RESULTS.md). |

**Try it:** the repo has the skill, the plugin, both bridges, a fictional demo and a three-phone dashboard. With Node 24, Python 3 and any OpenAI-compatible local model, it's about ten commands (see **Setup**).

## Demo

🎥 **Video (3 min, narrated, mock data), plays on any phone:** https://jenniferevangelista-de.github.io/vigia/

![The family dashboard at the end of the demo: Lucas's alerts, Dona Cida's chat with the vovó replies, and Mom's alerts with the report](https://raw.githubusercontent.com/jenniferevangelista-de/vigia/main/docs/dashboard.png)

What you'll see, all running live on one machine with a 4B model on the CPU:

1. 👦 **Lucas.** A Discord DM from "Alex_17" asks his age and tells him to keep it secret. Vigia flags it **high** and Mom gets the alert with the quotes. A friend's "bora jogar?" ("wanna play?") stays quiet.
2. 📱 **Vigia Ponte on Android.** CI boots an emulator, posts real chat notifications, and checks that each one reaches the Gateway and gets a verdict.
3. 👵 **Dona Cida.** "Oi mãe, troquei de número…" Vigia alerts the family, then vovó mode takes over. The grandmother can't find her glasses, asks "which of my grandsons is Marcos Vinicius?", then "which bank, dear? I want to see if it's the same as mine", and walks away with the Pix key, the holder's name and the bank. The scammer spent about 40 minutes on her.
4. 📄 **The report:** tactics with exact quotes, Pix key, holder, bank, amount, minutes wasted, plus ready-to-send texts for the bank, the police report and WhatsApp's Report button.
5. 🦞 **The agent, step by step.** The dashboard's bottom panel reads the Gateway's own transcript store, so every `vigia` command the agent ran shows up live.

Everything in the video is fictional: names, numbers and the Pix key. So that no real number is ever messaged, the demo runs with delivery off: the scammer's lines come from a script, and the replies and alerts land in the local outbox that the dashboard reads. The send path through `openclaw message send` is covered by tests.

## Track

**A Clawmas Miracle.** Before autonomous agents, nobody could put a patient, believable stand-in between a grandmother and a scammer, one that keeps him talking, collects evidence and files the paperwork, all on a box at home. What makes it possible is OpenClaw's mix of channels, webhooks, skills, per-contact state and plugin hooks. And it needs no cloud, no subscription, and nothing from the family except installing two apps.

## Setup

**Repo:** https://github.com/jenniferevangelista-de/vigia

```bash
npm install -g openclaw@latest
llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --alias vigia-brain --jinja -c 16384 --port 8080 &
openclaw onboard                                    # llama.cpp → http://127.0.0.1:8080/v1
cp openclaw/workspace/*.md ~/.openclaw/workspace/
cp -r skills/vigia ~/.openclaw/workspace/skills/
openclaw plugins install --link ./openclaw/plugin --accept-capabilities
openclaw plugins enable vigia-gate
```

Then add the `vigia-bridge` hook mapping from the README to `~/.openclaw/openclaw.json`, install the Ponte APK (`bridge-android/`, `./gradlew assembleRelease`) and type in the Gateway address and token. To see it without any phones: `python3 demo/dashboard.py` and `python3 demo/run_demo.py scam`.

**Tests:** 24 Python tests for the skill (rules, evidence, vovó guardrails, delivery and retries, the full CLI flow), the held-out chats, Node tests for the plugin's allowlist, and an Android emulator test in CI for the bridge.

**Disclosures**

- **Model:** Qwen3-4B-Instruct-2507 (open weights, Q4_K_M) on llama.cpp, local. No paid service or API is needed.
- **Earlier work of mine that's reused:** the 50 grooming tactics and the PC screen guard come from my earlier **Night Guard v2**. The "fixed rules are the floor, the model can only add" idea comes from my Solana project **Night Guard Wallet**.
- **New for this challenge:** the OpenClaw skill, workspace and gate plugin, Vigia Ponte for Android, the PC bridge, the elder-scam detector, evidence extraction, vovó mode and its guardrails, the bank and police report, and the dashboard.
- **Third-party code:** OpenClaw, llama.cpp and the Android SDK. The skill itself uses only Python's standard library.
