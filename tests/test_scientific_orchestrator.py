import unittest

from unittest.mock import patch

import test_intent_engine as fixtures

from core.orchestration_contract import (
    compile_scientific_plan
)

from core.scientific_orchestrator import (
    ScientificOrchestrator
)

from core.session_contract import (
    compile_session_request
)


class TestScientificOrchestrator(unittest.TestCase):

    def setUp(self):

        # Reuse the qualified isolated engine fixture.
        # No real inference or production database access.

        fixtures.TestScientificIntentEngine.setUp(self)

    def raw(self, output):

        return fixtures.TestScientificIntentEngine.raw(
            self, output
        )

    def direct(self, identifier="direct"):

        return {
            "step_id": identifier,
            "question": "What is 17 + 28?",
            "expected_action": "generate",
            "expected_task": None
        }

    def calculation(self, identifier="calculation"):

        return {
            "step_id": identifier,
            "question": fixtures.QUESTION,
            "expected_action": "propose",
            "expected_task": "symbolic_differentiate"
        }

    def documentary(self):

        return {
            "step_id": "documentary",
            "question": "What do local documents say?",
            "expected_action": "rag",
            "expected_task": None
        }

    def build(self, *steps):

        plan = compile_scientific_plan({
            "schema_version": 1,
            "objective": "Controlled scientific study.",
            "steps": list(steps)
        })

        return ScientificOrchestrator(
            plan,
            self.engine,
            self.retriever,
            self.client
        )

    def direct_outputs(self):

        return [
            self.raw({"action": "generate"}),
            self.raw({"answer": 45})
        ]

    def proposal_outputs(self):

        return [
            self.raw({
                "action": "propose",
                "task": "symbolic_differentiate"
            }),
            self.raw({
                "status": "proposed",
                "proposal": {
                    "task": "symbolic_differentiate",
                    "arguments": {
                        "coefficients": [1, 2, 3]
                    }
                }
            })
        ]

    def prepare(self, *steps):

        runner = self.build(*steps)

        self.generate.side_effect = self.proposal_outputs()

        state = runner.advance()

        self.assertEqual(
            state["status"], "awaiting_approval"
        )

        self.compute.assert_not_called()

        return runner, state["pending_review"]

    def request(self, pending, action="execute", **overrides):

        payload = {
            "proposal_id": pending["proposal_id"]
        }

        if action == "execute":

            payload.update({
                "approved": True,
                "approved_sha256":
                    pending["proposal_sha256"]
            })

        payload.update(overrides)

        return compile_session_request({
            "schema_version": 1,
            "action": action,
            "payload": payload
        })

    def control(self, runner, pending, request=None, **overrides):

        context = {
            key: pending[key]
            for key in (
                "run_id", "plan_sha256", "step_id"
            )
        }

        context.update(overrides)

        if request is None:

            request = self.request(pending)

        return runner.control(request, **context)

    def test_direct_sequence(self):

        runner = self.build(
            self.direct("first"),
            self.direct("second")
        )

        self.generate.side_effect = (
            self.direct_outputs()
            + self.direct_outputs()
        )

        state = runner.advance()

        self.assertEqual(state["status"], "completed")
        self.assertEqual(state["completed_steps"], 2)
        self.assertEqual(len(state["events"]), 2)
        self.assertEqual(self.generate.call_count, 4)
        self.compute.assert_not_called()

        runner.advance()

        self.assertEqual(self.generate.call_count, 4)

    def test_pause_and_explicit_approval(self):

        runner = self.build(
            self.direct(),
            self.calculation(),
            self.direct("final")
        )

        self.generate.side_effect = (
            self.direct_outputs()
            + self.proposal_outputs()
            + self.direct_outputs()
        )

        state = runner.advance()

        self.assertEqual(state["status"], "awaiting_approval")
        self.assertEqual(state["completed_steps"], 1)
        self.compute.assert_not_called()

        pending = state["pending_review"]

        runner.advance()

        self.assertEqual(self.generate.call_count, 4)

        approved = self.control(runner, pending)

        self.assertEqual(approved["status"], "ready")
        self.assertEqual(approved["completed_steps"], 2)
        self.assertEqual(self.generate.call_count, 4)
        self.compute.assert_called_once()

        final = runner.advance()

        self.assertEqual(final["status"], "completed")
        self.assertEqual(final["completed_steps"], 3)

    def test_two_independent_approvals(self):

        runner = self.build(
            self.calculation("first"),
            self.calculation("second")
        )

        self.generate.side_effect = (
            self.proposal_outputs()
            + self.proposal_outputs()
        )

        first = runner.advance()["pending_review"]

        self.control(runner, first)

        self.assertEqual(self.compute.call_count, 1)

        second = runner.advance()["pending_review"]

        self.assertNotEqual(
            first["proposal_id"],
            second["proposal_id"]
        )

        rejected = self.control(runner, first)

        self.assertEqual(
            rejected["command_rejected"],
            "review_context_mismatch"
        )

        self.assertEqual(self.compute.call_count, 1)

        final = self.control(runner, second)

        self.assertEqual(final["status"], "completed")
        self.assertEqual(self.compute.call_count, 2)

    def test_wrong_review_context(self):

        runner, pending = self.prepare(self.calculation())

        for key in ("run_id", "plan_sha256", "step_id"):

            rejected = self.control(
                runner, pending, **{key: "wrong"}
            )

            self.assertEqual(
                rejected["command_rejected"],
                "review_context_mismatch"
            )

            self.assertEqual(
                rejected["status"],
                "awaiting_approval"
            )

        self.compute.assert_not_called()

    def test_wrong_proposal_identity_and_digest(self):

        runner, pending = self.prepare(self.calculation())

        for key, value, reason in (
            (
                "proposal_id", "0" * 32,
                "proposal_identity_mismatch"
            ),
            (
                "approved_sha256", "0" * 64,
                "proposal_digest_mismatch"
            )
        ):

            rejected = self.control(
                runner,
                pending,
                self.request(pending, **{key: value})
            )

            self.assertEqual(
                rejected["command_rejected"], reason
            )

        self.compute.assert_not_called()

    def test_completed_approval_cannot_replay(self):

        runner, pending = self.prepare(self.calculation())

        self.control(runner, pending)

        replay = self.control(runner, pending)

        self.assertEqual(replay["status"], "completed")

        self.assertEqual(
            replay["command_rejected"],
            "no_pending_review"
        )

        self.compute.assert_called_once()

    def test_discard_stops_plan(self):

        runner, pending = self.prepare(
            self.calculation(),
            self.direct()
        )

        state = self.control(
            runner,
            pending,
            self.request(pending, action="discard")
        )

        self.assertEqual(state["status"], "interrupted")
        self.assertEqual(state["reason"], "proposal_discarded")
        self.assertEqual(state["completed_steps"], 0)
        self.assertIsNone(state["pending_review"])

        runner.advance()

        self.assertEqual(self.generate.call_count, 2)
        self.compute.assert_not_called()

    def test_planned_task_mismatch_discards(self):

        step = self.calculation()

        step["expected_task"] = "symbolic_integrate"

        runner = self.build(step)

        self.generate.side_effect = self.proposal_outputs()

        state = runner.advance()

        self.assertEqual(state["status"], "interrupted")

        self.assertEqual(
            state["reason"], "planned_intent_mismatch"
        )

        self.assertEqual(
            state["events"][0]["cleanup_report"]["status"],
            "discarded"
        )

        self.compute.assert_not_called()

    def test_planned_action_mismatch_discards(self):

        runner = self.build(self.direct())

        self.generate.side_effect = self.proposal_outputs()

        state = runner.advance()

        self.assertEqual(state["status"], "interrupted")

        self.assertEqual(
            state["reason"], "planned_intent_mismatch"
        )

        self.assertEqual(
            state["events"][0]["cleanup_report"]["status"],
            "discarded"
        )

        self.compute.assert_not_called()

    def test_clarification_stops_sequence(self):

        runner = self.build(
            self.calculation(),
            self.direct()
        )

        self.generate.return_value = self.raw({
            "action": "clarify",
            "message": "Specify polynomial coefficients."
        })

        state = runner.advance()

        self.assertEqual(state["status"], "interrupted")

        self.assertEqual(
            state["reason"], "step_clarification_required"
        )

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_documentary_failure_stops_sequence(self):

        runner = self.build(
            self.documentary(),
            self.calculation()
        )

        self.generate.return_value = self.raw({
            "action": "rag",
            "search_text": "unknownword"
        })

        state = runner.advance()

        self.assertEqual(state["status"], "interrupted")
        self.assertEqual(state["completed_steps"], 0)
        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_failed_calculation_stops_sequence(self):

        runner, pending = self.prepare(
            self.calculation(),
            self.direct()
        )

        self.compute.return_value = {
            "status": "error",
            "task": "symbolic_differentiate",
            "validation": {"passed": False}
        }

        state = self.control(runner, pending)

        self.assertEqual(state["status"], "interrupted")

        self.assertEqual(
            state["reason"], "authorized_execution_failed"
        )

        self.assertTrue(state["manual_review_required"])
        self.assertEqual(state["completed_steps"], 0)

        runner.advance()

        self.compute.assert_called_once()

    def test_unknown_route_outcome(self):

        runner = self.build(self.direct())

        with patch.object(
            runner._router,
            "route",
            side_effect=RuntimeError("Unknown outcome")
        ) as route:

            state = runner.advance()

            self.assertEqual(state["status"], "interrupted")
            self.assertTrue(state["manual_review_required"])

            runner.advance()

            route.assert_called_once()

        self.compute.assert_not_called()

    def test_unknown_control_outcome(self):

        runner, pending = self.prepare(self.calculation())

        with patch.object(
            runner._router,
            "control",
            side_effect=RuntimeError("Unknown outcome")
        ) as control:

            state = self.control(runner, pending)

            self.assertEqual(state["status"], "interrupted")

            self.assertEqual(
                state["reason"], "control_outcome_unknown"
            )

            self.assertTrue(state["manual_review_required"])

            self.control(runner, pending)

            control.assert_called_once()

    def test_busy_boundary(self):

        runner = self.build(self.direct())

        with runner._lock:

            self.assertEqual(
                runner.advance()["reason"],
                "orchestrator_busy"
            )

            self.assertEqual(
                runner.snapshot()["reason"],
                "orchestrator_busy"
            )

        self.generate.assert_not_called()
        self.compute.assert_not_called()

    def test_snapshot_defensive_copy(self):

        runner, pending = self.prepare(self.calculation())

        state = runner.snapshot()

        state["events"].clear()
        state["pending_review"]["proposal_id"] = "changed"
        state["plan"]["steps"].clear()

        restored = runner.snapshot()

        self.assertEqual(len(restored["events"]), 1)

        self.assertEqual(
            restored["pending_review"], pending
        )

        self.assertEqual(
            len(restored["plan"]["steps"]), 1
        )


if __name__ == "__main__":
    unittest.main()
