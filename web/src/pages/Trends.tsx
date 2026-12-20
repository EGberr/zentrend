import { useMemo, useState } from "react";
import { day, go, Link, nameOf, num, SECTORS, send, signed, stageHelp, stageName, STAGES, useApi, useApp, useLocation, whyText } from "../lib/core";
import type { Discovery, Opportunity, Sector, Stage, Trend } from "../lib/types";
import { vars } from "../lib/worlds";
import { Empty, Loading, sectorName, StageTag } from "../ui/bits";
import { Spark } from "../ui/charts";
import { More, Page } from "../ui/Page";
import { Thumb } from "../ui/Thumb";

type View = "all" | "leads" | "new";
export default function Trends() {
  const { L, lang, data } = useApp();
  const qs = new URLSearchParams(useLocation().split("?")[1]);
  const view = (qs.get("view") as View | null) ?? "all", sector = qs.get("sector") as Sector | null;
  const set = (k: string, v: string | null) => { v ? qs.set(k, v) : qs.delete(k); go(`/trends${qs.size ? `?${qs}` : ""}`, true); const top = document.querySelector<HTMLElement>(".poster")?.offsetHeight ?? 0; if (scrollY > top) window.scrollTo({ top: top + 1, behavior: "instant" }); };
  const views: [View, string, string][] = [
    ["all", L("Tout", "All"), L("Chaque sujet suivi, du plus rapide au plus lent. Coche-en deux pour les comparer.", "Every tracked subject, fastest first. Tick two to compare them.")],
    ["leads", L("À saisir", "Leads"), L("Ce qui monte, confronté à l'offre qu'on peut observer. Les pistes les plus solides d'abord.", "What rises, set against the supply we can observe. The strongest leads first.")],
    ["new", L("Hors radar", "Off the radar"), L("Des sujets que personne n'a demandé de suivre, repérés dans les articles Wikipédia les plus lus de huit pays.", "Subjects nobody asked to track, spotted in the most-read Wikipedia articles of eight countries.")],
  ];
  return (
    <Page tone={sector ?? "play"} title={L("Tendances", "Trends")} intro={views.find((v) => v[0] === view)![2]}>
      <div className="filters">
        <div className="switch" role="group" aria-label={L("Vue", "View")}>{views.map(([k, n]) => <button type="button" key={k} aria-pressed={view === k} onClick={() => set("view", k === "all" ? null : k)}>{n}</button>)}</div>
        {view !== "new" && <div className="worlds" role="group" aria-label={L("Secteur", "Sector")}><button type="button" aria-pressed={!sector} onClick={() => set("sector", null)}>{L("Tous", "All")}</button>{SECTORS.map((s) => <button type="button" key={s} style={vars(s)} aria-pressed={sector === s} onClick={() => set("sector", s)}>{sectorName(s, data, lang)}</button>)}</div>}
      </div>
      {!data ? <section className="state"><Loading /></section> : view === "all" ? <All key={sector} sector={sector} /> : view === "leads" ? <Leads sector={sector} /> : <New />}
    </Page>
  );
}

