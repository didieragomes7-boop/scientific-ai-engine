import sqlite3

from pathlib import Path
from contextlib import contextmanager


class PerformanceMemory:

    SCHEMA_VERSION = 1

    def __init__(self, db_path=None):

        self.db_path = (
            Path(db_path)
            if db_path is not None
            else Path(__file__).resolve().parent
            / "performance_memory.db"
        )

        self.initialize()

    @contextmanager
    def connect(self):

        conn = sqlite3.connect(
            self.db_path,
            timeout=10
        )

        try:

            conn.row_factory = sqlite3.Row

            conn.execute(
                "PRAGMA foreign_keys = ON"
            )

            yield conn

            conn.commit()

        except Exception:

            conn.rollback()
            raise

        finally:

            conn.close()

    def initialize(self):

        with self.connect() as conn:

            version = conn.execute(
                "PRAGMA user_version"
            ).fetchone()[0]

            if version not in (
                0, self.SCHEMA_VERSION
            ):
                raise RuntimeError(
                    "Unsupported database schema"
                )

            conn.execute("""
                CREATE TABLE IF NOT EXISTS
                performance_profiles (

                    id INTEGER PRIMARY KEY,

                    profile_type TEXT NOT NULL
                        CHECK (
                            profile_type IN (
                                'device',
                                'cpu_threads'
                            )
                        ),

                    profile_version TEXT NOT NULL,

                    source_sha256 TEXT NOT NULL UNIQUE,

                    system_sha256 TEXT,

                    imported_at TEXT NOT NULL,

                    payload TEXT NOT NULL
                )
            """)

            conn.execute("""
                CREATE TABLE IF NOT EXISTS
                performance_entries (

                    id INTEGER PRIMARY KEY,

                    profile_id INTEGER NOT NULL,

                    task TEXT NOT NULL,

                    qubits INTEGER NOT NULL
                        CHECK (qubits > 0),

                    shots INTEGER NOT NULL
                        CHECK (shots > 0),

                    precision TEXT NOT NULL
                        CHECK (
                            precision IN (
                                'single', 'double'
                            )
                        ),

                    recommended_device TEXT
                        CHECK (
                            recommended_device IN (
                                'CPU', 'GPU'
                            )
                        ),

                    recommended_threads INTEGER
                        CHECK (
                            recommended_threads > 0
                        ),

                    reason TEXT NOT NULL,

                    payload TEXT NOT NULL,

                    FOREIGN KEY (profile_id)
                        REFERENCES performance_profiles(id)
                        ON DELETE CASCADE,

                    UNIQUE (
                        profile_id,
                        task,
                        qubits,
                        shots,
                        precision
                    )
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_performance_lookup
                ON performance_entries (
                    task,
                    qubits,
                    shots,
                    precision
                )
            """)

            conn.execute("""
                CREATE INDEX IF NOT EXISTS
                idx_performance_system
                ON performance_profiles (
                    system_sha256,
                    profile_type
                )
            """)

            conn.execute(
                "PRAGMA user_version = 1"
            )

    def summary(self):

        with self.connect() as conn:

            profiles = conn.execute("""
                SELECT COUNT(*)
                FROM performance_profiles
            """).fetchone()[0]

            entries = conn.execute("""
                SELECT COUNT(*)
                FROM performance_entries
            """).fetchone()[0]

            integrity = conn.execute(
                "PRAGMA integrity_check"
            ).fetchone()[0]

            foreign_key_errors = conn.execute(
                "PRAGMA foreign_key_check"
            ).fetchall()

            version = conn.execute(
                "PRAGMA user_version"
            ).fetchone()[0]

            return {
                "schema_version": version,
                "profiles": profiles,
                "entries": entries,
                "integrity": integrity,
                "foreign_key_errors": len(
                    foreign_key_errors
                )
            }


if __name__ == "__main__":

    import json

    memory = PerformanceMemory()

    print(json.dumps(
        memory.summary(),
        indent=4
    ))
