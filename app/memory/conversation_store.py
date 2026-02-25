import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

import aiosqlite

logger = logging.getLogger(__name__)

DB_PATH = Path(__file__).parent.parent.parent / "career_assistant.db"


class ConversationStore:
    """SQLite-backed conversation history store."""

    def __init__(self, db_path: str | Path = DB_PATH):
        self.db_path = str(db_path)

    async def initialize(self):
        """Create tables if they don't exist."""
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS conversations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    employer_name TEXT NOT NULL,
                    employer_email TEXT NOT NULL,
                    company TEXT NOT NULL,
                    subject TEXT NOT NULL,
                    employer_message TEXT NOT NULL,
                    agent_response TEXT NOT NULL,
                    evaluation_score REAL,
                    evaluation_details TEXT,
                    retry_count INTEGER DEFAULT 0,
                    requires_human_review INTEGER DEFAULT 0,
                    confidence_score REAL,
                    message_type TEXT,
                    created_at TEXT NOT NULL
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS event_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    details TEXT NOT NULL,
                    created_at TEXT NOT NULL
                )
            """)
            await db.commit()
            logger.info("Database initialized at %s", self.db_path)

    async def save_conversation(
        self,
        employer_name: str,
        employer_email: str,
        company: str,
        subject: str,
        employer_message: str,
        agent_response: str,
        evaluation_score: float,
        evaluation_details: dict,
        retry_count: int,
        requires_human_review: bool,
        confidence_score: float,
        message_type: str,
    ) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                """INSERT INTO conversations
                   (employer_name, employer_email, company, subject,
                    employer_message, agent_response, evaluation_score,
                    evaluation_details, retry_count, requires_human_review,
                    confidence_score, message_type, created_at)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    employer_name, employer_email, company, subject,
                    employer_message, agent_response, evaluation_score,
                    json.dumps(evaluation_details), retry_count,
                    int(requires_human_review), confidence_score,
                    message_type, datetime.utcnow().isoformat(),
                ),
            )
            await db.commit()
            return cursor.lastrowid

    async def get_conversation_history(self, employer_email: str, limit: int = 10) -> list[dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                """SELECT * FROM conversations
                   WHERE employer_email = ?
                   ORDER BY created_at DESC LIMIT ?""",
                (employer_email, limit),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def get_all_conversations(self, limit: int = 50) -> list[dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            cursor = await db.execute(
                "SELECT * FROM conversations ORDER BY created_at DESC LIMIT ?",
                (limit,),
            )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]

    async def log_event(self, event_type: str, details: dict):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute(
                "INSERT INTO event_logs (event_type, details, created_at) VALUES (?, ?, ?)",
                (event_type, json.dumps(details), datetime.utcnow().isoformat()),
            )
            await db.commit()
            logger.info("Event logged: %s", event_type)

    async def get_event_logs(self, event_type: Optional[str] = None, limit: int = 50) -> list[dict]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            if event_type:
                cursor = await db.execute(
                    "SELECT * FROM event_logs WHERE event_type = ? ORDER BY created_at DESC LIMIT ?",
                    (event_type, limit),
                )
            else:
                cursor = await db.execute(
                    "SELECT * FROM event_logs ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                )
            rows = await cursor.fetchall()
            return [dict(row) for row in rows]
