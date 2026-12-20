import { useEffect, useMemo, useRef, useState } from "react";
import { useSize } from "./charts";

/** Width of one line at 100 px, at three points of the width axis of Anybody. */
const memo = new Map<string, [number, number, number]>();
let probe: HTMLSpanElement | null = null;
function measure(t: string): [number, number, number] {
  const hit = memo.get(t);
  if (hit) return hit;
  if (!probe) { probe = document.createElement("span"); probe.className = "fit-probe"; probe.ariaHidden = "true"; document.body.append(probe); }
  probe.textContent = t;
  const w = [50, 100, 150].map((s) => { probe!.style.fontVariationSettings = `"wdth" ${s}`; return probe!.getBoundingClientRect().width; }) as [number, number, number];
  memo.set(t, w);
  return w;
}
export interface FitLine { text: string; size: number; wdth: number }
const CAP = 0.76; // height of a capital, accent room included, against the font size

/** Break a name into the lines that fill a box best, then set each one to the exact width with the width axis. */
export function fitLines(text: string, W: number, H: number, m = measure): FitLine[] {
  const words = text.toUpperCase().replace(/,/g, "").split(/\s+/);
  let best: FitLine[] = [], top = -1;
  const cut = (from: number, left: number, acc: string[]): void => {
    if (from === words.length) {
      const n = acc.length, lines = acc.map((t) => {
        const [a0, b, c] = m(t), a = a0 + (b - a0) * 0.2, cap = H / n / CAP, size = Math.min(cap, (W * 100) / a), need = (W * 100) / size;
        const wdth = need >= c ? 150 : need <= b ? 60 + ((need - a) / Math.max(b - a, 1)) * 40 : 100 + ((need - b) / Math.max(c - b, 1)) * 50;
        return { text: t, size, wdth: Math.max(60, Math.min(150, wdth)), fill: Math.min(1, c / need) };
      });
      const score = lines.reduce((s, l) => s + l.size * l.fill, 0) - n * 4;
      if (score > top) { top = score; best = lines.map(({ text: t, size, wdth }) => ({ text: t, size, wdth })); }
      return;
    }
    if (!left) return;
    for (let i = from + 1; i <= words.length; i++) { const l = words.slice(from, i).join(" "); if (l !== "&" ) cut(i, left - 1, [...acc, l]); }
  };
  cut(0, Math.min(3, words.length), []);
  return best;
}

/** A name that always fills its box: short names stretch, long names tighten. */
export function Fit({ text, height, as: Tag = "span", className = "" }: { text: string; height: number; as?: "span" | "h1" | "h2"; className?: string }) {
  const [ref, w] = useSize<HTMLDivElement>();
  const [ready, setReady] = useState(false);
  useEffect(() => void document.fonts.load('900 100px "Anybody Variable"', text).then(() => setReady(true)), [text]);
  const lines = useMemo(() => (ready && w ? fitLines(text, w, height) : []), [ready, w, text, height]);
  const key = useRef(0);
  const last = useRef(text);
  if (last.current !== text) { last.current = text; key.current++; }
  return (
    <Tag className={`fit ${className}`} aria-label={text}>
      <span ref={ref} className="fit-box" aria-hidden style={{ minHeight: height }}>
        {lines.map((l, i) => <span key={`${key.current}-${i}`} className="fit-line" style={{ fontSize: l.size, height: l.size * CAP, "--w": l.wdth, "--i": i } as React.CSSProperties}><b>{l.text}</b></span>)}
      </span>
    </Tag>
  );
}
