import re
import threading

from core.intent_contract import (
    IntentDecision,
    compile_intent_request,
    compile_intent_decision,
    validate_question
)

from core.llm_client import LocalLLMClient

from core.scientific_session import (
    ScientificSession,
    SESSION_METHOD
)

from core.session_contract import (
    SessionRequest,
    compile_session_request,
    validate_proposal_id
)

from core.tool_contract import (
    compile_tool_proposal
)

from core.tool_execution import (
    checked_client_output
)


from knowledge.query import compile_query, tokenize

from knowledge.retrieval import KnowledgeRetriever

from knowledge.rag import (
    compile_rag_request,
    prepare_rag,
    verify_retrieval
)


SCHEMA_VERSION = 1

CLASSIFICATION_METHOD = (
    "controlled_scientific_intent_classification_v1"
)

DECISION_METHOD = (
    "controlled_scientific_intent_routing_v1"
)


SHOT_COUNT_PATTERN = re.compile(
    r"(?<![\w.,+-])[0-9]+\s+"
    r"(?:shots?|measurements?|mesures?)\b"
    r"|\b(?:shots?|measurements?|mesures?)"
    r"(?:\s+count)?\s*[:=]?\s*"
    r"[0-9]+(?!\w|[.,][0-9])",
    re.IGNORECASE
)


def has_explicit_shot_count(question):

    validate_question(question)

    return SHOT_COUNT_PATTERN.search(
        question
    ) is not None


def apply_parameter_policy(decision):

    if (
        decision.action == "propose"
        and decision.detail in ("bell_state", "ghz")
        and not has_explicit_shot_count(
            decision.question
        )
    ):

        effective = compile_intent_decision(
            decision.question,
            {
                "action": "clarify",
                "message": (
                    "Specify the shot count "
                    "(number of measurements)."
                )
            }
        )

        return effective, {
            "method": "explicit_quantum_shots_v1",
            "reason": "shot_count_not_identified",
            "model_action": decision.action,
            "model_task": decision.detail,
            "effective_action": effective.action,
            "scientific_execution_authorized": False
        }

    return decision, None


def classify_intent(client, question):

    if type(client) is not LocalLLMClient:
        raise TypeError("LocalLLMClient required")

    request = compile_intent_request(question)

    report = {
        "schema_version": SCHEMA_VERSION,
        "classification_method": CLASSIFICATION_METHOD,
        "status": "blocked",
        "reason": None,
        "question": question,
        "client_report": None,
        "decision": None,
        "decision_sha256": None,
        "model_decision": None,
        "model_decision_sha256": None,
        "decision_policy": None,
        "user_intent_verified": False,
        "scientific_execution_authorized": False
    }

    try:

        raw = client.generate(request)

    except Exception as exc:

        report["status"] = "error"
        report["reason"] = "classification_exception"
        report["error_type"] = type(exc).__name__

        return report

    report["client_report"] = raw

    if type(raw) is dict:

        if raw.get("status") == "blocked":

            report["reason"] = "inference_blocked"

            return report

        if raw.get("status") == "error":

            report["status"] = "error"
            report["reason"] = "inference_failed"

            return report

    try:

        output = checked_client_output(raw)

        decision = compile_intent_decision(
            question, output
        )

    except (
        ValueError,
        TypeError,
        KeyError,
        RuntimeError
    ) as exc:

        report["status"] = "error"
        report["reason"] = "invalid_intent_selection"
        report["error_type"] = type(exc).__name__

        return report

    report["model_decision"] = decision.to_dict()

    report["model_decision_sha256"] = (
        decision.fingerprint()
    )

    decision, policy = apply_parameter_policy(
        decision
    )

    report["decision_policy"] = policy

    report["status"] = "classified"

    report["decision"] = decision.to_dict()

    report["decision_sha256"] = (
        decision.fingerprint()
    )

    return report


