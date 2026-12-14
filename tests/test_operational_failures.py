import unittest

from dataclasses import replace
from unittest.mock import patch

import test_scientific_orchestrator as fixtures

import core.tool_execution as tools

from infrastructure.inference_policy import REFERENCE_MODEL


class TestOperationalFailures(unittest.TestCase):

    fixture = fixtures.TestScientificOrchestrator

    raw = fixture.raw
    build = fixture.build
    direct = fixture.direct
    calculation = fixture.calculation
    proposal_outputs = fixture.proposal_outputs
    prepare = fixture.prepare
    request = fixture.request
    control = fixture.control

    def setUp(self):

        self.fixture.setUp(self)

    def verify_interruption(
        self,
        runner,
        pending,
        state,
        reason,
        category,
        manual_review,
        compute_calls
    ):

        self.assertEqual(state["status"], "interrupted")
        self.assertEqual(state["reason"], reason)
        self.assertEqual(state["completed_steps"], 0)

        self.assertIsNone(state["pending_review"])

        self.assertIs(
            state["manual_review_required"],
            manual_review
        )

        self.assertFalse(
            state["automatic_execution_authorized"]
        )

        assessment = state["events"][-1][
            "failure_assessment"
        ]

        self.assertEqual(
            assessment["category"], category
        )

        self.assertFalse(
            assessment["automatic_retry_authorized"]
        )

        if category != "unknown_outcome":

            self.assertIs(
                assessment["execution_invoked"],
                compute_calls > 0
            )

        before = self.generate.call_count

        runner.advance()

        replay = self.control(runner, pending)

        self.assertEqual(
            replay["command_rejected"],
            "no_pending_review"
        )

        self.assertEqual(
            self.generate.call_count, before
        )

        self.assertEqual(
            self.compute.call_count,
            compute_calls
        )

        return assessment

    def verify_pre_execution_failure(
        self, runner, pending, state, reason
    ):

        assessment = self.verify_interruption(
            runner,
            pending,
            state,
            reason,
            "pre_execution_failure",
            False,
            0
        )

        self.assertTrue(
            assessment["authorization_consumed"]
        )

        self.assertIsNone(runner._router._candidate)

        self.assertIsNone(
            runner._router._session._tools._pending
        )

        self.assertEqual(
            self.memory.history(limit=100), []
        )

    def test_insufficient_host_ram(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        probe = tools.collect_resources

        probe.return_value = replace(
            probe.return_value,
            host_available_mib=1024
        )

        state = self.control(runner, pending)

        self.verify_pre_execution_failure(
            runner,
            pending,
            state,
            "insufficient_host_ram"
        )

    def test_resident_model_blocks_handoff(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        probe = tools.collect_resources

        probe.return_value = replace(
            probe.return_value,
            loaded_models=(REFERENCE_MODEL,)
        )

        state = self.control(runner, pending)

        self.verify_pre_execution_failure(
            runner,
            pending,
            state,
            "scientific_handoff_blocked"
        )

    def test_inference_lock_contention(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        with tools.INFERENCE_LOCK:

            state = self.control(runner, pending)

        self.verify_pre_execution_failure(
            runner,
            pending,
            state,
            "inference_busy"
        )

        self.assertFalse(
            tools.INFERENCE_LOCK.locked()
        )

    def test_resource_probe_exception(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        tools.collect_resources.side_effect = (
            RuntimeError("Resource probe unavailable")
        )

        state = self.control(runner, pending)

        self.verify_pre_execution_failure(
            runner,
            pending,
            state,
            "resource_handoff_failed"
        )

        self.assertFalse(
            tools.INFERENCE_LOCK.locked()
        )

    def test_model_blocked_stops_program(self):

        runner = self.build(
            self.calculation(),
            self.direct()
        )

        self.generate.return_value = {
            "status": "blocked"
        }

        state = runner.advance()

        self.assertEqual(
            state["status"], "interrupted"
        )

        self.assertEqual(state["reason"], "step_blocked")

        self.assertEqual(
            state["events"][0]["route_report"]["reason"],
            "inference_blocked"
        )

        self.assertIsNone(state["pending_review"])

        runner.advance()

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_model_error_stops_program(self):

        runner = self.build(
            self.calculation(),
            self.direct()
        )

        self.generate.return_value = {
            "status": "error"
        }

        state = runner.advance()

        self.assertEqual(
            state["status"], "interrupted"
        )

        self.assertEqual(state["reason"], "step_error")

        self.assertEqual(
            state["events"][0]["route_report"]["reason"],
            "inference_failed"
        )

        self.assertTrue(state["manual_review_required"])

        runner.advance()

        self.generate.assert_called_once()
        self.compute.assert_not_called()

    def test_expiry_between_review_and_execution(self):

        with patch(
            "core.tool_execution.monotonic",
            return_value=100.0
        ) as clock:

            runner, pending = self.prepare(
                self.calculation()
            )

            clock.side_effect = [
                399.999,
                400.0
            ]

            state = self.control(runner, pending)

        assessment = self.verify_interruption(
            runner,
            pending,
            state,
            "proposal_not_available_at_execution",
            "proposal_unavailable",
            False,
            0
        )

        self.assertFalse(
            assessment["authorization_consumed"]
        )

        self.assertIsNone(runner._router._candidate)

    def test_invalid_scientific_validation(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.compute.return_value["validation"] = {
            "passed": False
        }

        state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "authorized_execution_failed",
            "calculation_failure",
            True,
            1
        )

    def test_persistence_failure(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.compute.return_value.pop("memory_id")

        self.compute.return_value["memory_error"] = (
            "Simulated SQLite write failure"
        )

        state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "authorized_execution_failed",
            "persistence_failure",
            True,
            1
        )

    def test_execution_exception(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.compute.side_effect = RuntimeError(
            "Simulated computation failure"
        )

        state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "authorized_execution_failed",
            "execution_exception",
            True,
            1
        )

        self.assertFalse(
            tools.INFERENCE_LOCK.locked()
        )

    def test_wrong_scientific_record_identity(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.compute.return_value["task"] = (
            "symbolic_integrate"
        )

        state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "authorized_execution_failed",
            "invalid_scientific_record",
            True,
            1
        )

    def test_session_busy_after_review(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        original = runner._router.control

        def busy_control(request):

            with runner._router._session._lock:

                return original(request)

        with patch.object(
            runner._router,
            "control",
            side_effect=busy_control
        ):

            state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "control_outcome_unknown",
            "unknown_outcome",
            True,
            0
        )

    def test_contradictory_failure_receipt(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        probe = tools.collect_resources

        probe.return_value = replace(
            probe.return_value,
            host_available_mib=1024
        )

        original = runner._router.control

        def corrupted_control(request):

            receipt = original(request)

            receipt["result"]["execution_invoked"] = True

            return receipt

        with patch.object(
            runner._router,
            "control",
            side_effect=corrupted_control
        ):

            state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "control_outcome_unknown",
            "unknown_outcome",
            True,
            0
        )

    def test_corrupted_success_receipt(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        original = runner._router.control

        def corrupted_control(request):

            receipt = original(request)

            receipt["result"]["status"] = "error"

            return receipt

        with patch.object(
            runner._router,
            "control",
            side_effect=corrupted_control
        ):

            state = self.control(runner, pending)

        self.verify_interruption(
            runner,
            pending,
            state,
            "control_outcome_unknown",
            "unknown_outcome",
            True,
            1
        )


if __name__ == "__main__":
    unittest.main()
