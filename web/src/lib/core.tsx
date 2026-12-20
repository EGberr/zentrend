import { createContext, type ReactNode, useCallback, useContext, useEffect, useRef, useState, useSyncExternalStore } from "react";
import type { Category, Market, Overview, Sector, Stage, Trend } from "./types";

/* ── language ─────────────────────────────────────────────────────────────── */
export type Lang = "fr" | "en";
interface Ctx {
  lang: Lang;
  setLang: (l: Lang) => void;
  L: <T>(fr: T, en: T) => T;
  data: Overview | null;
  error: boolean;
  byId: Map<string, Trend>;
  cats: Map<string, Category>;
  reload: () => void;
}
const AppCtx = createContext<Ctx | null>(null);
export const useApp = () => {
  const c = useContext(AppCtx);
  if (!c) throw new Error("outside provider");
  return c;
};
export const nameOf = (t: { name: string; name_fr?: string }, lang: Lang) => (lang === "fr" && t.name_fr ? t.name_fr : t.name);

export function AppProvider({ children }: { children: ReactNode }) {
  const [lang, set] = useState<Lang>(() => (localStorage.getItem("zt-lang") as Lang) || (navigator.language.startsWith("fr") ? "fr" : "en"));
  const { data, error, reload } = useApi<Overview>("/api/overview");
  const setLang = (l: Lang) => {
    localStorage.setItem("zt-lang", l);
    set(l);
  };
  useEffect(() => void (document.documentElement.lang = lang), [lang]);
  // Collection runs in the background: refresh quietly while it works, rarely otherwise.
  const busy = !!data?.health.worker.current || !!data?.health.worker.queue.length;
  useEffect(() => {
    const id = setInterval(() => document.visibilityState === "visible" && reload(), busy ? 20_000 : 300_000);
    return () => clearInterval(id);
  }, [busy, reload]);
  const byId = new Map((data?.trends ?? []).map((t) => [t.id, t]));
  const cats = new Map((data?.categories ?? []).map((c) => [c.id, c]));
  return <AppCtx value={{ cats, lang, setLang, L: (f, e) => (lang === "fr" ? f : e), data, error: !!error, byId, reload }}>{children}</AppCtx>;
}

/* ── data ─────────────────────────────────────────────────────────────────── */
const cache = new Map<string, unknown>();
export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const r = await fetch(path, init);
  if (!r.ok) throw new Error((await r.json().catch(() => null))?.detail ?? `HTTP ${r.status}`);
  return r.json() as Promise<T>;
}
export const send = <T,>(path: string, method: string, body?: unknown) =>
  api<T>(path, { method, headers: body ? { "content-type": "application/json" } : undefined, body: body ? JSON.stringify(body) : undefined });

/** Shows the cached answer at once, then revalidates. */
export function useApi<T>(path: string | null) {
  const [state, setState] = useState<{ path: string | null; data: T | null; error: string | null }>(() => ({ path, data: path ? ((cache.get(path) as T) ?? null) : null, error: null }));
  const live = useRef(path);
  live.current = path;
  const load = useCallback(() => {
    if (!path) return;
    api<T>(path).then(
      (d) => {
        cache.set(path, d);
        if (live.current === path) setState({ path, data: d, error: null });
      },
      (e: Error) => live.current === path && setState((s) => ({ path, data: s.path === path ? s.data : null, error: e.message })),
    );
  }, [path]);
  useEffect(load, [load]);
  const fresh = state.path === path;
  return { data: fresh ? state.data : path ? ((cache.get(path) as T) ?? null) : null, error: fresh ? state.error : null, reload: load };
}

/* ── router: History API. Transitions belong to the stage, which survives navigation ── */
const subs = new Set<() => void>();
export const here = () => location.pathname + location.search;
if (typeof window !== "undefined") window.addEventListener("popstate", () => subs.forEach((f) => f()));
export const useLocation = () => useSyncExternalStore((f) => (subs.add(f), () => subs.delete(f)), here);
export const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;

