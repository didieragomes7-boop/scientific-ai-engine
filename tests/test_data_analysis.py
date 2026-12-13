import json
import math
import unittest

from unittest.mock import patch

from core.engine import ScientificEngine

from modules.data_analysis import (
    parse_samples,
    prepare_data_analysis_task
)


class TestDataAnalysis(unittest.TestCase):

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

    def execute(self, values, **options):

        return self.engine.execute(
            "descriptive_statistics",
            task_inputs={"values": values},
            **options
        )

    def statistics(self, values):

        report = self.execute(values)

        self.assertEqual(report["status"], "success")
        self.assertTrue(report["validation"]["passed"])
        self.assertEqual(report["memory_id"], 123)

        self.quantum.assert_not_called()

        json.dumps(report, allow_nan=False)

        return report["result"]["statistics"]

    def test_reference_dataset(self):

        result = self.statistics(
            [98, 99, 100, 101, 102]
        )

        self.assertEqual(result["count"], 5)
        self.assertEqual(result["minimum"], 98)
        self.assertEqual(result["maximum"], 102)
        self.assertEqual(result["mean"], 100)
        self.assertEqual(result["median"], 100)

        self.assertEqual(
            result["population_variance"], 2
        )

        self.assertEqual(
            result["sample_variance"], 2.5
        )

        self.assertAlmostEqual(
            result["sample_std"],
            math.sqrt(2.5)
        )

        self.assertAlmostEqual(
            result["standard_error_mean"],
            math.sqrt(0.5)
        )

    def test_constant_dataset(self):

        result = self.statistics([7, 7, 7])

        self.assertEqual(result["mean"], 7)

        self.assertEqual(
            result["sample_variance"], 0
        )

        self.assertEqual(
            result["standard_error_mean"], 0
        )

    def test_negative_values(self):

        result = self.statistics(
            [-4, -2, 0, 2]
        )

        self.assertEqual(result["mean"], -1)
        self.assertEqual(result["median"], -1)

        self.assertAlmostEqual(
            result["sample_variance"],
            20 / 3
        )

    def test_small_scale(self):

        result = self.statistics(
            [1e-12, 2e-12, 3e-12]
        )

        self.assertTrue(
            math.isclose(
                result["sample_variance"],
                1e-24,
                rel_tol=1e-12,
                abs_tol=0.0
            )
        )

    def test_large_offset(self):

        result = self.statistics(
            [1e9 - 0.5, 1e9 - 0.25, 1e9]
        )

        self.assertEqual(
            result["sample_variance"],
            0.0625
        )

    def test_maximum_count(self):

        result = self.statistics(
            [0, 1] * 512
        )

        self.assertEqual(result["count"], 1024)
        self.assertEqual(result["mean"], 0.5)

    def test_invalid_values(self):

        cases = (
            [],
            [1],
            [0] * 1025,
            [True, 1],
            ["1", 2],
            [None, 1],
            [float("nan"), 1],
            [float("inf"), 1],
            [1e10, 1],
            [1e-20, 1]
        )

        for values in cases:

            with self.subTest(values=values):

                with self.assertRaises(ValueError):

                    parse_samples(values)

    def test_incorrect_result_detected(self):

        prepared = prepare_data_analysis_task(
            "descriptive_statistics",
            inputs={
                "values": [1e-12, 2e-12, 3e-12]
            }
        )

        result = prepared.run()

        result["statistics"]["sample_variance"] = 0

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_generic_input_contract(self):

        for inputs in (
            None,
            {},
            {"values": [1, 2], "unexpected": 1}
        ):

            with self.subTest(inputs=inputs):

                report = self.engine.execute(
                    "descriptive_statistics",
                    task_inputs=inputs
                )

                self.assertEqual(
                    report["status"],
                    "error"
                )

        self.quantum.assert_not_called()

    def test_planning_boundary(self):

        report = self.execute(
            [1, 2, 3],
            plan_only=True
        )

        self.assertEqual(report["status"], "error")
        self.memory.save.assert_not_called()
        self.quantum.assert_not_called()

    def test_gpu_rejected(self):

        report = self.execute(
            [1, 2, 3],
            device="GPU"
        )

        self.assertEqual(report["status"], "error")
        self.quantum.assert_not_called()

    def test_registry_and_binding(self):

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

        module, task = (
            self.engine.module_registry.resolve(
                "descriptive_statistics"
            )
        )

        self.assertEqual(
            module.name,
            "data_analysis"
        )

        self.assertEqual(
            task.input_names,
            ("values",)
        )

        self.assertIn(
            "data_analysis",
            self.engine.module_runtime.bound_modules()
        )


if __name__ == "__main__":
    unittest.main()
