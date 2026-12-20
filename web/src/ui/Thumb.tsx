import { GOOD_IDS } from "../lib/goods";

/** Photograph of a modelled object: the trend's own when it has one, else its category's. */
export const goodOf = (trend: string | null | undefined, category?: string | null) => (trend && GOOD_IDS.has(trend) ? trend : category && GOOD_IDS.has(category) ? category : null);
export function Thumb({ id, cat, size = 96 }: { id?: string | null; cat?: string | null; size?: number }) {
  const g = goodOf(id, cat);
  return g ? <img className="thumb" src={`/goods/${g}.webp`} width={size} height={size} alt="" loading="lazy" decoding="async" draggable={false} /> : null;
}