def resolve_intent_request(decision, retriever):

    if type(decision) is not IntentDecision:
        raise TypeError("IntentDecision required")

    if type(retriever) is not KnowledgeRetriever:
        raise TypeError("KnowledgeRetriever required")

    original = decision.to_session_request()

    if decision.action != "rag":
        return original, None

    trace = {
        "method": "bounded_documentary_resolution_v1",
        "original_request": original.to_dict(),
        "attempts": [],
        "discovery": None,
        "fallback_used": False,
        "selected_search_text":
            original.payload["search_text"]
    }

    def inspect(request):

        context = prepare_rag(
            compile_rag_request(request.payload),
            retriever
        )

        trace["attempts"].append({
            "search_text":
                request.payload["search_text"],
            "match_mode":
                request.payload["match_mode"],
            "status": context["status"],
            "reason": context["reason"],
            "document_ids": [
                reference["document"]["document_id"]
                for reference in context["references"]
            ]
        })

        return context

    initial = inspect(original)

    if (
        initial["status"] != "blocked"
        or initial["reason"] != "no_matching_documents"
    ):

        return original, trace

    # Keep token order. Do not add new search terms.

    terms = tuple(dict.fromkeys(
        tokenize(original.payload["search_text"])
    ))

    def attempt_subset(selected_terms):

        payload = original.payload

        payload["search_text"] = " ".join(
            selected_terms
        )

        candidate = compile_session_request({
            "schema_version": 1,
            "action": "rag",
            "payload": payload
        })

        assert candidate.payload["question"] == (
            original.payload["question"]
        )

        assert candidate.payload["match_mode"] == "all"

        context = inspect(candidate)

        if context["status"] == "ready":

            trace["fallback_used"] = True

            trace["selected_search_text"] = (
                candidate.payload["search_text"]
            )

        return candidate, context

    # Preserve the previously qualified prefix fallback.

    if len(terms) > 3:

        candidate, context = attempt_subset(
            terms[:3]
        )

        if context["status"] == "ready":

            return candidate, trace

        if context["reason"] != "no_matching_documents":

            return original, trace

    if len(terms) < 3:

        return original, trace

    # Lexical discovery only. No LLM inference.
    # The final RAG query remains in ALL mode.

    discovery_query = compile_query({
        "text": original.payload["search_text"],
        "match_mode": "any",
        "source_type": original.payload["source_type"],
        "limit": 2
    })

    discovery = retriever.search(
        discovery_query
    )

    verify_retrieval(
        discovery,
        discovery_query
    )

    matches = discovery["results"]

    trace["discovery"] = {
        "method": "strict_majority_lexical_overlap_v1",
        "match_mode": "any",
        "status": "no_candidate",
        "candidates": [
            {
                "document_id":
                    item["document"]["document_id"],
                "matched_terms": item["matched_terms"],
                "score": item["score"]
            }
            for item in matches
        ]
    }

    if not matches:

        return original, trace

    best = matches[0]

    matched = set(best["matched_terms"])

    if (
        len(matched) < 2
        or 2 * len(matched) <= len(terms)
        or len(matched) >= len(terms)
    ):

        trace["discovery"]["status"] = (
            "insufficient_overlap"
        )

        return original, trace

    # Reject tied leaders rather than selecting one
    # by document identifier alone.

    if len(matches) > 1:

        second = matches[1]

        if (
            best["matched_term_count"],
            best["score"]
        ) == (
            second["matched_term_count"],
            second["score"]
        ):

            trace["discovery"]["status"] = (
                "ambiguous"
            )

            return original, trace

    subset = tuple(
        term for term in terms
        if term in matched
    )

    trace["discovery"]["selected_terms"] = list(
        subset
    )

    search_text = " ".join(subset)

    if any(
        item["search_text"] == search_text
        for item in trace["attempts"]
    ):

        trace["discovery"]["status"] = (
            "already_attempted"
        )

        return original, trace

    candidate, context = attempt_subset(
        subset
    )

    if context["status"] != "ready":

        trace["discovery"]["status"] = (
            "candidate_blocked"
        )

        return original, trace

    trace["discovery"]["status"] = "selected"

    return candidate, trace


