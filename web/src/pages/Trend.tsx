import { useMemo, useState } from "react";
import { ago, day, Link, marketHelp, marketName, nameOf, num, OFFICIAL_FR, pc, send, signed, SLOTS, stageName, useApi, useApp, whyText } from "../lib/core";
import { useAnswer } from "../lib/stream";
import type { TrendDetail } from "../lib/types";
import { vars } from "../lib/worlds";
import { Asker } from "../ui/Asker";
import { Empty, Loading } from "../ui/bits";
import { Spark, TimeChart } from "../ui/charts";
import { More } from "../ui/Page";
import { Thumb } from "../ui/Thumb";
import { AnswerMeta, Checked, EvidenceList, Prose } from "../ui/Prose";

const EDITION: Record<string, [string, string]> = { en: ["Anglais", "English"], fr: ["Français", "French"], de: ["Allemand", "German"], es: ["Espagnol", "Spanish"], it: ["Italien", "Italian"], ja: ["Japonais", "Japanese"] };
const IMPORTED = ["gt_interest", "tiktok_views", "ttshop_units", "sales_units", "yt_views", "reddit_rate"] as const;

/** First sentences of a description, up to about 240 characters. */
const lead = (d: string) => d.replace(/\s*\([^()]*(\([^()]*\)[^()]*)*\)/g, "").split(/(?<=[.。!?])\s+/).reduce((a, x) => (a && a.length + x.length > 240 ? a + "\u0000" : a.endsWith("\u0000") ? a : `${a} ${x}`.trim()), "").replace(/\u0000/g, "");

