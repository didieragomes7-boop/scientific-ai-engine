from core.llm_contract import (
    compile_request,
    validate_text
)

from core.llm_client import LocalLLMClient

from infrastructure.inference_policy import (
    REFERENCE_MODEL
)

from knowledge.rag import (
    RAGRequest,
    prepare_rag
)

from knowledge.retrieval import KnowledgeRetriever


SCHEMA_VERSION = 1

GENERATION_METHOD = (
    "controlled_scientific_rag_generation_v1"
)

MAX_ANSWER_BYTES = 2048


def validate_rag_output(output, references):

    if (
        type(output) is not dict
        or set(output) != {
            "status",
            "answer",
            "citations"
        }
    ):

        raise ValueError(
            "Invalid RAG response structure"
        )

    status = output["status"]

    if (
        type(status) is not str
        or status not in (
            "answered",
            "insufficient_evidence"
        )
    ):

        raise ValueError(
            "Invalid RAG answer status"
        )

    validate_text(
        output["answer"],
        "scientific answer",
        MAX_ANSWER_BYTES
    )

    citations = output["citations"]

    if (
        type(citations) is not list
        or len(citations) > len(references)
        or any(
            type(label) is not str
            for label in citations
        )
    ):

        raise ValueError(
            "Invalid citation structure"
        )

    if len(set(citations)) != len(citations):

        raise ValueError(
            "Duplicate citation labels"
        )

    available = {
        item["source_label"]: item
        for item in references
    }

    if not set(citations).issubset(available):

        raise ValueError(
            "Unknown citation label"
        )

    if status == "answered" and not citations:

        raise ValueError(
            "Documented answer requires citations"
        )

    if (
        status == "insufficient_evidence"
        and citations
    ):

        raise ValueError(
            "Insufficient-evidence response "
            "must not contain citations"
        )

    resolved = []

    for label in citations:

        reference = available[label]
        document = reference["document"]

        resolved.append({
            "source_label": label,
            "document_id":
                document["document_id"],
            "title": document["title"],
            "publisher": document["publisher"],
            "source_url": document["source_url"],
            "content_kind":
                document["content_kind"],
            "document_sha256":
                reference["document_sha256"],
            "content_sha256":
                reference["content_sha256"]
        })

    return {
        "status": status,
        "answer": output["answer"],
        "citations": list(citations),
        "resolved_references": resolved,
        "citation_membership_verified": True,
        "semantic_grounding_verified": False,
        "scientific_correctness_validated": False
    }


def verify_client_success(client_report):

    if (
        type(client_report) is not dict
        or client_report.get("status") != "success"
        or client_report.get("model")
        != REFERENCE_MODEL
    ):

        raise ValueError(
            "Invalid successful client report"
        )

    for key in (
        "generation_attempted",
        "generation_completed",
        "model_idle_verified",
        "reference_digest_rechecked"
    ):

        if client_report.get(key) is not True:

            raise ValueError(
                f"Missing client control: {key}"
            )

    for key in (
        "scientific_execution_authorized",
        "scientific_execution_performed"
    ):

        if client_report.get(key) is not False:

            raise ValueError(
                f"Unexpected client permission: {key}"
            )

    for key in ("preflight", "handoff"):

        decision = client_report.get(key)

        if (
            type(decision) is not dict
            or decision.get("status") != "eligible"
        ):

            raise ValueError(
                f"Invalid resource control: {key}"
            )

    response = client_report.get("response")

    if (
        type(response) is not dict
        or response.get("status") != "structured"
        or response.get("model") != REFERENCE_MODEL
        or response.get("structure_validated")
        is not True
    ):

        raise ValueError(
            "Invalid structured LLM response"
        )

    for key in (
        "scientific_correctness_validated",
        "scientific_execution_authorized",
        "tool_execution_performed"
    ):

        if response.get(key) is not False:

            raise ValueError(
                f"Unexpected response permission: {key}"
            )

    return response


class ScientificRAGEngine:

    def __init__(self, retriever, client=None):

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

        self.retriever = retriever
        self.client = client

    def answer(self, request):

        if type(request) is not RAGRequest:

            raise TypeError(
                "Compiled RAGRequest required"
            )

        context = prepare_rag(
            request,
            self.retriever
        )

        report = {
            "schema_version": SCHEMA_VERSION,
            "generation_method": GENERATION_METHOD,
            "status": "blocked",
            "reason": None,
            "context": context,
            "client_invoked": False,
            "generation_attempted": False,
            "client_report": None,
            "response": None,
            "reference_count":
                context["reference_count"],
            "citation_membership_verified": False,
            "semantic_grounding_verified": False,
            "source_authentication_performed": False,
            "scientific_correctness_validated": False,
            "scientific_execution_authorized": False,
            "scientific_execution_performed": False,
            "error": None
        }

        if context["status"] != "ready":

            report["reason"] = context["reason"]

            return report

        llm_request = compile_request(
            context["llm_request"]
        )

        report["client_invoked"] = True

        # Generation state is unknown if the
        # client raises before returning a report.

        report["generation_attempted"] = None

        try:

            client_report = self.client.generate(
                llm_request
            )

        except Exception as exc:

            report["status"] = "error"
            report["reason"] = "client_exception"

            report["error"] = {
                "type": type(exc).__name__
            }

            return report

        if type(client_report) is not dict:

            report["status"] = "error"
            report["reason"] = "invalid_client_report"

            return report

        report["client_report"] = client_report

        attempted = client_report.get(
            "generation_attempted"
        )

        if type(attempted) is bool:

            report["generation_attempted"] = attempted

        status = client_report.get("status")

        if status == "blocked":

            report["status"] = "blocked"
            report["reason"] = "inference_blocked"

            return report

        if status == "error":

            report["status"] = "error"
            report["reason"] = "inference_failed"

            return report

        try:

            response = verify_client_success(
                client_report
            )

            validated = validate_rag_output(
                response.get("output"),
                context["references"]
            )

        except (ValueError, TypeError, KeyError) as exc:

            report["status"] = "error"
            report["reason"] = "invalid_model_response"

            report["error"] = {
                "type": type(exc).__name__
            }

            return report

        report["status"] = validated["status"]
        report["response"] = validated

        report["citation_membership_verified"] = True

        return report
