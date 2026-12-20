import { geoConicConformal, geoPath } from "d3-geo";
import type { FeatureCollection } from "geojson";
import { useEffect, useMemo, useState } from "react";
import { feature } from "topojson-client";
import { INK, Link, nameOf, SLOTS, OFFICIAL_FR, num, signed, useApi, useApp } from "../lib/core";
import { Loading } from "../ui/bits";
import { Bar, TimeChart, useSize } from "../ui/charts";
import { More, Page } from "../ui/Page";

interface S { indicator: string; label: string; sector: string; geo: string; age: string; year: number; value: number }
interface M { languages: { lang: string; name: string; trends: number; median_g13: number; over: { id: string; index: number }[]; fast: { id: string; g13: number }[] }[]; eurostat: S[]; bls: S[] }
/** ISO numeric (map) to Eurostat code. */
const ISO: Record<string, string> = { "040": "AT", "056": "BE", "100": "BG", "191": "HR", "196": "CY", "203": "CZ", "208": "DK", "233": "EE", "246": "FI", "250": "FR", "276": "DE", "300": "EL", "348": "HU", "372": "IE", "380": "IT", "428": "LV", "440": "LT", "442": "LU", "470": "MT", "528": "NL", "616": "PL", "620": "PT", "642": "RO", "703": "SK", "705": "SI", "724": "ES", "752": "SE", "352": "IS", "578": "NO", "756": "CH", "826": "UK", "070": "BA", "499": "ME", "807": "MK", "008": "AL", "688": "RS", "792": "TR" };
const RAMP = ["#cfeaff", "#9fd4ff", "#5fb4f5", "#2b86dd", "#2b4fd0", "#161f8f"];
const country = (g: string, l: string) => (g === "EU27_2020" ? (l === "fr" ? "Union européenne" : "European Union") : (new Intl.DisplayNames(l, { type: "region" }).of({ EL: "GR", UK: "GB" }[g] ?? g) ?? g));