export default function TrendPage({ id }: { id: string }) {
  const { L, lang, data, byId, cats, reload: reloadAll } = useApp();
  const { data: t, error, reload } = useApi<TrendDetail>(`/api/trends/${id}`);
  const [span, setSpan] = useState(104);
  const hue = "var(--ink)";
  const chart = useMemo(() => {
    if (!t?.weeks.length) return null;
    const from = Math.max(0, t.weeks.length - span);
    const pts = t.values.slice(from).map((v, i) => [+new Date(t.weeks[from + i]), v] as [number, number]);
    const last = pts.at(-1)!;
    const f = t.forecast;
    const at = (i: number) => last[0] + (i + 1) * 7 * 864e5;
    return {
      now: last[0],
      series: [
        { id: "v", name: L("Vues par semaine", "Views a week"), color: hue, pts },
        ...(f ? [{ id: "f", name: L("Projection", "Projection"), color: "var(--ink)", dash: true, pts: [last, ...f.mid.map((v, i) => [at(i), v] as [number, number])] }] : []),
      ],
      band: f ? { color: "var(--ink)", pts: [[last[0], last[1], last[1]], ...f.mid.map((_, i) => [at(i), f.low[i], f.high[i]])] as [number, number, number][] } : undefined,
    };
  }, [t, span, L]);

  if (error && !t) return <section className="state"><h1>{L("Sujet inconnu.", "Unknown subject.")}</h1><Link to="/radar" className="btn">{L("Voir les tendances", "See the trends")}</Link></section>;
  if (!t) return <section className="state"><Loading h={500} /></section>;
  const c = t.curve;
  const desc = (lang === "fr" && t.description_fr.trim()) || t.description;
  const app = t.commerce.find((x) => x.id === "app_chart");
  const watch = async () => {
    const rules = (await (await fetch("/api/alerts")).json()).rules as { id: number; trend_id: string }[];
    const mine = rules.filter((r) => r.trend_id === id);
    if (mine.length) await Promise.all(mine.map((r) => send(`/api/alerts/${r.id}`, "DELETE")));
    else await send("/api/alerts", "POST", { trend_id: id, metric: "velocity", op: ">=", threshold: "70" });
    reloadAll();
  };
  const watched = data?.trends.find((x) => x.id === id)?.watched;
  const name = nameOf(t, lang), cat = cats.get(t.category ?? "");
  const mates = (cat?.subjects ?? []).filter((x) => x !== id).map((x) => byId.get(x)!).filter(Boolean).slice(0, 8);
  return (
    <article className="trend" style={vars(t.sector)}>
      <section className="tintro">
        {desc && <p className="what">{lead(desc)} <small>{L("Wikipédia en anglais, CC BY-SA", "Wikipedia, CC BY-SA")}</small></p>}
        <div><p className="verdict"><b>{stageName(t.stage, lang)}.</b> {t.why.length > 0 && `${L("Constaté :", "Observed:")} ${whyText(t.why, lang)}.`}</p>
          <div className="acts"><button type="button" className="btn" onClick={watch} aria-pressed={!!watched}>{watched ? L("Suivi, arrêter", "Watched, stop") : L("Suivre", "Watch")}</button><Link to={`/compare?ids=${[id, ...mates.slice(0, 2).map((m) => m.id)].join(",")}`}>{L("Comparer", "Compare")}</Link></div></div>
      </section>

      <section className="band">
        <header className="bhead"><h2>{L("La courbe.", "The curve.")}</h2>
          {c.g13 != null && <p>{L(`Curiosité du public : ${signed(c.g13, lang)} en trois mois`, `Public curiosity: ${signed(c.g13, lang)} in three months`)}{c.yoy != null && c.yoy < 1000 && L(`, ${signed(c.yoy, lang)} en un an`, `, ${signed(c.yoy, lang)} in a year`)}.</p>}</header>
        {chart ? <><div className="seg" role="group" aria-label={L("Période", "Period")}>{[[26, L("6 mois", "6 months")], [104, L("2 ans", "2 years")], [400, L("Tout", "All")]].map(([n, l]) => <button type="button" key={n} aria-pressed={span === n} onClick={() => setSpan(n as number)}>{l}</button>)}</div>
          <TimeChart key={span} {...chart} area height={380} caption={L("Vues Wikipédia par semaine, 6 langues. Curiosité du public, tous âges.", "Wikipedia views a week, 6 languages. Public curiosity, all ages.")} /></> : <Empty>{L("Ce sujet n'a pas d'article Wikipédia exploitable. Le verdict repose sur la conversation publique.", "This subject has no usable Wikipedia article. The verdict relies on public conversation.")}</Empty>}
        {t.forecast && <p className="note">{t.forecast.model === "flat"
          ? L(`Projection à 13 semaines : stable. Aucun modèle n'a fait mieux, sur le passé de cette courbe, que l'hypothèse « rien ne change » (erreur habituelle ${Math.round(t.forecast.error_pct)} %).`, `13-week projection: steady. On this curve's past, no model beat “nothing changes” (usual error ${Math.round(t.forecast.error_pct)}%).`)
          : L(`Projection à 13 semaines : ${signed(t.forecast.change_pct, lang)}. Erreur habituelle sur cette courbe : ${Math.round(t.forecast.error_pct)} %, soit ${Math.round(t.forecast.skill * 100)} % de mieux que « rien ne change ».`, `13-week projection: ${signed(t.forecast.change_pct, lang)}. Usual error on this curve: ${Math.round(t.forecast.error_pct)}%, ${Math.round(t.forecast.skill * 100)}% better than “nothing changes”.`)}</p>}
      </section>

      <section className="band sells">
        <header className="bhead"><h2>{L("Est-ce que ça se vend ?", "Does it sell?")}</h2>{t.now?.length ? <p><b>{t.now[0][lang]}.</b> <a href={t.now[0].url} target="_blank" rel="noreferrer">{t.now[0].publisher}</a>, {day(t.now[0].date, lang, { month: "long", year: "numeric" })}</p> : <p><b>{marketName(t.market, lang)}.</b> {marketHelp(t.market, lang)}</p>}</header>
            {t.signals.listings?.world ? (
              <>
                <TimeChart height={220} series={[{ id: "l", name: L("Nouveaux produits", "New products"), color: hue, step: true, pts: t.signals.listings.world.slice(0, -1).map(([d, v]) => [+new Date(d), v]) }]} caption={L("Nouveaux produits par mois, Open Food Facts ou Open Beauty Facts. De l'offre, pas des ventes.", "New products a month, Open Food Facts or Open Beauty Facts. Supply, not sales.")} />
                {t.products.brands.length > 0 && <><h3>{L("Marques les plus présentes", "Most present brands")}</h3><ul className="tags">{t.products.brands.map((b) => <li key={b.brand}>{b.brand} <small>{b.n}</small></li>)}</ul></>}
                {t.products.latest.length > 0 && <><h3>{L("Derniers produits repérés", "Latest products spotted")}</h3><ul className="found">{t.products.latest.slice(0, 5).map((p) => <li key={p.url}><a href={p.url} target="_blank" rel="noreferrer">{p.name}</a><small>{p.brand}</small><b>{day(p.date, lang, { day: "numeric", month: "short" })}</b></li>)}</ul></>}
                {t.products.countries.length > 0 && <p className="note">{L("Pays :", "Countries:")} {t.products.countries.map(([k, n]) => `${k.replace(/-/g, " ").replace(/(^| )[a-z]/g, (c) => c.toUpperCase())} ${n}`).join(", ")}</p>}
              </>
            ) : app ? (
              <ul className="found">{["us", "gb", "fr", "de", "es", "it"].map((g) => <li key={g}><span>{g.toUpperCase()}</span><small>{L("meilleur rang, classements gratuits", "best rank, free charts")}</small><b>{app.ranks?.[g] ? `#${app.ranks[g]}` : L("hors top 100", "not in top 100")}</b></li>)}</ul>
            ) : t.now?.length ? null : <Empty>{L("Aucune source commerciale ne couvre ce sujet. Importe un fichier de ventes dans Sources pour combler ce manque.", "No commercial source covers this subject. Import a sales file in Sources to fill the gap.")}</Empty>}

      </section>

      <Brief t={t} onSaved={reload} />

      <section className="band">
        <More title={L("Ce que les gens en disent", "What people say")} note={t.talk ? L(`${num(t.talk.rate, lang)} posts par jour sur Bluesky`, `${num(t.talk.rate, lang)} posts a day on Bluesky`) : undefined}>
            {t.signals.bsky_rate?.world?.length > 3 ? <TimeChart height={220} series={[{ id: "b", name: "Bluesky", color: hue, pts: t.signals.bsky_rate.world.map(([d, v]) => [+new Date(d), v]) }]} caption={L("Posts Bluesky par jour, estimés sur des échantillons de 100", "Bluesky posts a day, estimated from samples of 100")} /> : <Empty>{L("Pas encore assez de mesures.", "Not enough measurements yet.")}</Empty>}
            {t.voice.intent != null && (
              <dl className="voice">
                <div><dt>{L("disent acheter, vouloir acheter ou essayer", "say they buy, want to buy or try")}</dt><dd>{pc(t.voice.intent, lang)}</dd></div>
                <div><dt>{L("expriment de la lassitude", "express fatigue")}</dt><dd>{pc(t.voice.fatigue, lang)}</dd></div>
                <div><dt>{L("tonalité moyenne, de −1 à +1 (posts en anglais)", "average tone, −1 to +1 (posts in English)")}</dt><dd>{t.voice.tone?.toLocaleString(lang) ?? "n/a"}</dd></div>
              </dl>
            )}
            {t.voice.sample > 0 && <p className="note">{L(`Dernier échantillon : ${t.voice.sample} posts. Détection par mots-clés, à lire comme un ordre de grandeur.`, `Latest sample: ${t.voice.sample} posts. Keyword detection, read it as an order of magnitude.`)}</p>}
            <ul className="posts">{t.posts.slice(0, 3).map((p) => <li key={p.id}><a href={p.url} target="_blank" rel="noreferrer">{p.excerpt.slice(0, 220)}</a><small>Bluesky{p.published_at && `, ${day(p.published_at, lang)}`}{p.meta.intent && ` · ${L("intention d'achat", "purchase intent")}`}</small></li>)}</ul>
        </More>
        <More title={L("Dans la presse", "In the press")} note={L(`${t.press.d90} article${t.press.d90 > 1 ? "s" : ""} en 90 jours`, `${t.press.d90} article${t.press.d90 === 1 ? "" : "s"} in 90 days`)}>{t.documents.length ? <ul className="press">{t.documents.slice(0, 7).map((d) => <li key={d.id}><a href={d.url} target="_blank" rel="noreferrer">{d.title}</a><small>{d.publisher}{d.published_at && `, ${day(d.published_at, lang)}`}</small></li>)}</ul> : <Empty>{L("Aucun article collecté sur ce sujet.", "No article collected on this subject.")}</Empty>}</More>
        <More title={L("Vu avec", "Seen with")} note={L("Marques et sujets cités dans les mêmes articles", "Brands and subjects named in the same articles")}>{t.related.length ? <ul className="tags">{t.related.slice(0, 18).map((r) => <li key={r.kind + r.id}><Link to={r.kind === "brand" ? `/brands?b=${r.id}` : `/trend/${r.id}`} className={r.kind}>{r.kind === "trend" && byId.has(r.id) ? nameOf(byId.get(r.id)!, lang) : r.name} <small>{r.count}</small></Link></li>)}</ul> : <Empty>{L("Aucune association récurrente dans la presse collectée.", "No recurring association in the collected press.")}</Empty>}</More>
        {Object.keys(t.markets).length > 0 && <More title={L("Par langue", "By language")} note={L("Une langue n'est pas un pays", "A language is not a country")}><ul className="langs">{Object.entries(t.markets).sort((a, b) => b[1].g13 - a[1].g13).map(([g, m]) => <li key={g}><span>{EDITION[g]?.[lang === "fr" ? 0 : 1] ?? g}</span><Spark v={m.spark} color={hue} w={130} h={32} /><b>{signed(m.g13, lang)}</b><small>{num(m.level, lang)} {L("vues/sem.", "views/wk")}</small></li>)}</ul></More>}
        <More title={L("Repère officiel", "Official benchmark")} note={L("Le secteur, chez les jeunes uniquement", "The sector, young people only")}>{t.official.length ? <ul className="official">{t.official.slice(0, 4).map((o) => <li key={o.dataset + o.indicator}><b>{o.dataset === "bls" ? `$${num(o.young, lang)}` : `${num(o.young, lang)}${L("\u202f%", "%")}`}</b><div><span>{lang === "fr" ? (OFFICIAL_FR[o.indicator] ?? o.label) : o.label}</span><small>{o.dataset === "bls" ? L(`ménages américains de moins de 25 ans, par an, ${o.year}`, `US households under 25, a year, ${o.year}`) : L(`des 16-24 ans de l'UE, achat en ligne sur 3 mois, ${o.year}`, `of EU 16-24s, bought online within 3 months, ${o.year}`)}{o.all != null && ` · ${L("tous âges", "all ages")} ${o.dataset === "bls" ? `$${num(o.all, lang)}` : `${num(o.all, lang)}${L("\u202f%", "%")}`}`}</small></div></li>)}</ul> : <Empty>{L("Pas de statistique officielle pour ce secteur.", "No official statistic for this sector.")}</Empty>}</More>
        {IMPORTED.some((k) => t.signals[k]) && <More title={L("Tes imports et clés", "Your imports and keys")}>
            {IMPORTED.filter((k) => t.signals[k]).map((k) => <TimeChart key={k} height={200} series={Object.entries(t.signals[k]).slice(0, 4).map(([g, p], i) => ({ id: g, name: g, color: SLOTS[i], pts: p.map(([d, v]) => [+new Date(d), v] as [number, number]) }))} caption={{ gt_interest: "Google Trends (CSV), 0-100", tiktok_views: L("Vues TikTok (CSV)", "TikTok views (CSV)"), ttshop_units: L("Unités TikTok Shop (CSV)", "TikTok Shop units (CSV)"), sales_units: L("Ventes (CSV)", "Sales (CSV)"), yt_views: L("Vues YouTube, vidéos du mois", "YouTube views, videos of the month"), reddit_rate: L("Posts Reddit par jour", "Reddit posts a day") }[k]} />)}        </More>}
        <More title={L("Fiabilité de cette page", "How reliable this page is")} note={L(`Confiance ${t.confidence} sur 100`, `Confidence ${t.confidence} out of 100`)}>
          <dl className="facts">
            <div><dt>{L("Confiance", "Confidence")}</dt><dd>{t.confidence}<small>{L("Couverture", "Coverage")} {t.confidence_parts.coverage}/35, {L("historique", "history")} {t.confidence_parts.history}/25, {L("volume", "volume")} {t.confidence_parts.volume}/20, {L("accord", "agreement")} {t.confidence_parts.agreement}/20</small></dd></div>
            <div><dt>{L("Vitesse", "Velocity")}</dt><dd>{t.velocity ?? "n/a"}<small>{L("50 : évolue comme les autres sujets", "50: moves like other subjects")}</small></dd></div>
            <div><dt>{L("Popularité", "Popularity")}</dt><dd>{t.popularity}<small>{L("rang parmi les sujets suivis", "rank among tracked subjects")}</small></dd></div>
            <div><dt>{L("Maturité", "Maturity")}</dt><dd>{t.maturity ?? "n/a"}<small>{L("ancienneté, taille et stabilité", "age, size and steadiness")}</small></dd></div>
          </dl>
          {t.verdicts.length > 1 && <p className="note">{L("Verdicts passés :", "Past verdicts:")} {t.verdicts.slice(-8).map((v) => `${day(v.date, lang, { day: "numeric", month: "short" })} ${stageName(v.stage, lang)}`).join(", ")}</p>}
        </More>
      </section>
      {mates.length > 0 && <section className="mates"><h2>{L("Dans la même catégorie.", "In the same category.")} {cat && <Link to={`/c/${cat.id}`}>{cat[lang]}</Link>}</h2><ul>{mates.map((m) => <li key={m.id}><Link to={`/trend/${m.id}`}><Thumb id={m.id} cat={m.category} size={84} /><b>{nameOf(m, lang)}</b><Spark v={m.spark} w={110} h={34} /><span>{m.relative_g13 == null ? stageName(m.stage, lang) : signed(m.relative_g13, lang)}</span></Link></li>)}</ul></section>}
      <section className="cat-ask"><h2>{L("Une question précise ?", "A precise question?")}</h2><Asker place={`t-${id}`} trend={id} category={t.category ?? undefined} starters={L([`Pourquoi la Gen Z s'intéresse à « ${name} » ?`, `« ${name} » : effet de mode ou vraie demande ?`, `Quelles marques sont déjà sur « ${name} » ?`], [`Why does Gen Z care about “${name}”?`, `“${name}”: fad or real demand?`, `Which brands are already on “${name}”?`])} /></section>
    </article>
  );
}

