"""Rule-based writer. Plain, short, cited, in French or English. It states facts from the evidence and nothing else."""

from __future__ import annotations

from app.intelligence import engine
from app.rag.evidence import MARKET, STAGE, Evidence, Item, signed
from app.rag.plan import Plan


def write(question: str, plan: Plan, ev: Evidence, lang: str) -> str:
    fr = lang == "fr"
    L = lambda f, e: f if fr else e  # noqa: E731
    i = 1 if fr else 0
    sc = engine.scores()
    tr = [x for x in ev.items if x.kind == "trend"]
    docs = [x for x in ev.items if x.id.startswith("D") and not x.data.get("now") and not x.key.startswith("live:")]
    current = [x for x in ev.items if x.data.get("rows")]
    missing = ""
    if plan.missing:
        p = ", ".join(
            {"tiktok": "TikTok", "tiktok_shop": "TikTok Shop", "instagram": "Instagram"}[m] for m in plan.missing
        )
        missing = L(f"Zentrend n'a pas de données {p}. Cette réponse s'appuie sur Wikipédia, Bluesky, la presse, les études et les bases produits.",
                    f"Zentrend has no data from {p}. This answer relies on Wikipedia, Bluesky, the press, studies and product databases.")  # fmt: skip
    brands = [x for x in ev.items if x.kind == "brand"]
    stats = [x for x in ev.items if x.kind == "official"]
    if not ev.items:
        none = L(
            "Aucune donnée collectée ne permet de répondre à cette question.",
            "No collected data can answer this question.",
        )
        return f"{missing}\n\n{none}" if missing else none
    name = lambda x: sc[x.data["trend"]]["name_fr" if fr else "name"]  # noqa: E731

    def line(x: Item) -> str:
        s = sc[x.data["trend"]]
        bits = [STAGE[s["stage"]][i]]
        if s["curve"]:
            bits.append(
                L(
                    f"curiosité {signed(s['curve']['g13'])} sur 13 semaines",
                    f"curiosity {signed(s['curve']['g13'])} over 13 weeks",
                )
            )
        if s["talk"] and s["talk"]["growth"] is not None:
            bits.append(L(f"conversation {signed(s['talk']['growth'])}", f"conversation {signed(s['talk']['growth'])}"))
        k = next((c for c in s["commerce"] if c["growth"] is not None), None)
        if k and k["id"] == "listings":
            bits.append(
                L(
                    f"part des nouveaux produits en rayon {signed(k['growth'])} sur un an",
                    f"share of new products on shelves {signed(k['growth'])} in a year",
                )
            )
        return f"- **{name(x)}** : {', '.join(bits)} [{x.id}]. {MARKET[s['market']][i].capitalize()}."

    out = []
    if missing:
        out.append(missing)
    if current and plan.intent not in ("fading", "brand_gap"):
        who = {"teens": L("ados américains", "US teens"), "young": "Gen Z", "all": L("tous âges", "all ages")}
        rows = [(r, x.id) for x in current for r in x.data["rows"]][:6]
        out.append(L("En ce moment :", "Right now:"))
        out.append("\n".join(f"- **{r['name']}** : {r['fr' if fr else 'en']} ({who[r['who']]}) [{d}]" for r, d in rows))
    if brands:
        ok = [b for b in brands if b.data["reliable"] and b.data["gaps"]]
        out.append(L("Marques absentes, dans la presse collectée, de tendances montantes de leur secteur auxquelles d'autres marques sont associées :",
                     "Brands missing, in the collected press, from rising trends of their sector that other brands are already seen with:") if ok
                   else L("La couverture collectée ne suffit pas pour désigner une marque en retard.", "The collected coverage is too thin to call any brand late."))  # fmt: skip
        out.append(
            "\n".join(
                f"- **{b.title}** : "
                + ", ".join(sc[g]["name_fr" if fr else "name"] for g in b.data["gaps"][:3])
                + f" [{b.id}]"
                for b in ok
            )
        )
        out.append(L("C'est une piste à vérifier, pas une preuve d'inaction : une marque peut agir sans que ces titres en parlent.",
                     "This is a lead to check, not proof of inaction: a brand can act without these titles covering it."))  # fmt: skip
    if tr:
        head = {"fading": L("Ce qui retombe :", "What is fading:"), "commercial": L("Là où l'intérêt s'accompagne, ou non, d'un signal commercial :", "Where interest does, or does not, come with a commercial signal:"),
                "white_space": L("Demande en hausse face à l'offre observable :", "Rising demand against the supply we can observe:"), "compare": L("Comparaison :", "Comparison:"),
                "trend": ""}.get(plan.intent, L("Ce qui monte le plus nettement :", "What is rising most clearly:"))  # fmt: skip
        if head:
            out.append(head)
        out.append("\n".join(line(x) for x in tr))
    if stats:
        s = stats[0]
        out.append((L("Repère officiel : ", "Official benchmark: ")) + s.text.rstrip(".") + f" [{s.id}].")
    if docs:
        out.append(
            L("À lire : ", "Read: ")
            + " ; ".join(
                f"{d.publisher}, « {d.title[:90]} » [{d.id}]" if fr else f'{d.publisher}, "{d.title[:90]}" [{d.id}]'
                for d in docs[:3]
            )
            + "."
        )
    conf = [x.data["confidence"] for x in tr]
    if conf:
        m = sum(conf) / len(conf)
        word = L(
            "élevée" if m >= 70 else "moyenne" if m >= 50 else "faible",
            "high" if m >= 70 else "medium" if m >= 50 else "low",
        )
        out.append(L(f"**Confiance : {word}.** Ces sources couvrent tous les âges et mesurent l'attention et l'offre, pas les ventes.",
                     f"**Confidence: {word}.** These sources cover all ages and measure attention and supply, not sales."))  # fmt: skip
    return "\n\n".join(p for p in out if p)
