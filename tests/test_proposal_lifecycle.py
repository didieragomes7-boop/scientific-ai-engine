import unittest

from unittest.mock import patch

import test_scientific_orchestrator as fixtures

from core.tool_execution import APPROVAL_TTL_SECONDS


class TestProposalLifecycle(unittest.TestCase):

    fixture = fixtures.TestScientificOrchestrator

    raw = fixture.raw
    build = fixture.build
    direct = fixture.direct
    calculation = fixture.calculation
    direct_outputs = fixture.direct_outputs
    proposal_outputs = fixture.proposal_outputs
    prepare = fixture.prepare
    request = fixture.request
    control = fixture.control

    def setUp(self):

        self.fixture.setUp(self)

        self.clock = self.enterContext(
            patch(
                "core.tool_execution.monotonic",
                return_value=100.0
            )
        )

        self.assertEqual(APPROVAL_TTL_SECONDS, 300)

    def expire(self):

        self.clock.return_value = (
            100.0 + APPROVAL_TTL_SECONDS
        )

    def prepare_router(self):

        self.generate.side_effect = (
            self.proposal_outputs()
        )

        report = self.router.route(
            self.calculation()["question"]
        )

        self.assertEqual(report["status"], "proposed")

        return report["session_report"]["result"]

    def test_active_until_expiry_boundary(self):

        proposal = self.prepare_router()

        self.clock.return_value = (
            100.0 + APPROVAL_TTL_SECONDS - 0.001
        )

        status = self.router.refresh_review()

        self.assertEqual(status["status"], "active")

        report = self.router.route(
            "What is 17 + 28?"
        )

        self.assertEqual(
            report["reason"],
            "pending_review_required"
        )

        self.assertEqual(
            self.router._candidate[0],
            proposal["proposal_id"]
        )

        self.assertEqual(self.generate.call_count, 2)
        self.compute.assert_not_called()

    def test_exact_expiry_clears_candidate(self):

        proposal = self.prepare_router()

        self.expire()

        report = self.router.refresh_review()

        self.assertEqual(
            report,
            {
                "status": "expired",
                "reason": "proposal_expired"
            }
        )

        self.assertIsNone(self.router._candidate)

        self.assertIsNone(
            self.router._session._tools._pending
        )

        request = self.request(proposal)

        replay = self.router.control(request)

        self.assertEqual(
            replay["reason"],
            "no_reviewable_proposal"
        )

        self.compute.assert_not_called()

    def test_stale_route_requires_new_request(self):

        self.prepare_router()

        self.expire()

        before = self.generate.call_count

        expired = self.router.route(
            "What is 17 + 28?"
        )

        self.assertEqual(
            expired["reason"],
            "proposal_expired"
        )

        self.assertEqual(
            self.generate.call_count, before
        )

        self.assertIsNone(self.router._candidate)

        self.generate.side_effect = self.direct_outputs()

        fresh = self.router.route(
            "What is 17 + 28?"
        )

        self.assertEqual(fresh["status"], "success")

        self.assertEqual(
            self.generate.call_count,
            before + 2
        )

        self.compute.assert_not_called()

    def test_advance_detects_expiry(self):

        runner, pending = self.prepare(
            self.calculation(),
            self.direct()
        )

        self.expire()

        state = runner.advance()

        self.assertEqual(
            state["status"], "interrupted"
        )

        self.assertEqual(
            state["reason"], "proposal_expired"
        )

        self.assertEqual(state["completed_steps"], 0)
        self.assertIsNone(state["pending_review"])

        self.assertFalse(
            state["manual_review_required"]
        )

        self.assertEqual(
            state["events"][0]["review_refresh"]["status"],
            "expired"
        )

        runner.advance()

        self.assertEqual(self.generate.call_count, 2)
        self.compute.assert_not_called()

    def test_expired_approval_never_executes(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.expire()

        state = self.control(runner, pending)

        self.assertEqual(state["status"], "interrupted")

        self.assertEqual(
            state["reason"], "proposal_expired"
        )

        self.assertIsNone(
            state["events"][0]["control_report"]
        )

        replay = self.control(runner, pending)

        self.assertEqual(
            replay["command_rejected"],
            "no_pending_review"
        )

        self.compute.assert_not_called()

    def test_expired_discard_is_not_false_success(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.expire()

        state = self.control(
            runner,
            pending,
            self.request(pending, action="discard")
        )

        self.assertEqual(state["status"], "interrupted")

        self.assertEqual(
            state["reason"], "proposal_expired"
        )

        self.assertNotEqual(
            state["events"][0]["status"],
            "discarded"
        )

        self.compute.assert_not_called()

    def test_busy_session_retains_review(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        with runner._router._session._lock:

            state = runner.advance()

            self.assertEqual(
                state["command_rejected"],
                "review_refresh_blocked"
            )

            self.assertEqual(
                state["status"],
                "awaiting_approval"
            )

            self.assertEqual(
                state["pending_review"], pending
            )

        self.compute.assert_not_called()

    def test_busy_tool_controller_retains_review(self):

        self.prepare_router()

        candidate = self.router._candidate

        tools = self.router._session._tools

        with tools._lock:

            report = self.router.refresh_review()

        self.assertEqual(report["status"], "blocked")

        self.assertEqual(
            report["reason"],
            "tool_controller_busy"
        )

        self.assertEqual(
            self.router._candidate, candidate
        )

        self.compute.assert_not_called()

    def test_mismatch_quarantines_router(self):

        self.prepare_router()

        proposal_id, digest = self.router._candidate

        # Simulate an inconsistent cached identity.

        self.router._candidate = (
            "invalid_identity", digest
        )

        report = self.router.refresh_review()

        self.assertEqual(
            report["reason"],
            "pending_proposal_mismatch"
        )

        self.assertTrue(self.router._quarantined)

        blocked = self.router.route(
            "What is 17 + 28?"
        )

        self.assertEqual(
            blocked["reason"],
            "session_quarantined"
        )

        self.compute.assert_not_called()

    def test_missing_authoritative_proposal(self):

        proposal = self.prepare_router()

        # Simulate an already removed lower-layer proposal.

        self.assertTrue(
            self.router._session._tools.discard(
                proposal["proposal_id"]
            )
        )

        report = self.router.refresh_review()

        self.assertEqual(
            report["status"],
            "unavailable"
        )

        self.assertEqual(
            report["reason"],
            "proposal_not_available"
        )

        self.assertIsNone(self.router._candidate)

        self.compute.assert_not_called()

    def test_unknown_review_state_quarantines(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        with patch.object(
            runner._router._session,
            "review_status",
            side_effect=RuntimeError("Simulated failure")
        ):

            state = runner.advance()

        self.assertEqual(
            state["status"], "interrupted"
        )

        self.assertEqual(
            state["reason"],
            "review_state_unverified"
        )

        self.assertTrue(
            state["manual_review_required"]
        )

        self.assertTrue(
            runner._router._quarantined
        )

        self.compute.assert_not_called()

    def test_active_proposal_remains_authorizable(self):

        runner, pending = self.prepare(
            self.calculation()
        )

        self.clock.return_value = (
            100.0 + APPROVAL_TTL_SECONDS - 0.001
        )

        state = runner.advance()

        self.assertEqual(
            state["status"],
            "awaiting_approval"
        )

        self.assertEqual(
            state["pending_review"],
            pending
        )

        self.compute.assert_not_called()

        completed = self.control(runner, pending)

        self.assertEqual(
            completed["status"], "completed"
        )

        self.assertEqual(
            completed["completed_steps"], 1
        )

        self.compute.assert_called_once()


if __name__ == "__main__":
    unittest.main()
