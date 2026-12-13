import unittest

from dataclasses import FrozenInstanceError

from core.workflow import compile_workflow
from modules.catalog import build_registry


class TestWorkflowContract(unittest.TestCase):

    def setUp(self):

        self.registry = build_registry()

        self.specification = {
            "schema_version": 1,
            "workflow_id": "scientific_pipeline",
            "steps": [
                {
                    "id": "matrix",
                    "task": "matrix_multiply",
                    "inputs": {
                        "a": [[1, 2]],
                        "b": [[3], [4]]
                    }
                },
                {
                    "id": "primitive",
                    "task": "symbolic_integrate",
                    "inputs": {
                        "coefficients": [0, 0, 1]
                    }
                },
                {
                    "id": "measurements",
                    "task": "descriptive_statistics",
                    "inputs": {
                        "values": [98, 100, 102]
                    }
                }
            ]
        }

    def compile(self):

        return compile_workflow(
            self.specification,
            self.registry
        )

    def test_valid_workflow(self):

        plan = self.compile()

        self.assertEqual(len(plan.steps), 3)

        self.assertEqual(
            [step.module for step in plan.steps],
            ["mathematics", "mathematics", "data_analysis"]
        )

        self.assertEqual(
            plan.to_dict(),
            self.specification
        )

    def test_order_preserved(self):

        plan = self.compile()

        self.assertEqual(
            [step.step_id for step in plan.steps],
            ["matrix", "primitive", "measurements"]
        )

    def test_deterministic_fingerprint(self):

        first = self.compile().fingerprint()

        inputs = self.specification["steps"][0]["inputs"]

        self.specification["steps"][0]["inputs"] = {
            "b": inputs["b"],
            "a": inputs["a"]
        }

        self.assertEqual(
            self.compile().fingerprint(),
            first
        )

        self.specification["steps"].reverse()

        self.assertNotEqual(
            self.compile().fingerprint(),
            first
        )

    def test_input_snapshot(self):

        plan = self.compile()
        original = plan.fingerprint()

        self.specification["steps"][0]["inputs"]["a"][0][0] = 99

        self.assertEqual(
            plan.steps[0].inputs()["a"],
            [[1, 2]]
        )

        returned = plan.steps[0].inputs()

        returned["a"][0][0] = 88

        self.assertEqual(
            plan.fingerprint(),
            original
        )

    def test_immutable_plan(self):

        plan = self.compile()

        with self.assertRaises(FrozenInstanceError):

            plan.workflow_id = "modified"

        with self.assertRaises(FrozenInstanceError):

            plan.steps[0].task = "history"

    def test_duplicate_step_rejected(self):

        self.specification["steps"][1]["id"] = "matrix"

        with self.assertRaises(ValueError):

            self.compile()

    def test_unknown_task_rejected(self):

        self.specification["steps"][0]["task"] = "unknown"

        with self.assertRaises(ValueError):

            self.compile()

    def test_unsupported_capabilities(self):

        for task in (
            "ghz",
            "history",
            "resource_scan"
        ):

            with self.subTest(task=task):

                self.specification["steps"][0]["task"] = task

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_input_keys(self):

        for inputs in (
            {},
            {"a": [[1]]},
            {
                "a": [[1]],
                "b": [[2]],
                "extra": 1
            }
        ):

            with self.subTest(inputs=inputs):

                self.specification["steps"][0]["inputs"] = inputs

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_schema(self):

        for version in (0, 2, True, "1"):

            with self.subTest(version=version):

                self.specification["schema_version"] = version

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_identifiers(self):

        for identifier in (
            "",
            "Invalid Name",
            "../workflow",
            "x" * 65
        ):

            with self.subTest(identifier=identifier):

                self.specification["workflow_id"] = identifier

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_step_counts(self):

        for steps in (
            [],
            self.specification["steps"] * 3
        ):

            with self.subTest(count=len(steps)):

                self.specification["steps"] = steps

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_json_values(self):

        for value in (
            float("nan"),
            float("inf"),
            (1, 2),
            {1: 2},
            2**300,
            "x" * 4097,
            {"$ref": "matrix.result"}
        ):

            with self.subTest(value=value):

                self.specification["steps"][0]["inputs"]["a"] = value

                with self.assertRaises(ValueError):

                    self.compile()

    def test_input_size_limit(self):

        self.specification["steps"][0]["inputs"]["a"] = [
            "x" * 4096
            for _ in range(20)
        ]

        with self.assertRaises(ValueError):

            self.compile()

    def test_input_depth_limit(self):

        value = 1

        for _ in range(10):

            value = [value]

        self.specification["steps"][0]["inputs"]["a"] = value

        with self.assertRaises(ValueError):

            self.compile()


if __name__ == "__main__":
    unittest.main()
