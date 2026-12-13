import json
import unittest

from unittest.mock import patch

from core.engine import ScientificEngine

from modules.symbolic import (
    parse_coefficients,
    prepare_symbolic_task
)


class TestSymbolicComputing(unittest.TestCase):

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

    def execute(self, task, coefficients, **options):

        return self.engine.execute(
            task,
            task_inputs={
                "coefficients": coefficients
            },
            **options
        )

    def test_exact_derivative(self):

        report = self.execute(
            "symbolic_differentiate",
            [1, 5, 2, 3]
        )

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["result"]["coefficients"],
            [[5, 1], [4, 1], [9, 1]]
        )

        self.assertTrue(
            report["validation"]["passed"]
        )

        self.assertEqual(report["memory_id"], 123)

        self.quantum.assert_not_called()

        json.dumps(report, allow_nan=False)

    def test_exact_rational_primitive(self):

        report = self.execute(
            "symbolic_integrate",
            [0, 0, 1]
        )

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["result"]["coefficients"],
            [[0, 1], [0, 1], [0, 1], [1, 3]]
        )

        self.assertEqual(
            report["result"]["integration_constant"],
            0
        )

        self.assertTrue(
            report["validation"]["passed"]
        )

        json.dumps(report, allow_nan=False)

    def test_constant_derivative(self):

        report = self.execute(
            "symbolic_differentiate",
            [42]
        )

        self.assertEqual(report["status"], "success")

        self.assertEqual(
            report["result"]["coefficients"],
            [[0, 1]]
        )

    def test_zero_polynomial(self):

        for task in (
            "symbolic_differentiate",
            "symbolic_integrate"
        ):

            with self.subTest(task=task):

                report = self.execute(task, [0, 0])

                self.assertEqual(
                    report["status"],
                    "success"
                )

                self.assertEqual(
                    report["result"]["coefficients"],
                    [[0, 1]]
                )

    def test_maximum_degree(self):

        report = self.execute(
            "symbolic_integrate",
            [0] * 16 + [1]
        )

        self.assertEqual(report["status"], "success")

        coefficients = report["result"]["coefficients"]

        self.assertEqual(len(coefficients), 18)

        self.assertEqual(
            coefficients[-1],
            [1, 17]
        )

    def test_invalid_coefficients_rejected(self):

        cases = (
            [],
            [True],
            [1.5],
            ["x"],
            ["__import__('os')"],
            [None],
            [1_000_001],
            [0] * 18
        )

        for coefficients in cases:

            with self.subTest(coefficients=coefficients):

                with self.assertRaises(ValueError):

                    parse_coefficients(coefficients)

    def test_incorrect_symbolic_result_detected(self):

        prepared = prepare_symbolic_task(
            "symbolic_integrate",
            inputs={"coefficients": [1]}
        )

        result = prepared.run()

        result["coefficients"] = [
            [0, 1], [2, 1]
        ]

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_invalid_rational_format_detected(self):

        prepared = prepare_symbolic_task(
            "symbolic_integrate",
            inputs={"coefficients": [1]}
        )

        for candidate in (
            [[0, 1], [1, 0]],
            [[0, 1], [True, 1]],
            [[0, 1], [2, 2]],
            [[0, 1], [1.0, 1]]
        ):

            with self.subTest(candidate=candidate):

                self.assertFalse(
                    prepared.validate({
                        "coefficients": candidate
                    })["passed"]
                )

    def test_symbolic_planning_rejected(self):

        report = self.execute(
            "symbolic_integrate",
            [1],
            plan_only=True
        )

        self.assertEqual(report["status"], "error")

        self.memory.save.assert_not_called()
        self.quantum.assert_not_called()

    def test_catalog_and_runtime(self):

        catalog = self.engine.module_registry.catalog()

        self.assertEqual(catalog["module_count"], 4)
        self.assertEqual(catalog["task_count"], 13)

        for name in (
            "symbolic_differentiate",
            "symbolic_integrate"
        ):

            module, task = (
                self.engine.module_registry.resolve(name)
            )

            self.assertEqual(
                module.name,
                "mathematics"
            )

            self.assertEqual(
                task.input_names,
                ("coefficients",)
            )


if __name__ == "__main__":
    unittest.main()
