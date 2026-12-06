"""Small persistent store for OAuth clients, pending logins and tokens."""

import hashlib
import json
import sqlite3
import time
from pathlib import Path


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


class Store:
    def __init__(self, path: str):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with self._connect() as db:
            db.execute("CREATE TABLE IF NOT EXISTS clients (id TEXT PRIMARY KEY, payload TEXT NOT NULL)")
            db.execute(
                "CREATE TABLE IF NOT EXISTS records ("
                "kind TEXT NOT NULL, id TEXT NOT NULL, payload TEXT NOT NULL, "
                "expires REAL NOT NULL, PRIMARY KEY (kind, id))"
            )

    def _connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA journal_mode=WAL")
        return db

    def save_client(self, client_id: str, payload: dict):
        with self._connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO clients VALUES (?, ?)",
                (client_id, json.dumps(payload)),
            )

    def get_client(self, client_id: str):
        with self._connect() as db:
            row = db.execute("SELECT payload FROM clients WHERE id = ?", (client_id,)).fetchone()
        return json.loads(row["payload"]) if row else None

    def put(self, kind: str, value: str, payload: dict, expires: float):
        with self._connect() as db:
            db.execute(
                "INSERT OR REPLACE INTO records VALUES (?, ?, ?, ?)",
                (kind, digest(value), json.dumps(payload), expires),
            )

    def get(self, kind: str, value: str):
        with self._connect() as db:
            row = db.execute(
                "SELECT payload, expires FROM records WHERE kind = ? AND id = ?",
                (kind, digest(value)),
            ).fetchone()
        if not row or row["expires"] < time.time():
            return None
        return json.loads(row["payload"])

    def take(self, kind: str, value: str):
        # A transaction makes authorization codes and refresh tokens single-use.
        db = self._connect()
        try:
            db.execute("BEGIN IMMEDIATE")
            row = db.execute(
                "SELECT payload, expires FROM records WHERE kind = ? AND id = ?",
                (kind, digest(value)),
            ).fetchone()
            db.execute("DELETE FROM records WHERE kind = ? AND id = ?", (kind, digest(value)))
            db.commit()
            if not row or row["expires"] < time.time():
                return None
            return json.loads(row["payload"])
        finally:
            db.close()

    def delete(self, kind: str, value: str):
        with self._connect() as db:
            db.execute("DELETE FROM records WHERE kind = ? AND id = ?", (kind, digest(value)))
