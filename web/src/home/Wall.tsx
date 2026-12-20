import { useRef } from "react";
import { Link, signed, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import type { Category, Sector } from "../lib/types";
import { ORDER, vars } from "../lib/worlds";
import { byHeat } from "../hero/Host";

/** The width axis of the typeface carries the data: 60 for a 35 % fall, 92 for no move, 150 for a 40 % rise. */
export const wdthOf = (h: number | null) => (h == null ? 78 : Math.round(h >= 0 ? 92 + Math.min(1, h / 40) * 58 : 92 - Math.min(1, -h / 35) * 32));

export function Wall() {
  const { L, lang, data } = useApp();
  const float = useRef<HTMLImageElement>(null);
  const hover = (c: Category | null) => {
    const f = float.current; if (!f || !matchMedia("(hover: hover)").matches) return;
    if (c) f.src = `/goods/${c.id}.webp`;
    f.classList.toggle("on", !!c);
  };
  return (
    <section className="wall" aria-labelledby="wall-h" onPointerMove={(e) => { const f = float.current; if (f) f.style.translate = `${e.clientX}px ${e.clientY}px`; }}>
      <header className="sec-head"><h2 id="wall-h">{L("Plus le mot est large, plus ça monte.", "The wider the word, the faster it rises.")}</h2><p>{L("61 catégories. Intérêt du public sur trois mois.", "61 categories. Three months of public interest.")}</p></header>
      {ORDER.map((s) => <Strip key={s} s={s} name={data?.sectors.find((x) => x.id === s)?.[lang] ?? s} list={(data?.categories ?? []).filter((c) => c.sector === s).sort(byHeat)} hover={hover} />)}
      <img ref={float} className="float" alt="" aria-hidden src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7" />
    </section>
  );
}
function Strip({ s, name, list, hover }: { s: Sector; name: string; list: Category[]; hover: (c: Category | null) => void }) {
  const { lang } = useApp();
  const [ref, seen] = useSeen<HTMLDivElement>("0px 0px -22% 0px");
  return (
    <div ref={ref} className={`strip ${seen ? "seen" : ""}`} style={vars(s)}>
      <h3><Link to={`/trends?sector=${s}`}>{name}</Link></h3>
      <ul onPointerLeave={() => hover(null)}>{list.map((c, i) => (
        <li key={c.id} style={{ "--w": wdthOf(c.heat), "--i": i } as React.CSSProperties}><Link to={`/c/${c.id}`} onPointerEnter={() => hover(c)}><b>{c[lang]}</b>{c.heat != null && <small>{signed(c.heat, lang)}</small>}</Link></li>))}</ul>
    </div>
  );
}