export default function Markets() {
  const { L, lang, byId } = useApp();
  const { data } = useApi<M>("/api/markets");
  const [ind, setInd] = useState("I_BCBW");
  const [mode, setMode] = useState<"young" | "gap">("young");
  const [on, setOn] = useState("FR");
  const label = (k: string, en: string) => (lang === "fr" ? (OFFICIAL_FR[k] ?? en) : en);
  const inds = useMemo(() => [...new Map((data?.eurostat ?? []).map((s) => [s.indicator, s.label])).entries()], [data]);
  const val = useMemo(() => {
    const out = new Map<string, { young: number; all?: number; year: number; series: [number, number][] }>();
    for (const s of data?.eurostat ?? []) {
      if (s.indicator !== ind || s.age !== "16-24") continue;
      const p = out.get(s.geo), series = [...(p?.series ?? []), [s.year, s.value] as [number, number]];
      out.set(s.geo, { young: s.value, year: s.year, series, all: data!.eurostat.find((x) => x.indicator === ind && x.geo === s.geo && x.year === s.year && x.age === "all")?.value });
    }
    return out;
  }, [data, ind]);
  const of = (g: string) => { const v = val.get(g); return v ? (mode === "young" ? v.young : v.all != null ? v.young - v.all : undefined) : undefined; };
  const geos = [...val.keys()].filter((g) => g.length === 2 && g !== "EA" && of(g) != null).sort((a, b) => of(b)! - of(a)!);
  const unit = mode === "young" ? L("\u202f%", "%") : L(" pts", " pts");
  const f = (n: number) => `${mode === "gap" && n > 0 ? "+" : ""}${n.toLocaleString(lang, { maximumFractionDigits: 0 })}${unit}`;
  const cur = val.get(on), eu = val.get("EU27_2020");
  return (
    <Page tone="apps" title={L("Marchés", "Markets")} intro={L("Ce que les 16-24 ans achètent vraiment en ligne, mesuré par les instituts statistiques européens.", "What 16-24 year-olds really buy online, measured by European statistics offices.")}>
      <section className="band">
        <div className="toolbar"><label>{L("Achat", "Purchase")}<select value={ind} onChange={(e) => setInd(e.target.value)}>{inds.map(([k, n]) => <option key={k} value={k}>{label(k, n)}</option>)}</select></label>
          <div className="seg" role="group"><button type="button" aria-pressed={mode === "young"} onClick={() => setMode("young")}>{L("16-24 ans", "16-24")}</button><button type="button" aria-pressed={mode === "gap"} onClick={() => setMode("gap")}>{L("Écart avec tous les âges", "Gap with all ages")}</button></div></div>
        {!data ? <Loading h={520} /> : (
          <div className="mapwrap">
            <Europe value={of} on={on} setOn={setOn} f={f} name={(g) => country(g, lang)} />
            <div className="mapside">
              <h2>{country(on, lang)}</h2>
              {cur ? <><p className="big">{cur.young.toLocaleString(lang, { maximumFractionDigits: 0 })}{L("\u202f%", "%")}</p><p>{L(`des 16-24 ans en ${cur.year}`, `of 16-24s in ${cur.year}`)}{cur.all != null && L(`, contre ${cur.all.toFixed(0)}\u202f% tous âges`, `, against ${cur.all.toFixed(0)}% for all ages`)}{eu && L(`. UE : ${eu.young.toFixed(0)}\u202f%.`, `. EU: ${eu.young.toFixed(0)}%.`)}</p></> : <p>{L("Pas de donnée pour cet achat.", "No data for this purchase.")}</p>}
              <ol className="geo-rank">{geos.slice(0, 6).map((g) => <li key={g}><button type="button" onClick={() => setOn(g)} aria-pressed={on === g}><span>{country(g, lang)}</span><Bar v={of(g)!} max={of(geos[0])!} color="currentColor" /><b>{f(of(g)!)}</b></button></li>)}</ol>
            </div>
          </div>
        )}
        {cur && cur.series.length > 1 && eu && <><h3 className="over">{label(ind, "")} {L("dans le temps", "over time")}</h3>
          <TimeChart height={260} unit={L("\u202f%", "%")} caption={L("Part des 16-24 ans ayant acheté en ligne sur 3 mois, Eurostat", "Share of 16-24s who bought online within 3 months, Eurostat")} series={[{ id: "c", name: country(on, lang), color: SLOTS[0], pts: cur.series.map(([y, v]) => [+new Date(y, 6, 1), v]) }, ...(on === "EU27_2020" ? [] : [{ id: "e", name: country("EU27_2020", lang), color: INK, pts: eu.series.map(([y, v]) => [+new Date(y, 6, 1), v] as [number, number]) }])]} /></>}
      </section>
      <section className="band">
        <header className="bhead"><h2>{L("Chaque langue a ses goûts", "Every language has its taste")}</h2><p>{L("Ce que chaque édition de Wikipédia lit plus que les autres.", "What each Wikipedia edition reads more than the others.")}</p></header>
        <div className="langgrid">{data?.languages.filter((l) => l.over.some((o) => byId.has(o.id))).map((l) => (
          <div key={l.lang}><h3>{({ en: L("Anglais", "English"), fr: L("Français", "French"), de: L("Allemand", "German"), es: L("Espagnol", "Spanish"), it: L("Italien", "Italian"), ja: L("Japonais", "Japanese") })[l.lang]}</h3>
            <ul>{l.over.slice(0, 4).map((o) => byId.get(o.id) && <li key={o.id}><Link to={`/trend/${o.id}`}>{nameOf(byId.get(o.id)!, lang)}</Link></li>)}</ul>
            <small>{L("Plus forte hausse :", "Fastest rise:")} {l.fast[0] && byId.get(l.fast[0].id) && `${nameOf(byId.get(l.fast[0].id)!, lang)} ${signed(l.fast[0].g13, lang)}`}</small></div>))}</div>
        {!!data?.bls.length && <Bls rows={data.bls} />}
      </section>
    </Page>
  );
}

