import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from core.workflow_executor import execute_workflow
from memory.scientific_memory import ScientificMemory


class TestWorkflowExecutor(unittest.TestCase):

    def setUp(self):

        directory = self.enterContext(
            tempfile.TemporaryDirectory()
        )

        self.memory = ScientificMemory(
            db_path=Path(directory) / "workflow.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=self.memory
        ):

            self.engine = ScientificEngine()

        self.specification = {
            "schema_version": 1,
            "workflow_id": "scientific_pipeline",
            "steps": [
                {
                    "id": "statistics",
                    "task": "descriptive_statistics",
                    "inputs": {
                        "values": [98, 100, 102]
                    }
                },
                {
                    "id": "calibration",
                    "task": "linear_regression",
                    "inputs": {
                        "x": [0, 1, 2],
                        "y": [1, 3, 5]
                    }
                },
                {
                    "id": "primitive",
                    "task": "symbolic_integrate",
                    "inputs": {
                        "coefficients": [0, 0, 1]
                    }
                }
            ]
        }

    def run_workflow(self):

        return execute_workflow(
            self.engine,
            self.specification
        )

    def test_multi_instrument_execution(self):

        report = self.run_workflow()

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["completed_steps"], 3)
        self.assertEqual(report["attempted_steps"], 3)
        self.assertEqual(report["skipped_steps"], 0)
        self.assertIsNone(report["failure"])

        results = [
            step["record"]["result"]
            for step in report["steps"]
        ]

        self.assertEqual(
            results[0]["statistics"]["mean"], 100
        )

        self.assertAlmostEqual(
            results[1]["metrics"]["slope"], 2
        )

        self.assertEqual(
            results[2]["coefficients"][-1], [1, 3]
        )

        self.assertEqual(len(self.memory.history()), 3)
        self.assertFalse(self.engine.quantum_engines)

        json.dumps(report, allow_nan=False)

    def test_invalid_contract_rejected_before_execution(self):

        self.specification["steps"][2]["task"] = "unknown"

        with patch.object(
            self.engine,
            "execute"
        ) as execute:

            with self.assertRaises(ValueError):

                self.run_workflow()

            execute.assert_not_called()

        self.assertEqual(len(self.memory.history()), 0)

    def test_missing_module_binding(self):

        with patch.object(
            self.engine.module_runtime,
            "bound_modules",
            return_value=("data_analysis",)
        ), patch.object(
            self.engine,
            "execute"
        ) as execute:

            with self.assertRaises(ValueError):

                self.run_workflow()

            execute.assert_not_called()

    def test_scientific_failure_stops_workflow(self):

        self.specification["steps"][1] = {
            "id": "singular_system",
            "task": "linear_solve",
            "inputs": {
                "a": [[1, 2], [2, 4]],
                "b": [3, 6]
            }
        }

        report = self.run_workflow()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["completed_steps"], 1)
        self.assertEqual(report["attempted_steps"], 2)
        self.assertEqual(report["skipped_steps"], 1)

        self.assertEqual(
            report["failure"]["step_id"],
            "singular_system"
        )

        self.assertEqual(
            report["steps"][2]["status"],
            "skipped"
        )

        self.assertEqual(len(self.memory.history()), 2)

    def test_validation_failure_stops_workflow(self):

        record = {
            "task": "descriptive_statistics",
            "status": "success",
            "result": {},
            "validation": {"passed": False},
            "memory_id": 1
        }

        with patch.object(
            self.engine,
            "execute",
            return_value=record
        ) as execute:

            report = self.run_workflow()

            execute.assert_called_once()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["completed_steps"], 0)
        self.assertEqual(report["skipped_steps"], 2)

    def test_persistence_failure_stops_workflow(self):

        for extra in (
            {},
            {"memory_id": True},
            {"memory_id": 0},
            {"memory_id": 1, "memory_error": "failure"}
        ):

            with self.subTest(extra=extra):

                record = {
                    "task": "descriptive_statistics",
                    "status": "success",
                    "result": {},
                    "validation": {"passed": True},
                    **extra
                }

                with patch.object(
                    self.engine,
                    "execute",
                    return_value=record
                ) as execute:

                    report = self.run_workflow()

                    execute.assert_called_once()

                self.assertEqual(
                    report["status"], "failed"
                )

                self.assertEqual(
                    report["skipped_steps"], 2
                )

    def test_unverified_result_rejected(self):

        for validation in (
            None,
            {},
            {"passed": 1}
        ):

            with self.subTest(validation=validation):

                record = {
                    "task": "descriptive_statistics",
                    "status": "success",
                    "result": {},
                    "validation": validation,
                    "memory_id": 1
                }

                with patch.object(
                    self.engine,
                    "execute",
                    return_value=record
                ):

                    report = self.run_workflow()

                self.assertEqual(
                    report["status"], "failed"
                )

    def test_execution_exception_stops_workflow(self):

        with patch.object(
            self.engine,
            "execute",
            side_effect=RuntimeError("Instrument failure")
        ) as execute:

            report = self.run_workflow()

            execute.assert_called_once()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["attempted_steps"], 1)
        self.assertEqual(report["skipped_steps"], 2)

    def test_invalid_execution_records(self):

        for record in (
            None,
            {"task": "unexpected", "status": "success"},
            {"value": float("nan")}
        ):

            with self.subTest(record=record):

                with patch.object(
                    self.engine,
                    "execute",
                    return_value=record
                ):

                    report = self.run_workflow()

                self.assertEqual(
                    report["status"], "failed"
                )

                json.dumps(report, allow_nan=False)

    def test_input_snapshot_during_execution(self):

        original_execute = self.engine.execute

        def execute(task, **options):

            if task == "descriptive_statistics":

                self.specification["steps"][2][
                    "inputs"
                ]["coefficients"] = [42]

            return original_execute(task, **options)

        with patch.object(
            self.engine,
            "execute",
            side_effect=execute
        ):

            report = self.run_workflow()

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["steps"][2]["record"]["result"][
                "coefficients"
            ][-1],
            [1, 3]
        )

    def test_run_identity_and_plan_identity(self):

        first = self.run_workflow()
        second = self.run_workflow()

        self.assertNotEqual(
            first["run_id"],
            second["run_id"]
        )

        self.assertEqual(
            first["workflow_fingerprint"],
            second["workflow_fingerprint"]
        )

        self.assertEqual(len(self.memory.history()), 6)

    def test_single_step_workflow(self):

        self.specification["steps"] = (
            self.specification["steps"][:1]
        )

        report = self.run_workflow()

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["total_steps"], 1)
        self.assertEqual(report["completed_steps"], 1)
        self.assertEqual(report["skipped_steps"], 0)


if __name__ == "__main__":
    unittest.main()
