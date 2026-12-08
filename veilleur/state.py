import sqlite3
from datetime import datetime, timezone

from veilleur.config import STATE_DB


class State:
    def __init__(self, path=STATE_DB):
        path.parent.mkdir(exist_ok=True)
        self.db = sqlite3.connect(path)
        self.db.execute(
            "CREATE TABLE IF NOT EXISTS seen (fingerprint TEXT PRIMARY KEY, status TEXT, url TEXT, updated_at TEXT)"
        )
        self.db.commit()

    def status(self, fingerprint: str) -> str | None:
        row = self.db.execute("SELECT status FROM seen WHERE fingerprint = ?", (fingerprint,)).fetchone()
        return row[0] if row else None

    def mark(self, fingerprint: str, status: str, url: str = "") -> None:
        self.db.execute(
            "INSERT INTO seen VALUES (?, ?, ?, ?) "
            "ON CONFLICT(fingerprint) DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at",
            (fingerprint, status, url, datetime.now(timezone.utc).isoformat()),
        )
        self.db.commit()