export function go(to: string, replace = false) {
  if (to === here()) return;
  const samePage = to.split("?")[0] === location.pathname;
  history[replace ? "replaceState" : "pushState"](null, "", to);
  if (!samePage) window.dispatchEvent(new Event("zt:top"));
  subs.forEach((f) => f());
}
export function Link({ to, children, ...rest }: { to: string } & React.AnchorHTMLAttributes<HTMLAnchorElement>) {
  return (
    <a
      href={to}
      {...rest}
      onClick={(e) => {
        rest.onClick?.(e);
        if (e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button) return;
        e.preventDefault();
        go(to);
      }}
    >
      {children}
    </a>
  );
}

/* ── vocabulary ───────────────────────────────────────────────────────────── */
export const SECTORS: Sector[] = ["beauty", "fashion", "food", "wellness", "tech", "play", "home", "mobility", "apps"];
export const INK = "#0d0d0f";
/** Fixed order for compared subjects, checked with the dataviz palette validator on white. */
export const SLOTS = ["#2b3bff", "#e0341f", "#0a8f4e", "#b5179e"];
export const STAGES: Stage[] = ["weak", "emerging", "growing", "mature", "niche", "buzz", "declining", "unknown"];
const STAGE_NAME: Record<Stage, [string, string, string, string]> = {
  weak: ["Signal faible", "Weak signal", "Petit volume, hausse au-delà du bruit habituel.", "Small volume, rising beyond its usual noise."],
  emerging: ["Émergente", "Emerging", "Hausse nette sur trois mois, tendance encore jeune.", "Clear rise over three months, trend still young."],
  growing: ["En croissance", "Growing", "Déjà visible, et encore en hausse.", "Already visible, and still rising."],
  mature: ["Mature", "Mature", "Large audience, niveau stable.", "Large audience, steady level."],
  niche: ["Niche stable", "Stable niche", "Petite audience, niveau stable.", "Small audience, steady level."],
  buzz: ["Buzz retombé", "Faded buzz", "Pic court, puis moins de la moitié de l'attention.", "A short peak, then less than half the attention."],
  declining: ["En recul", "Declining", "Sous son niveau de l'an dernier, sans reprise.", "Below last year's level, no recovery."],
  unknown: ["Historique trop court", "Too little history", "Pas assez de semaines pour conclure.", "Not enough weeks to conclude."],
};
const MARKET_NAME: Record<Market, [string, string, string, string]> = {
  translating: ["Se traduit en offre", "Turning commercial", "L'attention tient et un signal commercial monte.", "Attention holds and a commercial signal is rising."],
  late: ["Offre à contretemps", "Supply arriving late", "L'offre accélère alors que l'attention baisse.", "Supply accelerates while attention falls."],
  present: ["Offre installée", "Supply in place", "Des produits existent, sans accélération du signal commercial.", "Products exist, but the commercial signal is not accelerating."],
  interest_only: ["Intérêt seul", "Interest only", "Signal commercial mesuré, et absent.", "A commercial signal was looked for and is absent."],
  unmeasured: ["Non mesuré", "Not measured", "Aucune source commerciale ne couvre ce sujet : rien à conclure sur les ventes.", "No commercial source covers this subject: nothing can be said about sales."],
};
export const stageName = (s: Stage, l: Lang) => STAGE_NAME[s][l === "fr" ? 0 : 1];
export const stageHelp = (s: Stage, l: Lang) => STAGE_NAME[s][l === "fr" ? 2 : 3];
const WHY: Record<string, [string, string]> = {
  rising_quarter: ["en hausse sur 13 semaines", "up over 13 weeks"], above_last_year: ["au-dessus de l'an dernier", "above last year"], below_last_year: ["sous l'an dernier", "below last year"],
  still_small: ["audience encore petite", "still a small audience"], new_subject: ["sujet récent", "recent subject"], recent_jump: ["saut sur quatre semaines", "jump over four weeks"],
  short_peak: ["pic court", "short peak"], fell_below_half: ["retombé sous la moitié du pic", "fell below half of the peak"], stable: ["stable", "stable"], small_audience: ["petite audience", "small audience"],
  large_audience: ["large audience", "large audience"], under_12_weeks: ["pas assez d'historique exploitable", "not enough usable history"], conversation_only: ["conversation seule, sans courbe Wikipédia fiable", "conversation only, no reliable Wikipedia curve"],
};
/** The measured facts behind a verdict. */
export const whyText = (codes: string[], l: Lang) => codes.map((c) => WHY[c]?.[l === "fr" ? 0 : 1]).filter(Boolean).join(", ");
export const marketName = (m: Market, l: Lang) => MARKET_NAME[m][l === "fr" ? 0 : 1];
export const marketHelp = (m: Market, l: Lang) => MARKET_NAME[m][l === "fr" ? 2 : 3];
export const RISING: Stage[] = ["weak", "emerging", "growing"];

