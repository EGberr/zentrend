import { useState } from "react";
import { go, useApp } from "../lib/core";
import { vars } from "../lib/worlds";
import { Arrow } from "../hero/Hero";
import { Field } from "../home/Field";
import { Figures } from "../home/Figures";
import { Gap } from "../home/Gap";
import { Places } from "../home/Places";
import { Wall } from "../home/Wall";
import { Movers } from "../home/Movers";
import { Now } from "../home/Now";

export default function Home() {
  return <><Now /><Wall /><Movers /><Figures /><Field /><Places /><Gap /><AskBand /></>;
}
export const questions = (L: <T>(fr: T, en: T) => T) => L(
  ["À quoi joue la Gen Z en ce moment ?", "Quelles sneakers sont tendance pour Noël ?", "Quels produits de beauté sont viraux ?", "Combien dépense un jeune Français par mois ?", "La Gen Z achète-t-elle encore sur Shein ?", "Quel réseau social la Gen Z utilise le plus ?"],
  ["What is Gen Z playing right now?", "Which sneakers are trending this Christmas?", "Which beauty products are viral?", "How much does a young French adult spend a month?", "Does Gen Z still buy on Shein?", "Which social network does Gen Z use most?"],
);
function AskBand() {
  const { L, data } = useApp();
  const [q, setQ] = useState("");
  const send = (x: string) => x.trim().length > 2 && go(`/ask?q=${encodeURIComponent(x.trim())}`);
  return (
    <section className="askband" style={vars("beauty")} aria-labelledby="ask-h">
      <h2 id="ask-h">{L("Pose ta question. Les preuves suivent.", "Ask away. The proof follows.")}</h2>
      <form className="askbar" onSubmit={(e) => { e.preventDefault(); send(q); }}><input value={q} maxLength={600} onChange={(e) => setQ(e.target.value)} placeholder={L("Qu'est-ce qui remplace Labubu ?", "What replaces Labubu?")} aria-label={L("Ta question", "Your question")} /><button type="submit" aria-label={L("Demander", "Ask")}><Arrow /></button></form>
      <ul className="starters">{questions(L).slice(0, 4).map((s) => <li key={s}><button type="button" onClick={() => send(s)}>{s.replace(" ?", "\u00a0?")}</button></li>)}</ul>
      {data && <p className="meta">{L(`${data.health.counts.documents.toLocaleString("fr")} textes collectés.`, `${data.health.counts.documents.toLocaleString("en")} collected texts.`)}</p>}
    </section>
  );
}