class ScientificIntentEngine:

    def __init__(
        self,
        engine,
        retriever,
        client=None
    ):

        if client is None:
            client = LocalLLMClient()

        self._session = ScientificSession(
            engine, retriever, client
        )

        self._client = client
        self._retriever = retriever

        self._lock = threading.Lock()

        self._candidate = None

        self._quarantined = False

    def _refresh_review_locked(self):

        if self._quarantined:

            return {
                "status": "error",
                "reason": "session_quarantined"
            }

        if self._candidate is None:

            return {
                "status": "unavailable",
                "reason": "no_reviewable_proposal"
            }

        try:

            proposal_id, digest = self._candidate

            report = self._session.review_status(
                proposal_id, digest
            )

            if (
                type(report) is not dict
                or set(report) != {"status", "reason"}
                or report["status"] not in (
                    "active",
                    "expired",
                    "unavailable",
                    "blocked",
                    "mismatch"
                )
            ):

                raise RuntimeError(
                    "Invalid proposal review status"
                )

        except Exception:

            self._quarantined = True

            return {
                "status": "error",
                "reason": "review_state_unverified"
            }

        if report["status"] == "mismatch":

            self._quarantined = True

            return {
                "status": "error",
                "reason": "pending_proposal_mismatch"
            }

        if report["status"] in (
            "expired", "unavailable"
        ):

            self._candidate = None

        return report

    def refresh_review(self):

        if not self._lock.acquire(blocking=False):

            return {
                "status": "blocked",
                "reason": "intent_engine_busy"
            }

        try:

            return self._refresh_review_locked()

        finally:

            self._lock.release()

    def _discard_request(self, proposal_id):

        return compile_session_request({
            "schema_version": 1,
            "action": "discard",
            "payload": {
                "proposal_id": proposal_id
            }
        })

    def route(self, question):

        validate_question(question)

        report = {
            "schema_version": SCHEMA_VERSION,
            "decision_method": DECISION_METHOD,
            "question": question,
            "status": "blocked",
            "reason": None,
            "classification": None,
            "session_request": None,
            "retrieval_resolution": None,
            "session_report": None,
            "cleanup_report": None,
            "task_consistency_verified": None,
            "proposal_available": False,
            "user_intent_verified": False,
            "scientific_execution_authorized": False
        }

        if not self._lock.acquire(blocking=False):

            report["reason"] = "intent_engine_busy"

            return report

        try:

            if self._quarantined:

                report["reason"] = (
                    "session_quarantined"
                )

                return report

            if self._candidate is not None:

                review = self._refresh_review_locked()

                report["review_refresh"] = review

                report["reason"] = (
                    "pending_review_required"
                    if review["status"] == "active"
                    else review["reason"]
                )

                if review["status"] == "error":

                    report["status"] = "error"

                # Even after expiry, the current request
                # is not automatically retried.

                return report

            classification = classify_intent(
                self._client, question
            )

            report["classification"] = (
                classification
            )

            if classification["status"] != (
                "classified"
            ):

                report["status"] = (
                    classification["status"]
                )

                report["reason"] = (
                    classification["reason"]
                )

                return report

            decision = compile_intent_decision(
                question,
                classification["decision"]["route"]
            )

            if decision.fingerprint() != (
                classification["decision_sha256"]
            ):

                raise RuntimeError(
                    "Intent fingerprint mismatch"
                )

            request, resolution = resolve_intent_request(
                decision, self._retriever
            )

            report["retrieval_resolution"] = resolution

            if request is None:

                report["status"] = "clarification_required"

                return report

            report["session_request"] = (
                request.to_dict()
            )

            try:

                delegated = self._session.dispatch(
                    request
                )

            except Exception:

                # Unknown delegation outcome.
                # Never retry automatically.

                self._quarantined = True

                raise

            report["session_report"] = delegated

            report["status"] = delegated["status"]

            report["reason"] = delegated["reason"]

            if (
                decision.action != "propose"
                or delegated["status"] != "proposed"
            ):

                return report

            # A pending proposal now exists.
            # Validate it before making it reviewable.

            self._quarantined = True

            result = delegated["result"]

            proposal_id = result["proposal_id"]

            validate_proposal_id(proposal_id)

            proposal = compile_tool_proposal(
                result["plan"]["proposal"]
            )

            digest = proposal.fingerprint()

            if (
                digest != result["proposal_sha256"]
                or digest != result["plan"][
                    "proposal_sha256"
                ]
            ):

                raise RuntimeError(
                    "Proposal fingerprint mismatch"
                )

            if proposal.task != decision.detail:

                report["status"] = "blocked"

                report["reason"] = (
                    "intent_task_mismatch"
                )

                report[
                    "task_consistency_verified"
                ] = False

                cleanup = self._session.dispatch(
                    self._discard_request(
                        proposal_id
                    )
                )

                report["cleanup_report"] = cleanup

                if (
                    cleanup["status"] == "discarded"
                    and cleanup["result"][
                        "discarded"
                    ] is True
                ):

                    self._quarantined = False

                else:

                    report["status"] = "error"

                    report["reason"] = (
                        "proposal_cleanup_failed"
                    )

                return report

            report[
                "task_consistency_verified"
            ] = True

            self._candidate = (
                proposal_id, digest
            )

            report["proposal_available"] = True

            self._quarantined = False

            return report

        finally:

            self._lock.release()

    def control(self, request):

        # This interface is reserved for trusted
        # caller code, never model-generated actions.

        if type(request) is not SessionRequest:

            raise TypeError(
                "Compiled SessionRequest required"
            )

        request = compile_session_request(
            request.to_dict()
        )

        if request.action not in (
            "execute", "discard"
        ):

            raise ValueError(
                "Explicit control action required"
            )

        report = {
            "schema_version": 1,
            "session_method": SESSION_METHOD,
            "action": request.action,
            "request_sha256":
                request.fingerprint(),
            "status": "blocked",
            "reason": None,
            "delegation_attempted": False,
            "result": None
        }

        if not self._lock.acquire(blocking=False):

            report["reason"] = "intent_engine_busy"

            return report

        try:

            if self._quarantined:

                report["reason"] = (
                    "session_quarantined"
                )

                return report

            if self._candidate is None:

                report["reason"] = (
                    "no_reviewable_proposal"
                )

                return report

            proposal_id, digest = (
                self._candidate
            )

            payload = request.payload

            if payload["proposal_id"] != proposal_id:

                report["reason"] = (
                    "proposal_identity_mismatch"
                )

                return report

            if (
                request.action == "execute"
                and payload["approved_sha256"]
                != digest
            ):

                report["reason"] = (
                    "proposal_digest_mismatch"
                )

                return report

            try:

                delegated = self._session.dispatch(
                    request
                )

            except Exception:

                self._quarantined = True

                raise

            result = delegated["result"]

            if request.action == "execute":

                if (
                    type(result) is dict
                    and (
                        result.get(
                            "authorization_consumed"
                        ) is True
                        or result.get("reason") == (
                            "no_pending_proposal"
                        )
                    )
                ):

                    self._candidate = None

            elif (
                delegated["status"] == "discarded"
                or delegated["reason"] == (
                    "proposal_not_available"
                )
            ):

                self._candidate = None

            return delegated

        finally:

            self._lock.release()
