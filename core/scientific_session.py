import threading

from core.engine import ScientificEngine

from core.llm_client import LocalLLMClient

from core.llm_contract import compile_request

from core.session_contract import (
    SessionRequest,
    compile_session_request
)

from core.tool_execution import (
    ControlledScientificTools
)

from knowledge.retrieval import KnowledgeRetriever

from knowledge.rag import compile_rag_request

from knowledge.rag_generation import (
    ScientificRAGEngine
)


SCHEMA_VERSION = 1

SESSION_METHOD = "unified_scientific_session_v1"

ACTION_STATUSES = {
    "generate": frozenset({
        "success", "blocked", "error"
    }),
    "rag": frozenset({
        "answered", "insufficient_evidence",
        "blocked", "error"
    }),
    "propose": frozenset({
        "proposed", "unsupported",
        "blocked", "error"
    }),
    "execute": frozenset({
        "success", "blocked", "error"
    }),
    "discard": frozenset({
        "discarded", "blocked"
    })
}


class ScientificSession:

    def __init__(
        self,
        engine,
        retriever,
        client=None
    ):

        if type(engine) is not ScientificEngine:

            raise TypeError(
                "ScientificEngine required"
            )

        if type(retriever) is not KnowledgeRetriever:

            raise TypeError(
                "KnowledgeRetriever required"
            )

        if client is None:

            client = LocalLLMClient()

        if type(client) is not LocalLLMClient:

            raise TypeError(
                "LocalLLMClient required"
            )

        self._client = client

        self._rag = ScientificRAGEngine(
            retriever,
            client
        )

        self._tools = ControlledScientificTools(
            engine,
            client
        )

        self._lock = threading.Lock()

    def review_status(self, proposal_id, proposal_sha256):

        if not self._lock.acquire(blocking=False):

            return {
                "status": "blocked",
                "reason": "session_busy"
            }

        try:

            return self._tools.review_status(
                proposal_id,
                proposal_sha256
            )

        finally:

            self._lock.release()

    def _delegate(self, action, payload):

        if action == "generate":

            return self._client.generate(
                compile_request(payload)
            )

        if action == "rag":

            return self._rag.answer(
                compile_rag_request(payload)
            )

        if action == "propose":

            return self._tools.propose(
                payload["question"]
            )

        if action == "execute":

            return self._tools.execute(
                payload["proposal_id"],
                payload["approved_sha256"],
                approved=payload["approved"]
            )

        if action == "discard":

            discarded = self._tools.discard(
                payload["proposal_id"]
            )

            if type(discarded) is not bool:

                raise RuntimeError(
                    "Invalid discard response"
                )

            return {
                "status": (
                    "discarded"
                    if discarded
                    else "blocked"
                ),
                "reason": (
                    None
                    if discarded
                    else "proposal_not_available"
                ),
                "proposal_id":
                    payload["proposal_id"],
                "discarded": discarded
            }

        raise ValueError(
            "Unsupported session action"
        )

    def dispatch(self, request):

        if type(request) is not SessionRequest:

            raise TypeError(
                "Compiled SessionRequest required"
            )

        request = compile_session_request(
            request.to_dict()
        )

        report = {
            "schema_version": SCHEMA_VERSION,
            "session_method": SESSION_METHOD,
            "action": request.action,
            "request_sha256":
                request.fingerprint(),
            "status": "blocked",
            "reason": None,
            "delegation_attempted": False,
            "result": None
        }

        if not self._lock.acquire(
            blocking=False
        ):

            report["reason"] = "session_busy"

            return report

        try:

            report["delegation_attempted"] = True

            result = self._delegate(
                request.action,
                request.payload
            )

            if type(result) is not dict:

                raise RuntimeError(
                    "Invalid delegated report"
                )

            status = result.get("status")

            if (
                type(status) is not str
                or status not in ACTION_STATUSES[
                    request.action
                ]
            ):

                raise RuntimeError(
                    "Invalid delegated status"
                )

            report["status"] = status

            report["reason"] = result.get(
                "reason"
            )

            report["result"] = result

            return report

        finally:

            self._lock.release()
