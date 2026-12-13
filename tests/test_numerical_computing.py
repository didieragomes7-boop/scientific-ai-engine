import unittest
import json

from unittest.mock import patch

from core.engine import ScientificEngine
from modules.mathematics import (
    prepare_mathematical_task
)


class TestNumericalComputing(unittest.TestCase):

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

        self.linear_inputs = {
            "a": [[3, 2], [1, 2]],
            "b": [7, 5]
        }

        self.integration_inputs = {
            "coefficients": [0, 0, 1],
            "lower": 0,
            "upper": 3
        }

    def execute(self, task, inputs):

        return self.engine.execute(
            task,
            task_inputs=inputs
        )

    def test_linear_solution(self):

        report = self.execute(
            "linear_solve",
            self.linear_inputs
        )

        self.assertEqual(report["status"], "success")

        x = report["result"]["solution"]

        self.assertAlmostEqual(x[0], 1.0)
        self.assertAlmostEqual(x[1], 2.0)

        self.assertTrue(report["validation"]["passed"])
        self.assertEqual(report["memory_id"], 123)

        json.dumps(report, allow_nan=False)

        self.quantum.assert_not_called()

    def test_singular_system_rejected(self):

        report = self.execute(
            "linear_solve",
            {
                "a": [[1, 2], [2, 4]],
                "b": [3, 6]
            }
        )

        self.assertEqual(report["status"], "error")

    def test_ill_conditioned_system_rejected(self):

        report = self.execute(
            "linear_solve",
            {
                "a": [[1, 0], [0, 1e-10]],
                "b": [1, 1]
            }
        )

        self.assertEqual(report["status"], "error")
        self.assertIn("ill-conditioned", report["message"])

    def test_invalid_linear_dimensions(self):

        cases = (
            {"a": [[1, 2]], "b": [1]},
            {"a": [[1]], "b": [1, 2]},
            {"a": [[1]], "b": [[1]]},
            {"a": [[1]], "b": [True]}
        )

        for inputs in cases:

            with self.subTest(inputs=inputs):

                report = self.execute(
                    "linear_solve",
                    inputs
                )

                self.assertEqual(
                    report["status"],
                    "error"
                )

    def test_incorrect_linear_solution_detected(self):

        prepared = prepare_mathematical_task(
            "linear_solve",
            inputs=self.linear_inputs
        )

        self.assertFalse(
            prepared.validate({
                "solution": [1, 3]
            })["passed"]
        )

    def test_polynomial_integration(self):

        report = self.execute(
            "polynomial_integrate",
            self.integration_inputs
        )

        self.assertEqual(report["status"], "success")

        self.assertAlmostEqual(
            report["result"]["integral"],
            9.0
        )

        self.assertTrue(report["validation"]["passed"])

        json.dumps(report, allow_nan=False)

        self.quantum.assert_not_called()

    def test_signed_integral(self):

        report = self.execute(
            "polynomial_integrate",
            {
                "coefficients": [0, 1],
                "lower": -2,
                "upper": 2
            }
        )

        self.assertEqual(report["status"], "success")

        self.assertAlmostEqual(
            report["result"]["integral"],
            0.0
        )

    def test_invalid_polynomial_inputs(self):

        cases = (
            {
                "coefficients": [1],
                "lower": 3,
                "upper": 0
            },
            {
                "coefficients": [1] * 10,
                "lower": 0,
                "upper": 1
            },
            {
                "coefficients": [True],
                "lower": 0,
                "upper": 1
            },
            {
                "coefficients": [1],
                "lower": 0,
                "upper": 11
            }
        )

        for inputs in cases:

            with self.subTest(inputs=inputs):

                report = self.execute(
                    "polynomial_integrate",
                    inputs
                )

                self.assertEqual(
                    report["status"],
                    "error"
                )

    def test_incorrect_integral_detected(self):

        prepared = prepare_mathematical_task(
            "polynomial_integrate",
            inputs=self.integration_inputs
        )

        result = prepared.run()

        result["integral"] = 12.0

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_numerical_capabilities_registered(self):

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

        for name in (
            "matrix_multiply",
            "linear_solve",
            "polynomial_integrate"
        ):

            module, task = (
                self.engine.module_registry.resolve(name)
            )

            self.assertEqual(module.name, "mathematics")
            self.assertFalse(task.supports_planning)


if __name__ == "__main__":
    unittest.main()
