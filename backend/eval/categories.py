"""Does the search find the figure that answers, in every purchase category? `uv run python -m eval.categories`

One question per category, in French and in English, written the way a brand team would ask it. The label is the exact
wording of the source, in eval/gold.txt. The questions were written knowing the answers exist, so this
measures the search, not the coverage of the corpus."""

from __future__ import annotations

import re
import statistics
import sys
import time
from functools import partial
from pathlib import Path

from app import db
from app.catalog.categories import CATEGORIES
from app.intelligence import categories
from app.rag.index import search

GOLD = Path(__file__).with_name("gold.txt")
Q = {
    "skincare": ("Les hommes de la Gen Z utilisent-ils des soins du visage ?", "Do Gen Z men use skincare?"),
    "makeup": ("Combien d'hommes ne se maquillent jamais ?", "How many men never wear makeup?"),
    "fragrance": ("Combien d'ados se parfument tous les jours ?", "How many teens wear fragrance daily?"),
    "haircare": ("À quelle fréquence la Gen Z se lave-t-elle les cheveux ?", "How often does Gen Z wash their hair?"),
    "mens-grooming": ("Quelle part des jeunes hommes porte du parfum ?", "What share of young men wear perfume?"),
    "oral-care": ("Que pense la Gen Z de la santé de ses dents ?", "What does Gen Z think about oral health?"),
    "clothing": ("Où la Gen Z découvre-t-elle de nouvelles marques de mode ?", "Where does Gen Z discover new fashion brands?"),
    "secondhand": ("Quelle part de la Gen Z achète d'occasion en ligne ?", "How many Gen Z shoppers buy secondhand online?"),
    "sneakers": ("La Gen Z est-elle prête à payer plus cher ses baskets ?", "Will Gen Z pay more for sneakers?"),
    "jewelry": ("La Gen Z achète-t-elle des diamants ?", "Does Gen Z buy diamond jewellery?"),
    "bags": ("Les jeunes achètent-ils leurs sacs de luxe d'occasion ?", "Do young people buy second-hand luxury handbags?"),
    "eyewear": ("La Gen Z préfère-t-elle les lentilles ou les lunettes ?", "Does Gen Z prefer contact lenses or glasses?"),
    "activewear": ("La Gen Z achète-t-elle des vêtements de sport ?", "Is Gen Z buying activewear?"),
    "energy-drinks": ("Les boissons énergisantes progressent-elles chez la Gen Z ?", "Are energy drinks growing with Gen Z?"),
    "plant-based": ("Combien de jeunes veulent manger végétal ?", "How many Gen Z plan to eat plant-based?"),
    "coffee-matcha": ("La Gen Z boit-elle du café glacé ?", "Does Gen Z drink iced coffee?"),
    "snacks": ("Combien de douceurs la Gen Z mange-t-elle par jour ?", "How often does Gen Z eat sweet snacks?"),
    "sweets": ("La Gen Z préfère-t-elle les bonbons ou le chocolat ?", "Does Gen Z prefer candy or chocolate?"),
    "asian-food": ("Quelle cuisine asiatique monte chez la Gen Z ?", "Which Asian cuisine is growing with Gen Z?"),
    "alcohol": ("Combien de jeunes arrêtent complètement l'alcool ?", "How many Gen Z are giving up alcohol entirely?"),
    "food-delivery": ("À quelle fréquence la Gen Z commande-t-elle à emporter ou en livraison ?", "How often does Gen Z order takeaway or delivery?"),
    "functional-drinks": ("La Gen Z boit-elle des boissons fonctionnelles ?", "How often does Gen Z drink functional beverages?"),
    "smartphones": ("Quel téléphone ont les ados ?", "Which phone do teens own?"),
    "audio": ("Combien de jeunes ont des écouteurs sans fil ?", "How many Gen Z own wireless earbuds?"),
    "gaming-hardware": ("Sur quel appareil la Gen Z joue-t-elle ?", "What device does Gen Z play games on?"),
    "wearables": ("La Gen Z suit-elle ses entraînements avec une montre connectée ?", "Does Gen Z track workouts with a wearable?"),
    "smart-home": ("La Gen Z a-t-elle des objets connectés à la maison ?", "Does Gen Z own smart home devices?"),
    "ai-tools": ("Les jeunes achètent-ils en s'aidant de l'intelligence artificielle ?", "Do young people use AI to shop?"),
    "music": ("À quelle fréquence la Gen Z achète-t-elle des vinyles ?", "How often does Gen Z buy vinyl records?"),
    "video-streaming": ("Comment les fans de la Gen Z suivent-ils leurs séries et artistes ?", "How do Gen Z fans follow their favourites across streaming and social?"),
    "video-games": ("Combien de la Gen Z joue aux jeux vidéo ?", "How many Gen Z call themselves gamers?"),
    "live-events": ("Les jeunes regrettent-ils leurs achats pour sortir ?", "Do young people regret impulse buys made for a night out?"),
    "books": ("Les jeunes découvrent-ils des livres sur TikTok ?", "Do young people find books on TikTok?"),
    "collectibles": ("Qui achète des blind boxes ?", "Who buys blind boxes?"),
    "hobbies": ("La Gen Z veut-elle des cadeaux sans écran ?", "Does Gen Z want screen-free gifts?"),
    "travel": ("La Gen Z compte-t-elle voyager plus à l'étranger ?", "Is Gen Z planning more trips abroad?"),
    "gym": ("Quelle part des nouveaux abonnés des salles de sport est de la Gen Z ?", "What share of new gym members are Gen Z?"),
    "sports": ("Que fait la Gen Z le week-end, du sport ou des sorties ?", "Does Gen Z play sport at the weekend?"),
    "supplements": ("La Gen Z achète-t-elle des vitamines ?", "Does Gen Z buy vitamins?"),
    "mental-wellness": ("La Gen Z cache-t-elle ses dépenses de bien-être ?", "Does Gen Z hide wellness spending?"),
    "recovery": ("Pourquoi la Gen Z abandonne-t-elle une réservation au spa ?", "Why does Gen Z abandon salon or spa bookings?"),
    "sleep": ("La Gen Z cherche-t-elle à mieux dormir ?", "Is Gen Z into sleepmaxxing?"),
    "period-care": ("Les adolescentes ont-elles du mal à payer leurs protections périodiques ?", "Do teens struggle to afford period products?"),
    "home-decor": ("Quand la Gen Z achète-t-elle pour sa maison ?", "When does Gen Z buy home furnishings?"),
    "plants": ("Quand les jeunes ont-ils acheté leur première plante ?", "When did young people buy their first houseplant?"),
    "kitchen": ("La Gen Z utilise-t-elle un air fryer ?", "Does Gen Z use air fryers?"),
    "furniture": ("La Gen Z achète-t-elle ses meubles en magasin ou en ligne ?", "Does Gen Z buy furniture in store or online?"),
    "electric-cars": ("Les jeunes sont-ils prêts à passer à la voiture électrique ?", "Would young French people switch to an electric car?"),
    "used-cars": ("Comment la Gen Z se renseigne-t-elle avant d'acheter une voiture ?", "How does Gen Z research a car purchase?"),
    "ride-hailing": ("Les jeunes font-ils du covoiturage ?", "Do young French people use car-pooling?"),
    "micromobility": ("Les étudiants utilisent-ils vélos et trottinettes partagés ?", "Do students use shared bikes and scooters?"),
    "shopping-apps": ("Les jeunes achètent-ils pendant un live shopping ?", "Have young people bought during live shopping?"),
    "social-apps": ("Où les jeunes se renseignent-ils avant d'acheter ?", "Where do young people check a product before buying?"),
    "bnpl": ("Qui paie ses cadeaux en plusieurs fois ?", "Who uses buy now, pay later for holiday gifts?"),
    "investing": ("Les jeunes dépassent-ils leur budget ?", "Do young people overspend their budget?"),
    "pet-care": ("La Gen Z a-t-elle plusieurs animaux ?", "Does Gen Z own multiple pets?"),
    "online-learning": ("La Gen Z apprend-elle des langues ?", "Is Gen Z learning languages?"),
}  # fmt: skip

