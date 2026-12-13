import sqlite3
import json

from pathlib import Path
from contextlib import closing
from datetime import datetime, timezone


class ScientificMemory:

    def __init__(self, db_path=None):
        self.db_path = Path(db_path) if db_path else (
            Path(__file__).resolve().parent / "scientific_memory.db"
        )
        self.initialize()

    def initialize(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS experiments (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    task TEXT NOT NULL,
                    status TEXT NOT NULL,
                    execution_time_s REAL,
                    payload TEXT NOT NULL
                )
            """)
            conn.commit()

    def save(self, record):
        with closing(sqlite3.connect(self.db_path)) as conn:
            cursor = conn.execute("""
                INSERT INTO experiments
                (timestamp, task, status,
                 execution_time_s, payload)
                VALUES (?, ?, ?, ?, ?)
            """, (
                datetime.now(timezone.utc).isoformat(),
                record.get("task", "unknown"),
                record["status"],
                record.get("execution_time_s"),
                json.dumps(record)
            ))
            conn.commit()
            return cursor.lastrowid

    def history(self, limit=10):
        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT id, timestamp, payload
                FROM experiments
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

        return [
            {
                "id": row[0],
                "timestamp": row[1],
                "record": json.loads(row[2])
            }
            for row in rows
        ]
