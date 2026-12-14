from dataclasses import dataclass, asdict
from types import MappingProxyType

from core.module_registry import validate_identifier
from modules.catalog import build_registry

from knowledge.query import compile_query


SCHEMA_VERSION = 1

ASSOCIATION_METHOD = "task_context_mapping_v1"

REFERENCE_ROLE = "background_only"

DEFAULT_CONTEXT_LIMIT = 3
MAX_CONTEXT_LIMIT = 5


@dataclass(frozen=True, slots=True)
class TaskContextBinding:

    module: str
    instrument: str
    query_text: str


TASK_CONTEXTS = MappingProxyType({
    "bell_state": TaskContextBinding(
        "quantum",
        "Qiskit Aer",
        "bell states"
    ),
    "ghz": TaskContextBinding(
        "quantum",
        "Qiskit Aer",
        "ghz state"
    ),
    "matrix_multiply": TaskContextBinding(
        "mathematics",
        "NumPy",
        "matrix multiplication"
    ),
    "linear_regression": TaskContextBinding(
        "data_analysis",
        "SciPy",
        "linear regression"
    ),
    "symbolic_differentiate": TaskContextBinding(
        "mathematics",
        "SymPy",
        "symbolic differentiation"
    ),
    "symbolic_integrate": TaskContextBinding(
        "mathematics",
        "SymPy",
        "symbolic integration"
    )
})


@dataclass(frozen=True, slots=True)
class ScientificContextRequest:

    task: str
    limit: int = DEFAULT_CONTEXT_LIMIT

    def __post_init__(self):

        validate_identifier(self.task)

        resolved = build_registry().resolve(
            self.task
        )

        if resolved is None:

            raise ValueError(
                "Unknown scientific task"
            )

        binding = TASK_CONTEXTS.get(
            self.task
        )

        if binding is None:

            raise ValueError(
                "Scientific task has no configured context"
            )

        module, task = resolved

        if (
            module.name != binding.module
            or task.name != self.task
        ):

            raise ValueError(
                "Scientific context registry mismatch"
            )

        if (
            type(self.limit) is not int
            or not 1 <= self.limit <= MAX_CONTEXT_LIMIT
        ):

            raise ValueError(
                "Invalid scientific context limit"
            )

        # Validate the generated documentary query.

        self.query

    @property
    def binding(self):

        return TASK_CONTEXTS[self.task]

    @property
    def query(self):

        return compile_query({
            "text": self.binding.query_text,
            "match_mode": "all",
            "source_type": "documentation",
            "limit": self.limit
        })

    def to_dict(self):

        return asdict(self)

    def plan(self):

        return {
            "schema_version": SCHEMA_VERSION,
            "status": "planned",
            "association_method": ASSOCIATION_METHOD,
            "request": self.to_dict(),
            "module": self.binding.module,
            "instrument": self.binding.instrument,
            "query": self.query.to_dict(),
            "normalized_terms": list(
                self.query.terms
            ),
            "reference_role": REFERENCE_ROLE,
            "source_authentication_performed": False,
            "retrieval_executed": False,
            "calculation_executed": False
        }


def compile_context(specification):

    allowed = {
        "task",
        "limit"
    }

    if (
        type(specification) is not dict
        or "task" not in specification
        or not set(specification).issubset(allowed)
    ):

        raise ValueError(
            "Invalid scientific context structure"
        )

    return ScientificContextRequest(
        **specification
    )