flat = partial(re.sub, r"\s+", " ")


def labels() -> dict[str, tuple[str, str]]:
    """Figure and words that must be in the passage. Only answers that are in the collected corpus are scored."""
    texts = [flat(d["text"]) for d in db.rows("SELECT text FROM document WHERE source='studies'")]
    out = {}
    for line in GOLD.read_text().splitlines():
        if line and not line.startswith("#"):
            cid, label, words = (x.strip() for x in line.split("|"))
            if any(words in t for t in texts):
                out[cid] = label, words
    return out


def run(k: int = 5, verbose: bool = False, **kw) -> dict:
    out: dict[str, list[int]] = {"fr": [], "en": []}
    times, lab = [], labels()
    for cid, (fr, en) in Q.items():
        if cid not in lab:
            continue
        # The same fact is often in a second article: its figure next to a word of the category counts as the answer.
        (label, words), pat = lab[cid], CATEGORIES[cid].pattern
        num = label.strip("+%")
        for lang, q in (("fr", fr), ("en", en)):
            t = time.perf_counter()
            hits = search(q, k=k, **kw)
            times.append(time.perf_counter() - t)
            good = lambda t_, w=words, n=num, p=pat: w in t_ or any(  # noqa: E731
                p.search(s) and re.search(rf"(?<!\d){n}(?:[.,]\d)?\s?(?:%|percent|per cent)", categories.digits(s)) for s in categories.sentences(t_))  # fmt: skip
            rank = next((i for i, h in enumerate(hits, 1) if good(flat(h.text))), 0)
            out[lang].append(rank)
            if verbose and not rank:
                print(f"  miss {lang} {cid}: {q}\n       got: " + " | ".join(h.title[:60] for h in hits[:3]))
    res: dict = {}
    for lang, r in (*out.items(), ("all", out["fr"] + out["en"])):
        n = len(r) or 1
        res[lang] = {"n": len(r), "first": sum(x == 1 for x in r) / n, "found": sum(x > 0 for x in r) / n}
    res["ms"] = statistics.median(times) * 1000 if times else 0
    return res


if __name__ == "__main__":
    for mode in ("lexical", "dense", "hybrid", "hybrid_rerank") if "--all" in sys.argv else ("hybrid_rerank",):
        r = run(mode=mode, verbose="-v" in sys.argv)
        print(f"{mode:14} " + "  ".join(f"{x}: first {r[x]['first']:.0%} top5 {r[x]['found']:.0%} (n={r[x]['n']})" for x in ("fr", "en", "all")) + f"  {r['ms']:.0f} ms")  # fmt: skip
