import { useState } from "react";
import { go, Link, marketName, nameOf, num, pc, signed, SLOTS, useApi, useApp, useLocation } from "../lib/core";
import type { Trend, TrendDetail } from "../lib/types";
import { Empty, Loading, StageTag } from "../ui/bits";
import { type Series, TimeChart } from "../ui/charts";
import { Page } from "../ui/Page";

type Row = Trend & Pick<TrendDetail, "weeks" | "values" | "signals">;

export default function Compare() {
  const { L, lang, data } = useApp();
  const ids = (new URLSearchParams(useLocation().split("?")[1]).get("ids") ?? "matcha,hojicha,ube").split(",").filter(Boolean).slice(0, 4);
  const { data: d } = useApi<{ items: Row[] }>(ids.length ? `/api/compare?ids=${ids.join(",")}` : null);
  const [mode, setMode] = useState<"index" | "abs" | "talk">("index");
  const set = (x: string[]) => go(`/compare?ids=${x.join(",")}`, true);
  const items = d?.items ?? [];
  const series: Series[] = items.map((t, i) => {
    const color = SLOTS[ids.indexOf(t.id)] ?? SLOTS[i];
    if (mode === "talk") return { id: t.id, name: nameOf(t, lang), color, pts: (t.signals.bsky_rate?.world ?? []).map(([a, v]) => [+new Date(a), v]) };
    const v = t.values.map((_, k) => { const w = t.values.slice(Math.max(0, k - 3), k + 1); return w.reduce((a, b) => a + b, 0) / w.length; });
    const from = Math.max(0, v.length - 104), top = Math.max(...v.slice(from), 1);
    return { id: t.id, name: nameOf(t, lang), color, pts: v.slice(from).map((x, k) => [+new Date(t.weeks[from + k]), mode === "index" ? (100 * x) / top : x]) };
  });
  const rows: [string, (t: Row) => React.ReactNode][] = [
    [L("Stade", "Stage"), (t) => <StageTag s={t.stage} />], [L("Vitesse", "Velocity"), (t) => t.velocity ?? "n/a"], [L("Curiosité, 13 sem.", "Curiosity, 13 wks"), (t) => signed(t.curve.g13, lang)], [L("Sur un an", "In a year"), (t) => signed(t.curve.yoy, lang)],
    [L("Posts par jour (Bluesky)", "Posts a day (Bluesky)"), (t) => (t.talk ? num(t.talk.rate, lang) : "n/a")], [L("Intention d'achat dans les posts", "Purchase intent in posts"), (t) => (t.voice.intent == null ? "n/a" : pc(t.voice.intent, lang))],
    [L("Nouveaux produits, 1 an", "New products, 1 yr"), (t) => signed(t.commerce.find((c) => c.id === "listings")?.growth, lang)], [L("Lecture commerciale", "Commercial reading"), (t) => marketName(t.market, lang)], [L("Confiance", "Confidence"), (t) => t.confidence],
  ];
  return (
    <Page tone="tech" title={L("Comparer", "Compare")} intro={L("Jusqu'à quatre tendances sur la même courbe.", "Up to four trends on the same chart.")}>
      <section className="band">
        <div className="chips">
          {ids.map((id, i) => { const t = data?.trends.find((x) => x.id === id); return t && <button type="button" key={id} aria-pressed onClick={() => set(ids.filter((x) => x !== id))} aria-label={L(`Retirer ${nameOf(t, lang)}`, `Remove ${nameOf(t, lang)}`)}><i className="dot" style={{ background: SLOTS[i] }} />{nameOf(t, lang)} ×</button>; })}
          {ids.length < 4 && <select value="" aria-label={L("Ajouter un sujet", "Add a subject")} onChange={(e) => set([...ids, e.target.value])}><option value="">{L("Ajouter un sujet", "Add a subject")}</option>{[...(data?.trends ?? [])].filter((t) => !ids.includes(t.id)).sort((a, b) => nameOf(a, lang).localeCompare(nameOf(b, lang))).map((t) => <option key={t.id} value={t.id}>{nameOf(t, lang)}</option>)}</select>}
        </div>
        {!ids.length ? <Empty>{L("Ajoute au moins un sujet.", "Add at least one subject.")}</Empty> : !d ? <Loading /> : (
          <>
            <div className="seg" role="group">{([["index", L("Forme de la courbe", "Curve shape")], ["abs", L("Volumes", "Volumes")], ["talk", L("Conversation", "Conversation")]] as const).map(([k, n]) => <button type="button" key={k} aria-pressed={mode === k} onClick={() => setMode(k)}>{n}</button>)}</div>
            <TimeChart series={series.filter((s) => s.pts.length)} height={380} caption={mode === "index" ? L("Vues Wikipédia, moyenne 4 semaines, 100 = pic de chaque sujet sur deux ans", "Wikipedia views, 4-week mean, 100 = each subject's two-year peak") : mode === "abs" ? L("Vues Wikipédia par semaine, moyenne 4 semaines, 6 langues", "Wikipedia views a week, 4-week mean, 6 languages") : L("Posts Bluesky par jour, estimés sur des échantillons de 100", "Bluesky posts a day, estimated from samples of 100")} />
            <div className="scroll"><table className="cmp"><thead><tr><th />{items.map((t) => <th key={t.id}><Link to={`/trend/${t.id}`}>{nameOf(t, lang)}</Link></th>)}</tr></thead><tbody>{rows.map(([n, f]) => <tr key={n}><th scope="row">{n}</th>{items.map((t) => <td key={t.id}>{f(t)}</td>)}</tr>)}</tbody></table></div>
          </>
        )}
      </section>
    </Page>
  );
}
