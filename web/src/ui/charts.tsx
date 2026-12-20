import { useEffect, useMemo, useRef, useState } from "react";
import { day, num, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";

export function useSize<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  const [w, setW] = useState(0);
  useEffect(() => {
    if (!ref.current) return;
    const ro = new ResizeObserver(([e]) => setW(e.contentRect.width));
    ro.observe(ref.current);
    return () => ro.disconnect();
  }, []);
  return [ref, w] as const;
}

export function Spark({ v, color = "currentColor", w = 120, h = 32, fill = false }: { v: number[]; color?: string; w?: number; h?: number; fill?: boolean }) {
  if (v.length < 2) return <svg width={w} height={h} aria-hidden />;
  const max = Math.max(...v, 1), min = Math.min(...v) * 0.9;
  const pts = v.map((x, i) => [(i / (v.length - 1)) * (w - 4) + 2, h - 3 - ((x - min) / (max - min || 1)) * (h - 6)]);
  const d = pts.map((p, i) => `${i ? "L" : "M"}${p[0].toFixed(1)} ${p[1].toFixed(1)}`).join("");
  return (
    <svg width={w} height={h} viewBox={`0 0 ${w} ${h}`} className="spark" aria-hidden>
      {fill && <path d={`${d}L${w - 2} ${h}L2 ${h}Z`} fill={color} opacity={0.14} />}
      <path d={d} fill="none" stroke={color} strokeWidth={2.5} strokeLinejoin="round" strokeLinecap="round" />
      <circle cx={pts.at(-1)![0]} cy={pts.at(-1)![1]} r={3.4} fill={color} />
    </svg>
  );
}

export interface Series { id: string; name: string; color: string; pts: [number, number][]; dash?: boolean; step?: boolean }
export interface Band { pts: [number, number, number][]; color: string }

const ticks = (max: number, n = 4) => {
  const raw = max / n, p = 10 ** Math.floor(Math.log10(raw || 1));
  const s = [1, 2, 2.5, 5, 10].map((k) => k * p).find((k) => k >= raw) ?? p;
  return Array.from({ length: Math.floor(max / s) + 1 }, (_, i) => i * s);
};

