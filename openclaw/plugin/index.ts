/**
 * Night Guard Gate: the agent's guardrails, enforced by OpenClaw instead of hoped for in a prompt.
 *
 * 1. before_tool_call: `exec` may run only the Night Guard tool (`ng event`, `ng vovo-reply`, ...),
 *    with no shell tricks. A message from a stranger can't talk the agent into running anything else.
 * 2. after_tool_call: remembers, per run, whether the event was checked and whether vovó mode is on.
 * 3. before_agent_finalize: a family event can't end unchecked. If the model answers without running
 *    `ng event`, OpenClaw sends it back for one more pass with the exact command to run.
 * 4. agent_end: in vovó mode the scammer is never left without an answer. If the model ran `ng event`
 *    but not `ng vovo-reply`, the gate sends the tool's own draft (which passed the same safety checks).
 * A small local model may forget; the gate doesn't.
 */
import { definePluginEntry } from "openclaw/plugin-sdk/plugin-entry";
import { execFile } from "node:child_process";
import { checkCommand } from "./gate.ts";

const EVENT = /Night Guard event\. device: (.+?), app: (.+?), contact: (.+?), source: (.+?)\. text: ([\s\S]*)$/;
type Run = { checked: boolean; vovo: boolean; replied: boolean; caseId?: string; draft?: string };
const runs = new Map<string, Run>();

function run(id: string | undefined): Run {
  const key = id ?? "unknown";
  let r = runs.get(key);
  if (!r) {
    r = { checked: false, vovo: false, replied: false };
    runs.set(key, r);
    if (runs.size > 500) runs.delete(runs.keys().next().value as string);
  }
  return r;
}

/** The JSON that `ng` printed, out of an exec tool result (whatever shape the runtime wraps it in). */
function ngJson(v: unknown): Record<string, any> | null {
  const parts: string[] = [];
  const walk = (x: unknown) => {
    if (typeof x === "string") parts.push(x);
    else if (Array.isArray(x)) x.forEach(walk);
    else if (x && typeof x === "object") Object.values(x).forEach(walk);
  };
  walk(v);
  for (const p of parts) {
    const i = p.indexOf("{");
    if (i < 0) continue;
    try { return JSON.parse(p.slice(i)); } catch { /* not this part */ }
  }
  return null;
}

function text(v: unknown): string {
  if (typeof v === "string") return v;
  try { return JSON.stringify(v) ?? ""; } catch { return ""; }
}

function eventFrom(messages: unknown[] | undefined) {
  for (const m of [...(messages ?? [])].reverse()) {
    const msg = m as { role?: string; content?: unknown };
    if (msg?.role !== "user") continue;
    const body = typeof msg.content === "string" ? msg.content
      : Array.isArray(msg.content) ? msg.content.map((p: any) => p?.text ?? "").join("\n") : "";
    const hit = body.match(EVENT);
    // OpenClaw wraps webhook text in untrusted-content markers and adds run notes after them: keep only the message
    if (hit) return { device: hit[1], app: hit[2], contact: hit[3], source: hit[4], text: hit[5].split(/\n?<<<END_EXTERNAL_UNTRUSTED_CONTENT/)[0].trim() };
  }
  return null;
}

const q = (s: string) => JSON.stringify(s); // double-quoted, with " and \ escaped

export default definePluginEntry({
  id: "night-guard-gate",
  name: "Night Guard Gate",
  description: "exec runs only the Night Guard tool, and every family event is checked before the agent may finish.",
  register(api) {
    api.on("before_tool_call", (event) => {
      if (event.toolName !== "exec") return;
      const why = checkCommand((event.params as { command?: unknown })?.command);
      if (why) return { block: true, blockReason: why };
    });

    api.on("after_tool_call", (event, ctx) => {
      if (event.toolName !== "exec" || event.error) return;
      const cmd = String((event.params as { command?: unknown })?.command ?? "");
      const out = text(event.result);
      const r = run(event.runId ?? ctx?.runId);
      const j = ngJson(event.result);
      if (/\bng\s+event\b/.test(cmd) && j?.ok) {
        r.checked = true;
        r.vovo = j.mode === "vovo";
        r.caseId = j.case ?? r.caseId;
        r.draft = j.draft_reply ?? r.draft;
      }
      if (/\bng\s+vovo-reply\b/.test(cmd) && (j?.sent_to_contact || /sent_to_contact/.test(out))) r.replied = true;
    });

    api.on("before_agent_finalize", (event, ctx) => {
      const ev = eventFrom(event.messages);
      if (!ev) return; // not a family event: nothing to enforce
      const r = run(event.runId ?? ctx?.runId);
      if (!r.checked) {
        return {
          action: "revise",
          reason: "Night Guard: este evento ainda não foi checado.",
          retry: {
            instruction: `Rode agora, com exec, exatamente: ng event --device ${ev.device} --app ${q(ev.app)} ` +
              `--contact ${q(ev.contact)} --text ${q(ev.text)} --source ${ev.source}`,
            idempotencyKey: "night-guard-event",
            maxAttempts: 2,
          },
        };
      }
    });

    api.on("agent_end", (event: any, ctx: any) => {
      const id = event?.runId ?? ctx?.runId;
      const r = runs.get(id ?? "unknown");
      runs.delete(id ?? "unknown");
      if (!r?.vovo || r.replied || !r.caseId || !r.draft) return;
      r.replied = true;
      // argv, not a shell string: the draft can't become a command
      execFile("ng", ["vovo-reply", "--case", r.caseId, "--text", r.draft], { timeout: 30_000 }, (err) => {
        api.logger?.info?.(`night-guard-gate: vovó reply sent from the tool's draft (case ${r.caseId})${err ? " failed: " + err.message : ""}`);
      });
    });
  },
});
