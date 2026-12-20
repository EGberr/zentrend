"""Background jobs: one worker thread, one source at a time, every run recorded.

A thread and a table replace a task queue: there is one machine, one user and a dozen jobs a day.
"""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Iterable
from datetime import UTC, datetime

from app import db
from app.config import settings
from app.connectors import CONNECTORS, Http, SourceError

log = logging.getLogger("zentrend.jobs")


class Worker:
    def __init__(self) -> None:
        self._queue: list[str] = []
        self._cv = threading.Condition()
        self._stop = False
        self._thread: threading.Thread | None = None
        self.current: dict | None = None

    # ── public ───────────────────────────────────────────────────────────────
    def start(self) -> None:
        with db.tx() as con:  # a crash or a forced quit leaves runs open
            con.execute("UPDATE run SET status='interrupted', finished_at=? WHERE status='running'", (db.now(),))
        self._stop = False
        self._thread = threading.Thread(target=self._loop, name="zentrend-worker", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        with self._cv:
            self._stop = True
            self._cv.notify()

    def enqueue(self, ids: Iterable[str]) -> list[str]:
        with self._cv:
            new = [i for i in ids if i not in self._queue and (self.current or {}).get("source") != i]
            self._queue += new
            self._cv.notify()
            return new

    def state(self) -> dict:
        return {"current": self.current, "queue": list(self._queue)}

    # ── loop ─────────────────────────────────────────────────────────────────
    def due(self) -> list[str]:
        last = {
            r["source"]: r["t"]
            for r in db.rows("SELECT source, MAX(started_at) t FROM run WHERE status IN ('ok','error') GROUP BY source")
        }
        errors = {
            r["source"]
            for r in db.rows("SELECT source, status FROM run WHERE id IN (SELECT MAX(id) FROM run GROUP BY source)")
            if r["status"] == "error"
        }
        out = []
        for c in CONNECTORS.values():
            if c.status != "ready":
                continue
            if c.id not in last:
                out.append(c.id)
                continue
            age = (datetime.now(UTC) - datetime.fromisoformat(last[c.id])).total_seconds() / 3600
            if age >= (min(c.every_hours, 2) if c.id in errors else c.every_hours):
                out.append(c.id)
        return out

    def _loop(self) -> None:
        dirty = False
        while not self._stop:
            with self._cv:
                if not self._queue and not dirty and settings.scheduler:
                    self._queue += self.due()
                if not self._queue and not dirty:
                    self._cv.wait(timeout=300)
                    continue
                job = self._queue.pop(0) if self._queue else None
            try:
                if job:
                    run_one(job, self._progress)
                    dirty = True
                else:  # the queue is drained: index, score and check alerts once
                    dirty = False
                    self._progress("analysis", "")
                    refresh_analysis(lambda s: self._progress("analysis", s))
            except Exception:
                log.exception("job failed")
            finally:
                self.current = None

    def _progress(self, source: str, text: str) -> None:
        self.current = {"source": source, "progress": text}


def run_one(source: str, progress=lambda s, t: None, http: Http | None = None) -> dict:
    c = CONNECTORS[source]
    if c.run is None or c.status != "ready":
        raise SourceError(f"{source} is not configured")
    with db.tx() as con:
        rid = con.execute(
            "INSERT INTO run(source, started_at, status) VALUES(?,?, 'running')", (source, db.now())
        ).lastrowid
    progress(source, "")
    t0 = time.perf_counter()
    try:
        r = c.run(http or Http(), lambda t: progress(source, t))
        status, added, dup, msg = "ok", r.added, r.duplicates, r.message
    except SourceError as exc:
        status, added, dup, msg = "error", 0, 0, str(exc)
    except Exception as exc:
        log.exception("%s failed", source)
        status, added, dup, msg = "error", 0, 0, f"{type(exc).__name__}: {exc}"[:300]
    with db.tx() as con:
        con.execute(
            "UPDATE run SET finished_at=?, status=?, added=?, duplicates=?, message=? WHERE id=?",
            (db.now(), status, added, dup, msg, rid),
        )
    log.info("%s %s added=%s dup=%s %.1fs %s", source, status, added, dup, time.perf_counter() - t0, msg)
    return {"source": source, "status": status, "added": added, "duplicates": dup, "message": msg}


def refresh_analysis(progress=lambda s: None) -> None:
    from app.intelligence import alerts, categories, engine
    from app.rag.index import embed_pending

    progress("categories")
    categories.retag()
    progress("scores")
    engine.refresh()
    alerts.evaluate()
    progress("index")
    embed_pending(progress)


worker = Worker()


def main() -> None:
    """`python -m app.jobs [source ...]`: collect from the command line (all due sources by default)."""
    import sys

    from app import catalog

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")
    logging.getLogger("httpx").setLevel(logging.WARNING)
    db.init()
    catalog.seed()
    ids = sys.argv[1:] or worker.due()
    for i in ids:
        run_one(i)
    refresh_analysis()


if __name__ == "__main__":
    main()
