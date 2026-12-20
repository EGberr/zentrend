import { useLayoutEffect, useRef } from "react";
import { calm, Link, useApp } from "../lib/core";
import { gsap } from "../lib/motion";
import { ORDER, vars } from "../lib/worlds";
import { Share } from "../ui/Share";
import { Arrow } from "../hero/Hero";

/** One published figure per sector, on a track the page scroll moves sideways. */
const PICK = ["fragrance", "sneakers", "coffee-matcha", "gym", "smartphones", "books", "kitchen", "used-cars", "shopping-apps"];
export function Figures() {
  const { L, lang, data, cats } = useApp();
  const root = useRef<HTMLElement>(null), track = useRef<HTMLOListElement>(null);
  const items = PICK.map((id) => cats.get(id)).filter((c) => c?.figure).map((c) => c!).sort((a, b) => ORDER.indexOf(a.sector) - ORDER.indexOf(b.sector));
  const n = items.length;
  useLayoutEffect(() => {
    if (!root.current || !track.current || !n || calm() || matchMedia("(max-width: 900px), (pointer: coarse)").matches) return;
    const c = gsap.context(() => {
      const dist = () => track.current!.scrollWidth - innerWidth;
      gsap.to(track.current, { x: () => -dist(), ease: "none", scrollTrigger: { trigger: root.current, start: "top top", end: () => `+=${dist()}`, pin: true, scrub: 0.5, invalidateOnRefresh: true } });
      gsap.utils.toArray<HTMLElement>(".slab img").forEach((e) => gsap.fromTo(e, { rotate: -14 }, { rotate: 14, ease: "none", scrollTrigger: { trigger: root.current, start: "top top", end: () => `+=${dist()}`, scrub: 1 } }));
    }, root);
    return () => c.revert();
  }, [n, lang]);
  if (!data) return null;
  return (
    <section className="figures" ref={root} aria-labelledby="fig-h">
      <ol ref={track}>
        <li className="slab intro"><h2 id="fig-h">{L("Ce que les études ont compté.", "What the studies counted.")}</h2><p>{L("Un chiffre par secteur. Un point, une personne sur cent.", "One figure per sector. One dot, one person in a hundred.")}</p></li>
        {items.map((c) => (
          <li key={c.id} className="slab" style={vars(c.sector)}>
            <strong>{c.figure!.label}</strong>
            <p>{lang === "fr" ? c.figure!.fr : c.figure!.en}</p>
            {c.figure!.value != null && <Share value={c.figure!.value} unit={c.figure!.unit} />}
            <img src={`/goods/${c.id}.webp`} alt="" loading="lazy" draggable={false} />
            <footer><a href={c.figure!.url} target="_blank" rel="noreferrer">{c.figure!.publisher}</a><Link to={`/c/${c.id}`}>{c[lang]}<Arrow /></Link></footer>
          </li>))}
      </ol>
    </section>
  );
}