type Key = "rel" | "yoy" | "popularity" | "confidence";
const val = (t: Trend, k: Key) => (k === "rel" ? t.relative_g13 : k === "yoy" ? t.curve.yoy : t[k]) ?? -9999;
function All({ sector }: { sector: Sector | null }) {
  const { L, lang, data, cats } = useApp();
  const [sort, setSort] = useState<Key>("rel"), [stage, setStage] = useState<Stage | "">(""), [q, setQ] = useState(""), [n, setN] = useState(40), [pick, setPick] = useState<string[]>([]);
  const list = useMemo(() => data!.trends.filter((t) => (!sector || t.sector === sector) && (!stage || t.stage === stage) && (!q || `${t.name} ${t.name_fr} ${cats.get(t.category ?? "")?.[lang]}`.toLowerCase().includes(q.toLowerCase()))).sort((a, b) => val(b, sort) - val(a, sort)), [data, sector, stage, q, sort]); // eslint-disable-line react-hooks/exhaustive-deps
  const cols: [Key, string][] = [["rel", L("3 mois", "3 months")], ["yoy", L("1 an", "1 year")], ["popularity", L("Popularité", "Popularity")], ["confidence", L("Confiance", "Confidence")]];
  return (
    <section className="ledger">
      <div className="toolbar"><label>{L("Chercher", "Search")}<input value={q} onChange={(e) => setQ(e.target.value)} placeholder="matcha" /></label>
        <label>{L("Stade", "Stage")}<select value={stage} onChange={(e) => setStage(e.target.value as Stage)}><option value="">{L("Tous", "All")}</option>{STAGES.map((s) => <option key={s} value={s}>{stageName(s, lang)}</option>)}</select></label>
        <label>{L("Trier par", "Sort by")}<select value={sort} onChange={(e) => setSort(e.target.value as Key)}>{cols.map(([k, l]) => <option key={k} value={k}>{l}</option>)}</select></label>
        <span className="count">{L(`${list.length} tendances`, `${list.length} trends`)}</span></div>
      {!list.length ? <Empty>{L("Rien ne correspond à ces filtres.", "Nothing matches these filters.")}</Empty> : (
        <ol>{list.slice(0, n).map((t) => (
          <li key={t.id} style={vars(t.sector)}>
            <input type="checkbox" aria-label={L(`Comparer ${nameOf(t, lang)}`, `Compare ${nameOf(t, lang)}`)} checked={pick.includes(t.id)} disabled={!pick.includes(t.id) && pick.length >= 4} onChange={() => setPick(pick.includes(t.id) ? pick.filter((x) => x !== t.id) : [...pick, t.id])} />
            <Link to={`/trend/${t.id}`} title={`${stageHelp(t.stage, lang)} ${whyText(t.why, lang)}`}>
              <Thumb id={t.id} cat={t.category} size={72} /><span className="nm"><b>{nameOf(t, lang)}</b><small>{cats.get(t.category ?? "")?.[lang]}</small></span><StageTag s={t.stage} /><Spark v={t.spark} w={130} h={38} />
              <strong>{t.relative_g13 == null ? "" : signed(t.relative_g13, lang)}</strong><span className="sub"><i>{L("1 an", "1 yr")}</i>{signed(t.curve.yoy, lang)}</span><span className="sub"><i>{L("confiance", "confidence")}</i>{t.confidence}</span>
            </Link>
          </li>))}</ol>)}
      {list.length > n && <button type="button" className="big-btn" onClick={() => setN(n + 80)}>{L(`Afficher la suite (${list.length - n})`, `Show more (${list.length - n})`)}</button>}
      {pick.length > 1 && <Link className="dock" to={`/compare?ids=${pick.join(",")}`}>{L(`Comparer ces ${pick.length} tendances`, `Compare these ${pick.length} trends`)}</Link>}
    </section>
  );
}

function Leads({ sector }: { sector: Sector | null }) {
  const { L, lang, byId, cats } = useApp();
  const { data } = useApi<{ items: Opportunity[] }>("/api/opportunities");
  const [n, setN] = useState(16);
  const items = (data?.items ?? []).filter((o) => byId.has(o.id) && (!sector || byId.get(o.id)!.sector === sector));
  const kind = {
    white_space: L("La demande monte et l'offre observée reste limitée.", "Demand rises and the supply we can see is still limited."), ride: L("La demande monte et l'offre accélère déjà.", "Demand rises and supply is already accelerating."),
    crowded: L("La demande monte, mais l'offre est dense : il faut un angle.", "Demand rises, but supply is dense: you need an angle."), explore: L("La demande monte, l'offre n'est pas mesurée ici.", "Demand rises, supply is not measured here."),
  } as const;
  const why = (o: Opportunity) => [
    o.products != null && L(`${num(o.products, lang)} produits sortis depuis 2024`, `${num(o.products, lang)} products launched since 2024`), o.listing_growth != null && L(`offre ${signed(o.listing_growth, lang)} sur un an`, `supply ${signed(o.listing_growth, lang)} in a year`),
    o.brands_seen ? (o.brands_seen > 1 ? L(`${o.brands_seen} marques suivies déjà associées`, `${o.brands_seen} tracked brands already associated`) : L("une marque suivie déjà associée", "one tracked brand already associated")) : L("aucune marque suivie associée", "no tracked brand associated"),
  ].filter(Boolean).join(", ").replace(/^./, (c) => c.toUpperCase());
  if (!data) return <section className="state"><Loading /></section>;
  return (
    <section className="leads">
      {!items.length ? <Empty>{L("Aucun sujet en hausse dans ce secteur.", "No rising subject in this sector.")}</Empty> : <ol>{items.slice(0, n).map((o) => { const t = byId.get(o.id)!; return (
        <li key={o.id} style={vars(t.sector)}><Link to={`/trend/${o.id}`}><Thumb id={t.id} cat={t.category} size={180} /><small>{cats.get(t.category ?? "")?.[lang]}</small><h2>{nameOf(t, lang)}</h2><p>{kind[o.kind]}</p><footer>{why(o)}.</footer><Spark v={t.spark} w={120} h={36} /></Link></li>); })}</ol>}
      {items.length > n && <button type="button" className="big-btn" onClick={() => setN(n + 24)}>{L(`Afficher la suite (${items.length - n})`, `Show more (${items.length - n})`)}</button>}
      <More title={L("Comment l'ordre est calculé", "How the order is computed")}><p>{L("Le score combine la demande, la place laissée par l'offre, les marques déjà associées et l'intention d'achat lue dans les posts publics. Il est réduit quand la confiance est faible. C'est une aide au tri, pas une prévision de ventes.", "The score combines demand, the room left by supply, brands already associated and the purchase intent read in public posts. It shrinks when confidence is low. It helps you sort, it does not forecast sales.")}</p></More>
    </section>
  );
}

