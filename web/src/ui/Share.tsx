import { useCount, useSeen } from "../lib/motion";
import { useApp } from "../lib/core";

/** Draws a share for what it is: so many people out of a hundred. A change is drawn as two lengths, before and after. */
export function Share({ value, unit }: { value: number; unit: string }) {
  const { L } = useApp();
  const [ref, seen] = useSeen<HTMLDivElement>("0px -8% -8% 0px");
  const n = useCount(value, seen, 1300);
  if (unit !== "%") return <div ref={ref} className={`grown ${seen ? "seen" : ""}`}><span><i style={{ "--l": 100 / Math.max(100, 100 + value) } as React.CSSProperties} />{L("avant", "before")}</span><span><i className="now" style={{ "--l": (100 + value) / Math.max(100, 100 + value) } as React.CSSProperties} />{L("après", "after")}</span></div>;
  return <div ref={ref} className="hundred" role="img" aria-label={L(`${Math.round(value)} personnes sur 100`, `${Math.round(value)} people out of 100`)}>{Array.from({ length: 100 }, (_, i) => <i key={i} className={i < Math.round(n) ? "on" : ""} />)}</div>;
}
