"""Compare the four search modes on your own database: `uv run python -m eval.retrieval`.

Each question names a subject without copying a headline. A passage counts as relevant when its document mentions the
subject (dictionary tagging), so the labels favour lexical search on English questions. The French half is the fair test of
meaning: the corpus is in English. Questions whose subject has fewer than five tagged documents are skipped."""

from __future__ import annotations

import statistics
import time

from app import db
from app.rag.index import search

QUESTIONS = [
    ("matcha", "Why are matcha supplies running short?", "Pourquoi manque-t-on de thé vert en poudre japonais ?"),
    (
        "k-beauty",
        "How are Korean cosmetics winning Western shoppers?",
        "Comment les cosmétiques coréens séduisent-ils les clients occidentaux ?",
    ),
    ("energy-drinks", "Who is launching new energy drinks?", "Qui lance de nouvelles boissons énergisantes ?"),
    (
        "prebiotic-soda",
        "Are gut-friendly sodas still growing?",
        "Les sodas bons pour l'intestin progressent-ils encore ?",
    ),
    (
        "tiktok-shop",
        "What do brands earn from TikTok Shop?",
        "Que rapporte la vente en direct dans l'application TikTok aux marques ?",
    ),
    ("protein-snacks", "Which snacks are adding protein?", "Quels en-cas ajoutent des protéines ?"),
    (
        "vintage-clothing",
        "Is second-hand clothing replacing new purchases?",
        "La seconde main remplace-t-elle l'achat de vêtements neufs ?",
    ),
    (
        "smart-glasses",
        "Are connected glasses finding buyers?",
        "Les lunettes connectées trouvent-elles des acheteurs ?",
    ),
    ("labubu", "What is left of the Labubu craze?", "Que reste-t-il de la folie des peluches de Pop Mart ?"),
    ("sunscreen", "What is new in daily sun protection?", "Quoi de neuf dans la protection solaire au quotidien ?"),
    (
        "run-clubs",
        "How do brands use running clubs?",
        "Comment les marques utilisent-elles les clubs de course à pied ?",
    ),
    ("creatine", "Is creatine moving beyond bodybuilders?", "La créatine sort-elle du monde de la musculation ?"),
    ("bnpl", "Do young shoppers split their payments?", "Les jeunes paient-ils en plusieurs fois ?"),
    ("mocktails", "What are people drinking instead of alcohol?", "Que boit-on à la place de l'alcool ?"),
    (
        "body-mist",
        "Why do teens collect perfumes?",
        "Pourquoi les adolescents collectionnent-ils les parfums ?",
    ),
    ("pickleball", "Which brands bet on pickleball?", "Quelles marques misent sur le pickleball ?"),
    (
        "dubai-chocolate",
        "Did the pistachio chocolate bar last?",
        "La tablette de chocolat à la pistache a-t-elle duré ?",
    ),
    ("kombucha", "How is fermented tea doing in stores?", "Comment se porte le thé fermenté en magasin ?"),
]
MODES = ("lexical", "dense", "hybrid", "hybrid_rerank")


def main() -> None:
    tagged: dict[str, set[int]] = {}
    for r in db.rows(
        "SELECT m.value v, m.doc_id d FROM mention m JOIN document x ON x.id=m.doc_id WHERE m.type='trend' AND x.duplicate_of IS NULL"
    ):
        tagged.setdefault(r["v"], set()).add(r["d"])
    usable = [q for q in QUESTIONS if len(tagged.get(q[0], ())) >= 5]
    print(f"{len(usable)} subjects used, skipped: {', '.join(q[0] for q in QUESTIONS if q not in usable) or 'none'}\n")
    search("warm up")
    print("| Mode | Language | Precision@5 | MRR@10 | Median ms |\n|---|---|---:|---:|---:|")
    for mode in MODES:
        for lang, col in (("en", 1), ("fr", 2)):
            p5, rr, ms = [], [], []
            for q in usable:
                t0 = time.perf_counter()
                hits = search(q[col], k=10, mode=mode, per_doc=1)
                ms.append((time.perf_counter() - t0) * 1000)
                good = [h.doc_id in tagged[q[0]] for h in hits]
                p5.append(sum(good[:5]) / 5)
                rr.append(next((1 / (i + 1) for i, g in enumerate(good) if g), 0))
            print(
                f"| {mode} | {lang} | {statistics.mean(p5):.2f} | {statistics.mean(rr):.2f} | {statistics.median(ms):.0f} |"
            )


if __name__ == "__main__":
    main()
