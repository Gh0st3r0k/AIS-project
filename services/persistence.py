"""Transactional schema upgrades and a retryable PEP outcome queue."""

import logging
from pathlib import Path
from threading import Event, Thread

from alembic import command
from alembic.config import Config
from sqlalchemy import text

log = logging.getLogger("uvicorn.error")


def migrate(db):
    cfg = Config()
    cfg.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    with db.begin() as conn:
        conn.execute(text("select pg_advisory_xact_lock(869945)"))
        cfg.attributes["connection"] = conn
        command.upgrade(cfg, "head")


def enqueue(conn, did):
    conn.execute(text("insert into pending_outcomes(id) values (:id)"), {"id": did})


def register_retry(app, db, send):
    stopped = Event()

    def retry():
        while not stopped.wait(4):
            try:
                with db.connect() as conn:
                    pending = (
                        conn.execute(
                            text(
                                "select id from pending_outcomes where created_at < now() - interval '3 seconds' order by created_at limit 10"
                            )
                        )
                        .scalars()
                        .all()
                    )
                for did in pending:
                    if stopped.is_set():
                        break
                    send(did)
            except Exception:
                log.error("Outcome retry unavailable")

    thread = Thread(target=retry, name="audit-retry", daemon=True)
    app.add_event_handler("startup", thread.start)
    app.add_event_handler("shutdown", stopped.set)
