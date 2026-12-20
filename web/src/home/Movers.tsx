import { useState } from "react";
import { Link, nameOf, signed, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import type { Trend } from "../lib/types";
import { vars } from "../lib/worlds";
import { Thumb } from "../ui/Thumb";
import { Spark } from "../ui/charts";
import { Arrow } from "../hero/Hero";

/** Ranked by relative growth among subjects with enough history and confidence to be compared. */
export const ranked = (ts: Trend[], up: boolean) => ts.filter((t) => t.relative_g13 != null && t.confidence >= 45 && (up ? t.relative_g13 > 0 && t.stage !== "buzz" : t.relative_g13 < 0)).sort((a, b) => (up ? b.relative_g13! - a.relative_g13! : a.relative_g13! - b.relative_g13!));

export function Movers() {
  const { L, lang, data } = useApp();
  const [up, setUp] = useState(true);
  const [ref, seen] = useSeen<HTMLOListElement>();
  const list = ranked(data?.trends ?? [], up).slice(0, 8), max = Math.max(...list.map((t) => Math.abs(t.relative_g13!)), 1);
  return (
    <section className="movers" aria-labelledby="mv-h">
      <header className="sec-head"><h2 id="mv-h">{up ? L("Ce qui décolle.", "What takes off.") : L("Ce qui s'essouffle.", "What runs out of steam.")}</h2>
        <div className="switch" role="group" aria-label={L("Sens", "Direction")}><button type="button" aria-pressed={up} onClick={() => setUp(true)}>{L("Monte", "Rising")}</button><button type="button" aria-pressed={!up} onClick={() => setUp(false)}>{L("Retombe", "Falling")}</button></div></header>
      <ol ref={ref} key={String(up)} className={seen ? "seen" : ""}>{list.map((t, i) => (
        <li key={t.id} style={{ ...vars(t.sector), "--l": 0.34 + 0.66 * (Math.abs(t.relative_g13!) / max), "--i": i } as React.CSSProperties}>
          <Link to={`/trend/${t.id}`}><i className="bar3" aria-hidden /><Thumb id={t.id} cat={t.category} size={112} /><b>{nameOf(t, lang)}</b><Spark v={t.spark} w={150} h={44} /><strong>{signed(t.relative_g13, lang)}</strong></Link>
        </li>))}</ol>
      <Link to="/trends" className="big-btn">{L("Voir toutes les tendances", "See every trend")}<Arrow /></Link>
      <p className="note">{L("Intérêt du public en trois mois, saison retirée.", "Three months of public interest, season removed.")}</p>
    </section>
  );
}
