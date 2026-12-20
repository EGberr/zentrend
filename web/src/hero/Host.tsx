import { useEffect, useMemo, useState } from "react";
import { go, Link, nameOf, signed, stageHelp, stageName, useApp } from "../lib/core";
import type { Category } from "../lib/types";
import { GOOD_IDS } from "../lib/goods";
import { Fit } from "../ui/Fit";
import { Hero, Open, Stat } from "./Hero";

let place = 0; // the shelf remembers where you left it

/** The shelf, from what gains most public interest to what loses most. Categories without a usable curve close the row. */
export const byHeat = (a: Category, b: Category) => +(a.heat == null) - +(b.heat == null) || (b.heat ?? 0) - (a.heat ?? 0);

/** Chooses what the stage shows from the address: the shelf, a category or a trend. */
export function HeroHost({ page, id }: { page: "home" | "category" | "trend"; id?: string }) {
  const { L, lang, data, byId, cats } = useApp();
  const row = useMemo(() => [...(data?.categories ?? [])].sort(byHeat), [data]);
  const ids = useMemo(() => row.map((c) => c.id), [row.map((c) => c.id).join()]); // eslint-disable-line react-hooks/exhaustive-deps
  const lift = useMemo(() => Object.fromEntries(row.map((c) => [c.id, Math.max(-0.1, Math.min(1, (c.heat ?? 0) / 30))])), [row]);
  const [i, setI] = useState(place), [auto, setAuto] = useState(true);
  useEffect(() => { place = i; }, [i]);
  useEffect(() => {
    if (page !== "home" || !auto || !ids.length || matchMedia("(prefers-reduced-motion: reduce)").matches) return;
    const t = setInterval(() => document.visibilityState === "visible" && scrollY < innerHeight * 0.5 && setI((x) => (x + 1) % ids.length), 5200);
    return () => clearInterval(t);
  }, [page, auto, ids]);
  const trend = page === "trend" && id ? byId.get(id) : undefined;
  const cat = page === "category" && id ? cats.get(id) : trend ? cats.get(trend.category ?? "") : row[i % Math.max(row.length, 1)];
  const soloIds = useMemo(() => (trend && GOOD_IDS.has(trend.id) ? [trend.id] : cat ? [cat.id] : []), [trend?.id, cat?.id]); // eslint-disable-line react-hooks/exhaustive-deps
  if (!data || !cat) return <section className="hero" style={{ backgroundColor: "#ff6fb1" }} aria-busy><div className="hero-name"><Fit text="Gen Z" height={innerHeight * 0.5} /></div></section>;
  const move = (h: number | null) => h == null ? L("Pas encore de courbe publique fiable", "No reliable public curve yet") : <><b>{signed(h, lang)}</b> {L("d'intérêt public en trois mois, face aux autres sujets", "public interest in three months, against other subjects")}</>;
  const fig = cat.figure, inside = cat.subjects.map((x) => byId.get(x)).filter(Boolean).slice(0, 4).map((t) => nameOf(t!, lang));
  const left = fig ? <Stat label={fig.label} text={lang === "fr" ? fig.fr! : fig.en!} publisher={fig.publisher} url={fig.url} /> : <p className="heat">{L("À l'intérieur : ", "Inside: ")}{inside.join(", ")}</p>;
  const at = row.findIndex((c) => c.id === cat.id), next = row[(at + 1) % row.length], prev = row[(at - 1 + row.length) % row.length];

  if (trend) return (
    <Hero ids={soloIds} index={0} solo sector={trend.sector} title={nameOf(trend, lang)} label={nameOf(trend, lang)}
      lead={<Link to={`/c/${cat.id}`}>{cat[lang]}</Link>}
      left={<div className="stat"><strong>{trend.curve.g13 != null ? signed(trend.curve.g13, lang) : stageName(trend.stage, lang)}</strong><p>{trend.curve.g13 != null ? L("de curiosité du public en trois mois.", "public curiosity in three months.") : ""} <em>{stageName(trend.stage, lang)}.</em> {stageHelp(trend.stage, lang)}</p></div>} />
  );
  if (page === "category") return (
    <Hero ids={soloIds} index={0} solo sector={cat.sector} title={cat[lang]} label={cat[lang]}
      lead={<>{data.sectors.find((s) => s.id === cat.sector)?.[lang]}</>}
      left={left}
      right={<nav className="prevnext" aria-label={L("Autres catégories", "Other categories")}><Link to={`/c/${prev.id}`}>{prev[lang]}</Link><Link to={`/c/${next.id}`}>{next[lang]}</Link></nav>} />
  );
  return (
    <Hero ids={ids} index={i} solo={false} sector={cat.sector} title={cat[lang]} lift={lift} label={L("Étagère de la Gen Z", "The Gen Z shelf")}
      tag={(x) => { const c = cats.get(x); return c ? { name: c[lang], heat: c.heat } : null; }}
      onIndex={setI} onOpen={(x) => go(`/c/${x}`)} onTouch={() => setAuto(false)}
      lead={<h1>{L(`Tout ce que la Gen Z achète. ${row.length}\u00a0catégories, ${data.trends.length}\u00a0tendances.`, `Everything Gen Z buys. ${row.length} categories, ${data.trends.length} trends.`)}</h1>}
      left={left}
      right={<><p className="heat">{move(cat.heat)}</p><Open to={`/c/${cat.id}`}>{L("Ouvrir la catégorie", "Open the category")}</Open></>} />
  );
}
