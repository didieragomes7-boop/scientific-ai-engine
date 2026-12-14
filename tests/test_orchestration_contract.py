import json
import unittest

from dataclasses import FrozenInstanceError

from core.orchestration_contract import (
    MAX_STEPS,
    MAX_PLAN_BYTES,
    ScientificPlan,
    compile_scientific_plan,
    parse_scientific_plan
)

from core.session_contract import canonical_json


class TestOrchestrationContract(unittest.TestCase):

    def specification(self):

        return {
            "schema_version": 1,
            "objective": (
                "Study quantum entanglement "
                "using references and simulations."
            ),
            "steps": [
                {
                    "step_id": "reference",
                    "question": (
                        "According to the local IBM summary, "
                        "what is quantum entanglement?"
                    ),
                    "expected_action": "rag",
                    "expected_task": None
                },
                {
                    "step_id": "bell",
                    "question": (
                        "Simulate a Bell state with 2 qubits "
                        "and 4096 shots on CPU."
                    ),
                    "expected_action": "propose",
                    "expected_task": "bell_state"
                },
                {
                    "step_id": "ghz",
                    "question": (
                        "Simulate a GHZ state with 26 qubits "
                        "and 4096 shots on GPU."
                    ),
                    "expected_action": "propose",
                    "expected_task": "ghz"
                }
            ]
        }

    def test_roundtrip(self):

        data = self.specification()

        plan = compile_scientific_plan(data)

        restored = parse_scientific_plan(
            plan.plan_json.encode("utf-8")
        )

        self.assertEqual(plan, restored)
        self.assertEqual(plan.to_dict(), data)
        self.assertEqual(plan.step_count, 3)

        self.assertEqual(
            plan.fingerprint(),
            restored.fingerprint()
        )

        report = plan.describe()

        self.assertTrue(
            report["explicit_approval_required"]
        )

        for key in (
            "automatic_execution_authorized",
            "scientific_execution_authorized",
            "scientific_execution_performed"
        ):

            self.assertFalse(report[key])

    def test_immutable(self):

        plan = compile_scientific_plan(
            self.specification()
        )

        with self.assertRaises(FrozenInstanceError):

            plan.plan_json = "{}"

    def test_defensive_copies(self):

        data = self.specification()

        plan = compile_scientific_plan(data)

        digest = plan.fingerprint()

        data["steps"][0]["question"] = "Changed"

        plan.to_dict()["steps"].clear()

        plan.steps[0]["question"] = "Changed again"

        self.assertEqual(plan.step_count, 3)

        self.assertEqual(
            plan.fingerprint(), digest
        )

        self.assertNotEqual(
            plan.steps[0]["question"],
            "Changed again"
        )

    def test_fingerprint_binds_plan(self):

        original = compile_scientific_plan(
            self.specification()
        )

        data = self.specification()

        data["steps"].reverse()

        reordered = compile_scientific_plan(data)

        self.assertNotEqual(
            original.fingerprint(),
            reordered.fingerprint()
        )

        data = self.specification()

        data["objective"] = "Different objective"

        changed = compile_scientific_plan(data)

        self.assertNotEqual(
            original.fingerprint(),
            changed.fingerprint()
        )

        data = self.specification()

        data["steps"][1]["question"] += " Explain."

        changed_question = compile_scientific_plan(data)

        self.assertNotEqual(
            original.fingerprint(),
            changed_question.fingerprint()
        )

    def test_reject_schema(self):

        for version in (True, "1", 0, 2, None):

            data = self.specification()

            data["schema_version"] = version

            with self.subTest(version=version):

                with self.assertRaises(ValueError):

                    compile_scientific_plan(data)

    def test_reject_extra_plan_fields(self):

        for key in (
            "approved",
            "execute",
            "auto_execute",
            "authorization"
        ):

            data = self.specification()

            data[key] = True

            with self.assertRaises(ValueError):

                compile_scientific_plan(data)

    def test_step_count_boundary(self):

        data = self.specification()

        step = data["steps"][0]

        data["steps"] = [
            dict(step, step_id=f"step_{index}")
            for index in range(MAX_STEPS)
        ]

        plan = compile_scientific_plan(data)

        self.assertEqual(
            plan.step_count,
            MAX_STEPS
        )

        data["steps"].append(
            dict(step, step_id="overflow")
        )

        with self.assertRaises(ValueError):

            compile_scientific_plan(data)

        data["steps"] = []

        with self.assertRaises(ValueError):

            compile_scientific_plan(data)

    def test_duplicate_step_identifiers(self):

        data = self.specification()

        data["steps"][1]["step_id"] = (
            data["steps"][0]["step_id"]
        )

        with self.assertRaises(ValueError):

            compile_scientific_plan(data)

    def test_invalid_step_identifier(self):

        for identifier in (
            "",
            "1step",
            "STEP",
            "step-1",
            "step name",
            "a" * 33,
            None
        ):

            data = self.specification()

            data["steps"][0]["step_id"] = identifier

            with self.subTest(identifier=identifier):

                with self.assertRaises(ValueError):

                    compile_scientific_plan(data)

    def test_invalid_question(self):

        for question in (
            "",
            " ",
            None,
            45,
            "x" * 1025,
            "invalid\x00question"
        ):

            data = self.specification()

            data["steps"][0]["question"] = question

            with self.assertRaises(ValueError):

                compile_scientific_plan(data)

    def test_invalid_objective(self):

        for objective in (
            "",
            " ",
            1,
            None,
            "x" * 1025
        ):

            data = self.specification()

            data["objective"] = objective

            with self.assertRaises(ValueError):

                compile_scientific_plan(data)

    def test_action_boundary(self):

        for action in (
            "execute",
            "discard",
            "clarify",
            "shell",
            "unknown",
            None
        ):

            data = self.specification()

            data["steps"][0]["expected_action"] = action

            with self.assertRaises(ValueError):

                compile_scientific_plan(data)

    def test_task_binding(self):

        data = self.specification()

        data["steps"][0]["expected_task"] = "ghz"

        with self.assertRaises(ValueError):

            compile_scientific_plan(data)

        for task in (None, "unknown_task"):

            data = self.specification()

            data["steps"][1]["expected_task"] = task

            with self.assertRaises((ValueError, TypeError)):

                compile_scientific_plan(data)

        data = self.specification()

        data["steps"][0]["expected_action"] = "generate"

        plan = compile_scientific_plan(data)

        self.assertEqual(
            plan.steps[0]["expected_action"],
            "generate"
        )

    def test_invalid_step_fields(self):

        for key in (
            "approved",
            "arguments",
            "depends_on",
            "proposal_id",
            "approved_sha256"
        ):

            data = self.specification()

            data["steps"][1][key] = True

            with self.assertRaises(ValueError):

                compile_scientific_plan(data)

        data = self.specification()

        del data["steps"][1]["expected_task"]

        with self.assertRaises(ValueError):

            compile_scientific_plan(data)

    def test_noncanonical_constructor(self):

        data = self.specification()

        with self.assertRaises(ValueError):

            ScientificPlan(
                json.dumps(data, indent=4)
            )

        canonical = canonical_json(data)

        plan = ScientificPlan(canonical)

        self.assertEqual(plan.to_dict(), data)

    def test_raw_json_boundary(self):

        for raw in (
            b"",
            b"{",
            b"\xff",
            b'{"schema_version":1,"schema_version":1}',
            b" " * (MAX_PLAN_BYTES + 1),
            b"[]"
        ):

            with self.subTest(length=len(raw)):

                with self.assertRaises(ValueError):

                    parse_scientific_plan(raw)


if __name__ == "__main__":
    unittest.main()