/** Time chart on one axis, with crosshair, tooltip and a table view. x is a timestamp. */
export function TimeChart({ series, band, height = 300, unit = "", now, caption, fmt, area }: {
  series: Series[]; band?: Band; height?: number; unit?: string; now?: number; caption: string; fmt?: (n: number) => string; area?: boolean;
}) {
  const { lang, L } = useApp();
  const [ref, w] = useSize<HTMLDivElement>();
  const [eye, seen] = useSeen<HTMLSpanElement>();
  const [at, setAt] = useState<number | null>(null);
  const [table, setTable] = useState(false);
  const f = fmt ?? ((n: number) => num(n, lang) + unit);
  const m = { l: 46, r: series.length > 1 ? 18 : 14, t: 14, b: 26 };
  const g = useMemo(() => {
    const all = series.flatMap((s) => s.pts);
    if (!all.length) return null;
    const xs = [...all.map((p) => p[0]), ...(band?.pts.map((p) => p[0]) ?? [])];
    const x0 = Math.min(...xs), x1 = Math.max(...xs);
    const top = Math.max(...all.map((p) => p[1]), ...(band?.pts.map((p) => p[2]) ?? [])) * 1.06 || 1;
    return { x0, x1, top };
  }, [series, band]);
  if (!g) return null;
  const X = (t: number) => m.l + ((t - g.x0) / (g.x1 - g.x0 || 1)) * (w - m.l - m.r);
  const Y = (v: number) => height - m.b - (v / g.top) * (height - m.t - m.b);
  const line = (p: [number, number][], step?: boolean) => p.map(([t, v], i) => (i ? (step ? `H${X(t).toFixed(1)}V${Y(v).toFixed(1)}` : `L${X(t).toFixed(1)} ${Y(v).toFixed(1)}`) : `M${X(t).toFixed(1)} ${Y(v).toFixed(1)}`)).join("");
  const span = g.x1 - g.x0, year = 365 * 864e5;
  const months: number[] = [];
  const d0 = new Date(g.x0);
  const stepM = span > 3 * year ? 12 : span > 1.6 * year ? 6 : span > 0.8 * year ? 3 : 1;
  for (let d = new Date(d0.getFullYear(), Math.ceil((d0.getMonth() + 1) / stepM) * stepM, 1); +d < g.x1; d = new Date(d.getFullYear(), d.getMonth() + stepM, 1)) months.push(+d);
  const near = (s: Series, t: number) => s.pts.reduce((a, b) => (Math.abs(b[0] - t) < Math.abs(a[0] - t) ? b : a));
  const move = (cx: number, left: number) => {
    const t = g.x0 + ((cx - left - m.l) / (w - m.l - m.r)) * span;
    setAt(t < g.x0 - span * 0.02 || t > g.x1 + span * 0.02 ? null : near(series.reduce((a, b) => (b.pts.length > a.pts.length ? b : a)), t)[0]);
  };
  const tipOf = at == null ? [] : series.map((s) => ({ s, p: near(s, at) })).filter(({ p }) => Math.abs(p[0] - at) < span * 0.04);
  const bandAt = at != null && band ? band.pts.find((p) => p[0] === at) : undefined;
  return (
    <figure className={`chart ${seen ? "seen" : ""}`} ref={ref}>
      <span ref={eye} className="eye" aria-hidden />
      {table ? (
        <div className="chart-table" style={{ maxHeight: height }}>
          <table>
            <thead><tr><th>Date</th>{series.map((s) => <th key={s.id}>{s.name}</th>)}</tr></thead>
            <tbody>
              {[...new Set(series.flatMap((s) => s.pts.map((p) => p[0])))].sort((a, b) => b - a).map((t) => (
                <tr key={t}><td>{day(new Date(t).toISOString(), lang)}</td>{series.map((s) => <td key={s.id}>{(() => { const p = s.pts.find((q) => q[0] === t); return p ? f(p[1]) : ""; })()}</td>)}</tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        w > 0 && (
          <svg width={w} height={height} role="img" aria-label={caption} tabIndex={0}
            onPointerMove={(e) => move(e.clientX, e.currentTarget.getBoundingClientRect().left)} onPointerLeave={() => setAt(null)}
            onKeyDown={(e) => {
              const p = series[0].pts, i = at == null ? p.length - 1 : p.findIndex((q) => q[0] === at);
              if (e.key === "ArrowLeft") setAt(p[Math.max(0, i - 1)][0]);
              if (e.key === "ArrowRight") setAt(p[Math.min(p.length - 1, i + 1)][0]);
            }}>
            {ticks(g.top).map((v) => <g key={v}><line x1={m.l} x2={w - m.r} y1={Y(v)} y2={Y(v)} className={v ? "grid" : "axis"} /><text x={m.l - 8} y={Y(v) + 4} textAnchor="end" className="tick">{f(v)}</text></g>)}
            {months.map((t) => <text key={t} x={X(t)} y={height - 6} textAnchor="middle" className="tick">{day(new Date(t).toISOString(), lang, stepM >= 12 ? { year: "numeric" } : { month: "short", year: "2-digit" })}</text>)}
            {band && <path d={`${band.pts.map((p, i) => `${i ? "L" : "M"}${X(p[0])} ${Y(p[2])}`).join("")}${[...band.pts].reverse().map((p) => `L${X(p[0])} ${Y(p[1])}`).join("")}Z`} fill={band.color} opacity={0.16} />}
            {area && series[0] && <path d={`${line(series[0].pts)}L${X(series[0].pts.at(-1)![0])} ${Y(0)}L${X(series[0].pts[0][0])} ${Y(0)}Z`} fill={series[0].color} opacity={0.1} />}
            {now && <g><line x1={X(now)} x2={X(now)} y1={m.t} y2={height - m.b} className="nowline" /><text x={X(now) - 6} y={m.t + 8} textAnchor="end" className="tick">{L("aujourd'hui", "today")}</text></g>}
            {series.map((s) => <path key={s.id} d={line(s.pts, s.step)} fill="none" stroke={s.color} strokeWidth={3} strokeLinejoin="round" strokeLinecap="round" strokeDasharray={s.dash ? "2 6" : undefined} className={s.dash ? "" : "draw"} pathLength={s.dash ? undefined : 1} />)}
            {at != null && <line x1={X(at)} x2={X(at)} y1={m.t} y2={height - m.b} className="cross" />}
            {tipOf.map(({ s, p }) => <circle key={s.id} cx={X(p[0])} cy={Y(p[1])} r={5} fill={s.color} stroke="var(--ground, #fff)" strokeWidth={2} />)}
          </svg>
        )
      )}
      {at != null && !table && tipOf.length > 0 && (
        <div className="tip" style={{ left: Math.min(Math.max(X(at) + 14, 0), Math.max(w - 220, 0)), top: 8 }}>
          <small>{day(new Date(at).toISOString(), lang)}</small>
          {tipOf.sort((a, b) => b.p[1] - a.p[1]).map(({ s, p }) => <span key={s.id}><i style={{ background: s.color }} /><b>{f(p[1])}</b> {s.name}</span>)}
          {bandAt && <span className="dim">{L("fourchette", "range")} {f(bandAt[1])} – {f(bandAt[2])}</span>}
        </div>
      )}
      <figcaption>
        {series.length > 1 && <span className="legend">{series.map((s) => <span key={s.id}><i style={{ background: s.color }} className={s.dash ? "dash" : ""} />{s.name}</span>)}</span>}
        <span className="cap">{caption}</span>
        <button type="button" className="textbtn" onClick={() => setTable(!table)} aria-pressed={table}>{table ? L("Voir la courbe", "Show chart") : L("Voir le tableau", "Show table")}</button>
      </figcaption>
    </figure>
  );
}

export function Bar({ v, max = 100, color = "currentColor" }: { v: number; max?: number; color?: string }) {
  return <span className="bar" aria-hidden><i style={{ width: `${Math.max(1.5, Math.min(100, (v / max) * 100))}%`, background: color }} /></span>;
}
