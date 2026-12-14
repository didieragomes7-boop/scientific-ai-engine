import hashlib
import json
import sqlite3
import unittest

from contextlib import closing
from dataclasses import replace, FrozenInstanceError
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from knowledge.importer import KnowledgeImporter
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage

from knowledge.rag import (
    RAGRequest,
    compile_rag_request,
    prepare_rag
)


ROOT = Path(__file__).resolve().parents[1]


class TestScientificRAG(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            TemporaryDirectory()
        )

        self.workspace = Path(directory)

        self.path = (
            self.workspace / "knowledge.db"
        )

        self.storage = KnowledgeStorage(
            self.path
        )

        self.bundle = parse_bundle(
            (
                ROOT
                / "examples/knowledge/scientific_foundation_001.json"
            ).read_bytes()
        )

        KnowledgeImporter(
            self.storage
        ).import_bundle(self.bundle)

        self.retriever = KnowledgeRetriever(
            self.storage
        )

        self.request = compile_rag_request({
            "question": "What is quark-gluon plasma?",
            "search_text": "quark gluon plasma"
        })

    def checksum(self):

        return hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

    def test_request_compilation(self):

        self.assertEqual(
            self.request.query.terms,
            ("gluon", "plasma", "quark")
        )

        self.assertEqual(
            self.request.limit, 2
        )

        self.assertEqual(
            compile_rag_request(
                self.request.to_dict()
            ),
            self.request
        )

    def test_invalid_request_structure(self):

        for data in (
            {},
            [],
            {"question": "Test"},
            {
                "question": "Test",
                "search_text": "quantum",
                "tools": []
            }
        ):

            with self.subTest(data=data):

                with self.assertRaises(ValueError):

                    compile_rag_request(data)

    def test_invalid_question(self):

        for question in (
            "",
            " ",
            42,
            "\x00",
            "\ud800",
            "a" * 1025
        ):

            with self.subTest(question_type=type(question)):

                with self.assertRaises(ValueError):

                    RAGRequest(
                        question,
                        "quantum"
                    )

    def test_invalid_query_configuration(self):

        for options in (
            {"search_text": ""},
            {"search_text": "!!!"},
            {"limit": 0},
            {"limit": 4},
            {"limit": True},
            {"match_mode": "unknown"},
            {"source_type": "unknown"}
        ):

            with self.subTest(options=options):

                with self.assertRaises(ValueError):

                    replace(
                        self.request,
                        **options
                    )

    def test_immutable_request(self):

        with self.assertRaises(FrozenInstanceError):

            self.request.question = "Modified"

    def test_explicit_abstention_example(self):

        report = prepare_rag(
            self.request,
            self.retriever
        )

        example = json.dumps({
            "status": "insufficient_evidence",
            "answer":
                "Insufficient evidence in the supplied documents.",
            "citations": []
        }, separators=(",", ":"))

        self.assertIn(
            example,
            report["llm_request"]["system"]
        )

        self.assertEqual(
            report["status"], "ready"
        )


    def test_single_reference_context(self):

        report = prepare_rag(
            self.request,
            self.retriever
        )

        self.assertEqual(
            report["status"], "ready"
        )

        self.assertEqual(
            report["reference_count"], 1
        )

        reference = report["references"][0]

        self.assertEqual(
            reference["source_label"], "S1"
        )

        self.assertEqual(
            reference["document"]["publisher"],
            "CERN"
        )

        context = json.loads(
            report["llm_request"]["prompt"]
        )

        self.assertEqual(
            context["question"],
            self.request.question
        )

        self.assertEqual(
            context["documents"][0]["content"],
            reference["document"]["content"]
        )

        self.assertEqual(
            report["llm_request"]["max_output_tokens"],
            256
        )

        self.assertTrue(
            report["reference_integrity_verified"]
        )

        for key in (
            "source_authentication_performed",
            "inference_executed",
            "scientific_correctness_validated",
            "scientific_execution_authorized"
        ):

            self.assertFalse(report[key])

    def test_multiple_ranked_references(self):

        request = RAGRequest(
            "What is quantum information?",
            "quantum"
        )

        report = prepare_rag(
            request,
            self.retriever
        )

        self.assertEqual(
            report["status"], "ready"
        )

        self.assertEqual(
            [
                item["document"]["publisher"]
                for item in report["references"]
            ],
            [
                "IBM Quantum Learning",
                "CERN"
            ]
        )

        self.assertEqual(
            [
                item["source_label"]
                for item in report["references"]
            ],
            ["S1", "S2"]
        )

    def test_no_matching_documents(self):

        report = prepare_rag(
            RAGRequest(
                "Explain an unknown subject.",
                "nonexistentkeyword"
            ),
            self.retriever
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "no_matching_documents"
        )

        self.assertEqual(
            report["reference_count"], 0
        )

        self.assertIsNone(
            report["llm_request"]
        )

    def test_missing_database_remains_absent(self):

        missing = (
            self.workspace / "missing.db"
        )

        retriever = KnowledgeRetriever(
            KnowledgeStorage(missing)
        )

        report = prepare_rag(
            self.request,
            retriever
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertFalse(missing.exists())

    def test_oversized_context_is_not_truncated(self):

        document = replace(
            self.bundle.documents[0],
            document_id="oversized_reference",
            content="oversizedtoken " * 500
        )

        self.storage.save(document)

        report = prepare_rag(
            RAGRequest(
                "Explain the reference.",
                "oversizedtoken"
            ),
            self.retriever
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "context_budget_exceeded"
        )

        self.assertFalse(
            report["context_truncated"]
        )

        self.assertIsNone(
            report["llm_request"]
        )

        self.assertGreater(
            report["prompt_bytes"],
            4096
        )

    def test_corrupted_database_rejected(self):

        with closing(
            sqlite3.connect(self.path)
        ) as connection:

            connection.execute(
                """
                UPDATE knowledge_documents
                SET payload = '{}'
                """
            )

            connection.commit()

        with self.assertRaises(ValueError):

            prepare_rag(
                self.request,
                self.retriever
            )

    def test_deterministic_read_only_context(self):

        before = self.checksum()

        first = prepare_rag(
            self.request,
            self.retriever
        )

        second = prepare_rag(
            self.request,
            self.retriever
        )

        self.assertEqual(first, second)

        self.assertEqual(
            self.checksum(),
            before
        )

    def test_tampered_retrieval_report_rejected(self):

        retrieval = self.retriever.search(
            self.request.query
        )

        retrieval["results"][0][
            "document_sha256"
        ] = "0" * 64

        with patch.object(
            self.retriever,
            "search",
            return_value=retrieval
        ):

            with self.assertRaises(ValueError):

                prepare_rag(
                    self.request,
                    self.retriever
                )


if __name__ == "__main__":
    unittest.main()
