import io
import json
import sqlite3
import tempfile
import unittest

from contextlib import closing, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import main

from core.engine import ScientificEngine
from core.workflow_executor import (
    execute_workflow,
    execute_archived_workflow
)
from memory.scientific_memory import ScientificMemory
from memory.workflow_memory import WorkflowMemory


class TestWorkflowMemory(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.directory = Path(directory)
        self.db_path = self.directory / "test.db"

        self.memory = ScientificMemory(
            db_path=self.db_path
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=self.memory
        ):

            self.engine = ScientificEngine()

        self.archive = WorkflowMemory(self.db_path)

        self.specification = {
            "schema_version": 1,
            "workflow_id": "memory_test",
            "steps": [
                {
                    "id": "matrix",
                    "task": "matrix_multiply",
                    "inputs": {
                        "a": [[1]],
                        "b": [[1, 2, 3]]
                    }
                },
                {
                    "id": "statistics",
                    "task": "descriptive_statistics",
                    "inputs": {
                        "values": {
                            "$ref": {
                                "step": "matrix",
                                "path": ["matrix", 0]
                            }
                        }
                    }
                }
            ]
        }

    def run_workflow(self):

        return execute_archived_workflow(
            self.engine,
            self.specification
        )

    def rows(self, query, parameters=()):

        with closing(
            sqlite3.connect(self.db_path)
        ) as conn:

            return conn.execute(
                query,
                parameters
            ).fetchall()

    def links(self, run_id):

        return self.rows(
            """
            SELECT experiment_id
            FROM workflow_run_steps
            WHERE run_id = ?
            ORDER BY experiment_id
            """,
            (run_id,)
        )

    def test_successful_archive(self):

        report = self.run_workflow()

        self.assertEqual(report["status"], "success")

        receipt = report["workflow_persistence"]

        self.assertEqual(receipt["status"], "saved")
        self.assertEqual(receipt["linked_experiments"], 2)
        self.assertEqual(len(receipt["payload_sha256"]), 64)

        stored = self.archive.load(report["run_id"])

        expected = {
            key: value
            for key, value in report.items()
            if key != "workflow_persistence"
        }

        self.assertEqual(stored, expected)
        self.assertEqual(self.links(report["run_id"]), [(1,), (2,)])
        self.assertEqual(len(self.memory.history()), 2)

        self.assertEqual(
            self.rows("PRAGMA foreign_key_check"),
            []
        )

        self.assertEqual(
            self.rows("PRAGMA integrity_check"),
            [("ok",)]
        )

    def test_failed_workflow_archived(self):

        self.specification["steps"][1]["inputs"] = {
            "values": [1]
        }

        report = self.run_workflow()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(
            report["workflow_persistence"]["status"],
            "saved"
        )

        self.assertEqual(
            report["workflow_persistence"]["linked_experiments"],
            2
        )

        self.assertEqual(
            self.archive.load(report["run_id"])["status"],
            "failed"
        )

    def test_unresolved_reference_archived(self):

        self.specification["steps"][1]["inputs"]["values"][
            "$ref"
        ]["path"] = ["missing"]

        report = self.run_workflow()

        self.assertEqual(report["status"], "failed")

        self.assertEqual(
            report["workflow_persistence"]["linked_experiments"],
            1
        )

        self.assertEqual(len(self.memory.history()), 1)
        self.assertEqual(self.links(report["run_id"]), [(1,)])

    def test_distinct_runs(self):

        first = self.run_workflow()
        second = self.run_workflow()

        self.assertNotEqual(first["run_id"], second["run_id"])

        self.assertEqual(
            first["workflow_fingerprint"],
            second["workflow_fingerprint"]
        )

        self.assertEqual(
            self.rows("SELECT COUNT(*) FROM workflow_runs"),
            [(2,)]
        )

        self.assertEqual(len(self.memory.history()), 4)

        self.assertIsNone(
            self.archive.load("0" * 32)
        )

    def test_duplicate_run_rejected(self):

        report = self.run_workflow()

        original = self.archive.load(report["run_id"])

        with self.assertRaises(sqlite3.IntegrityError):

            self.archive.save(original)

        self.assertEqual(
            self.archive.load(report["run_id"]),
            original
        )

        self.assertEqual(
            self.rows("SELECT COUNT(*) FROM workflow_runs"),
            [(1,)]
        )

        self.assertEqual(
            self.rows("SELECT COUNT(*) FROM workflow_run_steps"),
            [(2,)]
        )

    def test_payload_mismatch_rejected(self):

        report = execute_workflow(
            self.engine,
            self.specification
        )

        report["steps"][0]["record"]["result"][
            "matrix"
        ][0][0] = 999

        with self.assertRaisesRegex(
            ValueError,
            "payload mismatch"
        ):

            self.archive.save(report)

        self.assertEqual(
            self.rows(
                """
                SELECT name FROM sqlite_master
                WHERE name IN (
                    'workflow_runs',
                    'workflow_run_steps'
                )
                """
            ),
            []
        )

        self.assertEqual(len(self.memory.history()), 2)

    def test_corrupted_archive_detected(self):

        report = self.run_workflow()

        with closing(
            sqlite3.connect(self.db_path)
        ) as conn:

            conn.execute(
                """
                UPDATE workflow_runs
                SET payload = ?
                WHERE run_id = ?
                """,
                ("{}", report["run_id"])
            )

            conn.commit()

        with self.assertRaisesRegex(
            ValueError,
            "checksum mismatch"
        ):

            self.archive.load(report["run_id"])

    def test_archive_failure_preserves_calculations(self):

        with patch.object(
            WorkflowMemory,
            "save",
            side_effect=sqlite3.OperationalError(
                "Archive unavailable"
            )
        ):

            report = self.run_workflow()

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["workflow_persistence"]["status"],
            "error"
        )

        self.assertEqual(len(self.memory.history()), 2)

    def test_invalid_contract_has_no_side_effects(self):

        self.specification["steps"][0]["task"] = "unknown"

        with self.assertRaises(ValueError):

            self.run_workflow()

        self.assertEqual(len(self.memory.history()), 0)

        self.assertEqual(
            self.rows(
                """
                SELECT name FROM sqlite_master
                WHERE name = 'workflow_runs'
                """
            ),
            []
        )

    def invoke_cli(self):

        path = self.directory / "workflow.json"

        path.write_text(
            json.dumps(self.specification),
            encoding="utf-8"
        )

        stdout = io.StringIO()

        with patch(
            "sys.argv",
            ["main.py", "--workflow", str(path)]
        ), patch(
            "main.ScientificEngine",
            return_value=self.engine
        ), redirect_stdout(stdout):

            code = main.main()

        return code, json.loads(stdout.getvalue())

    def test_cli_archive_success(self):

        code, report = self.invoke_cli()

        self.assertEqual(code, 0)

        self.assertEqual(
            report["workflow_persistence"]["status"],
            "saved"
        )

    def test_cli_archive_failure_exit_code(self):

        with patch.object(
            WorkflowMemory,
            "save",
            side_effect=sqlite3.OperationalError(
                "Archive unavailable"
            )
        ):

            code, report = self.invoke_cli()

        self.assertEqual(code, 1)
        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["workflow_persistence"]["status"],
            "error"
        )


if __name__ == "__main__":
    unittest.main()
