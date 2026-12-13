import unittest

from modules.mathematics import (
    prepare_mathematical_task
)


class TestNumericalReliability(unittest.TestCase):

    def prepare(self, a, b):

        return prepare_mathematical_task(
            "linear_solve",
            inputs={"a": a, "b": b}
        )

    def test_small_scale_correct_solution(self):

        prepared = self.prepare(
            [[3e-18, 2e-18], [1e-18, 2e-18]],
            [7e-18, 5e-18]
        )

        result = prepared.run()

        self.assertAlmostEqual(
            result["solution"][0], 1.0
        )

        self.assertAlmostEqual(
            result["solution"][1], 2.0
        )

        self.assertTrue(
            prepared.validate(result)["passed"]
        )

    def test_small_scale_incorrect_solution(self):

        prepared = self.prepare(
            [[3e-18, 2e-18], [1e-18, 2e-18]],
            [7e-18, 5e-18]
        )

        self.assertFalse(
            prepared.validate({
                "solution": [0.0, 0.0]
            })["passed"]
        )

    def test_zero_right_hand_side(self):

        prepared = self.prepare(
            [[1, 0], [0, 1]],
            [0, 0]
        )

        result = prepared.run()

        self.assertTrue(
            prepared.validate(result)["passed"]
        )

        self.assertFalse(
            prepared.validate({
                "solution": [1e-18, 0.0]
            })["passed"]
        )

    def test_overflowing_candidate_rejected(self):

        prepared = self.prepare(
            [[1_000_000]],
            [1]
        )

        self.assertFalse(
            prepared.validate({
                "solution": [1e308]
            })["passed"]
        )


if __name__ == "__main__":
    unittest.main()
