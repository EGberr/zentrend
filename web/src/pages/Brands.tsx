import { forceCenter, forceCollide, forceLink, forceManyBody, forceSimulation, forceX, forceY, type SimulationNodeDatum } from "d3-force";
import { useEffect, useMemo, useRef, useState } from "react";
import { calm, go, INK, Link, nameOf, SECTORS, signed, useApi, useApp, useLocation } from "../lib/core";
import { glide } from "../lib/motion";
import { WORLDS } from "../lib/worlds";
import type { Brand, Sector, Stage } from "../lib/types";
import { Empty, Loading, sectorName, StageTag } from "../ui/bits";
import { Spark, useSize } from "../ui/charts";
import { More, Page } from "../ui/Page";

interface N extends SimulationNodeDatum { id: string; kind: "trend" | "brand"; key: string; name: string; name_fr: string; sector: Sector; degree: number; stage: Stage | null; r: number }
interface G { nodes: Omit<N, "r">[]; links: { a: string; b: string; count: number; lift: number }[] }

export default function Brands() {
  const { L, lang, data, byId } = useApp();
  const { data: d } = useApi<{ brands: Brand[] }>("/api/brands");
  const { data: g } = useApi<G>("/api/graph");
  const sel = new URLSearchParams(useLocation().split("?")[1]).get("b");
  const [sector, setSector] = useState<Sector | null>(null);
  const b = d?.brands.find((x) => x.id === sel);
  const list = (d?.brands ?? []).filter((x) => !sector || x.sector === sector);
  const open = (id: string) => go(`/brands?b=${id}`, true);
  const shown = b?.id;
  useEffect(() => { if (shown) glide(document.getElementById("brand"), -60); }, [shown]);
  return (
    <Page tone="fashion" title={L("Marques", "Brands")} intro={L("Choisis une marque : les sujets auxquels la presse l'associe, et ceux qui montent sans elle.", "Pick a brand: the subjects the press ties it to, and the ones rising without it.")}
      aside={<label className="pick"><span className="sr">{L("Secteur", "Sector")}</span><select value={sector ?? ""} onChange={(e) => setSector((e.target.value || null) as Sector | null)}><option value="">{L("Tous les secteurs", "All sectors")}</option>{SECTORS.map((s) => <option key={s} value={s}>{sectorName(s, data, lang)}</option>)}</select></label>}>
      <div id="brand">{b && (
          <article className="band bcard">
            <header className="bhead"><h2>{b.name}</h2><button type="button" className="textbtn" onClick={() => go("/brands", true)}>{L("Fermer", "Close")}</button></header>
            <p className="text">{L(`${b.articles} articles en 90 jours dans ${b.publishers} titres.`, `${b.articles} articles in 90 days across ${b.publishers} titles.`)}{b.g13 != null && ` ${L(`Curiosité Wikipédia en anglais : ${signed(b.g13, lang)} sur 13 semaines.`, `English Wikipedia curiosity: ${signed(b.g13, lang)} over 13 weeks.`)}`}{b.yoy != null && ` ${L(`${signed(b.yoy, lang)} sur un an.`, `${signed(b.yoy, lang)} in a year.`)}`}</p>
            <div className="split">
              <div><h3>{L("Associée à", "Associated with")}</h3>{b.trends.length ? <ul className="found">{b.trends.map((t) => <li key={t.id}><Link to={`/trend/${t.id}`}>{byId.get(t.id) ? nameOf(byId.get(t.id)!, lang) : t.id}</Link><StageTag s={t.stage} /></li>)}</ul> : <Empty>{L("Aucune association récurrente.", "No recurring association.")}</Empty>}</div>
              <div><h3>{L("Pas vue avec, alors que d'autres marques le sont", "Not seen with, while other brands are")}</h3>{b.gaps.some((t) => byId.has(t)) ? <ul className="found">{b.gaps.filter((t) => byId.has(t)).map((t) => <li key={t}><Link to={`/trend/${t}`}>{nameOf(byId.get(t)!, lang)}</Link><StageTag s={byId.get(t)!.stage} /></li>)}</ul> : <Empty>{L("Aucun manque repéré.", "No gap spotted.")}</Empty>}
                <p className="note">{b.gap_reliable ? L("Piste à vérifier : la marque peut être active sans que ces titres en parlent.", "A lead to check: the brand may be active without these titles covering it.") : L("Moins de 8 articles sur cette marque : ne rien en conclure.", "Fewer than 8 articles on this brand: draw no conclusion.")}</p></div>
            </div>
          </article>
      )}</div>
      <section className="band">
        {!d ? <Loading /> : <ul className="brandlist">{[...list].sort((x, y) => y.articles - x.articles).map((x) => <li key={x.id}><button type="button" aria-pressed={x.id === sel} onClick={() => open(x.id)}>{x.name}</button></li>)}</ul>}
      </section>
      <section className="band">
        <header className="bhead"><h2>{L("Qui va avec quoi", "Who goes with what")}</h2><p>{L("Un trait relie une marque et un sujet cités dans le même article plus souvent que par hasard. Survole ou touche pour isoler.", "A line links a brand and a subject named in the same article more often than by chance. Hover or tap to isolate.")}</p></header>
        {!g ? <Loading h={560} /> : !g.links.length ? <Empty>{L("Pas encore assez d'articles pour établir des liens.", "Not enough articles yet to draw links.")}</Empty> : <Constellation g={g} sector={sector} />}
        {d && <More title={L("Tout en tableau", "Everything as a table")} note={L("Une absence de lien n'est pas une preuve d'inaction", "A missing link is not proof of inaction")}><div className="scroll"><table>
            <thead><tr><th>{L("Marque", "Brand")}</th><th>{L("Secteur", "Sector")}</th><th>{L("Articles, 90 j", "Articles, 90 d")}</th><th>{L("Curiosité, 12 mois", "Curiosity, 12 months")}</th><th>{L("13 sem.", "13 wks")}</th><th>{L("1 an", "1 yr")}</th><th>{L("Sujets en hausse associés", "Rising subjects associated")}</th><th>{L("Sujets en hausse absents", "Rising subjects missing")}</th></tr></thead>
            <tbody>{list.map((x) => (
              <tr key={x.id} className={x.id === sel ? "sel" : ""}>
                <td><Link to={`/brands?b=${x.id}`}>{x.name}</Link></td><td>{sectorName(x.sector, data, lang)}</td><td className="n">{x.articles}</td>
                <td><Spark v={x.spark} w={96} h={28} /></td><td className="n">{signed(x.g13, lang)}</td><td className="n">{signed(x.yoy, lang)}</td><td className="n">{x.rising}</td>
                <td>{x.gap_reliable ? x.gaps.slice(0, 2).map((t) => nameOf(byId.get(t) ?? { name: t }, lang)).join(", ") : <small className="dim">{L("trop peu d'articles", "too few articles")}</small>}</td>
              </tr>))}</tbody>
          </table></div></More>}
      </section>
    </Page>
  );
}

