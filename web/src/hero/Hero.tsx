import { type ReactNode, useEffect, useLayoutEffect, useRef, useState } from "react";
import { calm, Link, signed, useApp } from "../lib/core";
import type { Sector } from "../lib/types";
import { vars, world } from "../lib/worlds";
import type { Engine, Spot } from "../stage/engine";
import { Fit } from "../ui/Fit";

export interface Props {
  ids: string[]; index: number; solo: boolean; sector: Sector; title: string; lift?: Record<string, number>; lead?: ReactNode; left: ReactNode; right?: ReactNode;
  tag?: (id: string) => { name: string; heat: number | null } | null; onIndex?: (i: number) => void; onOpen?: (id: string) => void; onTouch?: () => void; label: string;
}

/** The poster at the top of the home page, of every category and of every trend. It stays mounted while you move between them. */
export function Hero({ ids, index, solo, sector, title, lift, lead, left, right, tag, onIndex, onOpen, onTouch, label }: Props) {
  const { L, lang } = useApp();
  const canvas = useRef<HTMLCanvasElement>(null), root = useRef<HTMLElement>(null), flood = useRef<HTMLDivElement>(null), tags = useRef<HTMLDivElement>(null);
  const engine = useRef<Engine | null>(null);
  const [on, setOn] = useState(false), [bare, setBare] = useState(false);
  const cb = useRef({ onIndex, onOpen, onTouch });
  cb.current = { onIndex, onOpen, onTouch };
  const [box, setBox] = useState({ h: 300, small: false });
  const w = world(sector);

  useLayoutEffect(() => {
    const f = () => { const small = innerWidth < 760; setBox({ small, h: Math.round(small ? Math.min(innerHeight * 0.23, 200) : innerHeight * 0.5) }); };
    f(); addEventListener("resize", f);
    return () => removeEventListener("resize", f);
  }, []);
  useEffect(() => {
    let dead = false, e: Engine | null = null;
    Promise.all([import("../stage/engine"), document.fonts.load('900 60px "Anybody Variable"')]).then(([m]) => {
      if (dead || !canvas.current) return;
      try { e = engine.current = new m.Engine(canvas.current); } catch { setBare(true); return; }
      e.onIndex = (i) => cb.current.onIndex?.(i); e.onOpen = (id) => cb.current.onOpen?.(id); e.onTouch = () => cb.current.onTouch?.();
      e.onFrame = place;
      setOn(true);
    }).catch(() => setBare(true));
    return () => { dead = true; e?.dispose(); engine.current = null; };
  }, []);
  const place = (spots: Spot[]) => {
    if (!tags.current) return;
    for (const el of tags.current.children as unknown as HTMLElement[]) {
      const s = spots.find((x) => x.id === el.dataset.id);
      const o = s ? Math.min(1, Math.max(0, Math.abs(s.d) - 0.45) * 3) : 0;
      el.style.opacity = String(o); el.style.visibility = o < 0.05 ? "hidden" : "visible";
      if (s) el.style.transform = `translate(${s.x.toFixed(1)}px,${(s.y + 8).toFixed(1)}px) translateX(-50%)`;
    }
  };
  useEffect(() => { if (on) engine.current?.set({ ids, index, solo, tint: w.bg }, lift); }, [on, ids, index, solo, w.bg, lift]);

  // A new world floods in from the object.
  const ground = useRef(w.bg);
  useLayoutEffect(() => {
    const el = root.current;
    if (!el || !flood.current) return;
    document.querySelector('meta[name="theme-color"]')?.setAttribute("content", w.bg);
    document.documentElement.style.setProperty("--navink", w.ink);
    if (ground.current === w.bg || calm()) { ground.current = w.bg; el.style.backgroundColor = w.bg; return; }
    ground.current = w.bg;
    const d = document.createElement("i"), at = solo && !box.small ? "77% 46%" : "50% 46%";
    d.style.backgroundColor = w.bg;
    flood.current.append(d);
    const a = d.animate([{ clipPath: `circle(0% at ${at})` }, { clipPath: `circle(125% at ${at})` }], { duration: 760, easing: "cubic-bezier(.6,0,.15,1)", fill: "forwards" });
    const end = () => { el.style.backgroundColor = w.bg; d.remove(); };
    a.onfinish = end; a.oncancel = end;
  }, [w.bg, w.ink, solo, box.small]);

  const n = ids.length, near = solo ? [] : Array.from({ length: Math.min(n, 11) }, (_, k) => ids[(index + k - 5 + n * 2) % n]);
  return (
    <section ref={root} className={`hero ${solo ? "solo" : "shelf"}`} style={{ ...vars(sector), backgroundColor: ground.current }} aria-label={label}>
      <div ref={flood} className="flood" aria-hidden />
      <div className="hero-name"><Fit text={title} height={box.h} as={solo ? "h1" : "h2"} /></div>
      {bare ? <img className="hero-still" src={`/goods/${ids[index]}.webp`} alt="" /> : (
        <canvas ref={canvas} className="stage" tabIndex={0} role={solo ? "img" : "slider"} aria-label={solo ? L(`${title}, objet 3D. Fais-le tourner.`, `${title}, 3D object. Spin it.`) : L("Étagère des catégories. Flèches pour parcourir, Entrée pour ouvrir.", "Shelf of categories. Arrows to browse, Enter to open.")}
          {...(solo ? {} : { "aria-valuemin": 1, "aria-valuemax": n, "aria-valuenow": index + 1, "aria-valuetext": title })}
          onPointerDown={(e) => { if (e.button) return; e.currentTarget.setPointerCapture(e.pointerId); engine.current?.down(e.clientX, e.clientY); }}
          onPointerMove={(e) => engine.current?.moveTo(e.clientX, e.clientY)} onPointerUp={(e) => engine.current?.up(e.clientX, e.clientY)} onPointerCancel={(e) => engine.current?.up(e.clientX, e.clientY)}
          onKeyDown={(e) => { if (solo) return; if (e.key === "ArrowRight" || e.key === "ArrowLeft") { e.preventDefault(); onTouch?.(); engine.current?.step(e.key === "ArrowRight" ? 1 : -1); } if (e.key === "Enter") onOpen?.(ids[index]); }} />
      )}
      <div ref={tags} className="tags3d" aria-hidden>{!solo && tag && near.map((id) => { const t = tag(id); return t && <span key={id} data-id={id}>{t.name}{t.heat != null && <b>{signed(t.heat, lang)}</b>}</span>; })}</div>
      {lead && <div className="hero-lead">{lead}</div>}
      <div className="hero-left" key={title}>{left}</div>
      {right && <div className="hero-right">{right}</div>}
      {!solo && <div className="hero-arrows"><button type="button" aria-label={L("Catégorie précédente", "Previous category")} onClick={() => { onTouch?.(); engine.current?.step(-1); }}><Arrow flip /></button><button type="button" aria-label={L("Catégorie suivante", "Next category")} onClick={() => { onTouch?.(); engine.current?.step(1); }}><Arrow /></button></div>}
    </section>
  );
}
export const Arrow = ({ flip }: { flip?: boolean }) => <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="square" aria-hidden style={flip ? { transform: "scaleX(-1)" } : undefined}><path d="M3 12h17M13 4.5 20.5 12 13 19.5" /></svg>;

/** A published figure in display type, with its sentence and its source. */
export function Stat({ label, text, publisher, url }: { label: string; text: string; publisher: string; url: string }) {
  return (
    <div className="stat"><strong>{label}</strong><p>{text}<a href={url} target="_blank" rel="noreferrer">{publisher}</a></p></div>
  );
}
export const Open = ({ to, children }: { to: string; children: ReactNode }) => <Link to={to} className="big-btn">{children}<Arrow /></Link>;