/* ── numbers ──────────────────────────────────────────────────────────────── */
export const num = (n: number, l: Lang) => new Intl.NumberFormat(l, { notation: n >= 10_000 ? "compact" : "standard", maximumFractionDigits: n < 10 ? 1 : n >= 10_000 ? 1 : 0 }).format(n);
export const signed = (n: number | null | undefined, l: Lang) =>
  n == null ? "n/a" : `${n > 0 ? "+" : n < 0 ? "−" : ""}${new Intl.NumberFormat(l, { maximumFractionDigits: 0 }).format(Math.abs(n))} %`.replace(" %", l === "fr" ? "\u202f%" : "%");
export const day = (iso: string, l: Lang, o: Intl.DateTimeFormatOptions = { day: "numeric", month: "short", year: "numeric" }) => new Intl.DateTimeFormat(l, o).format(new Date(iso));
export function ago(iso: string, l: Lang) {
  const h = (Date.now() - +new Date(iso)) / 3.6e6;
  const f = new Intl.RelativeTimeFormat(l, { numeric: "auto" });
  return h < 1 ? f.format(-Math.max(1, Math.round(h * 60)), "minute") : h < 36 ? f.format(-Math.round(h), "hour") : f.format(-Math.round(h / 24), "day");
}

/** A percentage that is already on a 0-100 scale. */
export const pc = (n: number | null | undefined, l: Lang, d = 1) => (n == null ? "n/a" : `${n.toLocaleString(l, { maximumFractionDigits: d })}${l === "fr" ? "\u202f%" : "%"}`);

/** French labels of Eurostat and BLS items. */
export const OFFICIAL_FR: Record<string, string> = {
  I_BCBW: "Cosmétiques et beauté", I_BCLOT1: "Vêtements, chaussures, accessoires", I_BFDS: "Courses alimentaires", I_BFDR: "Livraison de repas", I_BMED1: "Médicaments et compléments", I_BSPG: "Articles de sport", I_BEEQU1: "Électronique et électroménager",
  I_BHARD1: "Ordinateurs, tablettes, téléphones", I_BGAMES2: "Jeux à télécharger", I_BTICK2: "Billets de spectacle", I_BBOOKNLG: "Livres et magazines papier", I_BFURN1: "Meubles et décoration", I_BMUSS2: "Abonnement musique", I_BFLMS2: "Abonnement vidéo", I_BHLFTS2: "Abonnement santé ou forme",
  APPAREL: "Habillement", FOOTWEAR: "Chaussures", PERSCARE: "Soins personnels", FOODHOME: "Alimentation à domicile", FOODAWAY: "Restauration", ALCBEVG: "Alcool", ENTRTAIN: "Loisirs", HHFURNSH: "Équipement de la maison",
};
