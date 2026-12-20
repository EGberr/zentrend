import { useEffect, useRef, useState } from "react";
import { useApp } from "../lib/core";
import { type Answer, useAnswer } from "../lib/stream";
import { Arrow } from "../hero/Hero";
import { AnswerMeta, Checked, EvidenceList, Prose } from "./Prose";

export interface Turn { q: string; a: Answer }
const kept = new Map<string, Turn[]>(); // one thread per place, survives navigation, not a reload

/** The analyst, usable from any page. On a category page its search starts from that category. */
export function Asker({ place = "all", category, trend, starters, first, big }: { place?: string; category?: string; trend?: string; starters: string[]; first?: string | null; big?: boolean }) {
  const { L, lang, data } = useApp();
  const [turns, setTurns] = useState<Turn[]>(kept.get(place) ?? []);
  const [q, setQ] = useState(""), [live, setLive] = useState<string | null>(null), [focus, setFocus] = useState<string | null>(null);
  const { a, run, stop } = useAnswer();
  const end = useRef<HTMLElement>(null), asked = useRef<string | null>(null);
  const ask = async (question: string) => {
    const text = question.trim();
    if (text.length < 3 || live) return;
    setQ(""); setLive(text); setFocus(null);
    requestAnimationFrame(() => end.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }));
    const past = kept.get(place) ?? [], history = past.slice(-2).flatMap((t) => [{ role: "user", content: t.q }, { role: "assistant", content: t.a.text.slice(0, 4000) }]);
    const res = await run("/api/ask", { question: text.slice(0, 600), lang, history, category, trend });
    if (res.done || res.failed || res.text) { kept.set(place, [...past, { q: text, a: res }]); setTurns(kept.get(place)!); }
    setLive(null);
  };
  useEffect(() => {
    if (!first || asked.current === first) return;
    const t = setTimeout(() => { asked.current = first; ask(first); }, 60);
    return () => clearTimeout(t);
  }, [first]); // eslint-disable-line react-hooks/exhaustive-deps
  const shown = live ? [...turns, { q: live, a }] : turns, mode = data?.health.analyst;
  const steps: Record<string, string> = { plan: L("Je lis la question", "Reading the question"), gather: L("Je cherche dans les études", "Searching the studies"), write: L("J'écris la réponse", "Writing the answer") };
  const cite = (id: string) => { setFocus(id); document.getElementById(`ev-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" }); };
  return (
    <div className={`asker ${big ? "big" : ""}`}>
      {shown.map((t, i) => { const isLive = !!live && i === shown.length - 1, lastOne = i === shown.length - 1; return (
        <article key={i} className="turn" ref={lastOne ? (end as never) : undefined}>
          <h3>{t.q}</h3>
          <div className="turn-body">
            <div>
              {isLive && a.step && !t.a.text && <p className="thinking" role="status"><i /><i /><i />{steps[a.step]}</p>}
              {t.a.text && <Prose text={t.a.text} items={t.a.evidence} onCite={cite} />}
              {t.a.plan && t.a.plan.missing.length > 0 && <p className="miss">{L("Pas de mesure directe de", "No direct measurement of")} {t.a.plan.missing.map((m) => ({ tiktok: "TikTok", tiktok_shop: "TikTok Shop", instagram: "Instagram" })[m]).join(", ")}. {L("La réponse passe par les études.", "The answer goes through studies.")}</p>}
              {t.a.failed && <p className="err">{L("La réponse s'est interrompue. Vérifie que Zentrend tourne, puis repose la question.", "The answer was interrupted. Check that Zentrend is running, then ask again.")}</p>}
              {t.a.verification && <Checked v={t.a.verification} />}<AnswerMeta a={t.a} />
            </div>
            {lastOne && t.a.evidence.length > 0 && <aside><h4>{L("Les preuves", "The evidence")}</h4><EvidenceList items={t.a.evidence} cited={t.a.verification?.cited} focus={focus} /></aside>}
          </div>
        </article>); })}
      <form className="askbar" onSubmit={(e) => { e.preventDefault(); ask(q); }}>
        <input value={q} maxLength={600} onChange={(e) => setQ(e.target.value)} placeholder={L("Pose ta question", "Ask your question")} aria-label={L("Ta question", "Your question")} />
        {live ? <button type="button" onClick={stop}>{L("Arrêter", "Stop")}</button> : <button type="submit" disabled={q.trim().length < 3} aria-label={L("Demander", "Ask")}><Arrow /></button>}
      </form>
      {!live && <ul className="starters">{starters.slice(0, turns.length ? 3 : 8).map((s) => <li key={s}><button type="button" onClick={() => ask(s)}>{s.replace(" ?", "\u00a0?")}</button></li>)}</ul>}
      <p className="meta">{mode === "local" ? L("Aucun modèle connecté : réponses rédigées par règles.", "No model connected: answers are written by rules.") : mode === "cli" ? L("Rédaction par Claude Code, avec la session de ce Mac. Les questions et les extraits cités lui sont envoyés.", "Written by Claude Code, with this Mac's session. Questions and cited excerpts are sent to it.") : mode === "api" ? L("Rédaction par l'API Claude. Les questions et les extraits cités lui sont envoyés.", "Written by the Claude API. Questions and cited excerpts are sent to it.") : ""}</p>
    </div>
  );
}
