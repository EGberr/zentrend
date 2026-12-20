import { useCallback, useEffect, useRef, useState } from "react";
import type { Item, Verification } from "./types";

export interface Answer {
  text: string;
  step: "plan" | "gather" | "write" | null;
  plan: { intent: string; steps: { tool: string; detail: string; count: number }[]; missing: string[] } | null;
  evidence: Item[];
  verification: Verification | null;
  done: { mode: string; model: string; fallback: string | null; ms: { evidence: number; first_text: number; total: number } } | null;
  failed: boolean;
}
export const EMPTY: Answer = { text: "", step: null, plan: null, evidence: [], verification: null, done: null, failed: false };

export function useAnswer() {
  const [a, setA] = useState<Answer>(EMPTY);
  const ctl = useRef<AbortController | null>(null);
  useEffect(() => () => ctl.current?.abort(), []);
  const stop = useCallback(() => {
    ctl.current?.abort();
    ctl.current = null;
    setA((s) => ({ ...s, step: null }));
  }, []);
  const run = useCallback(async (path: string, body?: unknown): Promise<Answer> => {
    ctl.current?.abort();
    const c = new AbortController();
    ctl.current = c;
    let cur: Answer = { ...EMPTY, step: "plan" };
    setA(cur);
    const patch = (p: Partial<Answer>) => {
      cur = { ...cur, ...p };
      if (ctl.current === c) setA(cur);
    };
    try {
      const r = await fetch(path, { method: "POST", signal: c.signal, headers: { "content-type": "application/json" }, body: body ? JSON.stringify(body) : undefined });
      if (!r.ok || !r.body) throw new Error(String(r.status));
      const rd = r.body.pipeThrough(new TextDecoderStream()).getReader();
      let buf = "";
      for (;;) {
        const { value, done } = await rd.read();
        if (done) break;
        buf += value.replaceAll("\r", "");
        let i: number;
        while ((i = buf.indexOf("\n\n")) >= 0) {
          const data = buf.slice(0, i).split("\n").filter((l) => l.startsWith("data:")).map((l) => l.slice(5).trim()).join("");
          buf = buf.slice(i + 2);
          if (!data) continue;
          const e = JSON.parse(data);
          if (e.type === "text") patch({ text: cur.text + e.delta });
          else if (e.type === "reset") patch({ text: "" });
          else if (e.type === "status") patch({ step: e.step });
          else if (e.type === "plan") patch({ plan: e });
          else if (e.type === "evidence") patch({ evidence: e.items });
          else if (e.type === "verification") patch({ verification: e });
          else if (e.type === "done") patch({ done: e, step: null });
          else if (e.type === "error") patch({ failed: true, step: null });
        }
      }
      patch({ step: null });
    } catch {
      if (!c.signal.aborted) patch({ failed: true, step: null });
    }
    return cur;
  }, []);
  return { a, run, stop };
}