function Brief({ t, onSaved }: { t: TrendDetail; onSaved: () => void }) {
  const { L, lang } = useApp();
  const { a, run } = useAnswer();
  const old = t.brief?.lang === lang ? t.brief : null;
  const live = a.step || a.text;
  const text = live ? a.text : (old?.text ?? ""), items = live ? a.evidence : (old?.evidence ?? []), v = live ? a.verification : old?.verification;
  return (
    <section className="band brief">
      <header className="bhead"><h2>{L("L'analyse.", "The analysis.")}</h2><button type="button" className="btn" disabled={!!a.step} onClick={() => run(`/api/trends/${t.id}/brief?lang=${lang}`).then(onSaved)}>{a.step ? L("Analyse en cours", "Analysing") : text ? L("Refaire l'analyse", "Run again") : L("Analyser ce sujet", "Analyse this subject")}</button></header>
      {!text && !a.step && <p className="lead">{L("L'analyste croise les mesures de cette page, la presse et les statistiques officielles, puis cite chaque source.", "The analyst combines this page's measurements, the press and official statistics, and cites every source.")}</p>}
      {a.step && !text && <p className="thinking" role="status">{L("Recherche des preuves", "Gathering evidence")}</p>}
      {text && (
        <div className="split wide">
          <div><Prose text={text} items={items} onCite={(id) => document.getElementById(`ev-${id}`)?.scrollIntoView({ behavior: "smooth", block: "center" })} />{v && <Checked v={v} />}<AnswerMeta a={a} />{!live && old && <p className="meta">{L("Analysé", "Analysed")} {ago(old.at, lang)} · {old.model}</p>}</div>
          <EvidenceList items={items.filter((i) => v?.cited.includes(i.id) ?? true)} />
        </div>
      )}
    </section>
  );
}
