"""Hybrid retrieval over SQLite: FTS5 (BM25) + multilingual embeddings, fused with RRF, then reranked.

Vectors live next to their chunk in the database and are searched by brute force in NumPy: at this scale
(tens of thousands of chunks) an exact scan takes about a millisecond, so a vector server would add an
operational dependency and an approximation for nothing.
"""

from __future__ import annotations

import logging
import platform
import re
import sqlite3
import threading
from dataclasses import dataclass, field
from typing import Literal

import numpy as np

from app import db
from app.catalog.categories import CATEGORIES, find
from app.config import settings
from app.rag.lexicon import to_english

log = logging.getLogger("zentrend.rag")
Mode = Literal["lexical", "dense", "hybrid", "hybrid_rerank"]
MAX_CHARS, SPLIT = 380, 2
RRF_K, POOL, RERANK_POOL = 60, 50, 40
FIGURE = 0.16  # a passage that states a share or an amount is better evidence than one that only names the subject
STATES = re.compile(r"\d\s?(?:%|percent|per cent)|[$€£]\s?\d|\d\s?€|percent of", re.I)
FUSION = 0.3  # weight of the first-stage score after reranking
CATEGORY_BOOST = 1.5  # a document that names the category asked about
E5, MMARCO = (
    "Xenova/multilingual-e5-small",
    "cross-encoder/mmarco-mMiniLMv2-L12-H384-v1",
)  # both read French and English
KIND_PRIOR = {"report": 1.15, "import": 1.15, "press": 1.0, "reference": 0.9, "social": 0.8}
AGE = ((1095, 0.7),)  # days since publication, weight: an old survey no longer says what people do today
STOP = set(
    "a an and are as at be by for from how in is it its of on or that the their this to was what when which who why will with does do "
    "au aux avec ce ces cette dans de des du elle en est et il ils la le les leur mais ne nous ou par pas pour qu que quel quelle quelles quels qui "
    "sa se ses son sont sur un une vers y sous plus moins tendance tendances trend trends".split()
)


