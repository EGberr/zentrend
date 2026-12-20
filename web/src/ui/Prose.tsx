import { Fragment, type ReactNode } from "react";
import { day, Link, stageName, useApp } from "../lib/core";
import type { Answer } from "../lib/stream";
import type { Item, Stage, Verification } from "../lib/types";

/** Minimal Markdown (headings, lists, bold) built as React nodes: model output is never injected as HTML. */
export function Prose({ text, items, onCite }: { text: string; items: Item[]; onCite?: (id: string) => void }) {
  const known = new Set(items.map((i) => i.id));
  const inline = (s: string): ReactNode[] =>
    s.split(/(\*\*[^*]+\*\*|\[[TDOB]\d+(?:\s*[,;]\s*[TDOB]\d+)*\])/g).map((p, i) => {
      if (p.startsWith("**") && p.endsWith("**")) return <strong key={i}>{p.slice(2, -2)}</strong>;
      const m = p.match(/^\[([TDOB]\d+(?:\s*[,;]\s*[TDOB]\d+)*)\]$/);
      if (m) return <span key={i} className="cites">{m[1].split(/\s*[,;]\s*/).map((id) => <button type="button" key={id} className={known.has(id) ? "" : "bad"} title={items.find((x) => x.id === id)?.title} onClick={() => onCite?.(id)}>{id}</button>)}</span>;
      return <Fragment key={i}>{p}</Fragment>;
    });
  const out: ReactNode[] = [];
  let list: ReactNode[] = [];
  const flush = () => {
    if (list.length) out.push(<ul key={out.length}>{list}</ul>);
    list = [];
  };
  text.split("\n").forEach((raw, i) => {
    const l = raw.trim();
    const li = l.match(/^(?:[-*•]|\d+[.)])\s+(.*)/);
    if (li) return void list.push(<li key={i}>{inline(li[1])}</li>);
    flush();
    if (!l) return;
    const h = l.match(/^#{1,4}\s+(.*)/) ?? l.match(/^\*\*([^*]+?):?\*\*$/);
    out.push(h ? <h3 key={i}>{inline(h[1])}</h3> : <p key={i}>{inline(l)}</p>);
  });
  flush();
  return <div className="prose">{out}</div>;
}

export function Checked({ v }: { v: Verification }) {
  const { L } = useApp();
  const why: Record<string, string> = {
    no_citation: L("chiffre sans source", "figure without a source"), not_in_source: L("chiffre absent de la source citée", "figure not found in the cited source"), unknown_source: L("source inconnue", "unknown source"),
  };
  const clean = !v.issues.length;
  return (
    <details className={`checked ${clean ? "ok" : "warn"}`} open={false}>
      <summary>{clean ? "✓" : "!"} {v.checked ? L(`${v.supported} phrases chiffrées sur ${v.checked} retrouvées dans leur source`, `${v.supported} of ${v.checked} sentences with figures found in their source`) : L("Aucun chiffre à contrôler", "No figure to check")}</summary>
      {clean ? <p>{L("Contrôle automatique, hors du modèle. Il vérifie les chiffres et les renvois, pas le raisonnement.", "Automatic check, outside the model. It verifies figures and references, not the reasoning.")}</p>
        : <ul>{v.issues.map((i, n) => <li key={n}><b>{why[i.reason]}{i.detail && ` (${i.detail})`}</b> {i.sentence}</li>)}</ul>}
    </details>
  );
}

export function EvidenceList({ items, cited, focus }: { items: Item[]; cited?: string[]; focus?: string | null }) {
  const { L, lang } = useApp();
  const kind: Record<string, string> = { trend: L("Mesure Zentrend", "Zentrend measure"), press: L("Presse", "Press"), report: L("Étude", "Study"), social: L("Post public", "Public post"), reference: L("Référence", "Reference"), import: L("Ton étude", "Your study"), official: L("Statistique officielle", "Official statistic"), brand: L("Marque", "Brand") };
  const order = [...items].sort((a, b) => Number(cited?.includes(b.id) ?? 0) - Number(cited?.includes(a.id) ?? 0));
  return (
    <ol className="evidence">
      {order.map((i) => (
        <li key={i.id} id={`ev-${i.id}`} className={`${focus === i.id ? "focus" : ""} ${cited && !cited.includes(i.id) ? "unused" : ""}`}>
          <span className="eid">{i.id}</span>
          <div>
            <small>{kind[i.kind] ?? i.kind}{i.publisher && ` · ${i.publisher}`}{i.date && ` · ${i.date.length > 4 ? day(i.date, lang) : i.date}`}</small>
            {i.kind === "trend" ? <Link to={`/trend/${i.data.trend as string}`}>{nameFr(i, lang)} · {stageName(i.data.stage as Stage, lang)}</Link> : i.url && !i.url.includes("import.local") ? <a href={i.url} target="_blank" rel="noreferrer">{i.title}</a> : <b>{i.title}</b>}
            <p>{i.text.length > 420 ? `${i.text.slice(0, 420)}…` : i.text}</p>
          </div>
        </li>
      ))}
    </ol>
  );
}
const nameFr = (i: Item, lang: string) => (lang === "fr" ? ((i.data.name_fr as string) ?? i.title) : i.title);

export function AnswerMeta({ a }: { a: Pick<Answer, "done"> }) {
  const { L } = useApp();
  if (!a.done) return null;
  const who = a.done.mode === "local" ? L("Rédaction par règles, sans modèle", "Written by rules, no model") : `${L("Rédigé par", "Written by")} ${a.done.model}`;
  return <p className="meta">{who} · {(a.done.ms.total / 1000).toFixed(1)} s{a.done.fallback && ` · ${L("le modèle n'a pas répondu, réponse par règles", "the model did not answer, rule-based reply")}`}</p>;
}