/** Canvas force graph: 2D stays readable with labels, and one canvas keeps 200 nodes smooth. */
function Constellation({ g, sector }: { g: G; sector: Sector | null }) {
  const { lang, L } = useApp();
  const [ref, w] = useSize<HTMLDivElement>();
  const cv = useRef<HTMLCanvasElement>(null);
  const [tip, setTip] = useState<{ n: N; x: number; y: number } | null>(null);
  const h = w < 640 ? 460 : 620;
  const model = useMemo(() => {
    const deg = [...g.nodes].sort((a, b) => b.degree - a.degree);
    const keep = new Set(deg.filter((n) => !sector || n.sector === sector || g.links.some((l) => (l.a === n.id && g.nodes.find((x) => x.id === l.b)?.sector === sector) || (l.b === n.id && g.nodes.find((x) => x.id === l.a)?.sector === sector))).slice(0, w < 640 ? 60 : 130).map((n) => n.id));
    const nodes: N[] = g.nodes.filter((n) => keep.has(n.id)).map((n) => ({ ...n, r: 4 + Math.sqrt(n.degree) * 2.1 }));
    const links = g.links.filter((l) => keep.has(l.a) && keep.has(l.b)).map((l) => ({ source: l.a, target: l.b, count: l.count }));
    return { nodes, links };
  }, [g, sector, w]);
  useEffect(() => {
    const c = cv.current, ctx = c?.getContext("2d");
    if (!c || !ctx || !w) return;
    const dpr = Math.min(devicePixelRatio, 2);
    c.width = w * dpr;
    c.height = h * dpr;
    const near = new Map<string, Set<string>>();
    let pin: N | null = null, drag: N | null = null, moved = false;
    const links = model.links.map((l) => ({ ...l })) as unknown as { source: N; target: N; count: number }[];
    const sim = forceSimulation<N>(model.nodes).force("l", forceLink<N, never>(links as never).id((n) => (n as N).id).distance((l) => 46 + 50 / Math.sqrt((l as { count: number }).count)).strength(0.35))
      .force("q", forceManyBody().strength(w < 640 ? -60 : -130)).force("c", forceCenter(w / 2, h / 2)).force("x", forceX<N>(w / 2).strength(0.05)).force("y", forceY<N>(h / 2).strength(0.1)).force("o", forceCollide<N>((n) => n.r + 4));
    for (const l of links) {
      near.set(l.source.id, (near.get(l.source.id) ?? new Set()).add(l.target.id));
      near.set(l.target.id, (near.get(l.target.id) ?? new Set()).add(l.source.id));
    }
    const labelled = new Set([...model.nodes].sort((a, b) => b.degree - a.degree).slice(0, w < 640 ? 14 : 34).map((n) => n.id));
    const byDegree = [...model.nodes].sort((a, b) => b.degree - a.degree);
    const draw = () => {
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.clearRect(0, 0, w, h);
      for (const n of model.nodes) {
        n.x = Math.max(n.r + 4, Math.min(w - n.r - 4, n.x ?? 0));
        n.y = Math.max(n.r + 14, Math.min(h - n.r - 4, n.y ?? 0));
      }
      const lit = (n: N) => !pin || n === pin || near.get(pin.id)?.has(n.id);
      for (const l of links) {
        const act = pin && (l.source === pin || l.target === pin);
        ctx.strokeStyle = act ? "#e0341f" : INK;
        ctx.globalAlpha = act ? 0.9 : pin ? 0.04 : 0.16;
        ctx.lineWidth = Math.min(5, 0.8 + Math.sqrt(l.count) * 0.7);
        ctx.beginPath();
        ctx.moveTo(l.source.x!, l.source.y!);
        ctx.lineTo(l.target.x!, l.target.y!);
        ctx.stroke();
      }
      ctx.font = "500 13px 'Instrument Sans Variable', sans-serif";
      ctx.textAlign = "center";
      for (const n of model.nodes) {
        ctx.globalAlpha = lit(n) ? 1 : 0.12;
        ctx.beginPath();
        if (n.kind === "trend") ctx.arc(n.x!, n.y!, n.r, 0, 7);
        else ctx.roundRect(n.x! - n.r, n.y! - n.r, n.r * 2, n.r * 2, 4);
        ctx.fillStyle = n.kind === "trend" ? WORLDS[n.sector].bg : INK;
        ctx.fill();
        ctx.lineWidth = 1.5; ctx.strokeStyle = INK; ctx.stroke();
      }
      const boxes: [number, number, number][] = [];
      for (const n of byDegree) {
        if (!(pin ? lit(n) : labelled.has(n.id))) continue;
        const half = ctx.measureText(nameOf(n, lang)).width / 2, x = Math.max(half + 3, Math.min(w - half - 3, n.x!)), y = n.y! - n.r - 5;
        if (n !== pin && boxes.some(([bx, by, bh]) => Math.abs(bx - x) < bh + half + 4 && Math.abs(by - y) < 15)) continue;
        boxes.push([x, y, half]);
        ctx.globalAlpha = 1;
        ctx.lineWidth = 4;
        ctx.strokeStyle = "#ffffff";
        const s = nameOf(n, lang);
        ctx.strokeText(s, x, y);
        ctx.fillStyle = INK;
        ctx.fillText(s, x, y);
      }
      ctx.globalAlpha = 1;
    };
    if (calm()) {
      sim.stop().tick(260);
      draw();
    } else {
      sim.stop().tick(60);
      sim.on("tick", draw).alpha(0.5).restart();
    }
    const find = (e: PointerEvent) => {
      const b = c.getBoundingClientRect(), x = e.clientX - b.left, y = e.clientY - b.top;
      const n = model.nodes.find((k) => Math.hypot(k.x! - x, k.y! - y) < Math.max(k.r + 4, 12)) ?? null;
      return { n, x, y };
    };
    let hold: N | null = null;
    const mv = (e: PointerEvent) => {
      const { n, x, y } = find(e);
      if (drag) {
        drag.fx = x;
        drag.fy = y;
        moved = true;
        sim.alphaTarget(0.15).restart();
        return;
      }
      pin = n ?? hold;
      c.style.cursor = n ? "pointer" : "default";
      setTip(n ? { n, x, y } : null);
      draw();
    };
    const dn = (e: PointerEvent) => {
      drag = find(e).n;
      moved = false;
      if (drag) c.setPointerCapture(e.pointerId);
    };
    const up = () => {
      if (drag && !moved) hold = hold === drag ? null : drag;
      else if (!drag) hold = null;
      if (drag) drag.fx = drag.fy = null;
      drag = null;
      sim.alphaTarget(0);
      pin = hold;
      draw();
    };
    const out = () => {
      if (!drag) {
        pin = hold;
        setTip(null);
        draw();
      }
    };
    c.addEventListener("pointermove", mv);
    c.addEventListener("pointerdown", dn);
    c.addEventListener("pointerup", up);
    c.addEventListener("pointerleave", out);
    return () => {
      sim.stop();
      c.removeEventListener("pointermove", mv);
      c.removeEventListener("pointerdown", dn);
      c.removeEventListener("pointerup", up);
      c.removeEventListener("pointerleave", out);
    };
  }, [model, w, h, lang]);
  return (
    <div ref={ref} className="graph">
      <canvas ref={cv} style={{ width: w, height: h }} role="img" aria-label={L("Graphe des marques et des sujets, détaillé dans le tableau ci-dessous", "Graph of brands and subjects, detailed in the table below")} />
      <p className="legend"><span><i style={{ background: WORLDS.beauty.bg }} />{L("sujet, couleur de son secteur", "subject, in its sector colour")}</span><span><i className="sq" style={{ background: INK }} />{L("marque", "brand")}</span></p>
      {tip && <div className="tip" style={{ left: Math.min(tip.x + 14, w - 220), top: Math.max(0, tip.y - 60) }}><b>{nameOf(tip.n, lang)}</b><span>{tip.n.degree} {L("co-citations", "co-mentions")}</span></div>}
    </div>
  );
}