interface D { scanned?: number; consumer?: number; items: Discovery[]; google: { day: string; items: { term: string; geo: string; traffic: number; match: string[] }[] } | null }
function New() {
  const { L, lang, data, reload: all } = useApp();
  const { data: d, reload } = useApi<D>("/api/discoveries");
  const [busy, setBusy] = useState<string | null>(null);
  const geos = [...new Set(d?.google?.items.map((i) => i.geo) ?? [])], land = (c: string) => new Intl.DisplayNames(lang, { type: "region" }).of(c);
  if (!d) return <section className="state"><Loading /></section>;
  return (
    <section className="finds">
      {!d.items.length ? <Empty>{L("Aucune montée anormale lors du dernier passage. Le prochain a lieu dans la journée.", "No abnormal rise in the last pass. The next one runs today.")}</Empty> : <ul>{d.items.map((i) => (
        <li key={i.id} style={vars(i.sector)}>
          <strong>×{i.ratio.toLocaleString(lang, { maximumFractionDigits: 1 })}</strong>
          <div><h2><a href={i.url} target="_blank" rel="noreferrer">{i.name}</a></h2><p>{i.description}</p><small>{L("son audience habituelle", "its usual audience")}, {sectorName(i.sector, data, lang)}, {Object.keys(i.countries).map(land).join(", ")}</small></div>
          <Spark v={i.spark} w={180} h={56} />
          {i.tracked ? <button type="button" className="btn" onClick={() => go(`/trend/${i.id}`)}>{L("Ouvrir", "Open")}</button> : <button type="button" className="btn" disabled={busy === i.id} onClick={async () => { setBusy(i.id); try { await send(`/api/discoveries/${i.id}/track`, "POST"); reload(); all(); } finally { setBusy(null); } }}>{L("Suivre", "Track")}</button>}
        </li>))}</ul>}
      {d.scanned && <p className="note">{L(`Dernier passage : ${num(d.scanned, lang)} articles lus, ${d.consumer} sujets de consommation, ${d.items.length} retenus.`, `Last pass: ${num(d.scanned, lang)} articles read, ${d.consumer} consumer subjects, ${d.items.length} kept.`)}</p>}
      {geos.length > 0 && <More title={L("Recherches Google du jour", "Today's Google searches")} note={d.google ? day(d.google.day, lang) : undefined}><p>{L("Flux public, sans filtre. La plupart n'ont rien à voir avec la consommation.", "Public feed, unfiltered. Most have nothing to do with consumption.")}</p>
        <div className="geos">{geos.map((g) => <div key={g}><h3>{land(g)}</h3><ol>{d.google!.items.filter((i) => i.geo === g).sort((a, b) => b.traffic - a.traffic).slice(0, 8).map((i) => <li key={i.term} className={i.match.length ? "hit" : ""}>{i.term}</li>)}</ol></div>)}</div></More>}
      <More title={L("Repères de lecture", "Reading notes")}><ul className="stages">{STAGES.map((s) => <li key={s}><StageTag s={s} /><span>{stageHelp(s, lang)}</span></li>)}</ul></More>
    </section>
  );
}
