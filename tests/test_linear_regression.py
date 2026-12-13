import json
import math
import unittest

from unittest.mock import patch

from core.engine import ScientificEngine

from modules.linear_regression import (
    prepare_linear_regression
)


class TestLinearRegression(unittest.TestCase):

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

    def execute(self, x, y):

        return self.engine.execute(
            "linear_regression",
            task_inputs={"x": x, "y": y}
        )

    def fit(self, x, y):

        report = self.execute(x, y)

        self.assertEqual(
            report["status"],
            "success",
            report
        )

        self.assertTrue(
            report["validation"]["passed"]
        )

        self.assertEqual(report["memory_id"], 123)

        self.quantum.assert_not_called()

        json.dumps(report, allow_nan=False)

        return report["result"]["metrics"]

    def test_exact_fit(self):

        result = self.fit(
            [0, 1, 2],
            [1, 3, 5]
        )

        self.assertAlmostEqual(result["slope"], 2)
        self.assertAlmostEqual(result["intercept"], 1)
        self.assertAlmostEqual(result["r_squared"], 1)
        self.assertAlmostEqual(result["rmse"], 0)

    def test_noisy_fit(self):

        result = self.fit(
            [0, 1, 2, 3, 4],
            [1, 3, 4, 7, 10]
        )

        self.assertAlmostEqual(result["slope"], 2.2)
        self.assertAlmostEqual(result["intercept"], 0.6)
        self.assertAlmostEqual(result["r_squared"], 0.968)

        self.assertAlmostEqual(
            result["residual_sum_squares"],
            1.6
        )

        self.assertAlmostEqual(
            result["rmse"],
            math.sqrt(1.6 / 5)
        )

        self.assertAlmostEqual(
            result["residual_standard_error"],
            math.sqrt(1.6 / 3)
        )

    def test_negative_slope(self):

        result = self.fit(
            [0, 1, 2],
            [5, 3, 1]
        )

        self.assertAlmostEqual(
            result["slope"], -2
        )

    def test_zero_slope(self):

        result = self.fit(
            [-1, 0, 1],
            [1, 2, 1]
        )

        self.assertAlmostEqual(result["slope"], 0)
        self.assertAlmostEqual(result["r_squared"], 0)

    def test_large_offset(self):

        result = self.fit(
            [1e9 - 2, 1e9 - 1, 1e9],
            [1, 3, 5]
        )

        self.assertAlmostEqual(result["slope"], 2)

        self.assertAlmostEqual(
            result["intercept"],
            -1999999995
        )

    def test_small_scale(self):

        result = self.fit(
            [1e-12, 2e-12, 3e-12],
            [3e-12, 5e-12, 7e-12]
        )

        self.assertAlmostEqual(result["slope"], 2)

        self.assertTrue(
            math.isclose(
                result["intercept"],
                1e-12,
                rel_tol=1e-12,
                abs_tol=0.0
            )
        )

    def test_invalid_lengths(self):

        for x, y in (
            ([1, 2], [3, 4]),
            ([1, 2, 3], [4, 5])
        ):

            with self.subTest(x=x, y=y):

                self.assertEqual(
                    self.execute(x, y)["status"],
                    "error"
                )

    def test_invalid_values(self):

        for value in (
            True,
            "2",
            float("nan"),
            float("inf")
        ):

            with self.subTest(value=value):

                self.assertEqual(
                    self.execute(
                        [1, 2, 3],
                        [1, value, 3]
                    )["status"],
                    "error"
                )

    def test_constant_series_rejected(self):

        for x, y in (
            ([1, 1, 1], [1, 2, 3]),
            ([1, 2, 3], [2, 2, 2])
        ):

            with self.subTest(x=x, y=y):

                self.assertEqual(
                    self.execute(x, y)["status"],
                    "error"
                )

    def test_incorrect_metrics_detected(self):

        prepared = prepare_linear_regression({
            "x": [0, 1, 2, 3, 4],
            "y": [1, 3, 4, 7, 10]
        })

        for name, value in (
            ("slope", 4.0),
            ("intercept", 9.0),
            ("r_squared", 1.0),
            ("residual_sum_squares", -1.0),
            ("rmse", 0.0),
            ("residual_standard_error", 0.0)
        ):

            with self.subTest(metric=name):

                result = prepared.run()
                result["metrics"][name] = value

                self.assertFalse(
                    prepared.validate(result)["passed"]
                )

    def test_incorrect_residual_detected(self):

        prepared = prepare_linear_regression({
            "x": [0, 1, 2],
            "y": [1, 3, 5]
        })

        result = prepared.run()

        result["metrics"]["residuals"][0] = 1

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_registry_and_persistence(self):

        module, task = (
            self.engine.module_registry.resolve(
                "linear_regression"
            )
        )

        self.assertEqual(
            module.name,
            "data_analysis"
        )

        self.assertEqual(
            task.input_names,
            ("x", "y")
        )

        self.fit(
            [0, 1, 2],
            [1, 3, 5]
        )

        self.memory.save.assert_called_once()


if __name__ == "__main__":
    unittest.main()
