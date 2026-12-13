import json
import unittest

from unittest.mock import patch

from core.engine import ScientificEngine
from modules.mathematics import (
    parse_matrix,
    prepare_mathematical_task
)


class TestMathematicalModule(unittest.TestCase):

    def setUp(self):

        with patch("core.engine.ScientificMemory") as memory:

            self.engine = ScientificEngine()
            self.memory = memory.return_value

        self.memory.save.return_value = 123

        self.quantum = self.enterContext(
            patch.object(
                self.engine,
                "get_quantum_engine"
            )
        )

        self.inputs = {
            "a": [[1, 2], [3, 4]],
            "b": [[5, 6], [7, 8]]
        }

    def execute(self, inputs=None, **kwargs):

        return self.engine.execute(
            "matrix_multiply",
            task_inputs=inputs,
            **kwargs
        )

    def test_mathematical_catalog(self):

        module, task = self.engine.module_registry.resolve(
            "matrix_multiply"
        )

        self.assertEqual(module.name, "mathematics")
        self.assertEqual(task.input_names, ("a", "b"))

    def test_matrix_multiplication(self):

        report = self.execute(self.inputs)

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["result"]["matrix"],
            [[19.0, 22.0], [43.0, 50.0]]
        )

        self.assertTrue(report["validation"]["passed"])
        self.assertEqual(report["memory_id"], 123)

        json.dumps(report, allow_nan=False)

        self.quantum.assert_not_called()
        self.memory.save.assert_called_once()

    def test_rectangular_matrices(self):

        report = self.execute({
            "a": [[1, 2, 3], [4, 5, 6]],
            "b": [[1], [2], [3]]
        })

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["result"]["matrix"],
            [[14.0], [32.0]]
        )

    def test_incompatible_dimensions(self):

        report = self.execute({
            "a": [[1, 2]],
            "b": [[1, 2]]
        })

        self.assertEqual(report["status"], "error")
        self.assertIn("dimensions", report["message"])

        self.quantum.assert_not_called()

    def test_invalid_matrix_entries(self):

        cases = (
            [],
            [[]],
            [[1], [2, 3]],
            [[True]],
            [["1"]],
            [[float("nan")]],
            [[float("inf")]],
            [[1_000_001]],
            [[0] * 33]
        )

        for case in cases:

            with self.subTest(case=case):

                with self.assertRaises(ValueError):

                    parse_matrix(case)

    def test_missing_or_unexpected_inputs(self):

        cases = (
            None,
            [],
            {},
            {"a": [[1]]},
            {**self.inputs, "unexpected": 1}
        )

        for inputs in cases:

            with self.subTest(inputs=inputs):

                report = self.execute(inputs)

                self.assertEqual(
                    report["status"],
                    "error"
                )

    def test_nonfinite_input_rejected(self):

        report = self.execute({
            "a": [[float("nan")]],
            "b": [[1]]
        })

        self.assertEqual(report["status"], "error")

        json.dumps(report, allow_nan=False)

    def test_incorrect_result_detected(self):

        prepared = prepare_mathematical_task(
            "matrix_multiply",
            inputs=self.inputs
        )

        result = prepared.run()

        result["matrix"][0][0] = 999.0

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_incorrect_result_shape_detected(self):

        prepared = prepare_mathematical_task(
            "matrix_multiply",
            inputs=self.inputs
        )

        self.assertFalse(
            prepared.validate({
                "matrix": [[19.0]]
            })["passed"]
        )

    def test_quantum_inputs_rejected(self):

        report = self.engine.execute(
            "ghz",
            task_inputs=self.inputs
        )

        self.assertEqual(report["status"], "error")
        self.quantum.assert_not_called()

    def test_mathematical_planning_not_yet_supported(self):

        report = self.execute(
            self.inputs,
            plan_only=True
        )

        self.assertEqual(report["status"], "error")

        self.memory.save.assert_not_called()
        self.quantum.assert_not_called()

    def test_unsupported_device_rejected(self):

        report = self.execute(
            self.inputs,
            device="GPU"
        )

        self.assertEqual(report["status"], "error")
        self.quantum.assert_not_called()


if __name__ == "__main__":
    unittest.main()
