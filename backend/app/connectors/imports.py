"""File imports: the supported route for sources that offer an export but no open API (TikTok Creative Center,
Google Trends, licensed studies)."""

from __future__ import annotations

import csv
import io
import re
from datetime import date, datetime

from app import catalog, db
from app.connectors.base import Doc, Result, SourceError, store_docs
from app.text import alias_pattern

METRICS = {
    "google_trends": "gt_interest",
    "tiktok": "tiktok_views",
    "tiktok_shop": "ttshop_units",
    "sales": "sales_units",
}


def _num(s: str) -> float | None:
    s = s.strip().replace("\xa0", "").replace(" ", "")
    if s in ("<1", "< 1"):
        return 0.5
    m = re.fullmatch(r"([\d.,]+)([KMB]?)", s, re.I)
    if not m:
        return None
    body = (
        m[1].replace(",", "") if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?|\d+(\.\d+)?", m[1]) else m[1].replace(",", ".")
    )
    try:
        return float(body) * {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}[m[2].upper()]
    except ValueError:
        return None


def _date(s: str) -> date | None:
    s = s.strip()
    for fmt, n in (("%Y-%m-%d", 10), ("%d/%m/%Y", 10), ("%Y-%m", 7), ("%Y-%m-%dT%H", 13)):
        try:
            return datetime.strptime(s[:n], fmt).date()
        except ValueError:
            continue
    return None


def match_trend(label: str) -> str | None:
    for t in catalog.trends():
        if label.strip().lower() in (t["id"], t["name"].lower(), t["name_fr"].lower()) or alias_pattern(
            t["aliases"]
        ).search(label):
            return t["id"]
    return None


def import_series(raw: bytes, source: str) -> Result:
    """Google Trends' 'multiTimeline' export, or any CSV with one date column and one column per trend,
    or a long CSV with the headers trend,date,value[,geo]."""
    if source not in METRICS:
        raise SourceError(f"unknown series source '{source}'")
    text = raw.decode("utf-8-sig", errors="replace")
    lines = text.splitlines()
    start = next(
        (i for i, ln in enumerate(lines) if max(len(next(csv.reader([ln], delimiter=d), [])) for d in ",;") >= 2), None
    )
    if start is None:
        raise SourceError("no table found in this file")
    body = "\n".join(lines[start:])
    delim = ";" if lines[start].count(";") > lines[start].count(",") else ","
    table = [r for r in csv.reader(io.StringIO(body), delimiter=delim) if any(c.strip() for c in r)]
    head = [h.strip() for h in table[0]]
    low = [h.lower() for h in head]
    pts, unknown = [], set()
    if {"trend", "date", "value"} <= set(low):
        ix = {k: low.index(k) for k in ("trend", "date", "value")}
        gi = low.index("geo") if "geo" in low else None
        for r in table[1:]:
            tid, d, v = match_trend(r[ix["trend"]]), _date(r[ix["date"]]), _num(r[ix["value"]])
            if tid is None:
                unknown.add(r[ix["trend"]])
            elif d and v is not None:
                pts.append(
                    (
                        f"trend:{tid}",
                        METRICS[source],
                        (r[gi].lower() if gi is not None else "world") or "world",
                        d.toordinal(),
                        v,
                        source,
                    )
                )
    else:
        cols = {}
        for i, h in enumerate(head[1:], 1):
            m = re.match(r"(.+?)(?::\s*\((.+)\))?$", h)
            tid = match_trend(m[1]) if m else None
            if tid:
                cols[i] = (tid, "world" if not m[2] or re.search("world|monde", m[2], re.I) else m[2].lower())
            else:
                unknown.add(h)
        for r in table[1:]:
            d = _date(r[0])
            for i, (tid, geo) in cols.items():
                if d and i < len(r) and (v := _num(r[i])) is not None:
                    pts.append((f"trend:{tid}", METRICS[source], geo, d.toordinal(), v, source))
    if not pts:
        raise SourceError(
            "no row matched a tracked trend" + (f" (unknown: {', '.join(sorted(unknown)[:5])})" if unknown else "")
        )
    n = db.observe(pts)
    return Result(
        n, 0, f"{len({p[0] for p in pts})} trends" + (f", ignored: {', '.join(sorted(unknown)[:5])}" if unknown else "")
    )


def import_document(raw: bytes, filename: str, publisher: str, published: str | None = None) -> Result:
    """A study you are allowed to use: PDF, Markdown, text or HTML. It stays in the local database."""
    name = filename.rsplit("/", 1)[-1]
    if name.lower().endswith(".pdf"):
        from pypdf import PdfReader
        from pypdf.errors import PyPdfError

        try:
            pages = [p.extract_text() or "" for p in PdfReader(io.BytesIO(raw)).pages]
        except PyPdfError as exc:
            raise SourceError("unreadable PDF") from exc
        text = "\n\n".join(pages)
        if len(text.strip()) < 200:
            raise SourceError("this PDF has no text layer (scanned pages need OCR first)")
    elif name.lower().endswith((".md", ".txt", ".html", ".htm")):
        text = raw.decode("utf-8", errors="replace")
    else:
        raise SourceError("supported formats: PDF, Markdown, text, HTML")
    title = re.sub(r"[-_]+", " ", name.rsplit(".", 1)[0]).strip()
    import hashlib

    url = f"https://import.local/{hashlib.sha256(raw).hexdigest()[:20]}"
    return store_docs(
        "import", [Doc(publisher or "Imported study", "import", url, title, text, published, meta={"file": name})]
    )
