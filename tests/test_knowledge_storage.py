import hashlib
import json
import sqlite3
import tempfile
import unittest

from contextlib import closing
from pathlib import Path

from knowledge.document import (
    compile_document,
    sha256_text
)

from knowledge.storage import KnowledgeStorage

from test_knowledge_document import fixture


class TestKnowledgeStorage(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.path = (
            Path(directory) / "knowledge.db"
        )

        self.storage = KnowledgeStorage(self.path)

        self.document = compile_document(fixture())

    def rows(self, query, parameters=()):

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            return conn.execute(
                query,
                parameters
            ).fetchall()

    def modify(self, query, parameters=()):

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            with conn:

                conn.execute(query, parameters)

    def checksum(self):

        return hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

    def test_save_and_reload(self):

        receipt = self.storage.save(
            self.document
        )

        self.assertEqual(
            receipt["status"],
            "stored"
        )

        self.assertEqual(
            receipt["document_sha256"],
            self.document.fingerprint()
        )

        self.assertEqual(
            receipt["content_sha256"],
            self.document.content_sha256()
        )

        reopened = KnowledgeStorage(self.path)

        self.assertEqual(
            reopened.load(self.document.document_id),
            self.document
        )

        self.assertEqual(
            self.rows("PRAGMA integrity_check"),
            [("ok",)]
        )

        self.assertEqual(
            self.rows("PRAGMA user_version"),
            [(1,)]
        )

    def test_missing_database_not_created(self):

        self.assertFalse(self.path.exists())

        self.assertIsNone(
            self.storage.load("unknown_document")
        )

        self.assertFalse(self.path.exists())

    def test_identical_import_is_idempotent(self):

        first = self.storage.save(
            self.document
        )

        before = self.rows(
            "SELECT * FROM knowledge_documents"
        )

        second = self.storage.save(
            self.document
        )

        self.assertEqual(
            first["status"],
            "stored"
        )

        self.assertEqual(
            second["status"],
            "already_stored"
        )

        self.assertEqual(
            first["document_sha256"],
            second["document_sha256"]
        )

        self.assertEqual(
            self.rows(
                "SELECT * FROM knowledge_documents"
            ),
            before
        )

    def test_identifier_conflict_rejected(self):

        self.storage.save(self.document)

        specification = fixture()

        specification["content"] = (
            "Different synthetic content."
        )

        changed = compile_document(
            specification
        )

        with self.assertRaisesRegex(
            ValueError,
            "identifier conflict"
        ):

            self.storage.save(changed)

        self.assertEqual(
            self.storage.load(
                self.document.document_id
            ),
            self.document
        )

        self.assertEqual(
            self.rows(
                "SELECT COUNT(*) FROM knowledge_documents"
            ),
            [(1,)]
        )

    def test_distinct_source_provenance_preserved(self):

        specification = fixture()

        specification["document_id"] = (
            "second_reference"
        )

        specification["source_url"] = (
            "https://other.example/reference"
        )

        second = compile_document(
            specification
        )

        self.assertEqual(
            self.document.content_sha256(),
            second.content_sha256()
        )

        self.assertNotEqual(
            self.document.fingerprint(),
            second.fingerprint()
        )

        self.storage.save(self.document)
        self.storage.save(second)

        self.assertEqual(
            self.storage.load("second_reference"),
            second
        )

        self.assertEqual(
            self.rows(
                "SELECT COUNT(*) FROM knowledge_documents"
            ),
            [(2,)]
        )

    def test_modified_payload_detected(self):

        self.storage.save(self.document)

        self.modify(
            """
            UPDATE knowledge_documents
            SET payload = ?
            """,
            ("{}",)
        )

        with self.assertRaisesRegex(
            ValueError,
            "document checksum mismatch"
        ):

            self.storage.load(
                self.document.document_id
            )

    def test_modified_checksums_detected(self):

        self.storage.save(self.document)

        self.modify(
            """
            UPDATE knowledge_documents
            SET document_sha256 = ?
            """,
            ("0" * 64,)
        )

        with self.assertRaises(ValueError):

            self.storage.load(
                self.document.document_id
            )

        self.modify(
            """
            UPDATE knowledge_documents
            SET document_sha256 = ?,
                content_sha256 = ?
            """,
            (
                self.document.fingerprint(),
                "0" * 64
            )
        )

        with self.assertRaisesRegex(
            ValueError,
            "content checksum mismatch"
        ):

            self.storage.load(
                self.document.document_id
            )

    def test_invalid_rehashed_payload_rejected(self):

        self.storage.save(self.document)

        specification = self.document.to_dict()

        specification["source_url"] = (
            "file:///tmp/reference"
        )

        payload = json.dumps(
            specification,
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False
        )

        self.modify(
            """
            UPDATE knowledge_documents
            SET payload = ?,
                document_sha256 = ?
            """,
            (
                payload,
                sha256_text(payload)
            )
        )

        with self.assertRaises(ValueError):

            self.storage.load(
                self.document.document_id
            )

    def test_unsupported_schema_rejected(self):

        self.modify(
            "PRAGMA user_version = 99"
        )

        before = self.checksum()

        with self.assertRaisesRegex(
            ValueError,
            "Unsupported knowledge database schema"
        ):

            self.storage.save(self.document)

        with self.assertRaises(ValueError):

            self.storage.load(
                self.document.document_id
            )

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_unrelated_database_preserved(self):

        self.modify(
            """
            CREATE TABLE experiments (
                id INTEGER PRIMARY KEY
            )
            """
        )

        before = self.checksum()

        with self.assertRaisesRegex(
            ValueError,
            "unrelated database"
        ):

            self.storage.save(self.document)

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_invalid_inputs_have_no_side_effects(self):

        with self.assertRaises(TypeError):

            self.storage.save(fixture())

        for identifier in (
            "../reference",
            "",
            "a" * 65
        ):

            with self.subTest(identifier=identifier):

                with self.assertRaises(ValueError):

                    self.storage.load(identifier)

        self.assertFalse(self.path.exists())

    def test_retrieval_is_read_only(self):

        self.storage.save(self.document)

        before = self.checksum()

        self.assertEqual(
            self.storage.load(
                self.document.document_id
            ),
            self.document
        )

        self.assertIsNone(
            self.storage.load("missing_document")
        )

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_corrupted_document_not_overwritten(self):

        self.storage.save(self.document)

        self.modify(
            """
            UPDATE knowledge_documents
            SET payload = ?
            """,
            ("{}",)
        )

        before = self.checksum()

        with self.assertRaises(ValueError):

            self.storage.save(self.document)

        self.assertEqual(
            self.checksum(),
            before
        )


if __name__ == "__main__":
    unittest.main()
