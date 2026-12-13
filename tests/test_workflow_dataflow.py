import json
import tempfile
import unittest

from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from core.workflow import (
    compile_workflow,
    resolve_step_inputs
)
from core.workflow_executor import execute_workflow
from memory.scientific_memory import ScientificMemory


def reference(step, path):

    return {
        "$ref": {
            "step": step,
            "path": path
        }
    }


def make_workflow():

    return {
        "schema_version": 1,
        "workflow_id": "scientific_dataflow",
        "steps": [
            {
                "id": "matrix",
                "task": "matrix_multiply",
                "inputs": {
                    "a": [[1]],
                    "b": [[0, 1, 2, 3, 4]]
                }
            },
            {
                "id": "regression",
                "task": "linear_regression",
                "inputs": {
                    "x": reference(
                        "matrix",
                        ["matrix", 0]
                    ),
                    "y": [1, 3, 4, 7, 10]
                }
            },
            {
                "id": "residual_analysis",
                "task": "descriptive_statistics",
                "inputs": {
                    "values": reference(
                        "regression",
                        ["metrics", "residuals"]
                    )
                }
            }
        ]
    }


class TestWorkflowDataflow(unittest.TestCase):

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

        self.specification = make_workflow()

    def compile(self):

        return compile_workflow(
            self.specification,
            self.engine.module_registry
        )

    def run_workflow(self):

        return execute_workflow(
            self.engine,
            self.specification
        )

    def test_chained_execution(self):

        report = self.run_workflow()

        self.assertEqual(
            report["status"],
            "success",
            report
        )

        self.assertEqual(report["completed_steps"], 3)

        matrix, regression, analysis = report["steps"]

        self.assertEqual(
            regression["resolved_inputs"]["x"],
            matrix["record"]["result"]["matrix"][0]
        )

        metrics = regression["record"]["result"]["metrics"]

        self.assertEqual(
            analysis["resolved_inputs"]["values"],
            metrics["residuals"]
        )

        statistics = analysis["record"]["result"]["statistics"]

        self.assertAlmostEqual(metrics["slope"], 2.2)
        self.assertAlmostEqual(metrics["r_squared"], 0.968)
        self.assertAlmostEqual(statistics["mean"], 0)
        self.assertAlmostEqual(statistics["sample_variance"], 0.4)

        self.assertAlmostEqual(
            statistics["population_variance"],
            metrics["rmse"]**2
        )

        self.assertEqual(len(self.memory.history()), 3)
        self.assertFalse(self.engine.quantum_engines)

        json.dumps(report, allow_nan=False)

    def test_forward_reference_rejected(self):

        self.specification["steps"][0]["inputs"]["a"] = (
            reference("regression", ["metrics"])
        )

        with self.assertRaises(ValueError):

            self.run_workflow()

        self.assertEqual(len(self.memory.history()), 0)

    def test_self_reference_rejected(self):

        self.specification["steps"][1]["inputs"]["x"] = (
            reference("regression", ["metrics"])
        )

        with self.assertRaises(ValueError):

            self.compile()

    def test_unknown_reference_rejected(self):

        self.specification["steps"][1]["inputs"]["x"] = (
            reference("unknown", ["matrix"])
        )

        with self.assertRaises(ValueError):

            self.compile()

    def test_invalid_path_rejected(self):

        for path in (
            [],
            [-1],
            [True],
            ["../matrix"],
            [1.5],
            "matrix"
        ):

            with self.subTest(path=path):

                self.specification["steps"][1]["inputs"]["x"] = (
                    reference("matrix", path)
                )

                with self.assertRaises(ValueError):

                    self.compile()

    def test_nested_reference_rejected(self):

        self.specification["steps"][1]["inputs"]["x"] = [
            reference("matrix", ["matrix", 0])
        ]

        with self.assertRaises(ValueError):

            self.compile()

    def test_missing_result_path_stops_workflow(self):

        self.specification["steps"][1]["inputs"]["x"] = (
            reference("matrix", ["missing"])
        )

        report = self.run_workflow()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["completed_steps"], 1)
        self.assertEqual(report["attempted_steps"], 2)
        self.assertEqual(report["skipped_steps"], 1)

        self.assertNotIn("record", report["steps"][1])

        self.assertEqual(len(self.memory.history()), 1)

    def test_out_of_range_index_stops_workflow(self):

        self.specification["steps"][1]["inputs"]["x"] = (
            reference("matrix", ["matrix", 20])
        )

        report = self.run_workflow()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(len(self.memory.history()), 1)

    def test_incompatible_result_rejected_by_instrument(self):

        self.specification["steps"][1]["inputs"]["x"] = (
            reference("matrix", ["matrix"])
        )

        report = self.run_workflow()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["completed_steps"], 1)
        self.assertEqual(report["skipped_steps"], 1)

        self.assertEqual(
            report["steps"][1]["record"]["status"],
            "error"
        )

        self.assertEqual(len(self.memory.history()), 2)

    def test_resolved_inputs_are_isolated(self):

        plan = self.compile()

        source = {
            "matrix": {
                "matrix": [[0, 1, 2, 3, 4]]
            }
        }

        inputs = resolve_step_inputs(
            plan.steps[1],
            source
        )

        inputs["x"][0] = 99

        self.assertEqual(
            source["matrix"]["matrix"][0][0],
            0
        )

    def test_failed_source_never_propagates(self):

        original = self.engine.execute

        def execute(task, **options):

            record = original(task, **options)

            record["validation"]["passed"] = False

            return record

        with patch.object(
            self.engine,
            "execute",
            side_effect=execute
        ) as instrument:

            report = self.run_workflow()

            instrument.assert_called_once()

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["completed_steps"], 0)
        self.assertEqual(report["skipped_steps"], 2)

    def test_fingerprint_includes_reference(self):

        before = self.compile().fingerprint()

        self.specification["steps"][1]["inputs"]["x"] = (
            reference("matrix", ["matrix", 1])
        )

        self.assertNotEqual(
            self.compile().fingerprint(),
            before
        )


if __name__ == "__main__":
    unittest.main()
