import json
import sqlite3
import uuid
from datetime import datetime, timezone

DB_PATH = "research_notes.db"


def _connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with _connect() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS conversations (
                id TEXT PRIMARY KEY,
                title TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                chat_history TEXT NOT NULL,
                context_history TEXT NOT NULL
            )
            """
        )


def create_conversation() -> dict:
    now = datetime.now(timezone.utc).isoformat()
    convo = {
        "id": str(uuid.uuid4()),
        "title": "New Research Note",
        "updated_at": now,
        "chat_history": [],
        "context_history": [],
    }
    with _connect() as conn:
        conn.execute(
            "INSERT INTO conversations VALUES (?, ?, ?, ?, ?)",
            (convo["id"], convo["title"], now, "[]", "[]"),
        )
    return convo


def list_conversations() -> list[dict]:
    with _connect() as conn:
        rows = conn.execute(
            "SELECT id, title, updated_at FROM conversations ORDER BY updated_at DESC"
        ).fetchall()
    return [dict(r) for r in rows]


def get_conversation(conversation_id: str) -> dict | None:
    with _connect() as conn:
        row = conn.execute(
            "SELECT * FROM conversations WHERE id = ?", (conversation_id,)
        ).fetchone()
    if not row:
        return None
    return {
        "id": row["id"],
        "title": row["title"],
        "updated_at": row["updated_at"],
        "chat_history": json.loads(row["chat_history"]),
        "context_history": json.loads(row["context_history"]),
    }


def save_conversation(convo: dict):
    now = datetime.now(timezone.utc).isoformat()
    with _connect() as conn:
        conn.execute(
            """
            UPDATE conversations
            SET title = ?, updated_at = ?, chat_history = ?, context_history = ?
            WHERE id = ?
            """,
            (
                convo["title"],
                now,
                json.dumps(convo["chat_history"]),
                json.dumps(convo["context_history"]),
                convo["id"],
            ),
        )