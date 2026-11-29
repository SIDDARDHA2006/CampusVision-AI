"""Generation history, stored in a small SQLite database.

SQLite ships with Python, so nothing extra needs installing. The database
holds the text details of each generation (prompt, settings, seeds, timings).
The images themselves stay on disk in outputs/generated/<id>/.
"""
import json
import logging
import sqlite3
import threading
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.services.storage import ID_RE

log = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS generations (
    id                 TEXT PRIMARY KEY,
    created_at         TEXT NOT NULL,
    upload_id          TEXT,
    backend            TEXT NOT NULL,
    device             TEXT NOT NULL,
    prompt             TEXT NOT NULL,
    full_prompt        TEXT NOT NULL,
    style              TEXT NOT NULL,
    mode               TEXT NOT NULL,
    quality            TEXT NOT NULL,
    guidance_scale     REAL NOT NULL,
    control_strength   REAL NOT NULL,
    num_variations     INTEGER NOT NULL,
    seeds              TEXT NOT NULL,
    load_seconds       REAL NOT NULL,
    generation_seconds REAL NOT NULL,
    notes              TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_generations_created ON generations(created_at DESC);
"""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _row_to_dict(row: sqlite3.Row) -> dict:
    data = dict(row)
    data["seeds"] = json.loads(data["seeds"])
    return data


def _like(text: str) -> str:
    """Escape LIKE wildcards so a search for '100%' means exactly that."""
    escaped = text.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


class HistoryStore:
    def __init__(self, db_path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        with self._lock, closing(self._connect()) as conn, conn:
            conn.executescript(SCHEMA)

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.row_factory = sqlite3.Row
        return conn

    def add(self, generation_id: str, upload_id: Optional[str], meta: dict,
            created_at: Optional[str] = None) -> None:
        """Record one generation. `meta` is GenerationResult.to_metadata()."""
        params = meta["params"]
        row = (
            generation_id, created_at or _now(), upload_id,
            meta["backend"], meta["device"],
            params["prompt"], meta["prompt"], params["style"], params["mode"], params["quality"],
            float(params["guidance_scale"]), float(params["control_strength"]),
            int(params["num_variations"]), json.dumps(meta["seeds"]),
            float(meta.get("load_seconds", 0.0)), float(meta.get("generation_seconds", 0.0)),
            meta.get("notes", ""),
        )
        with self._lock, closing(self._connect()) as conn, conn:
            conn.execute(
                "INSERT OR IGNORE INTO generations (id, created_at, upload_id, backend, device, "
                "prompt, full_prompt, style, mode, quality, guidance_scale, control_strength, "
                "num_variations, seeds, load_seconds, generation_seconds, notes) "
                "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)", row)

    def list(self, limit: int = 12, offset: int = 0, query: str = "") -> tuple:
        """Newest first. Returns (total_matching, [entries])."""
        where, args = "", []
        query = (query or "").strip()
        if query:
            where = "WHERE prompt LIKE ? ESCAPE '\\' OR style LIKE ? ESCAPE '\\'"
            args = [_like(query), _like(query)]
        with self._lock, closing(self._connect()) as conn:
            total = conn.execute(f"SELECT COUNT(*) FROM generations {where}", args).fetchone()[0]
            rows = conn.execute(
                f"SELECT * FROM generations {where} ORDER BY created_at DESC, rowid DESC "
                "LIMIT ? OFFSET ?", [*args, limit, offset]).fetchall()
        return total, [_row_to_dict(r) for r in rows]

    def get(self, generation_id: str) -> Optional[dict]:
        with self._lock, closing(self._connect()) as conn:
            row = conn.execute("SELECT * FROM generations WHERE id = ?", (generation_id,)).fetchone()
        return _row_to_dict(row) if row else None

    def delete(self, generation_id: str) -> Optional[dict]:
        """Delete one entry. Returns None if it did not exist, otherwise
        {"upload_id": ..., "upload_in_use": bool} so the caller knows whether
        the sketch file is still needed by another entry."""
        with self._lock, closing(self._connect()) as conn, conn:
            row = conn.execute("SELECT upload_id FROM generations WHERE id = ?",
                               (generation_id,)).fetchone()
            if row is None:
                return None
            conn.execute("DELETE FROM generations WHERE id = ?", (generation_id,))
            upload_id = row["upload_id"]
            in_use = bool(upload_id) and conn.execute(
                "SELECT 1 FROM generations WHERE upload_id = ? LIMIT 1", (upload_id,)
            ).fetchone() is not None
        return {"upload_id": upload_id, "upload_in_use": in_use}

    def backfill(self, output_dir) -> int:
        """Import renders that were made before history existed, using the
        metadata.json each generation folder already contains."""
        added = 0
        output_dir = Path(output_dir)
        if not output_dir.is_dir():
            return 0
        for folder in sorted(output_dir.iterdir()):
            meta_file = folder / "metadata.json"
            if not (folder.is_dir() and ID_RE.match(folder.name) and meta_file.is_file()):
                continue
            if self.get(folder.name) is not None:
                continue
            try:
                meta = json.loads(meta_file.read_text())
                created = datetime.fromtimestamp(
                    meta_file.stat().st_mtime, timezone.utc).isoformat(timespec="seconds")
                self.add(folder.name, None, meta, created)  # original sketch link is unknown
                added += 1
            except Exception as exc:
                log.warning("Skipping unreadable history folder %s (%s)", folder.name, exc)
        return added
