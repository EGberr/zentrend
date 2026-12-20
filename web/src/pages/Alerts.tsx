import { useState } from "react";
import { ago, Link, marketName, nameOf, send, stageName, STAGES, useApi, useApp } from "../lib/core";
import type { Market, Stage } from "../lib/types";
import { Empty, Loading, sectorName } from "../ui/bits";
import { Page } from "../ui/Page";

interface R { id: number; trend_id: string | null; sector: string | null; metric: string; op: string; threshold: string }
interface E { id: number; trend_id: string; kind: "stage" | "market" | "rule"; detail: Record<string, string>; created_at: string; seen: number }

export default function Alerts() {
  const { L, lang, data, byId, reload: all } = useApp();
  const { data: d, reload } = useApi<{ rules: R[]; events: E[] }>("/api/alerts");
  const [scope, setScope] = useState("");
  const [metric, setMetric] = useState("velocity");
  const [op, setOp] = useState(">=");
  const [val, setVal] = useState("70");
  const [err, setErr] = useState<string | null>(null);
  const M: Record<string, string> = {
    velocity: L("Vitesse (0 à 100)", "Velocity (0 to 100)"), g13: L("Curiosité sur 13 semaines, en %", "Curiosity over 13 weeks, in %"), talk_growth: L("Conversation face aux autres, en %", "Conversation vs others, in %"), popularity: L("Popularité (0 à 100)", "Popularity (0 to 100)"),
    intent: L("Intention d'achat, en %", "Purchase intent, in %"), confidence: L("Confiance (0 à 100)", "Confidence (0 to 100)"), yoy: L("Curiosité sur un an, en %", "Curiosity in a year, in %"), stage: L("Stade", "Stage"), market: L("Lecture commerciale", "Commercial reading"),
  };
  const nm = (id: string) => (byId.get(id) ? nameOf(byId.get(id)!, lang) : id);
  const word = (k: string, v: string) => (k === "stage" ? stageName(v as Stage, lang) : k === "market" ? marketName(v as Market, lang) : v);
  const cat = metric === "stage" || metric === "market";
  const add = async () => {
    setErr(null);
    const [k, id] = scope.split(":");
    try {
      await send("/api/alerts", "POST", { trend_id: k === "t" ? id : null, sector: k === "s" ? id : null, metric, op: cat ? "=" : op, threshold: val });
      reload();
      all();
    } catch (e) { setErr((e as Error).message); }
  };
  return (
    <Page tone="mobility" title={L("Alertes", "Alerts")} intro={L("Les changements de stade remontent tout seuls. Ajoute tes propres seuils pour le reste. Les règles sont relues après chaque collecte, tant que Zentrend est ouvert.", "Stage changes show up on their own. Add your own thresholds for the rest. Rules are checked after each collection, while Zentrend is open.")}>
      <section className="band">
        <form className="rule" onSubmit={(e) => { e.preventDefault(); add(); }}>
          <label>{L("Pour", "For")}<select value={scope} onChange={(e) => setScope(e.target.value)}><option value="">{L("tous les sujets", "all subjects")}</option><optgroup label={L("Secteurs", "Sectors")}>{data?.sectors.map((s) => <option key={s.id} value={`s:${s.id}`}>{s[lang]}</option>)}</optgroup><optgroup label={L("Sujets", "Subjects")}>{[...(data?.trends ?? [])].sort((a, b) => nameOf(a, lang).localeCompare(nameOf(b, lang))).map((t) => <option key={t.id} value={`t:${t.id}`}>{nameOf(t, lang)}</option>)}</optgroup></select></label>
          <label>{L("quand", "when")}<select value={metric} onChange={(e) => { setMetric(e.target.value); setVal(e.target.value === "stage" ? "emerging" : e.target.value === "market" ? "translating" : "70"); }}>{Object.entries(M).map(([k, n]) => <option key={k} value={k}>{n}</option>)}</select></label>
          {cat ? <label>{L("devient", "becomes")}<select value={val} onChange={(e) => setVal(e.target.value)}>{(metric === "stage" ? STAGES : ["translating", "late", "present", "interest_only"]).map((s) => <option key={s} value={s}>{word(metric, s)}</option>)}</select></label> : <><label>{L("passe", "goes")}<select value={op} onChange={(e) => setOp(e.target.value)}><option value=">=">{L("au-dessus de", "above")}</option><option value="<=">{L("en dessous de", "below")}</option></select></label><label>{L("seuil", "threshold")}<input type="number" step="any" required value={val} onChange={(e) => setVal(e.target.value)} /></label></>}
          <button type="submit" className="btn">{L("Créer l'alerte", "Create alert")}</button>
        </form>
        {err && <p className="err" role="alert">{err}</p>}
      </section>
      <section className="band">
        <div className="split">
          <div>
            <header className="bhead"><h2>{L("Ce qui a bougé", "What moved")}</h2>{!!data?.unseen && <button type="button" className="textbtn" onClick={() => send("/api/alerts/seen", "POST").then(() => { reload(); all(); })}>{L("Tout marquer comme lu", "Mark all as read")}</button>}</header>
            {!d ? <Loading /> : !d.events.length ? <Empty>{L("Rien pour l'instant. Un changement de stade apparaît quand deux jours d'analyse diffèrent.", "Nothing yet. A stage change appears when two days of analysis differ.")}</Empty> : (
              <ul className="events">{d.events.map((e) => <li key={e.id} className={e.seen ? "" : "new"}><Link to={`/trend/${e.trend_id}`}>{nm(e.trend_id)}</Link><span>{e.kind === "rule" ? `${M[e.detail.metric]} : ${word(e.detail.metric, String(e.detail.value))}` : `${word(e.kind, e.detail.from)} → ${word(e.kind, e.detail.to)}`}</span><small>{ago(e.created_at, lang)}</small></li>)}</ul>
            )}
          </div>
          <div>
            <header className="bhead"><h2>{L("Tes règles", "Your rules")}</h2></header>
            {d && !d.rules.length && <Empty>{L("Aucune règle. Crée la première ci-dessus, ou depuis la page d'un sujet.", "No rule yet. Create the first one above, or from a subject's page.")}</Empty>}
            <ul className="events">{d?.rules.map((r) => <li key={r.id}><b>{r.trend_id ? nm(r.trend_id) : r.sector ? sectorName(r.sector as never, data, lang) : L("Tous les sujets", "All subjects")}</b><span>{M[r.metric]} {r.op === "=" ? "=" : r.op === ">=" ? "≥" : "≤"} {word(r.metric, r.threshold)}</span><button type="button" className="textbtn" onClick={() => send(`/api/alerts/${r.id}`, "DELETE").then(() => { reload(); all(); })}>{L("Supprimer", "Delete")}</button></li>)}</ul>
          </div>
        </div>
      </section>
    </Page>
  );
}
