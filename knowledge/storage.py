import json
import sqlite3

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from core.module_registry import validate_identifier

from knowledge.document import (
    KnowledgeDocument,
    compile_document,
    sha256_text,
    MAX_IDENTIFIER_LENGTH
)


SCHEMA_VERSION = 1


def canonical_payload(document):

    return json.dumps(
        document.to_dict(),
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    )


class KnowledgeStorage:

    def __init__(self, db_path=None):

        self.db_path = (
            Path(db_path)
            if db_path is not None
            else Path(__file__).resolve().parent
            / "scientific_knowledge.db"
        )

    @staticmethod
    def check_schema(conn, *, initialize=False):

        version = conn.execute(
            "PRAGMA user_version"
        ).fetchone()[0]

        if version == SCHEMA_VERSION:

            return

        if version != 0 or not initialize:

            raise ValueError(
                "Unsupported knowledge database schema"
            )

        existing = conn.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE name NOT LIKE 'sqlite_%'
            """
        ).fetchall()

        if existing:

            raise ValueError(
                "Refusing to initialize an unrelated database"
            )

        conn.execute("""
            CREATE TABLE knowledge_documents (
                document_id TEXT PRIMARY KEY NOT NULL,
                document_sha256 TEXT NOT NULL,
                content_sha256 TEXT NOT NULL,
                stored_at TEXT NOT NULL,
                payload TEXT NOT NULL
            )
        """)

        conn.execute(
            "PRAGMA user_version = 1"
        )

    @staticmethod
    def select_document(conn, document_id):

        return conn.execute(
            """
            SELECT document_id,
                   document_sha256,
                   content_sha256,
                   payload
            FROM knowledge_documents
            WHERE document_id = ?
            """,
            (document_id,)
        ).fetchone()

    @staticmethod
    def decode_document(row):

        document_id, fingerprint, content_hash, payload = row

        if sha256_text(payload) != fingerprint:

            raise ValueError(
                "Knowledge document checksum mismatch"
            )

        document = compile_document(
            json.loads(payload)
        )

        if document.document_id != document_id:

            raise ValueError(
                "Stored document identity mismatch"
            )

        if document.content_sha256() != content_hash:

            raise ValueError(
                "Knowledge content checksum mismatch"
            )

        if (
            document.fingerprint() != fingerprint
            or canonical_payload(document) != payload
        ):

            raise ValueError(
                "Invalid canonical document payload"
            )

        return document

    def save(self, document):

        if type(document) is not KnowledgeDocument:

            raise TypeError(
                "Compiled KnowledgeDocument required"
            )

        # Revalidate the complete document before storage.

        document = compile_document(
            document.to_dict()
        )

        payload = canonical_payload(document)
        fingerprint = document.fingerprint()
        content_hash = document.content_sha256()

        with closing(
            sqlite3.connect(self.db_path, timeout=10)
        ) as conn:

            with conn:

                conn.execute("BEGIN IMMEDIATE")

                self.check_schema(
                    conn,
                    initialize=True
                )

                existing = self.select_document(
                    conn,
                    document.document_id
                )

                if existing is not None:

                    stored = self.decode_document(
                        existing
                    )

                    if stored != document:

                        raise ValueError(
                            "Document identifier conflict"
                        )

                    status = "already_stored"

                else:

                    conn.execute(
                        """
                        INSERT INTO knowledge_documents (
                            document_id,
                            document_sha256,
                            content_sha256,
                            stored_at,
                            payload
                        )
                        VALUES (?, ?, ?, ?, ?)
                        """,
                        (
                            document.document_id,
                            fingerprint,
                            content_hash,
                            datetime.now(
                                timezone.utc
                            ).isoformat(),
                            payload
                        )
                    )

                    status = "stored"

        return {
            "status": status,
            "document_id": document.document_id,
            "document_sha256": fingerprint,
            "content_sha256": content_hash
        }

    def load(self, document_id):

        validate_identifier(document_id)

        if len(document_id) > MAX_IDENTIFIER_LENGTH:

            raise ValueError(
                "Document identifier too long"
            )

        if not self.db_path.exists():

            return None

        # Retrieval must never create or modify a database.

        uri = (
            self.db_path.resolve().as_uri()
            + "?mode=ro"
        )

        with closing(
            sqlite3.connect(uri, uri=True, timeout=10)
        ) as conn:

            self.check_schema(conn)

            row = self.select_document(
                conn,
                document_id
            )

        if row is None:

            return None

        return self.decode_document(row)
