import { Link, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import { vars } from "../lib/worlds";

/** The name of the moment of nine sectors, each read in a dated ranking. */
const PICK = ["video-games", "bags", "fragrance", "sweets", "smartphones", "collectibles", "gym", "home-decor", "shopping-apps"];
export function Now() {
  const { L, lang, cats } = useApp();
  const [ref, seen] = useSeen<HTMLOListElement>("0px 0px -20% 0px");
  const items = PICK.map((id) => cats.get(id)).filter((c) => c?.now?.length).map((c) => c!);
  if (items.length < 3) return null;
  return (
    <section className="today" aria-labelledby="td-h">
      <header className="sec-head"><h2 id="td-h">{L("En ce moment.", "Right now.")}</h2></header>
      <ol ref={ref} className={seen ? "seen" : ""}>{items.map((c, i) => (
        <li key={c.id} style={{ ...vars(c.sector), "--i": i } as React.CSSProperties}>
          <Link to={`/c/${c.id}`}><small>{c[lang]}</small><b>{lang === "fr" ? c.now[0].name_fr : c.now[0].name}</b><span>{c.now[0][lang]}</span></Link>
        </li>))}</ol>
    </section>
  );
}
