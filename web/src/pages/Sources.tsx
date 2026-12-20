import { useEffect, useRef, useState } from "react";
import { ago, api, day, num, pc, send, STAGES, stageName, useApi, useApp } from "../lib/core";
import type { Health, Source, Stage } from "../lib/types";
import { Loading, StageTag } from "../ui/bits";
import { Bar } from "../ui/charts";
import { More, Page } from "../ui/Page";

interface D { sources: Source[]; publishers: { publisher: string; kind: string; n: number; latest: string | null }[]; worker: Health["worker"]; health: Health }
interface V { dates: number; calls: number; from: string; to: string; base_up: number; base_down: number; stages: Partial<Record<Stage, { calls: number; up: number; down: number; median: number }>>; forecast: { series: number; better_than_flat: number; median_error: number; median_skill: number } | null }

const FR: [RegExp, string][] = [[/(\d+) series/, "$1 courbes"], [/(\d+) left for the next runs/, "$1 au prochain passage"], [/(\d+) failed/, "$1 en échec"], [/samples/, "échantillons"], [/(\d+)\/(\d+) feeds/, "$1/$2 flux"], [/(\d+) trends/, "$1 sujets"], [/markets/, "pays"], [/updated/, "publié le"], [/articles scanned/, "articles lus"], [/consumer subjects/, "sujets de consommation"], [/trending searches/, "recherches"], [/about tracked subjects/, "sur un sujet suivi"]];
const frMsg = (m: string) => FR.reduce((a, [x, y]) => a.replace(x, y), m);

