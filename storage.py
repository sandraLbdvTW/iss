"""SQLite history of lane layouts and confirmed passages."""

import json
import sqlite3
import uuid
from contextlib import contextmanager
from pathlib import Path


class Conflict(Exception):
    """Another editor has already changed the layout."""


class Store:
    def __init__(self, path, initial_zones=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("BEGIN IMMEDIATE")
            db.execute("""
                CREATE TABLE IF NOT EXISTS layouts (
                    revision INTEGER PRIMARY KEY,
                    zones_json TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
                )
            """)
            db.execute("""
                CREATE TABLE IF NOT EXISTS passages (
                    id INTEGER PRIMARY KEY,
                    revision INTEGER NOT NULL REFERENCES layouts(revision),
                    run_id TEXT NOT NULL,
                    loop INTEGER NOT NULL,
                    lane_id TEXT NOT NULL,
                    track_id INTEGER NOT NULL,
                    class_id TEXT NOT NULL,
                    video_time REAL NOT NULL,
                    recorded_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
                    UNIQUE(revision, run_id, loop, lane_id, track_id)
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS passage_counts ON passages(revision, lane_id, class_id)")
            db.execute("CREATE INDEX IF NOT EXISTS passage_recent ON passages(revision, id DESC)")
            db.execute("INSERT OR IGNORE INTO layouts(revision, zones_json) VALUES (1, ?)",
                       (self._encode(initial_zones or []),))

    @contextmanager
    def _connection(self):
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.row_factory = sqlite3.Row
            db.execute("PRAGMA foreign_keys=ON")
            with db:
                yield db
        finally:
            db.close()

    @staticmethod
    def _encode(zones):
        return json.dumps(zones, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)

    def config(self, revision=None):
        with self._connection() as db:
            if revision is None:
                row = db.execute("SELECT revision, zones_json FROM layouts ORDER BY revision DESC LIMIT 1").fetchone()
            else:
                row = db.execute("SELECT revision, zones_json FROM layouts WHERE revision=?", (revision,)).fetchone()
            if row is None:
                raise KeyError(revision)
            return row["revision"], json.loads(row["zones_json"])

    def save_zones(self, expected, zones):
        encoded = self._encode(zones)
        with self._connection() as db:
            db.execute("BEGIN IMMEDIATE")
            current, previous = db.execute(
                "SELECT revision, zones_json FROM layouts ORDER BY revision DESC LIMIT 1"
            ).fetchone()
            if expected != current:
                raise Conflict("Разметка уже изменилась. Обновите страницу.")
            if previous == encoded or json.loads(previous) == zones:
                return current
            return db.execute("INSERT INTO layouts(zones_json) VALUES (?)", (encoded,)).lastrowid

    @staticmethod
    def new_run():
        return uuid.uuid4().hex

    def record(self, revision, run_id, loop, lane_id, track_id, class_id, video_time):
        with self._connection() as db:
            result = db.execute("""
                INSERT INTO passages(revision, run_id, loop, lane_id, track_id, class_id, video_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(revision, run_id, loop, lane_id, track_id) DO NOTHING
            """, (revision, run_id, loop, lane_id, track_id, class_id, video_time))
            return result.rowcount == 1

    def summary(self, revision):
        with self._connection() as db:
            # Both queries must reflect the same committed set of passages.
            db.execute("BEGIN")
            stats = {}
            for lane, label, amount in db.execute("""
                SELECT lane_id, class_id, COUNT(*) FROM passages
                WHERE revision=? GROUP BY lane_id, class_id
            """, (revision,)):
                stats.setdefault(lane, {})[label] = amount
            recent = db.execute("""
                SELECT lane_id, track_id, class_id, video_time, loop, recorded_at FROM passages
                WHERE revision=? ORDER BY id DESC LIMIT 20
            """, (revision,))
            return stats, [dict(row) for row in recent]
