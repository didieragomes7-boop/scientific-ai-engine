import unittest
import json

from unittest.mock import patch

from core.engine import ScientificEngine

from modules.symbolic_algebra import (
    prepare_algebraic_task,
    encode_root
)


class TestSymbolicAlgebra(unittest.TestCase):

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

    def solve(self, coefficients):

        result = self.engine.execute(
            "symbolic_solve",
            task_inputs={
                "coefficients": coefficients
            }
        )

        self.assertEqual(result["status"], "success")
        self.assertTrue(result["validation"]["passed"])
        self.assertEqual(result["memory_id"], 123)

        self.quantum.assert_not_called()

        json.dumps(result, allow_nan=False)

        return result["result"]

    def test_collect_terms(self):

        report = self.engine.execute(
            "symbolic_simplify",
            task_inputs={
                "terms": [
                    [3, 2], [2, 1],
                    [-1, 2], [4, 1]
                ]
            }
        )

        self.assertEqual(report["status"], "success")
        self.assertTrue(report["validation"]["passed"])

        self.assertEqual(
            report["result"]["coefficients"],
            [[0, 1], [6, 1], [2, 1]]
        )

        self.quantum.assert_not_called()

    def test_exact_cancellation(self):

        prepared = prepare_algebraic_task(
            "symbolic_simplify",
            inputs={
                "terms": [[3, 16], [-3, 16]]
            }
        )

        result = prepared.run()

        self.assertEqual(
            result["coefficients"],
            [[0, 1]]
        )

        self.assertTrue(
            prepared.validate(result)["passed"]
        )

    def test_invalid_terms(self):

        cases = (
            [],
            [[True, 1]],
            [[1, -1]],
            [[1, 17]],
            [["x", 2]],
            [[1, 2, 3]],
            [[1, 0]] * 65
        )

        for terms in cases:

            with self.subTest(terms=terms):

                with self.assertRaises(ValueError):

                    prepare_algebraic_task(
                        "symbolic_simplify",
                        inputs={"terms": terms}
                    )

    def test_linear_rational_root(self):

        result = self.solve([-1, 3])

        self.assertEqual(
            result["roots"],
            [{
                "rational_part": [1, 3],
                "radical_multiplier": [0, 1],
                "radicand": 0
            }]
        )

    def test_quadratic_rational_roots(self):

        result = self.solve([2, -3, 1])

        self.assertEqual(
            result["roots"],
            [encode_root(1), encode_root(2)]
        )

    def test_quadratic_irrational_roots(self):

        result = self.solve([-2, 0, 1])

        self.assertEqual(
            result["root_expressions"],
            ["-sqrt(2)", "sqrt(2)"]
        )

        self.assertEqual(
            result["discriminant"], 8
        )

        self.assertEqual(
            result["roots"],
            [
                {
                    "rational_part": [0, 1],
                    "radical_multiplier": [-1, 2],
                    "radicand": 8
                },
                {
                    "rational_part": [0, 1],
                    "radical_multiplier": [1, 2],
                    "radicand": 8
                }
            ]
        )

    def test_negative_leading_coefficient(self):

        result = self.solve([1, 3, -2])

        self.assertEqual(
            result["solution_set"],
            "finite"
        )

        self.assertEqual(
            result["roots"][0]["radical_multiplier"],
            [-1, 4]
        )

        self.assertEqual(
            result["roots"][1]["radical_multiplier"],
            [1, 4]
        )

    def test_repeated_root(self):

        result = self.solve([1, -2, 1])

        self.assertEqual(
            result["roots"],
            [encode_root(1), encode_root(1)]
        )

        self.assertEqual(
            result["discriminant"], 0
        )

    def test_no_real_solutions(self):

        result = self.solve([1, 0, 1])

        self.assertEqual(
            result["solution_set"], "empty"
        )

        self.assertEqual(result["roots"], [])

    def test_constant_equations(self):

        zero = self.solve([0])
        nonzero = self.solve([5])

        self.assertEqual(
            zero["solution_set"], "all_real"
        )

        self.assertEqual(
            nonzero["solution_set"], "empty"
        )

    def test_unsupported_degree_rejected(self):

        report = self.engine.execute(
            "symbolic_solve",
            task_inputs={
                "coefficients": [1, 0, 0, 1]
            }
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.quantum.assert_not_called()

    def test_incomplete_solution_rejected(self):

        prepared = prepare_algebraic_task(
            "symbolic_solve",
            inputs={
                "coefficients": [-2, 0, 1]
            }
        )

        result = prepared.run()

        result["roots"].pop()

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_incorrect_radical_rejected(self):

        prepared = prepare_algebraic_task(
            "symbolic_solve",
            inputs={
                "coefficients": [-2, 0, 1]
            }
        )

        result = prepared.run()

        result["roots"][0]["radicand"] = 9

        self.assertFalse(
            prepared.validate(result)["passed"]
        )

    def test_incorrect_simplification_rejected(self):

        prepared = prepare_algebraic_task(
            "symbolic_simplify",
            inputs={
                "terms": [[2, 1], [3, 1]]
            }
        )

        result = prepared.run()

        result["coefficients"] = [[0, 1], [4, 1]]

        self.assertFalse(
            prepared.validate(result)["passed"]
        )


if __name__ == "__main__":
    unittest.main()
