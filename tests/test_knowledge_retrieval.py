import hashlib
import sqlite3
import tempfile
import unittest

from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from knowledge.document import compile_document
from knowledge.query import compile_query
from knowledge.retrieval import KnowledgeRetriever
from knowledge.storage import KnowledgeStorage

from test_knowledge_document import fixture


class TestKnowledgeRetrieval(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.path = (
            Path(directory) / "knowledge.db"
        )

        self.storage = KnowledgeStorage(
            self.path
        )

        self.retriever = KnowledgeRetriever(
            self.storage
        )

    def add_document(
        self,
        identifier,
        title,
        content,
        **metadata
    ):

        document = compile_document({
            **fixture(),
            "document_id": identifier,
            "title": title,
            "content": content,
            **metadata
        })

        self.storage.save(document)

        return document

    def search(self, text, **options):

        return self.retriever.search(
            compile_query({
                "text": text,
                **options
            })
        )

    def identifiers(self, report):

        return [
            item["document"]["document_id"]
            for item in report["results"]
        ]

    def checksum(self):

        return hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

    def test_missing_database(self):

        report = self.search("quantum")

        self.assertEqual(
            report["results"],
            []
        )

        self.assertEqual(
            report["corpus_document_count"],
            0
        )

        self.assertFalse(self.path.exists())

    def test_all_terms_required(self):

        self.add_document(
            "complete",
            "Quantum entanglement",
            "Synthetic reference"
        )

        self.add_document(
            "partial",
            "Quantum",
            "Synthetic reference"
        )

        report = self.search(
            "quantum entanglement"
        )

        self.assertEqual(
            self.identifiers(report),
            ["complete"]
        )

    def test_any_term_matching(self):

        self.add_document(
            "quantum_reference",
            "Quantum",
            "Synthetic reference"
        )

        self.add_document(
            "optical_reference",
            "Optics",
            "Synthetic reference"
        )

        report = self.search(
            "quantum optics",
            match_mode="any"
        )

        self.assertEqual(
            report["matched_document_count"],
            2
        )

    def test_weighted_field_score(self):

        self.add_document(
            "weighted",
            "Quantum",
            "Quantum quantum quantum",
            publisher="Quantum institution"
        )

        match = self.search(
            "quantum"
        )["results"][0]

        self.assertEqual(match["score"], 9)

        self.assertEqual(
            match["field_matches"],
            {
                "title": ["quantum"],
                "content": ["quantum"],
                "publisher": ["quantum"]
            }
        )

    def test_weighted_ranking(self):

        self.add_document(
            "content_only",
            "Reference",
            "Quantum"
        )

        self.add_document(
            "title_match",
            "Quantum",
            "Synthetic reference"
        )

        report = self.search("quantum")

        self.assertEqual(
            self.identifiers(report),
            ["title_match", "content_only"]
        )

        self.assertEqual(
            [
                item["score"]
                for item in report["results"]
            ],
            [5, 3]
        )

    def test_coverage_before_score(self):

        self.add_document(
            "one_term",
            "Quantum",
            "Quantum",
            publisher="Quantum"
        )

        self.add_document(
            "two_terms",
            "Reference",
            "Quantum entanglement"
        )

        report = self.search(
            "quantum entanglement",
            match_mode="any"
        )

        self.assertEqual(
            self.identifiers(report),
            ["two_terms", "one_term"]
        )

        self.assertEqual(
            [
                item["score"]
                for item in report["results"]
            ],
            [6, 9]
        )

    def test_deterministic_tie_break(self):

        for identifier in ("z_reference", "a_reference"):

            self.add_document(
                identifier,
                "Quantum",
                "Synthetic reference"
            )

        first = self.search("quantum")
        second = self.search("quantum")

        self.assertEqual(first, second)

        self.assertEqual(
            self.identifiers(first),
            ["a_reference", "z_reference"]
        )

    def test_source_filter(self):

        self.add_document(
            "documentation_reference",
            "Quantum",
            "Synthetic reference",
            source_type="documentation"
        )

        self.add_document(
            "research_reference",
            "Quantum",
            "Synthetic reference",
            source_type="research_paper"
        )

        report = self.search(
            "quantum",
            source_type="research_paper"
        )

        self.assertEqual(
            self.identifiers(report),
            ["research_reference"]
        )

        self.assertEqual(
            report["corpus_document_count"],
            2
        )

        self.assertEqual(
            report["eligible_document_count"],
            1
        )

    def test_result_limit(self):

        for identifier in (
            "reference_a",
            "reference_b",
            "reference_c"
        ):

            self.add_document(
                identifier,
                "Quantum",
                "Synthetic reference"
            )

        report = self.search(
            "quantum",
            limit=2
        )

        self.assertEqual(
            report["matched_document_count"],
            3
        )

        self.assertEqual(
            report["returned_document_count"],
            2
        )

    def test_unicode_matching(self):

        self.add_document(
            "unicode_reference",
            "Énergie quantique",
            "État λ ψ ℏ"
        )

        report = self.search(
            "E\u0301NERGIE λ"
        )

        self.assertEqual(
            self.identifiers(report),
            ["unicode_reference"]
        )

    def test_whole_token_matching(self):

        self.add_document(
            "partial_word",
            "Photonic",
            "Synthetic reference"
        )

        report = self.search("photon")

        self.assertEqual(
            report["results"],
            []
        )

    def test_no_match(self):

        self.add_document(
            "reference",
            "Quantum",
            "Synthetic reference"
        )

        report = self.search("cosmology")

        self.assertEqual(
            report["matched_document_count"],
            0
        )

    def test_provenance_preserved(self):

        document = self.add_document(
            "reference",
            "Quantum",
            "Synthetic reference"
        )

        result = self.search(
            "quantum"
        )["results"][0]

        self.assertEqual(
            result["document"],
            document.to_dict()
        )

        self.assertEqual(
            result["document_sha256"],
            document.fingerprint()
        )

        self.assertEqual(
            result["content_sha256"],
            document.content_sha256()
        )

    def test_read_only_search(self):

        self.add_document(
            "reference",
            "Quantum",
            "Synthetic reference"
        )

        before = self.checksum()

        self.search("quantum")
        self.search("missing")

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_corrupted_document_rejected(self):

        self.add_document(
            "reference",
            "Quantum",
            "Synthetic reference"
        )

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            with conn:

                conn.execute(
                    """
                    UPDATE knowledge_documents
                    SET payload = ?
                    """,
                    ("{}",)
                )

        before = self.checksum()

        with self.assertRaisesRegex(
            ValueError,
            "checksum mismatch"
        ):

            self.search("quantum")

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_corpus_capacity_guard(self):

        for identifier in (
            "reference_a",
            "reference_b"
        ):

            self.add_document(
                identifier,
                "Quantum",
                "Synthetic reference"
            )

        before = self.checksum()

        with patch(
            "knowledge.retrieval.MAX_CORPUS_DOCUMENTS",
            1
        ):

            with self.assertRaisesRegex(
                ValueError,
                "corpus exceeds"
            ):

                self.search("quantum")

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_invalid_query_rejected(self):

        with self.assertRaises(TypeError):

            self.retriever.search({
                "text": "quantum"
            })

        self.assertFalse(self.path.exists())

    def test_unsupported_schema_rejected(self):

        self.add_document(
            "reference",
            "Quantum",
            "Synthetic reference"
        )

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            with conn:

                conn.execute(
                    "PRAGMA user_version = 99"
                )

        before = self.checksum()

        with self.assertRaises(ValueError):

            self.search("quantum")

        self.assertEqual(
            self.checksum(),
            before
        )


if __name__ == "__main__":
    unittest.main()
