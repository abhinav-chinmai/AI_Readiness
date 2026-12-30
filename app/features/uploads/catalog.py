import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path


@contextmanager
def upload_catalog(path: Path):
    with closing(sqlite3.connect(path, timeout=15)) as db:
        db.executescript("""
            PRAGMA foreign_keys = ON;
            CREATE TABLE IF NOT EXISTS logs (
                id TEXT PRIMARY KEY NOT NULL,
                timestamp TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                started_at TEXT,
                finished_at TEXT,
                status TEXT NOT NULL DEFAULT 'new'
                    CHECK (status IN ('new','running','success','fail')),
                filename TEXT NOT NULL,
                size_bytes INTEGER,
                error_type TEXT,
                logs TEXT NOT NULL DEFAULT ''
            );
            CREATE TABLE IF NOT EXISTS files (
                id INTEGER PRIMARY KEY,
                log_id TEXT NOT NULL REFERENCES logs(id) ON DELETE CASCADE,
                kind TEXT NOT NULL,
                filename TEXT NOT NULL,
                content BLOB NOT NULL,
                size_bytes INTEGER GENERATED ALWAYS AS (length(content)) VIRTUAL,
                UNIQUE (log_id, kind)
            );
        """)
        yield db


def save_outputs(db: sqlite3.Connection, run_id: str, artifacts: dict[str, Path]):
    # Read before taking the SQLite write lock. The caller commits the artifact batch.
    rows = [
        (run_id, kind, path.name, path.read_bytes())
        for kind, path in artifacts.items()
    ]
    db.executemany(
        "INSERT INTO files(log_id, kind, filename, content) VALUES (?, ?, ?, ?)",
        rows,
    )
