"""Does the search find the passage that answers? `uv run python -m eval.beauty`

25 questions a beauty team would ask about Gen Z, each in French and English. The label is a pattern taken from the
study that answers it: a passage counts only when it contains the answer, not when it is merely on the subject."""

from __future__ import annotations

import re
import statistics
import sys
import time

from app.rag.index import search

Q = [
    ("Quel est le premier critère d'achat beauté de la Gen Z ?", "What matters most to Gen Z when buying beauty?", r"58% (?:cite|of Gen Z now prioriti[sz]e) price|rapport qualité/prix"),
    ("Sur quel réseau la Gen Z découvre-t-elle la beauté ?", "Where does Gen Z discover beauty products?", r"TikTok usage for beauty content|60 % ont déjà acheté|Six jeunes sur 10|discover new personal"),
    ("La Gen Z achète-t-elle encore ses cosmétiques en magasin ?", "Does Gen Z still buy beauty in stores?", r"91% (?:of Gen Z )?include|85% of teen girls"),
    ("Combien une adolescente dépense-t-elle par an en beauté ?", "How much do teens spend on beauty a year?", r"US\$374|annual(?:ly)?[^.]{0,60}beauty|beauty spend[^.]{0,80}\$\d+"),
    ("Quelle est la marque de maquillage préférée des ados américaines ?", "What is US teens' favourite makeup brand?", r"cosmetics brand at 33%|shopped for the drugstore|e\.l\.f\.[^.]{0,80}No\. ?1"),
    ("Où les ados préfèrent-elles acheter leur maquillage ?", "Which beauty retailer do teen girls prefer?", r"Sephora 39%|beauty destination at 39%|Sephora[^.]{0,80}39%"),
    ("Quelles marques de soin dominent chez les ados ?", "Which skincare brands lead among teens?", r"CeraVe 30%|CeraVe owns ~15%|CeraVe[^.]{0,60}30%"),
    ("Les jeunes hommes se parfument-ils ?", "Do young men wear fragrance?", r"95 % des (?:jeunes )?hommes|51% of teen boys|74% of male teens"),
    ("Les garçons de la Gen Z se maquillent-ils ?", "Do Gen Z men wear makeup?", r"se maquillent ponctuellement|no makeup makeup look|men who never wear makeup"),
    ("Qui achète le plus de K-beauty en ligne ?", "Who buys the most K-beauty online?", r"69% higher than their share|scanned a Korean brand|K-beauty skews"),
    ("Quels ingrédients montent le plus vite en soin ?", "Which skincare ingredients are growing fastest?", r"PDRN|[Kk]ojic"),
    ("La Gen Z est-elle prête à payer pour du durable en beauté ?", "Does sustainability really drive Gen Z beauty purchases?", r"only 11% actively|84% (?:of|consider)|sustainability is somewhat"),
    ("Les recharges intéressent-elles les étudiants ?", "Would students use beauty refill stations?", r"refill"),
    ("Combien coûte une routine de soin d'ado vue sur TikTok ?", "How much does a teen TikTok skincare routine cost?", r"\$168|68 USD"),
    ("Les routines de soin des ados sont-elles dangereuses ?", "Are teen skincare routines on TikTok harmful?", r"contact allergen|allerg|irritat"),
    ("Les préados utilisent-elles du rétinol ?", "Are tweens using retinol?", r"one in four tweens|retinol and AHAs"),
    ("La Gen Z met-elle de la crème solaire ?", "Does Gen Z use sunscreen?", r"often forget|sunburned in 2024|only 26% of daytime|D or (?:an )?F|sunscreen use"),
    ("Pourquoi les jeunes croient-ils des choses fausses sur la crème solaire ?", "What does Gen Z get wrong about sunscreen?", r"more harmful|myth|misinformation|14%|base tan"),
    ("La Gen Z veut-elle des routines simples ou longues ?", "Does Gen Z want simple or long skincare routines?", r"routines minimalistes|[Mm]inimalist routine|simplif|fewer (?:steps|products)"),
    ("Les jeunes sont-ils fidèles aux marques de beauté ?", "Is Gen Z loyal to beauty brands?", r"fidèles|Rarely trying new|[Aa]lways trying new"),
    ("La Gen Z fait-elle confiance aux influenceurs beauté ?", "Does Gen Z trust beauty influencers?", r"distrust influencer|named influencers and friends|listen to influencers"),
    ("Pourquoi les brumes pour le corps marchent-elles chez les jeunes ?", "Why are body mists so popular with Gen Z?", r"\$474 million|body mist"),
    ("Le soin aide-t-il les jeunes à gérer leur stress ?", "Is skincare a way for young people to manage stress?", r"relax or manage stress|se sentir (?:bien|mieux)"),
    ("La Gen Z cache-t-elle ses dépenses beauté ?", "Does Gen Z hide how much it spends on beauty?", r"hidden or downplayed"),
    ("Combien pèse la Gen Z sur le marché de la beauté ?", "How much is Gen Z worth to the beauty market?", r"\$5B|\$5 billion"),
]  # fmt: skip


def run(k: int = 5, verbose: bool = False, **kw) -> dict:
    out = {"fr": [], "en": []}
    times = []
    for fr, en, pat in Q:
        for lang, q in (("fr", fr), ("en", en)):
            t = time.perf_counter()
            hits = search(q, k=k, **kw)
            times.append(time.perf_counter() - t)
            rank = next(
                (i for i, h in enumerate(hits, 1) if re.search(pat, f"{h.title}\n{h.text}".replace("\xa0", " "))), 0
            )
            out[lang].append(rank)
            if verbose and not rank:
                print(f"  miss {lang}: {q}\n       got: " + " | ".join(h.title[:60] for h in hits[:3]))
    res = {}
    for lang, ranks in (*out.items(), ("all", out["fr"] + out["en"])):
        n = len(ranks)
        res[lang] = {
            "first": sum(r == 1 for r in ranks) / n,
            "found": sum(r > 0 for r in ranks) / n,
            "mrr": sum(1 / r for r in ranks if r) / n,
        }
    res["ms"] = statistics.median(times) * 1000
    return res


def show(name: str, r: dict) -> None:
    print(
        f"{name:34} "
        + "  ".join(f"{x}: top1 {r[x]['first']:.0%} top5 {r[x]['found']:.0%}" for x in ("fr", "en", "all"))
        + f"  {r['ms']:.0f} ms"
    )


if __name__ == "__main__":
    from app.rag.index import embed_pending

    embed_pending()
    show("everything", run())
    show("texts about young people", run(audience=1, verbose="-v" in sys.argv))
