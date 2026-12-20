import { useEffect, useRef, useState } from "react";
import { Link, useApp, useLocation } from "../lib/core";
import type { Sector } from "../lib/types";
import { vars } from "../lib/worlds";
import { SearchDialog } from "./Search";

export function Nav() {
  const { L, lang, setLang, data } = useApp();
  const path = useLocation().split("?")[0];
  const [find, setFind] = useState(false), [menu, setMenu] = useState(false);
  const panel = useRef<HTMLDialogElement>(null);
  useEffect(() => setMenu(false), [path]);
  useEffect(() => { menu ? panel.current?.showModal() : panel.current?.close(); }, [menu]);
  useEffect(() => {
    const k = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key === "k") { e.preventDefault(); setFind((f) => !f); }
    };
    addEventListener("keydown", k);
    return () => removeEventListener("keydown", k);
  }, []);
  const bar = useRef<HTMLElement>(null);
  useEffect(() => {
    // Clear over the poster, then a white bar that leaves while reading and comes back as soon as you scroll up.
    let last = scrollY;
    const f = () => {
      const el = bar.current, hero = document.querySelector<HTMLElement>(".hero, .poster");
      if (!el) return;
      el.classList.toggle("solid", scrollY > (hero?.offsetHeight ?? 200) - 70);
      if (Math.abs(scrollY - last) > 6) { el.classList.toggle("away", scrollY > last && scrollY > 80); document.documentElement.classList.toggle("nav-in", !el.classList.contains("away")); last = scrollY; }
    };
    f(); addEventListener("scroll", f, { passive: true });
    return () => removeEventListener("scroll", f);
  }, [path]);
  const main: [string, string][] = [["/trends", L("Tendances", "Trends")], ["/brands", L("Marques", "Brands")], ["/markets", L("Marchés", "Markets")], ["/ask", L("Analyste", "Analyst")]];
  const all: [string, string, string, Sector][] = [
    ["/", L("Catégories", "Categories"), L("L'étagère, et tout ce qui se lit dessus", "The shelf, and everything you can read on it"), "beauty"],
    ["/trends", L("Tendances", "Trends"), L("Tout ce qui est suivi, les pistes à saisir, les découvertes", "Everything tracked, leads to act on, discoveries"), "play"],
    ["/ask", L("Analyste", "Analyst"), L("Une question, une réponse sourcée", "One question, one sourced answer"), "food"],
    ["/brands", L("Marques", "Brands"), L("Qui est associé à quoi, et qui manque un sujet", "Who is tied to what, and who is missing out"), "fashion"],
    ["/markets", L("Marchés", "Markets"), L("Pays par pays, avec les chiffres officiels", "Country by country, with official figures"), "apps"],
    ["/compare", L("Comparer", "Compare"), L("Deux à quatre tendances sur la même courbe", "Two to four trends on the same chart"), "tech"],
    ["/alerts", L("Alertes", "Alerts"), data?.unseen ? L(`${data.unseen} à lire`, `${data.unseen} unread`) : L("Ce qui a changé depuis ta dernière visite", "What changed since your last visit"), "mobility"],
    ["/sources", "Sources", L("D'où viennent les données, et leurs limites", "Where the data comes from, and its limits"), "home"],
  ];
  return (
    <>
      <a href="#main" className="skip">{L("Aller au contenu", "Skip to content")}</a>
      <header className="nav" ref={bar}>
        <Link to="/" className="logo" aria-label={L("Zentrend, accueil", "Zentrend, home")}>zentrend</Link>
        <nav aria-label={L("Principal", "Main")}>{main.map(([to, label]) => <Link key={to} to={to} aria-current={path === to ? "page" : undefined}>{label}</Link>)}</nav>
        <div className="nav-tools">
          <button type="button" onClick={() => setFind(true)} aria-label={L("Rechercher (commande K)", "Search (command K)")}><svg viewBox="0 0 20 20" width="19" height="19" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" aria-hidden><circle cx="8.8" cy="8.8" r="5.8" /><path d="m13.2 13.2 4.3 4.3" /></svg></button>
          <button type="button" onClick={() => setMenu(true)} aria-haspopup="dialog">Menu{!!data?.unseen && <i aria-label={L("alertes non lues", "unread alerts")} />}</button>
        </div>
      </header>
      <dialog ref={panel} className="menu" onClose={() => setMenu(false)} aria-label="Menu" data-lenis-prevent>
        <header><span className="logo">zentrend</span><button type="button" onClick={() => setMenu(false)}>{L("Fermer", "Close")}</button></header>
        <ul>{all.map(([to, label, note, tone], i) => <li key={to} style={{ ...vars(tone), "--i": i } as React.CSSProperties}><Link to={to} aria-current={path === to ? "page" : undefined} onClick={() => path === to && setMenu(false)}><b>{label}</b><span>{note}</span></Link></li>)}</ul>
        <button type="button" className="lang" onClick={() => setLang(lang === "fr" ? "en" : "fr")}>{lang === "fr" ? "Switch to English" : "Passer en français"}</button>
      </dialog>
      {find && <SearchDialog close={() => setFind(false)} />}
    </>
  );
}
