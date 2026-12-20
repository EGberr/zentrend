"""SQLite storage: one file, WAL mode, FTS5 for lexical search.

SQLite rather than a server database: the product is single-user and local, the largest table
(daily observations) stays under a few million rows, and the same file holds the lexical index.
"""

from __future__ import annotations

import json
import sqlite3
import threading
from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime
from pathlib import Path
from typing import Any

from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS trend(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, name_fr TEXT NOT NULL, sector TEXT NOT NULL,
  description TEXT DEFAULT '', aliases TEXT NOT NULL DEFAULT '[]', query TEXT NOT NULL DEFAULT '',
  wiki TEXT NOT NULL DEFAULT '{}', off_query TEXT DEFAULT '', apps TEXT NOT NULL DEFAULT '[]',
  image TEXT DEFAULT '', origin TEXT NOT NULL DEFAULT 'watchlist', created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS brand(
  id TEXT PRIMARY KEY, name TEXT NOT NULL, sector TEXT NOT NULL, aliases TEXT NOT NULL DEFAULT '[]',
  wiki TEXT NOT NULL DEFAULT '{}'
);
-- entity is 'trend:<id>' or 'brand:<id>' or 'basket:<name>'; day is a proleptic ordinal (compact and sortable)
CREATE TABLE IF NOT EXISTS observation(
  entity TEXT NOT NULL, metric TEXT NOT NULL, geo TEXT NOT NULL, day INTEGER NOT NULL,
  value REAL NOT NULL, source TEXT NOT NULL,
  PRIMARY KEY(entity, metric, geo, day)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS document(
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, publisher TEXT NOT NULL, kind TEXT NOT NULL,
  url TEXT NOT NULL, title TEXT NOT NULL, text TEXT NOT NULL, lang TEXT DEFAULT 'en',
  published_at TEXT, fetched_at TEXT NOT NULL, simhash INTEGER NOT NULL, duplicate_of INTEGER,
  engagement REAL DEFAULT 0, meta TEXT NOT NULL DEFAULT '{}'
);
CREATE UNIQUE INDEX IF NOT EXISTS document_url ON document(url);
CREATE INDEX IF NOT EXISTS document_date ON document(published_at);
CREATE TABLE IF NOT EXISTS mention(
  doc_id INTEGER NOT NULL REFERENCES document(id) ON DELETE CASCADE, type TEXT NOT NULL, value TEXT NOT NULL,
  count INTEGER NOT NULL DEFAULT 1, PRIMARY KEY(doc_id, type, value)
) WITHOUT ROWID;
CREATE INDEX IF NOT EXISTS mention_value ON mention(type, value);
CREATE TABLE IF NOT EXISTS chunk(
  id INTEGER PRIMARY KEY, doc_id INTEGER NOT NULL REFERENCES document(id) ON DELETE CASCADE,
  ordinal INTEGER NOT NULL, text TEXT NOT NULL, vector BLOB, model TEXT
);
CREATE INDEX IF NOT EXISTS chunk_doc ON chunk(doc_id);
CREATE VIRTUAL TABLE IF NOT EXISTS chunk_fts USING fts5(title, text, tokenize='unicode61 remove_diacritics 2');
CREATE TABLE IF NOT EXISTS product(
  trend_id TEXT NOT NULL, name TEXT NOT NULL, brand TEXT DEFAULT '', url TEXT DEFAULT '', day INTEGER,
  countries TEXT DEFAULT '[]', source TEXT NOT NULL, PRIMARY KEY(trend_id, name, brand)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS stat(
  dataset TEXT NOT NULL, indicator TEXT NOT NULL, label TEXT NOT NULL, sector TEXT NOT NULL, geo TEXT NOT NULL,
  age TEXT NOT NULL, year INTEGER NOT NULL, value REAL NOT NULL, unit TEXT NOT NULL,
  PRIMARY KEY(dataset, indicator, geo, age, year)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS score(
  trend_id TEXT NOT NULL, day INTEGER NOT NULL, stage TEXT NOT NULL, payload TEXT NOT NULL,
  PRIMARY KEY(trend_id, day)
) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS run(
  id INTEGER PRIMARY KEY, source TEXT NOT NULL, started_at TEXT NOT NULL, finished_at TEXT, status TEXT NOT NULL,
  added INTEGER DEFAULT 0, duplicates INTEGER DEFAULT 0, message TEXT DEFAULT ''
);
CREATE INDEX IF NOT EXISTS run_source ON run(source, id);
CREATE TABLE IF NOT EXISTS alert_rule(
  id INTEGER PRIMARY KEY, trend_id TEXT, sector TEXT, metric TEXT NOT NULL, op TEXT NOT NULL, threshold TEXT NOT NULL,
  created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS alert_event(
  id INTEGER PRIMARY KEY, rule_id INTEGER, trend_id TEXT NOT NULL, kind TEXT NOT NULL, detail TEXT NOT NULL,
  created_at TEXT NOT NULL, seen INTEGER NOT NULL DEFAULT 0, dedupe TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS kv(key TEXT PRIMARY KEY, value TEXT NOT NULL, updated_at TEXT NOT NULL);
"""

_local = threading.local()
_write_lock = threading.RLock()


def connect(path: Path | None = None) -> sqlite3.Connection:
    path = path or settings.db_path
    path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(path, timeout=30, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con


def db() -> sqlite3.Connection:
    """One connection per thread and per database path (tests switch paths)."""
    path = str(settings.db_path)
    if getattr(_local, "path", None) != path:
        _local.con = connect()
        _local.path = path
    return _local.con


def init() -> None:
    with _write_lock:
        con = db()
        con.executescript(SCHEMA)
        if "description_fr" not in {r["name"] for r in con.execute("PRAGMA table_info(trend)")}:
            con.execute("ALTER TABLE trend ADD COLUMN description_fr TEXT DEFAULT ''")
            con.commit()
        if "audience" not in {r["name"] for r in con.execute("PRAGMA table_info(document)")}:
            # 2 = about young people, 1 = mentions them, 0 = does not
            from app.text import audience

            con.execute("ALTER TABLE document ADD COLUMN audience INTEGER NOT NULL DEFAULT 0")
            con.create_function("audience", 2, audience)
            con.execute("UPDATE document SET audience=audience(title, text)")
            con.commit()


@contextmanager
def tx() -> Iterator[sqlite3.Connection]:
    """Serialised write transaction."""
    with _write_lock:
        con = db()
        try:
            yield con
            con.commit()
        except BaseException:
            con.rollback()
            raise


def rows(sql: str, args: Iterable[Any] = ()) -> list[dict[str, Any]]:
    return [dict(r) for r in db().execute(sql, tuple(args))]


def one(sql: str, args: Iterable[Any] = ()) -> dict[str, Any] | None:
    r = db().execute(sql, tuple(args)).fetchone()
    return dict(r) if r else None


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def today() -> int:
    return datetime.now(UTC).date().toordinal()


def iso(day: int) -> str:
    return date.fromordinal(day).isoformat()


def kv_get(key: str, default: Any = None) -> Any:
    r = one("SELECT value FROM kv WHERE key=?", (key,))
    return json.loads(r["value"]) if r else default


def kv_set(key: str, value: Any) -> None:
    with tx() as con:
        con.execute(
            "INSERT INTO kv VALUES(?,?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value, updated_at=excluded.updated_at",
            (key, json.dumps(value, ensure_ascii=False), now()),
        )


def observe(points: Iterable[tuple[str, str, str, int, float, str]]) -> int:
    """Upsert (entity, metric, geo, day, value, source) points. Returns the number of rows written."""
    pts = list(points)
    with tx() as con:
        con.executemany(
            "INSERT INTO observation VALUES(?,?,?,?,?,?) ON CONFLICT DO UPDATE SET value=excluded.value, source=excluded.source",
            pts,
        )
    return len(pts)
