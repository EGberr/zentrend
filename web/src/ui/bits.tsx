import type { ReactNode } from "react";
import { marketHelp, marketName, stageHelp, stageName, useApp } from "../lib/core";
import type { Market, Sector, Stage } from "../lib/types";

/** Stage glyph: the shape of the curve itself, so the state never depends on colour. */
const CURVE: Record<Stage, string> = {
  weak: "M2 13h9l3-3 4-1", emerging: "M2 14c8 0 8-3 10-6s3-4 6-5", growing: "M2 12c5 0 9-3 16-8", mature: "M2 6c3-2 5 0 8 0s5-1 8 0",
  niche: "M2 12c3-1 5 0 8 0s5-1 8 0", buzz: "M2 14c4 0 4-11 7-11s2 10 9 11", declining: "M2 4c6 1 9 4 16 9", unknown: "M3 10h2M9 10h2M15 10h2",
};
export function StageTag({ s }: { s: Stage }) {
  const { lang } = useApp();
  return (
    <span className="stage-tag" title={stageHelp(s, lang)}>
      <svg viewBox="0 0 20 17" width="20" height="17" aria-hidden><path d={CURVE[s]} fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round" /></svg>
      {stageName(s, lang)}
    </span>
  );
}
export function MarketTag({ m }: { m: Market }) {
  const { lang } = useApp();
  return <span className={`mkt m-${m}`} title={marketHelp(m, lang)}>{marketName(m, lang)}</span>;
}
export const sectorName = (s: Sector, data: { sectors: { id: Sector; fr: string; en: string }[] } | null, lang: "fr" | "en") => data?.sectors.find((x) => x.id === s)?.[lang] ?? s;

export const Loading = ({ h = 300 }: { h?: number }) => {
  const { L } = useApp();
  return <div className="loading" style={{ minHeight: h }} role="status"><span />{L("Chargement", "Loading")}</div>;
};
export const Empty = ({ children }: { children: ReactNode }) => <p className="empty">{children}</p>;

