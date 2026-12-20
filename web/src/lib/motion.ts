import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import Lenis from "lenis";
import { useCallback, useEffect, useRef, useState } from "react";
import { calm } from "./core";

gsap.registerPlugin(ScrollTrigger);
export { gsap, ScrollTrigger };

let lenis: Lenis | null = null;
/** Scroll to an element through Lenis when it runs, so the two never fight. */
export function glide(el: Element | null, offset = -80) {
  if (!el) return;
  if (lenis) { lenis.resize(); lenis.scrollTo(el as HTMLElement, { offset }); }
  else scrollTo({ top: el.getBoundingClientRect().top + scrollY + offset, behavior: calm() ? "instant" : "smooth" });
}

/** One smooth scroll for the whole app, driven by the GSAP clock. */
export function useSmoothScroll() {
  useEffect(() => {
    // Data and images arrive after the first layout: recompute trigger positions when the page grows.
    let id = 0;
    const ro = new ResizeObserver(() => { clearTimeout(id); id = window.setTimeout(() => ScrollTrigger.refresh(), 160); });
    ro.observe(document.body);
    return () => { clearTimeout(id); ro.disconnect(); };
  }, []);
  useEffect(() => {
    if (calm() || matchMedia("(pointer: coarse)").matches) return;
    const l = (lenis = new Lenis({ lerp: 0.12, anchors: true }));
    const tick = (t: number) => l.raf(t * 1000);
    l.on("scroll", ScrollTrigger.update);
    gsap.ticker.add(tick);
    gsap.ticker.lagSmoothing(0);
    return () => { gsap.ticker.remove(tick); l.destroy(); lenis = null; };
  }, []);
}

/** Every page starts at the top, whoever drives the scroll. */
if (typeof window !== "undefined") window.addEventListener("zt:top", () => { lenis?.scrollTo(0, { immediate: true, force: true }); scrollTo({ top: 0, behavior: "instant" }); });

/** True once the element has entered the screen. Charts use it to draw themselves when they are seen. */
export function useSeen<T extends Element>(margin = "0px 0px -12% 0px") {
  const [seen, setSeen] = useState(() => calm());
  const io = useRef<IntersectionObserver | null>(null);
  // A callback ref, because most charts mount after the data and not with the component.
  const ref = useCallback((el: T | null) => {
    io.current?.disconnect();
    if (!el) return;
    io.current = new IntersectionObserver(([e]) => { if (e.isIntersecting) { setSeen(true); io.current?.disconnect(); } }, { rootMargin: margin });
    io.current.observe(el);
  }, [margin]);
  return [ref, seen] as const;
}

/** A number that counts up to its value when seen. */
export function useCount(to: number, go: boolean, ms = 1100) {
  const [v, set] = useState(() => (typeof window !== "undefined" && calm() ? to : 0));
  useEffect(() => {
    if (!go || calm()) { if (go) set(to); return; }
    const o = { v: 0 }, t = gsap.to(o, { v: to, duration: ms / 1000, ease: "power3.out", onUpdate: () => set(o.v) });
    return () => void t.kill();
  }, [to, go, ms]);
  return v;
}
