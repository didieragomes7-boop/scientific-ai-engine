import hashlib
import sqlite3
import tempfile
import unittest

from contextlib import closing
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from knowledge.document import compile_document
from knowledge.importer import KnowledgeImporter
from knowledge.query import compile_query
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage

from test_source_bundle import CORPUS


class TestKnowledgeImporter(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.path = Path(directory) / "knowledge.db"

        self.storage = KnowledgeStorage(self.path)
        self.importer = KnowledgeImporter(self.storage)

        self.bundle = parse_bundle(
            CORPUS.read_bytes()
        )

    def checksum(self):

        return hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

    def rows(self):

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            return conn.execute(
                """
                SELECT *
                FROM knowledge_documents
                ORDER BY document_id
                """
            ).fetchall()

    def modify(self, sql, parameters=()):

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            with conn:

                conn.execute(sql, parameters)

    def test_complete_bundle_import(self):

        report = self.importer.import_bundle(
            self.bundle
        )

        self.assertEqual(
            report["status"], "imported"
        )

        self.assertTrue(
            report["transaction_committed"]
        )

        self.assertEqual(
            report["stored_count"], 5
        )

        self.assertEqual(
            report["existing_count"], 0
        )

        self.assertEqual(
            report["bundle_sha256"],
            self.bundle.fingerprint()
        )

        self.assertEqual(len(self.rows()), 5)

        reopened = KnowledgeStorage(self.path)

        for document in self.bundle.documents:

            self.assertEqual(
                reopened.load(document.document_id),
                document
            )

    def test_identical_reimport(self):

        self.importer.import_bundle(self.bundle)

        before = self.rows()

        report = self.importer.import_bundle(
            self.bundle
        )

        self.assertEqual(
            report["status"], "already_imported"
        )

        self.assertEqual(report["stored_count"], 0)
        self.assertEqual(report["existing_count"], 5)
        self.assertEqual(self.rows(), before)

    def test_partial_existing_collection(self):

        self.storage.save(
            self.bundle.documents[0]
        )

        original_row = self.rows()[0]

        report = self.importer.import_bundle(
            self.bundle
        )

        self.assertEqual(report["stored_count"], 4)
        self.assertEqual(report["existing_count"], 1)
        self.assertEqual(len(self.rows()), 5)
        self.assertEqual(self.rows()[0], original_row)

    def test_late_identifier_conflict_rolls_back(self):

        original = self.bundle.documents[-1]

        conflict = compile_document({
            **original.to_dict(),
            "content": "Conflicting local content."
        })

        self.storage.save(conflict)

        before = self.rows()
        checksum = self.checksum()

        with self.assertRaisesRegex(
            ValueError,
            "identifier conflict"
        ):

            self.importer.import_bundle(self.bundle)

        self.assertEqual(self.rows(), before)
        self.assertEqual(self.checksum(), checksum)

        self.assertIsNone(
            self.storage.load(
                self.bundle.documents[0].document_id
            )
        )

        self.assertEqual(
            self.storage.load(original.document_id),
            conflict
        )

    def test_capacity_overflow_rolls_back(self):

        self.storage.save(
            self.bundle.documents[0]
        )

        before = self.rows()

        with patch(
            "knowledge.importer.MAX_CORPUS_DOCUMENTS",
            4
        ):

            with self.assertRaisesRegex(
                ValueError,
                "corpus capacity"
            ):

                self.importer.import_bundle(
                    self.bundle
                )

        self.assertEqual(self.rows(), before)

    def test_invalid_input_has_no_side_effects(self):

        with self.assertRaises(TypeError):

            self.importer.import_bundle(
                self.bundle.to_dict()
            )

        self.assertFalse(self.path.exists())

    def test_invalid_compiled_bundle_rejected(self):

        invalid = replace(
            self.bundle,
            provenance_method="authenticated"
        )

        with self.assertRaises(ValueError):

            self.importer.import_bundle(invalid)

        self.assertFalse(self.path.exists())

    def test_corrupted_document_rolls_back(self):

        document = self.bundle.documents[-1]

        self.storage.save(document)

        self.modify(
            """
            UPDATE knowledge_documents
            SET payload = ?
            """,
            ("{}",)
        )

        before = self.rows()

        with self.assertRaisesRegex(
            ValueError,
            "checksum mismatch"
        ):

            self.importer.import_bundle(
                self.bundle
            )

        self.assertEqual(self.rows(), before)

    def test_incompatible_schema_preserved(self):

        self.modify("PRAGMA user_version = 99")

        before = self.checksum()

        with self.assertRaises(ValueError):

            self.importer.import_bundle(
                self.bundle
            )

        self.assertEqual(
            self.checksum(), before
        )

    def test_sqlite_write_failure_rolls_back(self):

        self.storage.save(
            self.bundle.documents[0]
        )

        self.modify("""
            CREATE TRIGGER reject_final_document
            BEFORE INSERT ON knowledge_documents
            WHEN NEW.document_id =
                'sympy_symbolic_calculus_001'
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Simulated SQLite write failure'
                );
            END
        """)

        before = self.rows()

        with self.assertRaises(
            sqlite3.IntegrityError
        ):

            self.importer.import_bundle(
                self.bundle
            )

        self.assertEqual(self.rows(), before)

    def test_imported_documents_are_searchable(self):

        self.importer.import_bundle(self.bundle)

        retriever = KnowledgeRetriever(
            self.storage
        )

        report = retriever.search(
            compile_query({
                "text": "quark gluon plasma"
            })
        )

        self.assertEqual(
            report["corpus_document_count"], 5
        )

        self.assertEqual(
            report["matched_document_count"], 1
        )

        self.assertEqual(
            report["results"][0]["document"][
                "publisher"
            ],
            "CERN"
        )


if __name__ == "__main__":
    unittest.main()
