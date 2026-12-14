from core.engine import ScientificEngine

from knowledge.context import (
    ScientificContextRequest,
    compile_context,
    REFERENCE_ROLE
)

from knowledge.retrieval import KnowledgeRetriever


SCHEMA_VERSION = 1

INTEGRATION_METHOD = "contextual_scientific_execution_v1"

ALLOWED_EXECUTION_OPTIONS = frozenset({
    "device",
    "qubits",
    "shots",
    "precision",
    "cpu_threads",
    "task_inputs"
})


class ContextualScientificEngine:

    def __init__(self, engine, retriever):

        if not isinstance(engine, ScientificEngine):

            raise TypeError(
                "ScientificEngine required"
            )

        if not isinstance(retriever, KnowledgeRetriever):

            raise TypeError(
                "KnowledgeRetriever required"
            )

        self.engine = engine
        self.retriever = retriever

    def execute(self, request, **options):

        if type(request) is not ScientificContextRequest:

            raise TypeError(
                "Compiled ScientificContextRequest required"
            )

        request = compile_context(
            request.to_dict()
        )

        if not set(options).issubset(
            ALLOWED_EXECUTION_OPTIONS
        ):

            raise ValueError(
                "Unsupported contextual execution option"
            )

        resolved = self.engine.module_registry.resolve(
            request.task
        )

        if (
            resolved is None
            or resolved[0].name != request.binding.module
        ):

            raise ValueError(
                "Scientific engine registry mismatch"
            )

        # Documentary retrieval must succeed before
        # invoking the scientific calculation.

        retrieval = self.retriever.search(
            request.query
        )

        if retrieval["status"] != "success":

            raise RuntimeError(
                "Scientific context retrieval failed"
            )

        report = {
            "schema_version": SCHEMA_VERSION,
            "integration_method": INTEGRATION_METHOD,
            "status": "context_unavailable",
            "task": request.task,
            "module": request.binding.module,
            "instrument": request.binding.instrument,
            "context_plan": request.plan(),
            "reference_role": REFERENCE_ROLE,
            "references_used_for_validation": False,
            "source_authentication_performed": False,
            "retrieval": retrieval,
            "reference_count": len(retrieval["results"]),
            "execution_invoked": False,
            "scientific_validation_passed": False,
            "scientific_record_persisted": False,
            "scientific_record": None
        }

        if not retrieval["results"]:

            report["reason"] = (
                "No matching scientific background reference"
            )

            return report

        # References are background information only.
        # They never modify scientific execution parameters.

        report["execution_invoked"] = True

        record = self.engine.execute(
            request.task,
            **options
        )

        if (
            type(record) is not dict
            or record.get("task") != request.task
        ):

            raise RuntimeError(
                "Invalid scientific execution record"
            )

        report["scientific_record"] = record

        validation = record.get("validation")

        validated = (
            type(validation) is dict
            and validation.get("passed") is True
        )

        persisted = (
            type(record.get("memory_id")) is int
            and record["memory_id"] > 0
            and "memory_error" not in record
        )

        report["scientific_validation_passed"] = validated

        report["scientific_record_persisted"] = persisted

        if (
            record.get("status") != "success"
            or not validated
            or type(record.get("result")) is not dict
        ):

            report["status"] = "calculation_failed"

            report["reason"] = (
                "Scientific calculation or validation failed"
            )

        elif not persisted:

            report["status"] = "persistence_failed"

            report["reason"] = (
                "Scientific record persistence failed"
            )

        else:

            report["status"] = "success"

        return report