def split(text: str) -> list[str]:
    """Passages of a few sentences. A figure is found by the sentence that states it: in a long passage the
    surrounding text drowns it. Readers get the neighbouring passages back (see `widen`)."""
    out, buf = [], ""
    for part in re.split(r"(?<=[.!?])\s+(?=[^a-z\s])|\n+", text.strip()):
        part = part.strip()
        while len(part) > MAX_CHARS:
            cut = max(part.rfind(" ", 0, MAX_CHARS), MAX_CHARS // 2)
            if buf:
                out.append(buf)
                buf = ""
            out.append(part[:cut].strip())
            part = part[cut:].strip()
        if buf and len(buf) + len(part) > MAX_CHARS:
            out.append(buf)
            buf = ""
        buf = f"{buf} {part}".strip()
    if buf:
        out.append(buf)
    return out


def rechunk() -> int:
    """Split every stored document again when the way of splitting changes."""
    if db.kv_get("split") == SPLIT:
        return 0
    docs = db.rows("SELECT id, title, text FROM document")
    with db.tx() as con:
        con.execute("DELETE FROM chunk_fts")
        con.execute("DELETE FROM chunk")
        for d in docs:
            add_chunks(con, d["id"], d["title"], d["text"])
    db.kv_set("split", SPLIT)
    return len(docs)


def widen(doc_id: int, ordinal: int) -> str:
    """The passage with its neighbours, as the writer and the reader see it."""
    rs = db.rows(
        "SELECT text FROM chunk WHERE doc_id=? AND ordinal BETWEEN ? AND ? ORDER BY ordinal",
        (doc_id, ordinal - 1, ordinal + 1),
    )
    return "\n".join(r["text"] for r in rs)


def add_chunks(con: sqlite3.Connection, doc_id: int, title: str, text: str) -> None:
    for i, part in enumerate(split(text) or [title]):
        cur = con.execute("INSERT INTO chunk(doc_id, ordinal, text) VALUES(?,?,?)", (doc_id, i, part))
        con.execute("INSERT INTO chunk_fts(rowid, title, text) VALUES(?,?,?)", (cur.lastrowid, title, part))


# ── models (loaded on first use) ─────────────────────────────────────────────
_lock = threading.Lock()
_models: dict[str, object] = {}


def embedder():
    with _lock:
        if "embed" not in _models:
            from fastembed import TextEmbedding
            from fastembed.common.model_description import ModelSource, PoolingType

            if settings.embedding_model == E5:
                TextEmbedding.add_custom_model(
                    model=E5, pooling=PoolingType.MEAN, normalization=True, sources=ModelSource(hf=E5), dim=384, model_file="onnx/model_quantized.onnx"
                )  # fmt: skip
            _models["embed"] = TextEmbedding(settings.embedding_model, cache_dir=str(settings.model_cache), threads=6)
        return _models["embed"]


def reranker():
    with _lock:
        if "rerank" not in _models:
            from fastembed.common.model_description import ModelSource
            from fastembed.rerank.cross_encoder import TextCrossEncoder

            if settings.reranker_model == MMARCO:
                file = "model_qint8_arm64" if platform.machine() in ("arm64", "aarch64") else "model_quint8_avx2"
                TextCrossEncoder.add_custom_model(
                    model=MMARCO, model_file=f"onnx/{file}.onnx", sources=ModelSource(hf=MMARCO)
                )
            _models["rerank"] = TextCrossEncoder(
                settings.reranker_model, cache_dir=str(settings.model_cache), threads=6
            )
        return _models["rerank"]


def embed(texts: list[str], query: bool = False) -> np.ndarray:
    if settings.embedding_model == E5:  # this family expects to be told what it reads
        texts = [f"{'query' if query else 'passage'}: {t}" for t in texts]
    v = np.array(list(embedder().embed(texts, batch_size=32)), dtype=np.float32)
    return v / np.clip(np.linalg.norm(v, axis=1, keepdims=True), 1e-9, None)


def embed_pending(progress=lambda s: None) -> int:
    """Embed the chunks that have no vector for the current model (incremental)."""
    rechunk()
    if not settings.use_dense:
        return 0
    todo = db.rows(
        "SELECT c.id, d.title, c.text FROM chunk c JOIN document d ON d.id=c.doc_id WHERE c.vector IS NULL OR c.model IS NOT ?",
        (settings.embedding_model,),
    )
    for i in range(0, len(todo), 128):
        batch = todo[i : i + 128]
        vecs = embed([f"{r['title']}\n{r['text']}" for r in batch])
        with db.tx() as con:
            con.executemany(
                "UPDATE chunk SET vector=?, model=? WHERE id=?",
                [
                    (v.astype(np.float16).tobytes(), settings.embedding_model, r["id"])
                    for v, r in zip(vecs, batch, strict=True)
                ],
            )
        progress(f"{min(i + 128, len(todo))}/{len(todo)}")
    return len(todo)


_matrix: tuple[tuple, np.ndarray, np.ndarray] | None = None


def matrix() -> tuple[np.ndarray, np.ndarray]:
    global _matrix
    v = db.one(
        "SELECT COUNT(*) n, COALESCE(MAX(id),0) m FROM chunk WHERE vector IS NOT NULL AND model=?",
        (settings.embedding_model,),
    )
    key = (str(settings.db_path), v["n"], v["m"])
    if _matrix is None or _matrix[0] != key:
        rs = db.rows(
            "SELECT id, vector FROM chunk WHERE vector IS NOT NULL AND model=? ORDER BY id", (settings.embedding_model,)
        )
        ids = np.array([r["id"] for r in rs], dtype=np.int64)
        m = (
            np.stack([np.frombuffer(r["vector"], np.float16) for r in rs]).astype(np.float32)
            if rs
            else np.zeros((0, 384), np.float32)
        )
        _matrix = (key, ids, m)
    return _matrix[1], _matrix[2]


# ── search ───────────────────────────────────────────────────────────────────
@dataclass
class Hit:
    chunk_id: int
    doc_id: int
    score: float
    title: str
    text: str
    publisher: str
    kind: str
    url: str
    published_at: str | None
    ranks: dict[str, int] = field(default_factory=dict)

    def to_dict(self) -> dict:
        return {**self.__dict__, "score": round(self.score, 4)}


def fts_query(q: str) -> str:
    words = [w for w in re.findall(r"\w+", q.lower()) if w not in STOP and len(w) > 1]
    return " OR ".join(f'"{w}"' for w in dict.fromkeys(words))


def _age(published_at: str | None) -> float:
    if not published_at:
        return 1.0  # unknown: the writer is told to prefer dated studies
    days = db.today() - db.date.fromisoformat(published_at[:10]).toordinal()
    return next((w for d, w in reversed(AGE) if days > d), 1.0)


def search(
    query: str,
    k: int = 8,
    mode: Mode = "hybrid_rerank",
    trends: list[str] | None = None,
    kinds: list[str] | None = None,
    since: str | None = None,
    rerank_query: str | None = None,
    per_doc: int = 2,
    audience: int = 0,
) -> list[Hit]:
    where, args = ["d.duplicate_of IS NULL"], []
    if trends:
        where.append(
            f"d.id IN (SELECT doc_id FROM mention WHERE type='trend' AND value IN ({','.join('?' * len(trends))}))"
        )
        args += trends
    if kinds:
        where.append(f"d.kind IN ({','.join('?' * len(kinds))})")
        args += kinds
    if since:
        where.append("d.published_at >= ?")
        args.append(since)
    if audience:
        where.append("d.audience >= ?")
        args.append(audience)
    cond = " AND ".join(where)
    filtered = bool(trends or kinds or since or audience)
    allowed = (
        {r["id"] for r in db.rows(f"SELECT c.id FROM chunk c JOIN document d ON d.id=c.doc_id WHERE {cond}", args)}
        if filtered
        else None
    )  # noqa: S608
    if allowed is not None and not allowed:
        return []

    # A French question is searched twice: as written, and with its words in English.
    english = to_english(query)
    about = find(query) or (find(english) if english else [])
    if english and about:  # the category's own words, for what the word list does not know
        english += " " + " ".join(CATEGORIES[c].en for c in about[:1])
    asked = [query, english] if english else [query]
    ranked: dict[str, list[int]] = {}
    if mode != "dense":
        for n, q in enumerate(asked):
            if not (fq := fts_query(q)):
                continue
            ids = [
                r["rowid"]
                for r in db.rows(
                    "SELECT rowid FROM chunk_fts WHERE chunk_fts MATCH ? ORDER BY bm25(chunk_fts, 2.0, 1.0) LIMIT 1500",
                    (fq,),
                )
            ]
            ranked["lexical" + "_en" * n] = [i for i in ids if allowed is None or i in allowed][:POOL]
    if mode != "lexical" and settings.use_dense:
        try:
            ids, m = matrix()
            if len(ids):
                for n, v in enumerate(embed(asked, query=True)):
                    s = m @ v
                    if allowed is not None:
                        s = np.where(np.isin(ids, np.fromiter(allowed, np.int64)), s, -np.inf)
                    top = np.argsort(-s)[:POOL]
                    ranked["dense" + "_en" * n] = [int(ids[i]) for i in top if np.isfinite(s[i]) and s[i] > 0.15]
        except Exception as exc:  # first run without network: the model cannot be downloaded
            log.warning("dense retrieval unavailable: %s", exc)

    fused: dict[int, float] = {}
    ranks: dict[int, dict[str, int]] = {}
    for name, ids_ in ranked.items():
        for r, i in enumerate(ids_):
            fused[i] = fused.get(i, 0) + 1 / (RRF_K + r + 1)
            ranks.setdefault(i, {})[name] = r + 1
    if not fused:
        return []
    marks = ",".join("?" * len(fused))
    meta = {r["id"]: r for r in db.rows(
        f"SELECT c.id, c.doc_id, c.ordinal, c.text, d.title, d.publisher, d.kind, d.url, d.published_at FROM chunk c JOIN document d ON d.id=c.doc_id "  # noqa: S608
        f"WHERE c.id IN ({marks}) AND d.duplicate_of IS NULL", list(fused))}  # fmt: skip
    named = (
        {
            r["doc_id"]
            for r in db.rows(
                f"SELECT DISTINCT doc_id FROM mention WHERE type='category' AND value IN ({','.join('?' * len(about))})",
                about,
            )
        }  # noqa: S608
        if about
        else set()
    )

    def prior(m_) -> float:
        return (
            KIND_PRIOR.get(m_["kind"], 1) * _age(m_["published_at"]) * (CATEGORY_BOOST if m_["doc_id"] in named else 1)
        )

    score = {i: s * prior(meta[i]) for i, s in fused.items() if i in meta}
    order = sorted(score, key=lambda i: -score[i])

    if mode == "hybrid_rerank" and settings.use_reranker and len(order) > 2:
        try:
            pool = order[:RERANK_POOL]
            texts = [f"{meta[i]['title']}\n{meta[i]['text']}"[:600] for i in pool]
            ce = np.max(
                [list(reranker().rerank(q, texts)) for q in ([rerank_query] if rerank_query else asked)], axis=0
            )
            ce = 1 / (1 + np.exp(-ce))
            # The cross-encoder judges the sentence, the fusion remembers the searches that agreed on the document.
            first = np.array([score[i] for i in pool]) / score[pool[0]]
            score = {
                i: float(c)
                for i, c in zip(
                    pool,
                    (1 - FUSION) * ce
                    + FUSION * first
                    + np.array(
                        [
                            FIGURE * bool(STATES.search(meta[i]["text"])) + 0.5 * (_age(meta[i]["published_at"]) - 1)
                            for i in pool
                        ]
                    ),
                    strict=True,
                )
            }
            order = sorted(pool, key=lambda i: -score[i])
            for r, i in enumerate(order):
                ranks[i]["rerank"] = r + 1
        except Exception as exc:
            log.warning("reranker unavailable: %s", exc)

    out: list[Hit] = []
    seen: dict[int, list[int]] = {}
    for i in order:
        m_ = meta[i]
        had = seen.setdefault(m_["doc_id"], [])
        if len(had) >= per_doc or any(abs(m_["ordinal"] - o) <= 2 for o in had):  # already shown with its neighbours
            continue
        had.append(m_["ordinal"])
        out.append(
            Hit(
                i,
                m_["doc_id"],
                score[i],
                m_["title"],
                widen(m_["doc_id"], m_["ordinal"]),
                m_["publisher"],
                m_["kind"],
                m_["url"],
                m_["published_at"],
                ranks[i],
            )
        )
        if len(out) == k:
            break
    return out
