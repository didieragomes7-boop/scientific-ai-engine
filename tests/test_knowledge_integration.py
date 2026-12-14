import hashlib
import sqlite3
import tempfile
import unittest

from contextlib import closing
from pathlib import Path
from unittest.mock import Mock

from core.engine import ScientificEngine
from modules.catalog import build_registry

from knowledge.context import compile_context
from knowledge.importer import KnowledgeImporter
from knowledge.integration import ContextualScientificEngine
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage


ROOT = Path(__file__).resolve().parents[1]

CORPUS = (
    ROOT / "examples/knowledge/scientific_foundation_001.json"
)


class TestKnowledgeIntegration(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.path = Path(directory) / "knowledge.db"

        self.storage = KnowledgeStorage(self.path)

        self.bundle = parse_bundle(
            CORPUS.read_bytes()
        )

        self.engine = Mock(spec=ScientificEngine)

        self.engine.module_registry = build_registry()

        self.engine.execute.return_value = {
            "status": "success",
            "task": "matrix_multiply",
            "result": {
                "matrix": [[19, 22], [43, 50]]
            },
            "validation": {"passed": True},
            "memory_id": 1
        }

        self.integration = ContextualScientificEngine(
            self.engine,
            KnowledgeRetriever(self.storage)
        )

        self.request = compile_context({
            "task": "matrix_multiply"
        })

        self.inputs = {
            "a": [[1, 2], [3, 4]],
            "b": [[5, 6], [7, 8]]
        }

    def populate(self):

        KnowledgeImporter(
            self.storage
        ).import_bundle(self.bundle)

    def checksum(self):

        return hashlib.sha256(
            self.path.read_bytes()
        ).hexdigest()

    def test_successful_integration(self):

        self.populate()

        before = self.checksum()

        report = self.integration.execute(
            self.request,
            task_inputs=self.inputs
        )

        self.assertEqual(
            report["status"], "success"
        )

        self.assertEqual(
            report["reference_count"], 1
        )

        self.assertEqual(
            report["retrieval"]["results"][0][
                "document"
            ]["publisher"],
            "NumPy"
        )

        self.assertEqual(
            report["reference_role"],
            "background_only"
        )

        self.assertFalse(
            report["references_used_for_validation"]
        )

        self.assertTrue(
            report["scientific_validation_passed"]
        )

        self.assertTrue(
            report["scientific_record_persisted"]
        )

        self.engine.execute.assert_called_once_with(
            "matrix_multiply",
            task_inputs=self.inputs
        )

        self.assertEqual(
            self.checksum(), before
        )

    def test_missing_context_blocks_execution(self):

        report = self.integration.execute(
            self.request,
            task_inputs=self.inputs
        )

        self.assertEqual(
            report["status"],
            "context_unavailable"
        )

        self.assertFalse(
            report["execution_invoked"]
        )

        self.assertIsNone(
            report["scientific_record"]
        )

        self.engine.execute.assert_not_called()

        self.assertFalse(self.path.exists())

    def test_corrupted_context_blocks_execution(self):

        self.populate()

        with closing(
            sqlite3.connect(self.path)
        ) as conn:

            with conn:

                conn.execute(
                    """
                    UPDATE knowledge_documents
                    SET payload = ?
                    WHERE document_id = ?
                    """,
                    ("{}", "sympy_symbolic_calculus_001")
                )

        before = self.checksum()

        with self.assertRaisesRegex(
            ValueError,
            "checksum mismatch"
        ):

            self.integration.execute(
                self.request,
                task_inputs=self.inputs
            )

        self.engine.execute.assert_not_called()

        self.assertEqual(
            self.checksum(), before
        )

    def test_invalid_request_rejected(self):

        with self.assertRaises(TypeError):

            self.integration.execute({
                "task": "matrix_multiply"
            })

        self.engine.execute.assert_not_called()

    def test_planning_and_unknown_options_rejected(self):

        for options in (
            {"plan_only": True},
            {"task": "ghz"},
            {"unknown_option": True}
        ):

            with self.subTest(options=options):

                with self.assertRaises(ValueError):

                    self.integration.execute(
                        self.request,
                        **options
                    )

        self.engine.execute.assert_not_called()

    def test_failed_scientific_validation(self):

        self.populate()

        record = self.engine.execute.return_value

        record["status"] = "validation_failed"
        record["validation"] = {"passed": False}

        report = self.integration.execute(
            self.request,
            task_inputs=self.inputs
        )

        self.assertEqual(
            report["status"],
            "calculation_failed"
        )

        self.assertFalse(
            report["scientific_validation_passed"]
        )

        self.assertEqual(
            report["reference_count"], 1
        )

    def test_scientific_error_preserved(self):

        self.populate()

        self.engine.execute.return_value = {
            "status": "error",
            "task": "matrix_multiply",
            "message": "Invalid scientific inputs",
            "memory_id": 2
        }

        report = self.integration.execute(
            self.request,
            task_inputs=self.inputs
        )

        self.assertEqual(
            report["status"],
            "calculation_failed"
        )

        self.assertEqual(
            report["scientific_record"]["message"],
            "Invalid scientific inputs"
        )

    def test_persistence_failure_not_success(self):

        self.populate()

        record = self.engine.execute.return_value

        record.pop("memory_id")
        record["memory_error"] = "SQLite write error"

        report = self.integration.execute(
            self.request,
            task_inputs=self.inputs
        )

        self.assertEqual(
            report["status"],
            "persistence_failed"
        )

        self.assertTrue(
            report["scientific_validation_passed"]
        )

        self.assertFalse(
            report["scientific_record_persisted"]
        )

    def test_missing_validation_not_success(self):

        self.populate()

        self.engine.execute.return_value.pop(
            "validation"
        )

        report = self.integration.execute(
            self.request,
            task_inputs=self.inputs
        )

        self.assertEqual(
            report["status"],
            "calculation_failed"
        )

    def test_invalid_execution_record_rejected(self):

        self.populate()

        self.engine.execute.return_value[
            "task"
        ] = "ghz"

        with self.assertRaisesRegex(
            RuntimeError,
            "Invalid scientific execution record"
        ):

            self.integration.execute(
                self.request,
                task_inputs=self.inputs
            )

    def test_registry_mismatch_blocks_execution(self):

        self.engine.module_registry = Mock()

        self.engine.module_registry.resolve.return_value = None

        with self.assertRaisesRegex(
            ValueError,
            "registry mismatch"
        ):

            self.integration.execute(
                self.request,
                task_inputs=self.inputs
            )

        self.engine.execute.assert_not_called()


if __name__ == "__main__":
    unittest.main()
