/** The exec allowlist, kept free of OpenClaw imports so it can be tested on its own. */
const VIGIA = /^\s*(?:\/usr\/local\/bin\/)?vigia\s+(event|vovo-reply|vovo-start|alert|report|cases)\b/;
// command substitution works even inside double quotes; the rest only matters outside quotes
const ALWAYS_BAD = /`|\$\(/;
const BAD_OUTSIDE_QUOTES = /[;&|<>\n]/;

function outsideQuotes(cmd: string): string {
  let out = "", q: string | null = null;
  for (let i = 0; i < cmd.length; i++) {
    const c = cmd[i];
    if (q) {
      if (c === "\\" && q === '"') { i++; continue; }
      if (c === q) q = null;
    } else if (c === '"' || c === "'") q = c;
    else out += c;
  }
  return q ? out + "\n" : out; // an unclosed quote is treated as unsafe
}

export function checkCommand(cmd: unknown): string | null {
  if (typeof cmd !== "string" || !VIGIA.test(cmd)) return "Vigia só pode rodar o comando vigia (vigia event, vigia vovo-reply...).";
  if (ALWAYS_BAD.test(cmd)) return "Tire crases e $( do texto e rode o comando vigia de novo.";
  if (BAD_OUTSIDE_QUOTES.test(outsideQuotes(cmd))) return "Um comando vigia por vez, sem ; | & > <. Ponha o texto entre aspas.";
  return null;
}

