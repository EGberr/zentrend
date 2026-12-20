import { useMemo, useState } from "react";
import { go, nameOf, signed, stageName, useApp } from "../lib/core";
import { useSeen } from "../lib/motion";
import type { Trend } from "../lib/types";
import { ORDER, WORLDS } from "../lib/worlds";
import { Thumb } from "../ui/Thumb";
import { Spark, useSize } from "../ui/charts";

/** Pack circles along a row without overlap: each one slides to the nearest free height. */
export function swarm(items: { x: number; r: number }[], pad = 1.5): number[] {
  const order = items.map((_, i) => i).sort((a, b) => items[b].r - items[a].r), done: { x: number; y: number; r: number }[] = [], out = new Array<number>(items.length).fill(0);
  for (const i of order) {
    const { x, r } = items[i], near = done.filter((d) => Math.abs(d.x - x) < d.r + r + pad), tries = [0];
    for (const d of near) { const h = Math.sqrt(Math.max(0, (d.r + r + pad) ** 2 - (d.x - x) ** 2)); tries.push(d.y + h, d.y - h); }
    const y = tries.sort((a, b) => Math.abs(a) - Math.abs(b)).find((t) => near.every((d) => Math.hypot(d.x - x, d.y - t) >= d.r + r + pad - 0.01)) ?? 0;
    out[i] = y; done.push({ x, y, r });
  }
  return out;
}

/** Every tracked trend in one picture: a row per sector, growth from left to right, size for audience. */
export function Field() {
  const { L, lang, data } = useApp();
  const [ref, w] = useSize<HTMLDivElement>();
  const [eye, seen] = useSeen<HTMLDivElement>("0px 0px -25% 0px");
  const [tip, setTip] = useState<{ t: Trend; x: number; y: number } | null>(null);
  const small = w < 700, row = small ? 74 : 92, left = small ? 14 : 170, right = small ? 14 : 60, lo = -60, hi = 60;
  const X = (g: number) => left + ((Math.max(lo, Math.min(hi, g)) - lo) / (hi - lo)) * (w - left - right);
  const rows = useMemo(() => ORDER.map((s) => {
    const ts = (data?.trends ?? []).filter((t) => t.sector === s && t.relative_g13 != null), it = ts.map((t) => ({ x: X(t.relative_g13!), r: (small ? 3.2 : 4.5) + (t.popularity / 100) ** 1.4 * (small ? 6.5 : 12) }));
    const ys = swarm(it);
    return { s, dots: ts.map((t, i) => ({ t, ...it[i], y: ys[i] })), top: ts.reduce<Trend | null>((a, t) => (!a || t.relative_g13! > a.relative_g13! ? t : a), null) };
  }), [data, w, small]); // eslint-disable-line react-hooks/exhaustive-deps
  const H = rows.length * row + 46, none = (data?.trends ?? []).filter((t) => t.relative_g13 == null).length;
  return (
    <section className="field" aria-labelledby="field-h">
      <header className="sec-head"><h2 id="field-h">{L("Chaque tendance, à sa vraie place.", "Every trend, where it really stands.")}</h2><p>{L("À droite, ça monte. À gauche, ça retombe. Touche un point.", "Right, it rises. Left, it falls. Tap a dot.")}</p></header>
      <div ref={eye}><div ref={ref} className="swarm" onPointerLeave={() => setTip(null)}>
        {w > 0 && <svg width={w} height={H} role="group" aria-label={L("Évolution de chaque tendance par secteur", "Move of every trend, by sector")}>
          {[-60, -30, 0, 30, 60].map((g) => <g key={g}><line x1={X(g)} x2={X(g)} y1={26} y2={H - 12} className={g ? "grid" : "zero"} /><text x={X(g)} y={16} textAnchor="middle" className="tick">{g === 60 ? "≥\u202f" : g === -60 ? "≤\u202f" : ""}{g ? signed(g, lang) : L("comme les autres", "like the others")}</text></g>)}
          {rows.map(({ s, dots, top }, i) => { const cy = 34 + i * row + row / 2; return (
            <g key={s}>
              <text x={small ? left : left - 18} y={small ? cy - row / 2 + 12 : cy + 6} textAnchor={small ? "start" : "end"} className="rowname">{data?.sectors.find((x) => x.id === s)?.[lang]}</text>
              <line x1={left} x2={w - right} y1={cy} y2={cy} className="grid" />
              {dots.map(({ t, x, y, r }, k) => (
                <a key={t.id} href={`/trend/${t.id}`} aria-label={`${nameOf(t, lang)}, ${signed(t.relative_g13, lang)}`} onClick={(e) => { if (e.metaKey || e.ctrlKey) return; e.preventDefault(); go(`/trend/${t.id}`); }}
                  onPointerEnter={() => setTip({ t, x, y: cy + y })} onFocus={() => setTip({ t, x, y: cy + y })} onBlur={() => setTip(null)}
                  className={`dot ${tip && tip.t !== t ? "dim" : ""}`} style={{ transform: seen ? `translate(${x}px,${cy + y}px)` : `translate(${X(0)}px,${cy}px) scale(0)`, transitionDelay: seen ? `${(i * 60 + (k % 12) * 22)}ms` : "0ms" }}>
                  <circle r={Math.max(r + 5, 11)} fill="transparent" /><circle r={r} fill={WORLDS[s].bg} /></a>))}
              {top && !small && top.relative_g13! > 18 && <text className={`top ${seen ? "seen" : ""}`} x={Math.min(X(top.relative_g13!), w - right - 4)} y={cy - 24} textAnchor={X(top.relative_g13!) > w - 260 ? "end" : "start"}>{nameOf(top, lang)}</text>}
            </g>); })}
        </svg>}
        {tip && <div className="dot-tip" style={{ left: Math.max(4, Math.min(tip.x + 18, w - 270)), top: Math.max(0, tip.y - 60) }}><Thumb id={tip.t.id} cat={tip.t.category} size={64} /><div><b>{nameOf(tip.t, lang)}</b><span>{signed(tip.t.relative_g13, lang)} · {stageName(tip.t.stage, lang)}</span><Spark v={tip.t.spark} w={150} h={34} /></div></div>}
      </div></div>
      {none > 0 && <p className="note">{L(`Lectures Wikipédia, tous âges. ${none} tendances sans courbe fiable ne sont pas affichées.`, `Wikipedia reads, all ages. ${none} trends without a reliable curve are not shown.`)}</p>}
    </section>
  );
}
