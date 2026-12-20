export type Stage = "weak" | "emerging" | "growing" | "mature" | "niche" | "buzz" | "declining" | "unknown";
export type Market = "translating" | "late" | "present" | "interest_only" | "unmeasured";
export type Sector = "beauty" | "fashion" | "food" | "wellness" | "tech" | "play" | "home" | "mobility" | "apps";

export interface Commerce {
  id: string;
  growth: number | null;
  present: boolean;
  n: number;
  prior?: number;
  ranks?: Record<string, number>;
}
export interface Trend {
  id: string;
  name: string;
  name_fr: string;
  sector: Sector;
  category: string | null;
  image: string;
  origin: string;
  stage: Stage;
  why: string[];
  market: Market;
  market_why: string[];
  popularity: number;
  velocity: number | null;
  maturity: number | null;
  confidence: number;
  confidence_parts: Record<string, number>;
  families: Record<string, boolean>;
  curve: {
    weeks?: number; level?: number; position?: number; since_peak?: number; half_width?: number;
    g4?: number | null; g13?: number | null; g13_adj?: number | null; yoy?: number | null; acceleration?: number | null; z?: number;
  };
  relative_g13: number | null;
  talk: { rate: number; growth: number | null; yoy: number | null } | null;
  voice: { intent: number | null; fatigue: number | null; tone: number | null; sample: number };
  press: { d30: number; d90: number; publishers: number };
  commerce: Commerce[];
  commerce_growth: number | null;
  imports: string[];
  spark: number[];
  asof: string | null;
  watched?: boolean;
}
export interface Health {
  analyst: "api" | "cli" | "local";
  counts: { observations: number; documents: number; duplicates: number; vectors: number; chunks: number };
  analysis: { at: string } | null;
  worker: { current: { source: string; progress: string } | null; queue: string[] };
}
/** A figure published by a study, with the sentence it comes from. */
export interface Figure {
  label: string; value: number | null; unit: string; text: string; doc: number; publisher: string; url: string; title: string; date: string | null;
  en?: string; fr?: string;
}
export type Who = "teens" | "young" | "all";
export interface Category {
  id: string; sector: Sector; en: string; fr: string; heat: number | null; subjects: string[]; now: { name: string; name_fr: string; who: Who; en: string; fr: string; publisher: string; url: string; date: string; link: string | null }[]; rising: number; figure: Figure | null; figures: number;
  docs: number; young_docs: number; tiktok: number;
  official: { indicator: string; label: string; young: number; all: number | null; year: number; geo: string } | null;
}
export interface CategoryDetail extends Omit<Category, "figures" | "official"> {
  figures: Figure[];
  live: { kind: "music" | "books" | "apps" | "read"; day: string; countries: Record<string, { name: string; by?: string; url: string }[]> } | null;
  questions: { fr: string[]; en: string[] };
  shops: { kind: "brand" | "trend"; id: string; name: string; docs: number; lift: number }[];
  official: OfficialStat[];
  documents: { id: number; publisher: string; kind: string; url: string; title: string; excerpt: string; published_at: string | null; source: string }[];
  brands: { id: string; name: string; here: number; g13: number | null; spark: number[] }[];
}
export interface Shops { docs: Record<Sector, number>; shops: { kind: string; id: string; name: string; docs: number; by: Record<Sector, number> }[] }
export interface Overview {
  sectors: { id: Sector; en: string; fr: string }[];
  categories: Category[];
  shops: Shops;
  trends: Trend[];
  analysis: { at: string } | null;
  unseen: number;
  health: Health;
}
export interface Forecast {
  model: "flat" | "damped" | "seasonal";
  weeks: number;
  mid: number[];
  low: number[];
  high: number[];
  error_pct: number;
  skill: number;
  change_pct: number;
}
export interface Doc {
  id: number; publisher: string; kind: string; url: string; title: string; excerpt: string; published_at: string | null;
  engagement: number; central: boolean; meta: { intent?: boolean };
}
export interface OfficialStat {
  dataset: string; indicator: string; label: string; geo: string; year: number; young: number; all: number | null;
  from_year: number; from: number; unit: string; series: [number, number][];
}
export interface Opportunity {
  id: string; score: number; kind: "white_space" | "ride" | "crowded" | "explore"; demand: number; talk_growth: number | null; products: number | null;
  product_brands: number | null; listing_growth: number | null; brands_seen: number; intent: number | null; confidence: number; market: Market; stage: Stage;
}
export interface TrendDetail extends Trend {
  description: string; description_fr: string;
  wiki: Record<string, string>;
  weeks: string[];
  values: number[];
  forecast: Forecast | null;
  now: Category["now"];
  markets: Record<string, { level: number; g13: number; yoy: number | null; spark: number[] }>;
  signals: Record<string, Record<string, [string, number][]>>;
  related: { kind: "trend" | "brand"; id: string; name: string; count: number; lift: number }[];
  documents: Doc[];
  posts: Doc[];
  products: { latest: { name: string; brand: string; url: string; date: string; countries: string[] }[]; brands: { brand: string; n: number }[]; countries: [string, number][]; total: number };
  official: OfficialStat[];
  opportunity: Opportunity | null;
  verdicts: { date: string; stage: Stage }[];
  brief: (Brief & { lang: string; at: string }) | null;
}
export interface Item {
  id: string; kind: string; title: string; text: string; url: string; publisher: string; date: string | null; data: Record<string, unknown>;
}
export interface Verification {
  checked: number; supported: number; cited: string[]; issues: { sentence: string; reason: string; detail: string }[];
}
export interface Brief { text: string; evidence?: Item[]; verification?: Verification; mode: string; model: string }
export interface Brand {
  id: string; name: string; sector: Sector; articles: number; publishers: number; views: number | null; g13: number | null; yoy: number | null;
  spark: number[]; trends: { id: string; count: number; stage: Stage }[]; rising: number; gaps: string[]; gap_reliable: boolean;
}
export interface Discovery {
  id: string; name: string; title: string; lang: string; sector: Sector; description: string; countries: Record<string, number>; url: string;
  recent: number; base: number; ratio: number; spark: number[]; tracked: boolean;
}
export interface Source {
  id: string; name: string; family: string; role: string; role_fr: string; access: string; access_fr: string; limits: string; limits_fr: string; url: string;
  every_hours: number; blocked: string; blocked_fr: string; status: "ready" | "needs_key" | "import_only"; needs: string[];
  last: { status: string; finished_at: string | null; added: number; message: string } | null; last_ok: string | null;
}