export default function Sources() {
  const { L, lang } = useApp();
  const { data: d, reload } = useApi<D>("/api/sources");
  const { data: v } = useApi<V>("/api/validation");
  const rise = v?.stages ? (["weak", "emerging", "growing"] as Stage[]).flatMap((s) => v.stages[s] ?? []) : [];
  const cases = rise.reduce((a, b) => a + b.calls, 0);
  const up = cases ? { up: rise.reduce((a, b) => a + b.up * b.calls, 0) / cases, down: rise.reduce((a, b) => a + b.down * b.calls, 0) / cases } : null;
  const working = !!d?.worker.current || !!d?.worker.queue.length;
  useEffect(() => {
    const id = setInterval(reload, working ? 2500 : 20_000);
    return () => clearInterval(id);
  }, [working, reload]);
  const groups: [string, string][] = [["ready", L("En service", "In service")], ["needs_key", L("Prêtes, il manque ta clé gratuite", "Ready, waiting for your free key")], ["import_only", L("Fermées à la collecte automatique", "Closed to automatic collection")]];
  return (
    <Page tone="home" title={L("Sources", "Sources")} intro={L("Aucune donnée simulée. Uniquement des API officielles, des flux publics et les fichiers que tu déposes. Quand une plateforme refuse l'accès, c'est écrit ici.", "No simulated data. Only official APIs, public feeds and the files you drop in. When a platform refuses access, it is written here.")}>
      <section className="band">
        <div className="acts"><button type="button" className="btn" disabled={working} onClick={() => send("/api/sources/all/run", "POST").then(reload)}>{working ? L("Collecte en cours", "Collecting") : L("Tout actualiser", "Refresh everything")}</button>{d?.worker.current && <span>{d.sources.find((s) => s.id === d.worker.current!.source)?.name ?? L("Analyse", "Analysis")} {d.worker.current.progress}</span>}
          {d && <small>{L(`${num(d.health.counts.observations, lang)} mesures datées et ${num(d.health.counts.documents, lang)} documents sur ce Mac.`, `${num(d.health.counts.observations, lang)} dated measurements and ${num(d.health.counts.documents, lang)} documents on this Mac.`)}</small>}</div>
        {!d ? <Loading /> : groups.map(([k, title]) => (
          <More key={k} title={title} note={L(`${d.sources.filter((x) => x.status === k).length} sources`, `${d.sources.filter((x) => x.status === k).length} sources`)} open={k === "ready"}>
            <ul className="sources">{d.sources.filter((s) => s.status === k).map((s) => (
              <li key={s.id}>
                <div><h3>{s.url ? <a href={s.url} target="_blank" rel="noreferrer">{s.name}</a> : s.name}</h3><p>{lang === "fr" ? s.role_fr : s.role}</p></div>
                <div><b>{lang === "fr" ? s.access_fr : s.access}</b><p>{(lang === "fr" ? s.blocked_fr : s.blocked) || (lang === "fr" ? s.limits_fr : s.limits)}</p>{k === "needs_key" && <p>{L("À ajouter dans", "Add to")} <code>.env</code> : {s.needs.map((n) => <code key={n}>{n}</code>)}</p>}</div>
                <div className="slast">{k === "ready" && (s.last ? <><span className={`st ${s.last.status}`}>{{ ok: L("À jour", "Up to date"), error: L("Échec", "Failed"), running: L("En cours", "Running"), interrupted: L("Interrompue", "Interrupted") }[s.last.status]}</span><small>{s.last_ok && ago(s.last_ok, lang)}{s.last.message && ` · ${lang === "fr" ? frMsg(s.last.message) : s.last.message}`}</small></> : <small>{L("Jamais collectée", "Never collected")}</small>)}{k === "ready" && <button type="button" className="textbtn" onClick={() => send(`/api/sources/${s.id}/run`, "POST").then(reload)}>{L("Actualiser", "Refresh")}</button>}</div>
              </li>))}</ul></More>
        ))}
        <Imports onDone={reload} />
      </section>
      <section className="band dark">
        <header className="bhead"><h2>{L("Est-ce que ça marche ?", "Does it work?")}</h2><p>{v?.calls ? L(`Le détecteur a été rejoué sur ${v.dates} dates passées, de ${day(v.from, lang, { month: "long", year: "numeric" })} à ${day(v.to, lang, { month: "long", year: "numeric" })}, en ne voyant que les données d'avant chaque date. On regarde ensuite si l'attention a gagné plus de 10 % face aux autres sujets dans les 13 semaines suivantes. Sans détecteur, cela arrive dans ${pc(v.base_up, lang)} des cas.`, `The detector was replayed on ${v.dates} past dates, from ${day(v.from, lang, { month: "long", year: "numeric" })} to ${day(v.to, lang, { month: "long", year: "numeric" })}, seeing only data from before each date. We then check whether attention gained more than 10% against other subjects in the next 13 weeks. Without any detector, this happens ${pc(v.base_up, lang)} of the time.`) : L("Le rejeu demande au moins deux ans de courbes.", "The replay needs at least two years of curves.")}</p></header>
        {v?.calls && up ? <p className="lead verdict-line">{up.up - v.base_up > 8
          ? L(`Un sujet jugé en hausse a continué de monter dans ${pc(up.up, lang, 0)} des cas, plus souvent que la moyenne.`, `A subject called rising kept rising ${pc(up.up, lang, 0)} of the time, more often than average.`)
          : L(`Résultat : le détecteur décrit, il ne prédit pas. Un sujet jugé en hausse a continué de monter dans ${pc(up.up, lang, 0)} des cas, comme la moyenne, et a reflué dans ${pc(up.down, lang, 0)}. Lis un stade comme une photo du moment.`, `Result: the detector describes, it does not predict. A subject called rising kept rising ${pc(up.up, lang, 0)} of the time, like the average, and fell back ${pc(up.down, lang, 0)} of the time. Read a stage as a snapshot.`)}</p> : null}
        {v?.calls ? <More title={L("Le détail du test", "The test in detail")}><div className="scroll"><table><thead><tr><th>{L("Verdict d'alors", "Verdict at the time")}</th><th>{L("Cas", "Cases")}</th><th>{L("A monté ensuite", "Rose afterwards")}</th><th>{L("A baissé ensuite", "Fell afterwards")}</th><th>{L("Évolution médiane", "Median move")}</th></tr></thead><tbody>
          {STAGES.filter((s) => v.stages[s]).map((s) => { const x = v.stages[s]!; return <tr key={s}><td><StageTag s={s} /></td><td className="n">{x.calls}</td><td className="n"><b>{x.up.toFixed(0)}{L("\u202f%", "%")}</b><Bar v={x.up} color="currentColor" /></td><td className="n">{x.down.toFixed(0)}{L("\u202f%", "%")}<Bar v={x.down} color="currentColor" /></td><td className="n">{x.median > 0 ? "+" : ""}{x.median.toFixed(0)}{L("\u202f%", "%")}</td></tr>; })}
          <tr className="base"><td>{L("Tous, sans détecteur", "All, no detector")}</td><td className="n">{v.calls}</td><td className="n">{v.base_up.toFixed(0)}{L("\u202f%", "%")}</td><td className="n">{v.base_down.toFixed(0)}{L("\u202f%", "%")}</td><td /></tr></tbody></table></div></More> : null}
        <p className="note">{L("Limite : la liste de sujets a été choisie en 2026, donc avec une part de recul. Les cas d'un même sujet à des dates voisines ne sont pas indépendants. Ce test porte sur l'attention, pas sur les ventes.", "Limit: the list of subjects was chosen in 2026, so with some hindsight. Cases of the same subject at nearby dates are not independent. This test is about attention, not sales.")}{v?.forecast && ` ${L(`Projections : sur ${v.forecast.series} courbes, ${v.forecast.better_than_flat} battent l'hypothèse « rien ne change ». Les autres affichent « stable ».`, `Projections: out of ${v.forecast.series} curves, ${v.forecast.better_than_flat} beat “nothing changes”. The others show “steady”.`)}`}</p>
      </section>
      <section className="band">
        <More title={L("Comment un sujet est classé", "How a subject is classified")}>
        <dl className="rules">{([
          ["weak", L("En hausse nette mais dans le quart le moins lu, ou bond récent supérieur au bruit habituel de sa courbe.", "Clearly rising but in the least-read quarter, or a recent jump above its curve's usual noise.")],
          ["emerging", L("Plus de 10 % de hausse sur le trimestre une fois la saison retirée, au-dessus de l'an dernier, sujet récent ou audience sous le 60e rang centile.", "More than 10% up over the quarter once season is removed, above last year, a recent subject or an audience below the 60th percentile.")],
          ["growing", L("Même hausse, mais le sujet est déjà largement lu.", "Same rise, but the subject is already widely read.")],
          ["mature", L("Ni hausse ni baisse marquée, audience large.", "No marked rise or fall, large audience.")],
          ["buzz", L("Pic vieux d'au moins 8 semaines, pas plus de 30 semaines au-dessus de la moitié du pic, niveau actuel sous 45 % du pic.", "Peak at least 8 weeks old, no more than 30 weeks above half the peak, current level below 45% of the peak.")],
          ["declining", L("Environ 20 % ou plus sous l'an dernier, sans reprise sur le trimestre.", "About 20% or more below last year, no recovery over the quarter.")],
        ] as [Stage, string][]).map(([s, t]) => <div key={s}><dt>{stageName(s, lang)}</dt><dd>{t}</dd></div>)}</dl></More>
        <More title={L("Titres lus", "Titles read")}>
        <ul className="tags">{d?.publishers.map((p) => <li key={p.publisher}>{p.publisher} <small>{p.n}</small></li>)}</ul></More>
      </section>
    </Page>
  );
}

function Imports({ onDone }: { onDone: () => void }) {
  const { L, reload } = useApp();
  const [kind, setKind] = useState("google_trends");
  const [pub, setPub] = useState("");
  const [msg, setMsg] = useState<{ ok: boolean; t: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const file = useRef<HTMLInputElement>(null);
  const study = kind === "study";
  const up = async (f?: File) => {
    if (!f) return;
    setBusy(true);
    setMsg(null);
    const b = new FormData();
    b.set("file", f);
    b.set(study ? "publisher" : "source", study ? pub : kind);
    try {
      const r = await api<{ added: number; duplicates: number; message: string }>(`/api/import/${study ? "document" : "series"}`, { method: "POST", body: b });
      setMsg({ ok: true, t: study ? (r.added ? L("Étude ajoutée et indexée. L'analyste peut la citer.", "Study added and indexed. The analyst can cite it.") : L("Cette étude était déjà là.", "This study was already here.")) : L(`${r.added} points ajoutés. ${r.message}`, `${r.added} points added. ${r.message}`) });
      onDone();
      reload();
    } catch (e) { setMsg({ ok: false, t: (e as Error).message }); }
    setBusy(false);
    if (file.current) file.current.value = "";
  };
  return (
    <div className="import" onDragOver={(e) => e.preventDefault()} onDrop={(e) => { e.preventDefault(); up(e.dataTransfer.files[0]); }}>
      <h2>{L("Dépose un fichier", "Drop a file")}</h2>
      <div className="toolbar">
        <label>{L("Contenu", "Content")}<select value={kind} onChange={(e) => setKind(e.target.value)}><option value="google_trends">{L("Google Trends, export CSV", "Google Trends, CSV export")}</option><option value="tiktok">{L("Vues TikTok, CSV", "TikTok views, CSV")}</option><option value="tiktok_shop">{L("Ventes TikTok Shop, CSV", "TikTok Shop sales, CSV")}</option><option value="sales">{L("Tes ventes, CSV", "Your sales, CSV")}</option><option value="study">{L("Une étude : PDF, Markdown, texte, HTML", "A study: PDF, Markdown, text, HTML")}</option></select></label>
        {study && <label>{L("Éditeur", "Publisher")}<input value={pub} maxLength={80} onChange={(e) => setPub(e.target.value)} placeholder="Euromonitor" /></label>}
        <label className="btn">{busy ? L("Lecture du fichier", "Reading file") : L("Choisir un fichier", "Choose a file")}<input ref={file} type="file" hidden disabled={busy} accept={study ? ".pdf,.md,.txt,.html,.htm" : ".csv"} onChange={(e) => up(e.target.files?.[0])} /></label>
      </div>
      <p className="note">{study ? L("Le fichier reste sur ce Mac. Les passages cités dans une réponse sont envoyés au modèle qui la rédige.", "The file stays on this Mac. Passages cited in an answer are sent to the model that writes it.") : L("Une colonne de dates et une colonne par sujet, ou les colonnes trend, date, value et geo.", "One date column and one column per subject, or the columns trend, date, value and geo.")}</p>
      {msg && <p className={msg.ok ? "okmsg" : "err"} role="status">{msg.t}</p>}
    </div>
  );
}
