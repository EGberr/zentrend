import { useEffect, useState } from "react";
import { go, useApp, useLocation } from "../lib/core";
import { Asker } from "../ui/Asker";
import { Page } from "../ui/Page";
import { questions } from "./Home";

export default function Ask() {
  const { L } = useApp();
  const q0 = new URLSearchParams(useLocation().split("?")[1]).get("q");
  const [first, setFirst] = useState(q0);
  // The question leaves the address once taken, so a reload does not ask it again.
  useEffect(() => { if (q0) { setFirst(q0); go("/ask", true); } }, [q0]);
  return (
    <Page tone="food" title={L("Analyste", "Analyst")} intro={L("Une réponse courte. Chaque chiffre a sa source.", "A short answer. Every figure has its source.")}>
      <section className="ask"><Asker big first={first} starters={questions(L)} /></section>
    </Page>
  );
}
