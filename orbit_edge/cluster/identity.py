"""Persistent per-worker identity and enrollment credential."""

from dataclasses import dataclass
import os
from pathlib import Path
import secrets
import sqlite3
from uuid import uuid4


@dataclass(frozen=True)
class WorkerIdentity:
    node_id: str
    node_token: str


def load_or_create_identity(path: str | Path) -> WorkerIdentity:
    """Persist the ID and credential together; concurrent opens reuse the same pair."""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(target, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    except FileExistsError:
        pass
    else:
        os.close(descriptor)
    connection = sqlite3.connect(target, timeout=5)
    try:
        with connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS worker_identity ("
                "singleton INTEGER PRIMARY KEY CHECK(singleton = 1), "
                "node_id TEXT NOT NULL, node_token TEXT NOT NULL)"
            )
            connection.execute(
                "INSERT OR IGNORE INTO worker_identity VALUES (1, ?, ?)",
                (str(uuid4()), secrets.token_urlsafe(32)),
            )
            row = connection.execute(
                "SELECT node_id, node_token FROM worker_identity WHERE singleton = 1"
            ).fetchone()
        return WorkerIdentity(*row)
    finally:
        connection.close()
