import { useMemo, useState } from "react";
import { day, go, Link, nameOf, num, OFFICIAL_FR, pc, signed, stageName, useApi, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import type { Category, CategoryDetail, Figure, OfficialStat, Trend } from "../lib/types";
import { vars } from "../lib/worlds";
import { Asker } from "../ui/Asker";
import { Empty, Loading } from "../ui/bits";
import { TimeChart, useSize } from "../ui/charts";
import { Share } from "../ui/Share";
import { Thumb } from "../ui/Thumb";

export default function CategoryPage({ id }: { id: string }) {
  const { L, lang, byId, cats, data } = useApp();
  const { data: d, error } = useApi<CategoryDetail>(`/api/categories/${id}`);
  const c = cats.get(id);
  if ((data && !c) || (error && !d)) return <section className="state"><h1>{L("Cette catégorie n'existe pas.", "This category does not exist.")}</h1><Link to="/" className="big-btn">{L("Retour à l'étagère", "Back to the shelf")}</Link></section>;
  if (!c) return null;
  const subs = c.subjects.map((s) => byId.get(s)!).filter(Boolean);
  return (
    <div className="cat" style={vars(c.sector)} key={id}>
      <Now rows={d?.now ?? c.now ?? []} live={d?.live ?? null} />
      <Curves subs={subs} />
      {!d ? <section className="state"><Loading h={400} /></section> : <>
        {d.figures.length > 0 && <Studies figs={d.figures.filter((f) => f.text !== d.figure?.text)} />}
        <Official rows={d.official} />
        <Where d={d} />
        <section className="cat-ask" aria-labelledby="ca-h"><h2 id="ca-h">{L("Creuse avec l'analyste.", "Dig in with the analyst.")}</h2>
          <Asker key={id} place={id} category={id} starters={d.questions?.[lang] ?? []} /></section>
        {d.documents.length > 0 && <section className="reads" aria-labelledby="rd-h"><header className="sec-head"><h2 id="rd-h">{L("À lire en entier.", "Worth reading in full.")}</h2><p>{L(`${c.docs} textes collectés, dont ${c.young_docs} sur les jeunes.`, `${c.docs} collected texts, ${c.young_docs} about young people.`)}</p></header>
          <ul>{d.documents.slice(0, 5).map((x) => <li key={x.id}><a href={x.url} target="_blank" rel="noreferrer"><b>{x.title}</b><small>{x.publisher}{x.published_at && `, ${day(x.published_at, lang, { month: "short", year: "numeric" })}`}</small></a></li>)}</ul></section>}
      </>}
    </div>
  );
}

const WHO = { teens: ["Ados, États-Unis", "Teens, US"], young: ["Gen Z", "Gen Z"], all: ["Tous âges", "All ages"] } as const;
const CHART = { music: ["Les plus écoutés", "Most played"], books: ["Les plus vendus", "Best sellers"], apps: ["Les plus téléchargées", "Most downloaded"], read: ["Les plus recherchés", "Most looked up"] } as const;
const FROM = { music: "Apple Music", books: "Apple Books", apps: "App Store", read: "Wikipedia" } as const;
const COUNTRY: Record<string, [string, string]> = { fr: ["France", "France"], us: ["États-Unis", "United States"], gb: ["Royaume-Uni", "United Kingdom"], de: ["Allemagne", "Germany"], es: ["Espagne", "Spain"], it: ["Italie", "Italy"] };
/** What is bought, played or searched today: names read in dated rankings, then the chart of the day when one exists. */
function Now({ rows, live }: { rows: Category["now"]; live: CategoryDetail["live"] }) {
  const { L, lang } = useApp();
  const [ref, seen] = useSeen<HTMLUListElement>("0px 0px -12% 0px");
  if (!rows.length && !live) return null;
  const k = lang === "fr" ? 0 : 1, said = (x: Category["now"][number]) => (lang === "fr" ? x.name_fr : x.name), when = (d: string) => day(d, lang, { month: "long", year: "numeric" });
  return (
    <section className="now" aria-labelledby="now-h">
      <header className="sec-head"><h2 id="now-h">{L("En ce moment.", "Right now.")}</h2></header>
      {rows.length > 0 && <ul ref={ref} className={`now-names ${seen ? "seen" : ""}`}>{rows.slice(0, 4).map((x, i) => { const to = x.link && x.link.replace("trend:", "/trend/").replace("brand:", "/brands?b="); return (
        <li key={x.name} style={{ "--i": i } as React.CSSProperties}>
          <h3>{to ? <Link to={to}>{said(x)}</Link> : said(x)}</h3>
          <p>{x[lang]}</p>
          <small>{WHO[x.who][k]}<br /><a href={x.url} target="_blank" rel="noreferrer">{x.publisher}</a>, {when(x.date)}</small>
        </li>); })}</ul>}
      {live && <div className="now-live">{Object.entries(live.countries).slice(0, 2).map(([cc, list]) => (
        <div key={cc}><h3>{CHART[live.kind][k]}, {COUNTRY[cc]?.[k] ?? cc.toUpperCase()}</h3>
          <ol>{list.slice(0, 5).map((x, n) => <li key={x.url}><i>{n + 1}</i><a href={x.url} target="_blank" rel="noreferrer">{x.name}</a>{x.by && <small>{x.by}</small>}</li>)}</ol></div>))}
        <p className="note">{FROM[live.kind]}, {day(live.day, lang, { day: "numeric", month: "long" })}. {L("Tous âges.", "All ages.")}</p></div>}
    </section>
  );
}

const smooth = (v: number[]) => v.map((_, i) => { const w = v.slice(Math.max(0, i - 3), i + 1); return w.reduce((a, b) => a + b, 0) / w.length; });
/** All the subjects of the category on one chart, 100 = their own average. One is in focus, the rest give the context. */
function Curves({ subs }: { subs: Trend[] }) {
  const { L, lang } = useApp();
  const [ref, w] = useSize<HTMLDivElement>();
  const [eye, seen] = useSeen<HTMLDivElement>();
  const withCurve = useMemo(() => subs.filter((t) => t.spark.length > 12).map((t) => { const v = smooth(t.spark), m = v.reduce((a, b) => a + b, 0) / v.length || 1; return { t, v: v.map((x) => (100 * x) / m) }; }), [subs]);
  const [on, setOn] = useState<string | null>(null);
  const [at, setAt] = useState<number | null>(null);
  const cur = withCurve.find((x) => x.t.id === on) ?? withCurve[0];
  const small = w < 600, H = small ? 280 : 440, top = Math.max(160, ...(cur?.v ?? []), Math.min(320, Math.max(0, ...withCurve.flatMap((x) => x.v)))) * 1.04, pad = { l: 4, r: 4, t: 22, b: 26 };
  const X = (i: number, n: number) => pad.l + (i / (n - 1)) * (w - pad.l - pad.r), Y = (v: number) => H - pad.b - (Math.min(v, top) / top) * (H - pad.t - pad.b);
  const path = (v: number[]) => v.map((y, i) => `${i ? "L" : "M"}${X(i, v.length).toFixed(1)} ${Y(y).toFixed(1)}`).join("");
  const sorted = [...subs].sort((a, b) => +(a.relative_g13 == null) - +(b.relative_g13 == null) || (b.relative_g13 ?? 0) - (a.relative_g13 ?? 0)), max = Math.max(...sorted.map((t) => Math.abs(t.relative_g13 ?? 0)), 10);
  return (
    <section className="curves" aria-labelledby="cv-h">
      <header className="sec-head"><h2 id="cv-h">{L("Ce qui bouge dedans.", "What moves inside.")}</h2></header>
      <div className="curves-in">
        <div ref={eye}><div ref={ref} className={`lines ${seen ? "seen" : ""}`} onPointerLeave={() => setAt(null)} onPointerMove={(e) => { if (!cur) return; const b = e.currentTarget.getBoundingClientRect(); setAt(Math.max(0, Math.min(cur.v.length - 1, Math.round(((e.clientX - b.left - pad.l) / (w - pad.l - pad.r)) * (cur.v.length - 1))))); }}>
          {!withCurve.length ? <Empty>{L("Aucun sujet de cette catégorie n'a encore de courbe publique fiable. Les études ci-dessous prennent le relais.", "No subject of this category has a reliable public curve yet. The studies below take over.")}</Empty> : w > 0 && <svg width={w} height={H} role="img" aria-label={L("Courbes des sujets sur un an, 100 = moyenne de l'année", "Curves of the subjects over a year, 100 = yearly average")}>
            <line x1={0} x2={w} y1={Y(100)} y2={Y(100)} className="mean" />
            {withCurve.filter((x) => x !== cur).map((x) => <path key={x.t.id} d={path(x.v)} className="ctx" />)}
            {cur && <><path d={`${path(cur.v)}L${X(cur.v.length - 1, cur.v.length)} ${H - pad.b}L${pad.l} ${H - pad.b}Z`} className="under" /><path key={cur.t.id} d={path(cur.v)} pathLength={1} className="cur" /></>}
            {cur && (() => { const i = at ?? cur.v.length - 1; return <g><line x1={X(i, cur.v.length)} x2={X(i, cur.v.length)} y1={pad.t} y2={H - pad.b} className="cross" opacity={at == null ? 0 : 1} /><circle cx={X(i, cur.v.length)} cy={Y(cur.v[i])} r={8} className="pin" /></g>; })()}
            {!small && <text x={4} y={Y(100) - 7} className="tick halo">{L("moyenne de l'année", "yearly average")}</text>}
            <text x={4} y={H - 4} className="tick">{L("il y a un an", "a year ago")}</text><text x={w - 4} y={H - 4} textAnchor="end" className="tick">{L("cette semaine", "this week")}</text>
          </svg>}
          {cur && <p className="lines-say"><b>{nameOf(cur.t, lang)}</b> {at == null ? `${signed(cur.t.relative_g13, lang)} ${L("en trois mois, ", "in three months, ")}${stageName(cur.t.stage, lang).toLowerCase()}` : `${Math.round(cur.v[at])} ${L(`il y a ${cur.v.length - 1 - at} semaines (100 = moyenne)`, `${cur.v.length - 1 - at} weeks ago (100 = average)`)}`}</p>}
        </div></div>
        <ol className={seen ? "seen" : ""}>{sorted.map((t, i) => (
          <li key={t.id} className={cur?.t.id === t.id ? "on" : ""} style={{ "--l": Math.abs(t.relative_g13 ?? 0) / max, "--i": i } as React.CSSProperties}>
            <Link to={`/trend/${t.id}`} onPointerEnter={() => setOn(t.id)} onFocus={() => setOn(t.id)}><i className={(t.relative_g13 ?? 0) < 0 ? "neg" : ""} /><Thumb id={t.id} size={44} /><b>{nameOf(t, lang)}</b><span>{t.relative_g13 == null ? stageName(t.stage, lang) : signed(t.relative_g13, lang)}</span></Link>
          </li>))}</ol>
      </div>
      <p className="note">{L("Lectures Wikipédia sur trois mois, tous âges. De l'attention, pas des ventes.", "Wikipedia reads over three months, all ages. Attention, not sales.")}</p>
    </section>
  );
}

function Studies({ figs }: { figs: Figure[] }) {
  const { L } = useApp();
  const [all, setAll] = useState(false);
  if (!figs.length) return null;
  // The short sentences first: three that read at a glance, the rest on request.
  const order = [...figs.filter((f) => f.text.length <= 170), ...figs.filter((f) => f.text.length > 170)], shown = all ? order : order.slice(0, 3);
  return (
    <section className="studies" aria-labelledby="st-h">
      <header className="sec-head"><h2 id="st-h">{L("Ce que disent les études.", "What the studies say.")}</h2><p>{L("Citées telles quelles.", "Quoted as written.")}</p></header>
      <ul>{shown.map((f, i) => (
        <li key={f.doc + f.text.slice(0, 40)} className={all && i % 5 === 3 ? "wide" : ""}>
          <strong>{f.label}</strong>{f.value != null && f.unit === "%" && f.value <= 100 && <Share value={f.value} unit="%" />}
          <blockquote lang="en">{f.text}</blockquote><a href={f.url} target="_blank" rel="noreferrer">{f.publisher}{f.date && `, ${f.date.slice(0, 4)}`}</a>
        </li>))}</ul>
      {figs.length > 3 && <button type="button" className="big-btn" onClick={() => setAll(!all)}>{all ? L("Réduire", "Show less") : L(`Voir les ${figs.length} chiffres`, `See all ${figs.length} figures`)}</button>}
    </section>
  );
}

function Official({ rows }: { rows: OfficialStat[] }) {
  const { L, lang } = useApp();
  const eu = rows.filter((r) => r.dataset === "eurostat"), us = rows.filter((r) => r.dataset === "bls");
  if (!rows.length) return null;
  const nm = (o: OfficialStat) => (lang === "fr" ? (OFFICIAL_FR[o.indicator] ?? o.label) : o.label.replace(/^./, (x) => x.toUpperCase()));
  return (
    <section className="off" aria-labelledby="of-h">
      <header className="sec-head"><h2 id="of-h">{L("Le chiffre officiel.", "The official figure.")}</h2></header>
      <div className="off-in">
        {eu.slice(0, 1).map((o) => <div key={o.indicator}><p><strong>{pc(o.young, lang, 0)}</strong> {L(`des 16-24 ans de l'UE ont acheté en ligne en trois mois : ${nm(o).toLowerCase()}. Tous âges : ${pc(o.all, lang, 0)}.`, `of EU 16-24s bought online within three months: ${nm(o).toLowerCase()}. All ages: ${pc(o.all, lang, 0)}.`)}</p>
          {o.series.length > 1 && <TimeChart height={220} area unit={L("\u202f%", "%")} caption={`Eurostat, ${o.from_year}-${o.year}`} series={[{ id: "y", name: L("16-24 ans", "16-24"), color: "var(--ink)", pts: o.series.map(([y, v]) => [+new Date(y, 6, 1), v]) }]} />}</div>)}
        {us.slice(0, 1).map((o) => <div key={o.indicator}><p><strong>${num(o.young, lang)}</strong> {L(`par an et par ménage américain de moins de 25 ans : ${nm(o).toLowerCase()}. Tous âges : $${num(o.all ?? 0, lang)}.`, `a year per US household under 25: ${nm(o).toLowerCase()}. All ages: $${num(o.all ?? 0, lang)}.`)}</p>
          <div className="duo"><span><i style={{ "--l": o.young / Math.max(o.young, o.all ?? 0) } as React.CSSProperties} />{L("moins de 25 ans", "under 25")}</span><span><i className="alt" style={{ "--l": (o.all ?? 0) / Math.max(o.young, o.all ?? 0) } as React.CSSProperties} />{L("tous les âges", "all ages")}</span></div><small>Bureau of Labor Statistics, {o.year}</small></div>)}
      </div>
    </section>
  );
}

function Where({ d }: { d: CategoryDetail }) {
  const { L } = useApp();
  const [ref, seen] = useSeen<HTMLDivElement>();
  const shops = d.shops.filter((s) => s.docs >= 3 && s.lift >= 3).slice(0, 9); // named here far more often than elsewhere
  if (shops.length < 4) return null;
  const max = Math.max(...shops.map((s) => s.docs), 1);
  return (
    <section className="where" aria-labelledby="wh-h">
      <header className="sec-head"><h2 id="wh-h">{L("Les noms qui reviennent.", "The names that come back.")}</h2><p>{L("Nombre de textes qui les citent. Pas des ventes.", "Number of texts that name them. Not sales.")}</p></header>
      <div ref={ref} className={`names ${seen ? "seen" : ""}`}>{shops.map((s, i) => <button type="button" key={s.kind + s.id} style={{ "--s": 0.42 + 0.58 * Math.sqrt(s.docs / max), "--i": i } as React.CSSProperties} onClick={() => go(s.kind === "brand" ? `/brands?b=${s.id}` : `/trend/${s.id}`)}>{s.name}<sup>{s.docs}</sup></button>)}</div>
    </section>
  );
}
