import hashlib
import sqlite3
import unittest

from contextlib import closing
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from core.llm_client import LocalLLMClient

from infrastructure.inference_policy import (
    REFERENCE_MODEL
)

from knowledge.importer import KnowledgeImporter
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage

from knowledge.rag import (
    RAGRequest,
    compile_rag_request
)

from knowledge.rag_generation import (
    ScientificRAGEngine,
    validate_rag_output
)


ROOT = Path(__file__).resolve().parents[1]


class TestRAGGeneration(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            TemporaryDirectory()
        )

        self.path = (
            Path(directory) / "knowledge.db"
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

        self.client = LocalLLMClient()

        self.engine = ScientificRAGEngine(
            self.retriever,
            self.client
        )

        self.request = compile_rag_request({
            "question":
                "What is quark-gluon plasma?",
            "search_text":
                "quark gluon plasma"
        })

        self.output = {
            "status": "answered",
            "answer":
                "Heavy-ion collisions can produce "
                "quark-gluon plasma.",
            "citations": ["S1"]
        }

        self.generation = self.enterContext(
            patch.object(
                self.client,
                "generate"
            )
        )

        self.generation.return_value = (
            self.client_report(self.output)
        )

    def client_report(self, output):

        return {
            "status": "success",
            "model": REFERENCE_MODEL,
            "generation_attempted": True,
            "generation_completed": True,
            "model_idle_verified": True,
            "reference_digest_rechecked": True,
            "scientific_execution_authorized": False,
            "scientific_execution_performed": False,
            "preflight": {
                "status": "eligible"
            },
            "handoff": {
                "status": "eligible"
            },
            "response": {
                "status": "structured",
                "model": REFERENCE_MODEL,
                "structure_validated": True,
                "scientific_correctness_validated": False,
                "scientific_execution_authorized": False,
                "tool_execution_performed": False,
                "output": output
            }
        }

    def assert_rejected(self, output):

        self.generation.return_value = (
            self.client_report(output)
        )

        report = self.engine.answer(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["reason"],
            "invalid_model_response"
        )

        self.assertIsNone(
            report["response"]
        )

        self.assertFalse(
            report["citation_membership_verified"]
        )

    def test_answered_with_resolved_reference(self):

        before = hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

        report = self.engine.answer(
            self.request
        )

        self.assertEqual(
            report["status"], "answered"
        )

        self.assertTrue(
            report["citation_membership_verified"]
        )

        reference = report["response"][
            "resolved_references"
        ][0]

        self.assertEqual(
            reference["publisher"],
            "CERN"
        )

        self.assertEqual(
            reference["document_id"],
            "cern_quark_gluon_plasma_001"
        )

        self.assertEqual(
            reference["document_sha256"],
            report["context"]["references"][0][
                "document_sha256"
            ]
        )

        self.generation.assert_called_once()

        for key in (
            "semantic_grounding_verified",
            "source_authentication_performed",
            "scientific_correctness_validated",
            "scientific_execution_authorized",
            "scientific_execution_performed"
        ):

            self.assertFalse(report[key])

        self.assertEqual(
            hashlib.sha256(
                self.path.read_bytes()
            ).hexdigest(),
            before
        )

    def test_multiple_reference_resolution(self):

        request = RAGRequest(
            "Describe quantum research.",
            "quantum"
        )

        output = {
            "status": "answered",
            "answer":
                "Quantum information and "
                "quantum chromodynamics are "
                "distinct research subjects.",
            "citations": ["S2", "S1"]
        }

        self.generation.return_value = (
            self.client_report(output)
        )

        report = self.engine.answer(request)

        self.assertEqual(
            report["status"], "answered"
        )

        self.assertEqual(
            [
                item["publisher"]
                for item in report["response"][
                    "resolved_references"
                ]
            ],
            ["CERN", "IBM Quantum Learning"]
        )

    def test_insufficient_evidence_response(self):

        output = {
            "status": "insufficient_evidence",
            "answer":
                "The documents do not establish "
                "the requested result.",
            "citations": []
        }

        self.generation.return_value = (
            self.client_report(output)
        )

        report = self.engine.answer(
            self.request
        )

        self.assertEqual(
            report["status"],
            "insufficient_evidence"
        )

        self.assertEqual(
            report["response"][
                "resolved_references"
            ],
            []
        )

    def test_observed_invalid_abstention_rejected(self):

        self.assert_rejected({
            "status": "insufficient_evidence",
            "answer": "",
            "citations": ["S1"]
        })


    def test_invalid_response_fields(self):

        for output in (
            None,
            [],
            {"answer": "Test"},
            {
                **self.output,
                "command": "execute"
            }
        ):

            self.assert_rejected(output)

    def test_invalid_answer_content(self):

        for answer in (
            "",
            " ",
            123,
            "\x00",
            "\ud800",
            "a" * 2049
        ):

            self.assert_rejected({
                **self.output,
                "answer": answer
            })

    def test_invalid_citation_types(self):

        for citations in (
            None,
            "S1",
            {"source": "S1"},
            [1],
            [[]]
        ):

            self.assert_rejected({
                **self.output,
                "citations": citations
            })

    def test_unknown_and_duplicate_citations(self):

        for citations in (
            ["S999"],
            ["S1", "S1"],
            ["s1"],
            ["https://invented.example"]
        ):

            self.assert_rejected({
                **self.output,
                "citations": citations
            })

    def test_status_and_citation_consistency(self):

        for output in (
            {
                **self.output,
                "status": "unknown"
            },
            {
                **self.output,
                "status": True
            },
            {
                **self.output,
                "citations": []
            },
            {
                **self.output,
                "status": "insufficient_evidence"
            }
        ):

            self.assert_rejected(output)

    def test_missing_context_blocks_inference(self):

        request = RAGRequest(
            "Unknown question",
            "nonexistentkeyword"
        )

        report = self.engine.answer(request)

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "no_matching_documents"
        )

        self.assertFalse(
            report["client_invoked"]
        )

        self.generation.assert_not_called()

    def test_oversized_context_blocks_inference(self):

        document = replace(
            self.bundle.documents[0],
            document_id="large_reference",
            content="oversizedtoken " * 500
        )

        self.storage.save(document)

        report = self.engine.answer(
            RAGRequest(
                "Explain this reference.",
                "oversizedtoken"
            )
        )

        self.assertEqual(
            report["reason"],
            "context_budget_exceeded"
        )

        self.generation.assert_not_called()

    def test_corrupted_context_blocks_inference(self):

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

            self.engine.answer(
                self.request
            )

        self.generation.assert_not_called()

    def test_resource_blocked_inference(self):

        self.generation.return_value = {
            "status": "blocked",
            "generation_attempted": False,
            "response": None
        }

        report = self.engine.answer(
            self.request
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertEqual(
            report["reason"],
            "inference_blocked"
        )

        self.assertIsNone(
            report["response"]
        )

    def test_failed_inference(self):

        self.generation.return_value = {
            "status": "error",
            "generation_attempted": True,
            "response": None
        }

        report = self.engine.answer(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["reason"],
            "inference_failed"
        )

        self.assertIsNone(
            report["response"]
        )

    def test_missing_client_controls(self):

        for key, value in (
            ("model_idle_verified", False),
            ("reference_digest_rechecked", False),
            ("scientific_execution_authorized", True),
            ("generation_completed", False),
            ("handoff", {"status": "blocked"}),
            ("response", None)
        ):

            client_report = self.client_report(
                self.output
            )

            client_report[key] = value

            self.generation.return_value = (
                client_report
            )

            report = self.engine.answer(
                self.request
            )

            self.assertEqual(
                report["status"], "error"
            )

            self.assertIsNone(
                report["response"]
            )

    def test_invalid_interface_inputs(self):

        with self.assertRaises(TypeError):

            ScientificRAGEngine(None)

        with self.assertRaises(TypeError):

            ScientificRAGEngine(
                self.retriever,
                client=object()
            )

        with self.assertRaises(TypeError):

            self.engine.answer({
                "question": "Test"
            })

        self.generation.assert_not_called()

    def test_unexpected_client_exception(self):

        self.generation.side_effect = (
            RuntimeError("Client failure")
        )

        report = self.engine.answer(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["reason"],
            "client_exception"
        )

        self.assertIsNone(
            report["generation_attempted"]
        )

        self.assertIsNone(
            report["response"]
        )


if __name__ == "__main__":
    unittest.main()
