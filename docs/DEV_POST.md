---
title: My grandma's new bodyguard is an OpenClaw agent that answers the scammer for her
published: false
tags: devchallenge, openclawchallenge, ai, security
cover_image: https://raw.githubusercontent.com/jenniferevangelista-de/night-guard-family/main/docs/cover.png
---

*This is a submission for the [OpenClaw Challenge: Round 2](https://dev.to/challenges/openclaw-2026-12-16).*

## What it does

Two messages arrive in the same family on the same night:

- 👦 **Lucas, 11**, gets a Discord DM: *"quantos anos vc tem? não conta pros seus pais"* ("how old are you? don't tell your parents").
- 👵 **Dona Cida, 78**, gets a WhatsApp: *"Oi mãe, troquei de número… me faz um Pix de R$ 1.890?"* ("Hi mom, I changed my number… can you send me a Pix of R$ 1,890?").

It's the same crime with different victims. A stranger builds trust, asks for secrecy or hurry, then asks for something. In Brazil, the "fake son" Pix scam is so common that banks warn about it on every login screen.

**Night Guard turns one OpenClaw agent, running at home, into the family's night watchman:**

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
 + Night Guard Ponte (new)       bridge-pc/forward.py
          └──── POST /hooks/ng-bridge ────┘                          │
                         ▼                                           ▼
          OpenClaw Gateway at home: agent + skill "night-guard" + plugin "night-guard-gate"
          model: Qwen3-4B on llama.cpp, on a CPU, no cloud
                 ▼                                          ▼
       alert to the parents                 vovó mode: replies to the scammer → report
```

**Where OpenClaw does the work:**

1. **Channels and inbound webhooks.** OpenClaw's own Android app forwards notifications, but it deliberately skips the chat apps OpenClaw can connect to as a bot (WhatsApp, Telegram, Discord, Signal). On a kid's phone, though, the DM that matters arrives on the **kid's** Discord account, not a bot's. So I built **Night Guard Ponte** ("bridge"), a small Kotlin app that reads only those apps' notifications and posts each new message to the Gateway's `/hooks/ng-bridge` mapping. The family PC does the same through a 60-line Python bridge. Every source ends up as the same agent event.
2. **A skill with a real tool.** `skills/night-guard` gives the agent one command, `ng`, run through `exec`. `ng event` stores the case per contact, runs the rules, asks the local model for extra tactics, extracts evidence (Pix key, holder, bank, amount) and returns JSON: severity, each tactic **with a verbatim quote**, what Night Guard already did, and the `next` step.
3. **State across turns.** Each contact is a case file. The scammer's fifth message is judged with the first four in view, and vovó mode knows which evidence is still missing, so every reply asks for the next missing piece.
4. **A plugin that enforces the guardrails with typed hooks.** A 4B model on a CPU writes a believable grandma, but it doesn't reliably follow ten rules. So **Night Guard Gate** puts every rule that matters in code:

| Hook | What it guarantees |
|---|---|
| `before_tool_call` | `exec` may run **only** `ng …`: no `;`, pipes, redirects, `$( )` or backticks. A stranger's message can't talk the agent into running anything else. |
| `after_tool_call` | Reads `ng`'s JSON to track the run: was the event checked, is vovó mode on, was the reply sent. |
| `before_agent_finalize` | A family event **can't end unchecked.** If the model answers without running `ng event`, OpenClaw sends it back for another pass with the exact command. |
| `agent_end` | If vovó mode is on and the run ended without a reply, the plugin sends the reply `ng` already drafted and checked, so the scammer is never left waiting. |

Replies and alerts leave through OpenClaw itself: with `NG_DELIVER=openclaw`, `ng` hands each vovó reply to the scammer, and each alert to the guardians, to `openclaw message send` on the paired channel. A send that fails comes back to the agent as a failure.

Inside the tool, the family alert, the start of vovó mode, the report and the closing alert happen **in code**. The model can't forget an alert or claim one it never sent. `ng vovo-reply` rejects any reply containing a CPF number, a 6-digit code, a password, a receipt or "I already sent it". Vovó mode cannot pay, and it only exists for elders who opted in. It never talks to a child's contacts.

**Try it:** the repo has the skill, the plugin, both bridges, a fictional demo and a three-phone dashboard. With Node 24, Python 3 and any OpenAI-compatible local model, it's about ten commands (see **Setup**).

## Demo

🎥 **Video (2 min, narrated, mock data):** https://github.com/jenniferevangelista-de/night-guard-family/blob/main/docs/night-guard-family-demo.mp4

![The family dashboard at the end of the demo: Lucas's alerts, Dona Cida's chat with the vovó replies, and Mom's alerts with the report](https://raw.githubusercontent.com/jenniferevangelista-de/night-guard-family/main/docs/dashboard.png)

What you'll see, all running live on one machine with a 4B model on the CPU:

1. 👦 **Lucas.** A Discord DM from "Alex_17" asks his age and tells him to keep it secret. Night Guard flags it **high** and Mom gets the alert with the quotes. A friend's "bora jogar?" ("wanna play?") stays quiet.
2. 📱 **Night Guard Ponte on Android.** CI boots an emulator, posts real chat notifications, and checks that each one reaches the Gateway and gets a verdict.
3. 👵 **Dona Cida.** "Oi mãe, troquei de número…" Night Guard alerts the family, then vovó mode takes over. The grandmother can't find her glasses, asks "which of my grandsons is Marcos Vinicius?", then "which bank, dear? I want to see if it's the same as mine", and walks away with the Pix key, the holder's name and the bank. The scammer spent about 40 minutes on her.
4. 📄 **The report:** tactics with exact quotes, Pix key, holder, bank, amount, minutes wasted, plus ready-to-send texts for the bank, the police report and WhatsApp's Report button.
5. 🦞 **The agent, step by step.** The dashboard's bottom panel reads the Gateway's own transcript store, so every `ng` command the agent ran shows up live.

Everything in the video is fictional: names, numbers and the Pix key. So that no real number is ever messaged, the demo runs with delivery off: the scammer's lines come from a script, and the replies and alerts land in the local outbox that the dashboard reads. The send path through `openclaw message send` is covered by tests.

## Track

**A Clawmas Miracle.** Before autonomous agents, nobody could put a patient, believable stand-in between a grandmother and a scammer, one that keeps him talking, collects evidence and files the paperwork, all on a box at home. What makes it possible is OpenClaw's mix of channels, webhooks, skills, per-contact state and plugin hooks. And it needs no cloud, no subscription, and nothing from the family except installing two apps.

## Setup

**Repo:** https://github.com/jenniferevangelista-de/night-guard-family

```bash
npm install -g openclaw@latest
llama-server -m Qwen3-4B-Instruct-2507-Q4_K_M.gguf --alias ng-brain --jinja -c 16384 --port 8080 &
openclaw onboard                                    # llama.cpp → http://127.0.0.1:8080/v1
cp openclaw/workspace/*.md ~/.openclaw/workspace/
cp -r skills/night-guard ~/.openclaw/workspace/skills/
openclaw plugins install --link ./openclaw/plugin --accept-capabilities
openclaw plugins enable night-guard-gate
```

Then add the `ng-bridge` hook mapping from the README to `~/.openclaw/openclaw.json`, install the Ponte APK (`bridge-android/`, `./gradlew assembleRelease`) and type in the Gateway address and token. To see it without any phones: `python3 demo/dashboard.py` and `python3 demo/run_demo.py scam`.

**Tests:** 22 Python tests for the skill (rules, evidence, vovó guardrails, delivery, the full CLI flow), Node tests for the plugin's allowlist, and an Android emulator test in CI for the bridge.

**Disclosures**

- **Model:** Qwen3-4B-Instruct-2507 (open weights, Q4_K_M) on llama.cpp, local. No paid service or API is needed.
- **Earlier work of mine that's reused:** the 50 grooming tactics and the PC screen guard come from my earlier **Night Guard v2**. The "fixed rules are the floor, the model can only add" idea comes from my Solana project **Night Guard Wallet**.
- **New for this challenge:** the OpenClaw skill, workspace and gate plugin, Night Guard Ponte for Android, the PC bridge, the elder-scam detector, evidence extraction, vovó mode and its guardrails, the bank and police report, and the dashboard.
- **Third-party code:** OpenClaw, llama.cpp and the Android SDK. The skill itself uses only Python's standard library.
