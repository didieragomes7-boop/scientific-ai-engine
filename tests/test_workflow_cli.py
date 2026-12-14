import io
import json
import tempfile
import unittest

from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path
from unittest.mock import patch

import main

from core.engine import ScientificEngine
from core.workflow import MAX_WORKFLOW_BYTES
from memory.scientific_memory import ScientificMemory


class TestWorkflowCLI(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.directory = Path(directory)

        self.path = self.directory / "workflow.json"

        self.specification = {
            "schema_version": 1,
            "workflow_id": "cli_test",
            "steps": [
                {
                    "id": "statistics",
                    "task": "descriptive_statistics",
                    "inputs": {
                        "values": [98, 100, 102]
                    }
                }
            ]
        }

        self.write_workflow()

    def write_workflow(self):

        self.path.write_text(
            json.dumps(self.specification),
            encoding="utf-8"
        )

    def invoke(self, *arguments):

        stdout = io.StringIO()
        stderr = io.StringIO()

        with patch(
            "sys.argv",
            ["main.py", *arguments]
        ), redirect_stdout(stdout), redirect_stderr(stderr):

            try:

                code = main.main()

            except SystemExit as error:

                code = error.code

        return code, stdout.getvalue(), stderr.getvalue()

    def plan(self, *options):

        return self.invoke(
            "--workflow",
            str(self.path),
            "--plan",
            *options
        )

    def assert_rejected(self, *options):

        with patch(
            "main.ScientificEngine"
        ) as engine:

            code, stdout, stderr = self.plan(
                *options
            )

            engine.assert_not_called()

        self.assertEqual(code, 2)
        self.assertEqual(stdout, "")
        self.assertIn("error:", stderr)

    def test_plan_without_engine(self):

        with patch(
            "main.ScientificEngine"
        ) as engine:

            code, stdout, stderr = self.plan()

            engine.assert_not_called()

        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")

        report = json.loads(stdout)

        self.assertEqual(report["status"], "planned")
        self.assertFalse(report["execution_started"])
        self.assertEqual(report["validation_scope"], "structural")
        self.assertEqual(report["total_steps"], 1)
        self.assertEqual(len(report["workflow_fingerprint"]), 64)

    def test_real_execution(self):

        memory = ScientificMemory(
            db_path=self.directory / "test.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):

            engine = ScientificEngine()

        with patch(
            "main.ScientificEngine",
            return_value=engine
        ):

            code, stdout, stderr = self.invoke(
                "--workflow",
                str(self.path)
            )

        report = json.loads(stdout)

        self.assertEqual(code, 0)
        self.assertEqual(stderr, "")
        self.assertEqual(report["status"], "success")
        self.assertEqual(report["completed_steps"], 1)

        self.assertEqual(
            report["steps"][0]["record"]["result"][
                "statistics"
            ]["mean"],
            100
        )

        self.assertEqual(len(memory.history()), 1)
        self.assertFalse(engine.quantum_engines)

    def test_scientific_failure_exit_code(self):

        self.specification["steps"][0]["inputs"] = {
            "values": [1]
        }

        self.write_workflow()

        memory = ScientificMemory(
            db_path=self.directory / "test.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):

            engine = ScientificEngine()

        with patch(
            "main.ScientificEngine",
            return_value=engine
        ):

            code, stdout, stderr = self.invoke(
                "--workflow",
                str(self.path)
            )

        self.assertEqual(code, 1)
        self.assertEqual(
            json.loads(stdout)["status"],
            "failed"
        )

    def test_missing_file(self):

        self.path.unlink()
        self.assert_rejected()

    def test_malformed_json(self):

        self.path.write_text("{invalid", encoding="utf-8")
        self.assert_rejected()

    def test_duplicate_keys(self):

        self.path.write_text(
            '{"schema_version":1,"schema_version":1}',
            encoding="utf-8"
        )

        self.assert_rejected()

    def test_nonfinite_json(self):

        for value in (
            "NaN", "Infinity", "-Infinity", "1e999"
        ):

            with self.subTest(value=value):

                self.path.write_text(
                    json.dumps(self.specification).replace(
                        "[98, 100, 102]",
                        f"[98, 100, {value}]"
                    ),
                    encoding="utf-8"
                )

                self.assert_rejected()

    def test_file_size_limit(self):

        self.path.write_bytes(
            b" " * (MAX_WORKFLOW_BYTES + 1)
        )

        self.assert_rejected()

    def test_invalid_utf8(self):

        self.path.write_bytes(b"\xff\xfe")
        self.assert_rejected()

    def test_invalid_contract(self):

        self.specification["steps"][0]["task"] = "unknown"
        self.write_workflow()
        self.assert_rejected()

    def test_conflicting_options(self):

        for options in (
            ("history",),
            ("--list-modules",),
            ("--device", "CPU"),
            ("--qubits", "2"),
            ("--shots", "1024"),
            ("--theta", "90"),
            ("--precision", "double"),
            ("--cpu-threads", "2"),
            ("--inputs", "null")
        ):

            with self.subTest(options=options):

                self.assert_rejected(*options)

    def test_existing_catalog_cli(self):

        with patch(
            "main.ScientificEngine"
        ) as engine:

            code, stdout, stderr = self.invoke(
                "--list-modules"
            )

            engine.assert_not_called()

        self.assertEqual(code, 0)

        catalog = json.loads(stdout)

        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

    def test_existing_task_cli_defaults(self):

        with patch(
            "main.ScientificEngine"
        ) as factory:

            engine = factory.return_value

            engine.execute.return_value = {
                "status": "success"
            }

            code, stdout, stderr = self.invoke(
                "bell_state"
            )

            engine.execute.assert_called_once_with(
                task="bell_state",
                device="CPU",
                qubits=None,
                shots=1024,
                theta=90.0,
                precision="double",
                cpu_threads=None,
                plan_only=False,
                task_inputs=None
            )

        self.assertEqual(code, 0)

    def test_directory_rejected(self):

        self.path = self.directory
        self.assert_rejected()


if __name__ == "__main__":
    unittest.main()
