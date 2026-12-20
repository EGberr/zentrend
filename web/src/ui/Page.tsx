import { type ReactNode, useLayoutEffect } from "react";
import { Link, useApp } from "../lib/core";
import type { Sector } from "../lib/types";
import { vars, world } from "../lib/worlds";
import { Fit } from "./Fit";

/** Frame of the tool pages: a poster title on its own colour, one sentence, then the tool. */
export function Page({ title, intro, aside, tone, children }: { title: string; intro?: ReactNode; k?: unknown; aside?: ReactNode; tone: Sector; children: ReactNode }) {
  const w = world(tone);
  useLayoutEffect(() => {
    document.documentElement.style.setProperty("--navink", w.ink);
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", w.bg);
  }, [w]);
  return (
    <div className="page" style={vars(tone)}>
      <header className="poster"><i className="sweep" aria-hidden /><Fit text={title} height={innerWidth < 760 ? 150 : Math.min(300, innerHeight * 0.3)} as="h1" />{(intro || aside) && <div className="poster-row">{intro && <p>{intro}</p>}{aside}</div>}</header>
      {children}
    </div>
  );
}

/** Secondary material, closed by default so the page stays readable. */
export function More({ title, note, children, open }: { title: string; note?: string; children: ReactNode; open?: boolean }) {
  return <details className="more" open={open}><summary><b>{title}</b>{note && <span>{note}</span>}<i aria-hidden /></summary><div>{children}</div></details>;
}

export function Footer() {
  const { L, lang, data } = useApp();
  const asof = data?.trends.find((t) => t.asof)?.asof;
  return (
    <footer className="foot">
      <Fit text="Zentrend" height={innerWidth < 760 ? 90 : innerHeight * 0.34} />
      <div><p>{L("Données publiques : études, presse, Wikimedia, Bluesky, Open Food Facts, Open Beauty Facts, Eurostat, BLS et boutiques d'applications.", "Public data: studies, press, Wikimedia, Bluesky, Open Food Facts, Open Beauty Facts, Eurostat, BLS and app stores.")}{asof && ` ${L("Courbes arrêtées au", "Curves up to")} ${new Date(asof).toLocaleDateString(lang)}.`}</p><Link to="/sources">{L("Sources et limites", "Sources and limits")}</Link></div>
    </footer>
  );
}
