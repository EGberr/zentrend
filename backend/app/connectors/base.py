"""Connector contract and a polite shared HTTP client."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from typing import Any, Literal
from urllib.parse import unquote, urlsplit

import httpx

from app import db
from app.config import settings
from app.text import audience, canonical_url, clean_html, extract, hamming, simhash

log = logging.getLogger("zentrend.ingest")

# Minimum seconds between two requests to the same host.
PACE = {
    "wikimedia.org": 6.2,
    "wikipedia.org": 1.0,
    "api.bsky.app": 0.25,
    "search.openfoodfacts.org": 6.5,
    "world.openbeautyfacts.org": 6.5,
    "api.gdeltproject.org": 8.0,
    "oauth.reddit.com": 1.0,
}


class SourceError(RuntimeError):
    """A readable reason why a source could not be collected."""


class Http:
    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        self.client = httpx.Client(
            timeout=45, follow_redirects=True, headers={"User-Agent": settings.user_agent}, transport=transport
        )
        self._next: dict[str, float] = {}
        self._lock = threading.Lock()
        self.paced = transport is None

    def _wait(self, host: str) -> None:
        gap = next((v for k, v in PACE.items() if host.endswith(k)), 0.3)
        with self._lock:
            at = max(time.monotonic(), self._next.get(host, 0.0))
            self._next[host] = at + gap
        if self.paced and (d := at - time.monotonic()) > 0:
            time.sleep(d)

    def get(self, url: str, params: dict[str, Any] | None = None, retries: int = 3, **kw: Any) -> httpx.Response:
        host = urlsplit(url).netloc
        for attempt in range(retries + 1):
            self._wait(host)
            try:
                r = self.client.get(url, params=params, **kw)
            except httpx.HTTPError as exc:
                if attempt == retries:
                    raise SourceError(f"{host}: {type(exc).__name__}") from exc
            else:
                if r.status_code < 400 or r.status_code == 404:
                    return r
                if r.status_code not in (429, 500, 502, 503, 504) or attempt == retries:
                    raise SourceError(f"{host} answered HTTP {r.status_code}")
                if self.paced:
                    ra = r.headers.get("retry-after", "")
                    time.sleep(min(float(ra) + 1 if ra.isdigit() else 2.0 * 2**attempt, 90))
                continue
            if self.paced:
                time.sleep(1.5 * 2**attempt)
        raise SourceError(f"{host}: no answer")


@dataclass
class Doc:
    publisher: str
    kind: Literal["press", "report", "social", "reference", "import"]
    url: str
    title: str
    text: str
    published_at: str | None = None
    lang: str = "en"
    engagement: float = 0.0
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class Result:
    added: int = 0
    duplicates: int = 0
    message: str = ""


Progress = Callable[[str], None]


@dataclass
class Connector:
    """One source. `needs` lists the settings that must be filled in before it may run."""

    id: str
    name: str
    family: str  # curiosity · conversation · media · commerce · official · discovery
    role: str
    role_fr: str
    access: str
    access_fr: str
    limits: str
    limits_fr: str
    url: str
    every_hours: float
    run: Callable[[Http, Progress], Result] | None = None
    needs: tuple[str, ...] = ()
    blocked: str = ""  # why it can't be automated, when it can't
    blocked_fr: str = ""

    @property
    def status(self) -> Literal["ready", "needs_key", "import_only"]:
        if self.run is None:
            return "import_only"
        return "ready" if all(getattr(settings, n) for n in self.needs) else "needs_key"


def parse_date(raw: str | None) -> str | None:
    if not raw:
        return None
    raw = raw.strip()
    try:
        d = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            d = parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            for fmt in ("%a, %d %b %Y", "%B %d, %Y"):
                try:
                    d = datetime.strptime(raw, fmt)
                    break
                except ValueError:
                    continue
            else:
                return None
    return (d.replace(tzinfo=UTC) if d.tzinfo is None else d.astimezone(UTC)).isoformat(timespec="seconds")


def _replace(old: dict, d: Doc, title: str, text: str) -> None:
    from app.rag.index import add_chunks

    meta = db.json.dumps(d.meta)
    if hamming(old["simhash"], sh := simhash(f"{title} {text}")) <= 3:
        with db.tx() as con:
            con.execute("UPDATE document SET meta=? WHERE id=?", (meta, old["id"]))
        return
    with db.tx() as con:
        con.execute("DELETE FROM chunk_fts WHERE rowid IN (SELECT id FROM chunk WHERE doc_id=?)", (old["id"],))
        con.execute("DELETE FROM chunk WHERE doc_id=?", (old["id"],))
        con.execute("DELETE FROM mention WHERE doc_id=?", (old["id"],))
        con.execute(
            "UPDATE document SET title=?, text=?, fetched_at=?, simhash=?, meta=?, audience=?, duplicate_of=NULL WHERE id=?",
            (title, text, db.now(), sh, meta, audience(title, text), old["id"]),
        )
        con.executemany(
            "INSERT INTO mention VALUES(?,?,?,?)",
            [(old["id"], k, v, n) for (k, v), n in extract(f"{title}\n{text}").items()],
        )
        add_chunks(con, old["id"], title, text)


def store_docs(source: str, docs: list[Doc], keep_unmatched: bool = True, refresh: bool = False) -> Result:
    """Normalise, deduplicate (URL, then SimHash against the last 60 days) and tag documents. With `refresh`, a page
    that was rewritten since the last visit replaces the version kept."""
    from app.rag.index import add_chunks

    res = Result()
    recent = [
        (r["id"], r["simhash"])
        for r in db.rows(
            "SELECT id, simhash FROM document WHERE duplicate_of IS NULL AND fetched_at > datetime('now','-60 day')"
        )
    ]
    for d in docs:
        title, text = (
            clean_html(unquote(d.title) if "%20" in d.title else d.title)[:300],
            clean_html(d.text),
        )  # some PDFs are titled by their file name
        url = canonical_url(d.url)
        if not title:
            continue
        if old := db.one("SELECT id, simhash FROM document WHERE url=?", (url,)):
            if refresh:
                _replace(old, d, title, text)
            res.duplicates += 1
            continue
        entities = extract(f"{title}\n{text}")
        if not keep_unmatched and not any(k == "trend" for k, _ in entities):
            continue
        sh = simhash(f"{title} {text}")
        # Short texts collide too easily for a near-duplicate test.
        dup = next((i for i, h in recent if hamming(h, sh) <= 3), None) if len(text) > 120 else None
        with db.tx() as con:
            cur = con.execute(
                """INSERT INTO document(source,publisher,kind,url,title,text,lang,published_at,fetched_at,simhash,duplicate_of,engagement,meta,audience)
                   VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
                (source, d.publisher, d.kind, url, title, text, d.lang, d.published_at, db.now(), sh, dup, d.engagement, db.json.dumps(d.meta), audience(title, text)),
            )  # fmt: skip
            doc_id = cur.lastrowid
            con.executemany(
                "INSERT INTO mention VALUES(?,?,?,?)", [(doc_id, k, v, n) for (k, v), n in entities.items()]
            )
            if dup is None:
                add_chunks(con, doc_id, title, text)
        if dup is None:
            recent.append((doc_id, sh))
            res.added += 1
        else:
            res.duplicates += 1
    return res
