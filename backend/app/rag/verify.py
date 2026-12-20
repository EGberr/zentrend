"""Citation check: after writing, every sentence with a figure is compared with the evidence it cites.

This runs outside the model. It catches invented or misattributed numbers; it does not judge the reasoning."""

from __future__ import annotations

import re

from app.rag.evidence import Evidence

CITE = re.compile(r"\[((?:[TDOB]\d+)(?:\s*[,;]\s*[TDOB]\d+)*)\]")
NUM = re.compile(r"(?<![\w.])[-+−]?\d{1,3}(?:[ \u202f\xa0,]\d{3})+(?:[.,]\d+)?|(?<![\w.])[-+−]?\d+(?:[.,]\d+)?")
# Figures that belong to the question or to the method, not to a finding.
HARMLESS = re.compile(
    r"\b(?:16|24|25|13|90|30|100|12|52)\b(?=[\s-]*(?:à|-|–|to|ans|years?|semaines?|weeks?|jours?|days?|/|mois|months?))|/\s?100|\b(?:19|20)\d\d\b"
    r"|\b\d{2}\s?(?:-|–|à|to)\s?\d{2}(?=[\s-]*(?:ans|years?))"
    r"|\b(?:\d{1,2}|1er) (?:janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|january|february|march|april|may|june|july|august|september|october|november|december)\b"
    r"|\b(?:january|february|march|april|may|june|july|august|september|october|november|december) \d{1,2}\b",
    re.I,
)

ADVICE = re.compile(
    r"^\W*(?:à faire|what to do)\b", re.I
)  # a recommendation is not a finding: only its citations count


UNITS = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "twenty thirty forty fifty sixty seventy eighty ninety".split()
SPELLED = re.compile(rf"\b(?:({'|'.join(TENS)})(?:[- ]({'|'.join(UNITS[1:10])}))?|({'|'.join(UNITS[3:])}))\b", re.I)


def spelled(text: str) -> list[float]:
    """Numbers a source writes in words: fifty-seven percent, six in 10."""
    return [
        float(
            UNITS.index(m[3].lower())
            if m[3]
            else 20 + 10 * TENS.index(m[1].lower()) + (UNITS.index(m[2].lower()) if m[2] else 0)
        )
        for m in SPELLED.finditer(text)
    ]


def numbers(text: str) -> list[float]:
    out = []
    for m in NUM.finditer(text):
        raw = m[0].replace("−", "-").replace("\u202f", "").replace("\xa0", "").replace(" ", "")
        raw = re.sub(r",(?=\d{3}(?:\D|$))", "", raw).replace(",", ".")
        try:
            out.append(abs(float(raw)))
        except ValueError:
            continue
    return out


def sentences(text: str) -> list[str]:
    text = re.sub(r"\n+", "\n", text)
    # keep a citation that follows the full stop attached to its sentence
    parts = re.split(r"(?<=[.!?:])\s+(?=[^\s\[])|\n", text)
    return [p.strip() for p in parts if p.strip()]


def cites(text: str) -> list[str]:
    return [x.strip() for m in CITE.finditer(text) for x in re.split(r"[,;]", m[1])]


def verify(answer: str, ev: Evidence) -> dict:
    known = {i.id: i for i in ev.items}
    cited: set[str] = set()
    checked, issues = 0, []
    pairs = [(s, line) for line in re.sub(r"(?m)^\s*\d+[.)]\s+", "- ", answer).split("\n") for s in sentences(line)]
    for s, line in pairs:
        ids = cites(s)
        bad = [i for i in ids if i not in known]
        cited |= {i for i in ids if i in known}
        if bad:
            issues.append({"sentence": s, "reason": "unknown_source", "detail": ", ".join(bad)})
        body = HARMLESS.sub(" ", CITE.sub(" ", s))
        nums = [n for n in numbers(body) if n > 2]  # "two brands", "1 in 2": wording, not data
        if not nums or ADVICE.search(line) and not ids:
            continue
        checked += 1
        ids = ids or cites(line)  # a source given once for a whole bullet or paragraph covers its sentences
        if not ids:
            issues.append({"sentence": s, "reason": "no_citation", "detail": ""})
            continue
        pool = [
            n for i in ids if i in known for t in [f"{known[i].title} {known[i].text}"] for n in numbers(t) + spelled(t)
        ]
        off = [n for n in nums if not any(abs(n - p) <= max(0.6, 0.03 * p) for p in pool)]
        if off:
            issues.append({"sentence": s, "reason": "not_in_source", "detail": ", ".join(f"{n:g}" for n in off)})
    failing = {i["sentence"] for i in issues if i["reason"] != "unknown_source"}
    return {"checked": checked, "supported": checked - len(failing), "cited": sorted(cited), "issues": issues}
