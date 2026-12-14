import threading
import uuid

from copy import deepcopy

from core.orchestration_contract import (
    ScientificPlan,
    compile_scientific_plan
)

from core.intent_contract import compile_intent_decision

from core.intent_engine import ScientificIntentEngine

from core.session_contract import (
    SessionRequest,
    compile_session_request,
    validate_proposal_id
)

from core.tool_contract import compile_tool_proposal


SCHEMA_VERSION = 1

ORCHESTRATION_METHOD = "controlled_sequential_orchestration_v1"

TERMINAL_STATES = frozenset({
    "completed",
    "interrupted"
})


class ScientificOrchestrator:

    def __init__(self, plan, engine, retriever, client=None):

        if type(plan) is not ScientificPlan:

            raise TypeError("ScientificPlan required")

        self._plan = compile_scientific_plan(
            plan.to_dict()
        )

        self._plan_sha256 = self._plan.fingerprint()

        self._run_id = uuid.uuid4().hex

        # Own a dedicated intent session.
        # Do not reuse a shared pending proposal.

        self._router = ScientificIntentEngine(
            engine, retriever, client
        )

        self._lock = threading.Lock()

        self._state = "ready"
        self._reason = None
        self._index = 0
        self._events = []
        self._pending = None
        self._manual_review = False

    def _snapshot(self, rejected=None):

        return deepcopy({
            "schema_version": SCHEMA_VERSION,
            "orchestration_method": ORCHESTRATION_METHOD,
            "run_id": self._run_id,
            "plan_sha256": self._plan_sha256,
            "plan": self._plan.to_dict(),
            "status": self._state,
            "reason": self._reason,
            "command_rejected": rejected,
            "completed_steps": self._index,
            "total_steps": self._plan.step_count,
            "pending_review": self._pending,
            "events": self._events,
            "manual_review_required": self._manual_review,
            "automatic_execution_authorized": False
        })

    def _busy(self):

        return {
            "status": "blocked",
            "reason": "orchestrator_busy",
            "automatic_execution_authorized": False
        }

    def snapshot(self):

        if not self._lock.acquire(blocking=False):
            return self._busy()

        try:

            return self._snapshot()

        finally:

            self._lock.release()

    def _interrupt(self, reason, manual_review=False):

        self._state = "interrupted"
        self._reason = reason
        self._manual_review = manual_review
        self._pending = None

    def _complete_step(self):

        self._events[-1]["status"] = "completed"

        self._index += 1

        if self._index == self._plan.step_count:

            self._state = "completed"

        else:

            self._state = "ready"

    def _verified_decision(self, report, step):

        classification = report["classification"]

        decision = compile_intent_decision(
            step["question"],
            classification["decision"]["route"]
        )

        if (
            classification["decision"] != decision.to_dict()
            or classification["decision_sha256"]
            != decision.fingerprint()
        ):

            raise RuntimeError("Intent decision mismatch")

        return decision

    def _verified_proposal(self, report, step):

        if (
            report["status"] != "proposed"
            or report["proposal_available"] is not True
            or report["task_consistency_verified"] is not True
            or report["scientific_execution_authorized"] is not False
        ):

            raise RuntimeError("Invalid reviewable proposal")

        delegated = report["session_report"]

        result = delegated["result"]

        proposal_id = result["proposal_id"]

        validate_proposal_id(proposal_id)

        proposal = compile_tool_proposal(
            result["plan"]["proposal"]
        )

        digest = proposal.fingerprint()

        if (
            digest != result["proposal_sha256"]
            or digest != result["plan"]["proposal_sha256"]
            or delegated["status"] != "proposed"
        ):

            raise RuntimeError("Proposal fingerprint mismatch")

        return {
            "run_id": self._run_id,
            "plan_sha256": self._plan_sha256,
            "step_id": step["step_id"],
            "proposal_id": proposal_id,
            "proposal_sha256": digest,
            "task": proposal.task,
            "proposal": proposal.to_dict(),
            "approval_required": True
        }

    def _discard_mismatch(self, pending, event):

        request = compile_session_request({
            "schema_version": 1,
            "action": "discard",
            "payload": {
                "proposal_id": pending["proposal_id"]
            }
        })

        cleanup = self._router.control(request)

        event["cleanup_report"] = deepcopy(cleanup)

        result = cleanup.get("result")

        return (
            cleanup.get("status") == "discarded"
            and type(result) is dict
            and result.get("discarded") is True
        )

    def advance(self):

        if not self._lock.acquire(blocking=False):
            return self._busy()

        try:

            if self._state != "ready":

                return self._snapshot(
                    rejected="advance_not_available"
                )

            self._state = "running"

            while self._index < self._plan.step_count:

                step = self._plan.steps[self._index]

                event = {
                    "step_id": step["step_id"],
                    "expected_action": step["expected_action"],
                    "expected_task": step["expected_task"],
                    "status": "running",
                    "route_report": None,
                    "control_report": None,
                    "cleanup_report": None
                }

                self._events.append(event)

                try:

                    report = self._router.route(
                        step["question"]
                    )

                    event["route_report"] = deepcopy(report)

                    if report["status"] not in (
                        "success", "answered", "proposed"
                    ):

                        event["status"] = "interrupted"

                        self._interrupt(
                            "step_" + report["status"],
                            manual_review=(
                                report["status"] == "error"
                            )
                        )

                        break

                    pending = None

                    if report["proposal_available"] is True:

                        pending = self._verified_proposal(
                            report, step
                        )

                    decision = self._verified_decision(
                        report, step
                    )

                    expected_action = step["expected_action"]

                    mismatch = (
                        decision.action != expected_action
                        or (
                            expected_action == "propose"
                            and (
                                decision.detail
                                != step["expected_task"]
                                or pending is None
                                or pending["task"]
                                != step["expected_task"]
                            )
                        )
                    )

                    if mismatch:

                        event["status"] = "interrupted"

                        cleaned = True

                        if pending is not None:

                            cleaned = self._discard_mismatch(
                                pending, event
                            )

                        self._interrupt(
                            "planned_intent_mismatch"
                            if cleaned
                            else "proposal_cleanup_failed",
                            manual_review=not cleaned
                        )

                        break

                    if expected_action == "propose":

                        self._pending = pending

                        event["status"] = "awaiting_approval"

                        self._state = "awaiting_approval"

                        break

                    if pending is not None:

                        raise RuntimeError(
                            "Unexpected pending proposal"
                        )

                    expected_status = {
                        "generate": "success",
                        "rag": "answered"
                    }[expected_action]

                    if (
                        report["status"] != expected_status
                        or report["session_report"]["action"]
                        != expected_action
                        or report["session_report"]["status"]
                        != expected_status
                    ):

                        raise RuntimeError(
                            "Unexpected delegation result"
                        )

                    self._complete_step()

                    if self._state == "completed":
                        break

                    self._state = "running"

                except Exception as exc:

                    event["status"] = "interrupted"
                    event["error_type"] = type(exc).__name__

                    self._interrupt(
                        "step_processing_failed",
                        manual_review=True
                    )

                    break

            return self._snapshot()

        finally:

            self._lock.release()

    def control(
        self,
        request,
        *,
        run_id,
        plan_sha256,
        step_id
    ):

        if type(request) is not SessionRequest:

            raise TypeError("SessionRequest required")

        request = compile_session_request(
            request.to_dict()
        )

        if request.action not in ("execute", "discard"):

            raise ValueError("Explicit control required")

        if not self._lock.acquire(blocking=False):
            return self._busy()

        try:

            if self._state != "awaiting_approval":

                return self._snapshot(
                    rejected="no_pending_review"
                )

            pending = self._pending

            if (
                run_id != self._run_id
                or plan_sha256 != self._plan_sha256
                or step_id != pending["step_id"]
            ):

                return self._snapshot(
                    rejected="review_context_mismatch"
                )

            payload = request.payload

            if payload["proposal_id"] != pending["proposal_id"]:

                return self._snapshot(
                    rejected="proposal_identity_mismatch"
                )

            if (
                request.action == "execute"
                and payload["approved_sha256"]
                != pending["proposal_sha256"]
            ):

                return self._snapshot(
                    rejected="proposal_digest_mismatch"
                )

            event = self._events[-1]

            self._state = "running"

            try:

                receipt = self._router.control(request)

                event["control_report"] = deepcopy(receipt)

                result = receipt.get("result")

                if (
                    receipt["request_sha256"]
                    != request.fingerprint()
                    or receipt["action"] != request.action
                ):

                    raise RuntimeError(
                        "Control receipt mismatch"
                    )

                if request.action == "discard":

                    discarded = (
                        receipt["status"] == "discarded"
                        and type(result) is dict
                        and result.get("discarded") is True
                    )

                    event["status"] = (
                        "discarded" if discarded
                        else "interrupted"
                    )

                    self._interrupt(
                        "proposal_discarded"
                        if discarded
                        else "discard_failed",
                        manual_review=not discarded
                    )

                    return self._snapshot()

                success = (
                    receipt["status"] == "success"
                    and type(result) is dict
                    and result.get("proposal_id")
                    == pending["proposal_id"]
                    and result.get("proposal_sha256")
                    == pending["proposal_sha256"]
                    and result.get("authorization_accepted") is True
                    and result.get("authorization_consumed") is True
                    and result.get("scientific_execution_authorized") is True
                    and result.get("execution_invoked") is True
                    and result.get("scientific_validation_passed") is True
                    and result.get("persistence_receipt_verified") is True
                )

                if success:

                    record = result.get("scientific_record")

                    success = (
                        type(record) is dict
                        and record.get("task") == pending["task"]
                        and record.get("status") == "success"
                    )

                if not success:

                    event["status"] = "interrupted"

                    self._interrupt(
                        "authorized_execution_failed",
                        manual_review=True
                    )

                    return self._snapshot()

                self._pending = None

                self._complete_step()

                # A new advance call is required.
                # Never reuse the previous approval.

                return self._snapshot()

            except Exception as exc:

                event["status"] = "interrupted"
                event["error_type"] = type(exc).__name__

                self._interrupt(
                    "control_outcome_unknown",
                    manual_review=True
                )

                return self._snapshot()

        finally:

            self._lock.release()
