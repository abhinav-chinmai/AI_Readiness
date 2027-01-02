"""Local, single-user Chat snapshots. No prompt or retrieval logic lives here."""
import json
import sqlite3
from contextlib import closing, contextmanager

from app.core.constants import env


@contextmanager
def history():
    with closing(sqlite3.connect(env.DATA_DIR / "chat.sqlite3", timeout=10)) as db:
        db.row_factory = sqlite3.Row
        with db:
            db.execute("""
                CREATE TABLE IF NOT EXISTS chat_turns (
                    id INTEGER PRIMARY KEY,
                    conversation_id TEXT NOT NULL,
                    question TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    response TEXT,
                    error TEXT,
                    created_at INTEGER NOT NULL DEFAULT (unixepoch())
                )
            """)
            db.execute("CREATE INDEX IF NOT EXISTS chat_order ON chat_turns(conversation_id, id)")
            yield db


def start(conversation_id: str, question: str, mode: str) -> int:
    with history() as db:
        return db.execute(
            "INSERT INTO chat_turns(conversation_id,question,mode) VALUES(?,?,?)",
            (conversation_id, question, mode),
        ).lastrowid


def finish(turn_id: int, *, response=None, error=None):
    with history() as db:
        db.execute("UPDATE chat_turns SET response=?, error=? WHERE id=?",
                   (response, error, turn_id))


def recent():
    with history() as db:
        return [dict(row) for row in db.execute("""
            SELECT first.conversation_id AS id, substr(first.question,1,80) AS title
            FROM chat_turns AS first
            JOIN (SELECT min(id) AS first_id, max(id) AS last_id
                  FROM chat_turns GROUP BY conversation_id) AS grouped
            ON grouped.first_id=first.id ORDER BY grouped.last_id DESC
        """)]


def turns(conversation_id: str):
    with history() as db:
        rows = db.execute("""
            SELECT id, question, mode, response,
              CASE WHEN response IS NULL AND error IS NULL AND created_at < unixepoch()-600
                   THEN 'Reply interrupted. Reopen to check for a late answer.'
                   ELSE error END AS error
            FROM chat_turns WHERE conversation_id=? ORDER BY id
        """, (conversation_id,))
        return [dict(row, response=json.loads(row["response"]) if row["response"] else None)
                for row in rows]
