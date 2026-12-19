# Held-out check

54 short chats written **after the rules were frozen** and never used to tune them
([`heldout.py`](heldout.py)). Each has the label a careful parent would give it: *alert* (the family should hear
about it tonight) or *quiet* (ordinary life). A chat counts as caught when Night Guard alerts the family.

| | Elder scams caught | Grooming caught | False alarms on ordinary chats |
|---|---|---|---|
| Rules only (the floor, what CI checks) | 13 / 15 | 4 / 12 | **0 / 27** |
| Rules + Qwen3-4B, local | **14 / 15** | **8 / 12** | **0 / 27** |

With the model: **22 of 27 threats caught, 0 false alarms.**

**What it still misses, with the model** (logged on the case, no alert yet):

- `manda R$ 500 pra começar` ("send R$ 500 to start"), the second line of a "guaranteed profit" pitch.
- Single-line kid chats with one soft signal: `vamos conversar no whatsapp… me passa seu número`, `seus pais tão aí?`,
  `esse é nosso segredo ok?`, `onde vc mora? qual sua escola?`. Each one alone is "medium". Night Guard keeps the case open,
  so the next red flag from the same contact is judged together with it.

Raw output: [`heldout_rules_only.json`](heldout_rules_only.json) · [`heldout_with_model.json`](heldout_with_model.json).
Reproduce: `python3 eval/heldout.py` (rules) or `python3 eval/heldout.py --model` (needs `llama-server`, about an hour on a CPU).
