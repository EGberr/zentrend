import { Link, OFFICIAL_FR, pc, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import type { Category } from "../lib/types";
import { WORLDS } from "../lib/worlds";

/** Official statistics: how many 16-24s bought each thing online, against everyone. */
export function Gap() {
  const { L, lang, data } = useApp();
  const [ref, seen] = useSeen<HTMLOListElement>("0px 0px -25% 0px");
  const rows = [...new Map((data?.categories ?? []).filter((c) => c.official?.all != null).reverse().map((c) => [c.official!.indicator, c])).values()].sort((a, b) => b.official!.young - a.official!.young);
  if (!rows.length) return null;
  const max = Math.max(...rows.flatMap((c) => [c.official!.young, c.official!.all!])) * 1.05, years = [...new Set(rows.map((c) => c.official!.year))].sort(), year = years.length > 1 ? `${years[0]}-${years.at(-1)}` : years[0];
  const name = (c: Category) => (lang === "fr" ? (OFFICIAL_FR[c.official!.indicator] ?? c.official!.label) : c.official!.label.replace(/^./, (x) => x.toUpperCase()));
  return (
    <section className="gap" aria-labelledby="gap-h">
      <header className="sec-head"><h2 id="gap-h">{L("Ce qu'ils achètent vraiment.", "What they really buy.")}</h2><p>{L(`Achats en ligne sur trois mois, Union européenne. Eurostat, ${year}.`, `Online purchases over three months, European Union. Eurostat, ${year}.`)}</p>
        <p className="key"><span><i className="y" />{L("16-24 ans", "16-24")}</span><span><i className="a" />{L("tous les âges", "all ages")}</span></p></header>
      <ol ref={ref} className={seen ? "seen" : ""}>{rows.map((c, i) => { const o = c.official!, a = (o.all! / max) * 100, y = (o.young / max) * 100; return (
        <li key={o.indicator} style={{ "--i": i, "--a": `${a}%`, "--y": `${y}%`, "--c": WORLDS[c.sector].bg } as React.CSSProperties}>
          <Link to={`/c/${c.id}`}><span>{name(c)}</span><div className="rail"><i className="join" style={{ left: `${Math.min(a, y)}%`, width: `${Math.abs(y - a)}%` }} /><i className="all" /><i className="young" /></div><b>{pc(o.young, lang, 0)}</b><small>{pc(o.all, lang, 0)}</small></Link>
        </li>); })}</ol>
      <p className="note"><Link to="/markets">{L("Voir chaque pays sur la carte", "See every country on the map")}</Link></p>
    </section>
  );
}
