import { go, Link, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import { ORDER, vars } from "../lib/worlds";

/** Shops and platforms named in texts about young buyers. Counts of texts, said as such. */
export function Places() {
  const { L, lang, data } = useApp();
  const [ref, seen] = useSeen<HTMLDivElement>("0px 0px -20% 0px");
  const shops = data?.shops?.shops.slice(0, 7) ?? [], max = shops[0]?.docs ?? 1, sec = ORDER.filter((s) => (data?.shops?.docs[s] ?? 0) > 0);
  if (!shops.length) return null;
  return (
    <section className="places" style={vars("play")} aria-labelledby="pl-h">
      <header className="sec-head"><h2 id="pl-h">{L("Les enseignes dont on parle pour eux.", "The shops people name for them.")}</h2><p>{L("Nombre d'études et d'articles qui les citent. Pas des ventes.", "Number of studies and articles that name them. Not sales.")}</p></header>
      <div ref={ref} className={`shops ${seen ? "seen" : ""}`}>{shops.map((s, i) => (
        <button type="button" key={s.id} style={{ "--l": s.docs / max, "--i": i } as React.CSSProperties} onClick={() => go(s.kind === "brand" ? `/brands?b=${s.id}` : `/trend/${s.id}`)}>
          <b>{s.name}</b><span className="len"><i /><em>{s.docs}</em></span>
          <span className="cells" aria-hidden>{sec.map((k) => { const v = s.by[k] ?? 0; return <i key={k} title={`${data?.sectors.find((x) => x.id === k)?.[lang]} : ${v}`} style={{ ...vars(k), opacity: v ? 1 : 0.12, transform: `scale(${v ? 0.45 + 0.55 * Math.min(1, v / 8) : 0.3})` }} />; })}</span>
        </button>))}
        <div className="cells key" aria-hidden>{sec.map((k) => <span key={k}><i style={vars(k)} />{data?.sectors.find((x) => x.id === k)?.[lang]}</span>)}</div>
      </div>
      <p className="note"><Link to="/brands">{L("Voir toutes les marques", "See every brand")}</Link></p>
    </section>
  );
}