function Bls({ rows }: { rows: S[] }) {
  const { L, lang } = useApp();
  const year = Math.max(...rows.map((r) => r.year));
  const get = (i: string, a: string) => rows.find((r) => r.indicator === i && r.age === a && r.year === year)?.value;
  const ty = get("TOTALEXP", "<25"), ta = get("TOTALEXP", "all");
  if (!ty || !ta) return null;
  const items = [...new Set(rows.map((r) => r.indicator))].filter((i) => i !== "TOTALEXP").map((i) => ({ i, label: rows.find((r) => r.indicator === i)!.label, y: ((get(i, "<25") ?? 0) / ty) * 100, a: ((get(i, "all") ?? 0) / ta) * 100, usd: get(i, "<25") ?? 0 })).sort((p, q) => q.y / q.a - p.y / p.a);
  return (
    <More title={L("Le portefeuille américain", "The American wallet")} note={L("Moins de 25 ans contre tous les ménages", "Under 25 against all households")}><p className="text">{L(`Part de chaque poste dans les dépenses, ménages de moins de 25 ans contre tous les ménages, ${year}. Bureau of Labor Statistics.`, `Share of each item in spending, households under 25 against all households, ${year}. Bureau of Labor Statistics.`)}</p>
      <div className="scroll"><table className="bls"><thead><tr><th>{L("Poste", "Item")}</th><th>{L("Moins de 25 ans", "Under 25")}</th><th>{L("Tous", "All")}</th><th>{L("Par an, moins de 25 ans", "A year, under 25")}</th></tr></thead><tbody>{items.map((x) => <tr key={x.i}><td>{lang === "fr" ? OFFICIAL_FR[x.i] : x.label}</td><td className="n"><b>{x.y.toLocaleString(lang, { maximumFractionDigits: 1 })}{L("\u202f%", "%")}</b><Bar v={x.y} max={14} /></td><td className="n">{x.a.toLocaleString(lang, { maximumFractionDigits: 1 })}{L("\u202f%", "%")}<Bar v={x.a} max={14} color="#9aa0ab" /></td><td className="n">${num(x.usd, lang)}</td></tr>)}</tbody></table></div></More>
  );
}

function Europe({ value, on, setOn, f, name }: { value: (g: string) => number | undefined; on: string; setOn: (g: string) => void; f: (n: number) => string; name: (g: string) => string }) {
  const { L } = useApp();
  const [ref, w] = useSize<HTMLDivElement>();
  const [geo, setGeo] = useState<FeatureCollection | null>(null);
  useEffect(() => void import("world-atlas/countries-50m.json").then((m) => { const t = (m.default ?? m) as never as Parameters<typeof feature>[0]; setGeo(feature(t, (t.objects as Record<string, never>).countries) as never as FeatureCollection); }), []);
  const h = Math.min(680, Math.max(380, w * 0.86));
  const paths = useMemo(() => {
    if (!geo || !w) return [];
    const proj = geoConicConformal().rotate([-12, 0]).center([1, 53.4]).parallels([40, 65]).scale(w * 1.22).translate([w / 2, h / 2]).clipExtent([[0, 0], [w, h]]);
    const p = geoPath(proj);
    return geo.features.map((x) => ({ g: ISO[String(x.id).padStart(3, "0")], d: p(x) })).filter((x) => x.d);
  }, [geo, w, h]);
  const vals = Object.values(ISO).map(value).filter((v): v is number => v != null).sort((a, b) => a - b);
  const cut = RAMP.slice(1).map((_, i) => vals[Math.floor(((i + 1) / RAMP.length) * vals.length)] ?? 0);
  const fill = (v?: number) => (v == null ? "#ffffff" : RAMP[cut.filter((c) => v >= c).length]);
  return (
    <div ref={ref} className="map">
      <svg width={w} height={h} role="group" aria-label={L("Carte d'Europe", "Map of Europe")}>
        {paths.map((p, i) => { const v = p.g && value(p.g); return <path key={i} d={p.d!} fill={p.g ? fill(v as number | undefined) : "#e6e8ec"} className={`${p.g ? "ctry" : "other"} ${p.g === on ? "on" : ""}`} onPointerEnter={() => p.g && v != null && setOn(p.g)}><title>{p.g ? `${name(p.g)} ${v != null ? f(v as number) : ""}` : ""}</title></path>; })}
      </svg>
      <p className="ramp">{RAMP.map((c, i) => <span key={c}><i style={{ background: c }} />{i === 0 ? `< ${f(cut[0])}` : `${f(cut[i - 1])} +`}</span>)}</p>
    </div>
  );
}
