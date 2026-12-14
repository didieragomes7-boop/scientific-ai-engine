import hashlib
import re

from dataclasses import dataclass

from core.intent_contract import (
    compile_intent_request
)

from core.llm_contract import (
    decode_json,
    validate_text
)

from core.session_contract import (
    canonical_json,
    require_fields
)

from core.tool_contract import resolve_tool


SCHEMA_VERSION = 1

CONTRACT_METHOD = "scientific_orchestration_plan_v1"

MAX_STEPS = 8
MAX_OBJECTIVE_BYTES = 1024
MAX_PLAN_BYTES = 32768

PLANNED_ACTIONS = frozenset({
    "generate",
    "rag",
    "propose"
})


def normalize_step(step):

    require_fields(
        step,
        {
            "step_id",
            "question",
            "expected_action",
            "expected_task"
        }
    )

    step_id = step["step_id"]

    if (
        type(step_id) is not str
        or re.fullmatch(
            r"[a-z][a-z0-9_]{0,31}",
            step_id
        ) is None
    ):

        raise ValueError(
            "Invalid orchestration step identifier"
        )

    question = step["question"]

    # Validate the question and classification
    # prompt budget without invoking the model.

    compile_intent_request(question)

    action = step["expected_action"]

    if (
        type(action) is not str
        or action not in PLANNED_ACTIONS
    ):

        raise ValueError(
            "Unsupported planned action"
        )

    task = step["expected_task"]

    if action == "propose":

        resolve_tool(task)

    elif task is not None:

        raise ValueError(
            "Unexpected scientific task"
        )

    return {
        "step_id": step_id,
        "question": question,
        "expected_action": action,
        "expected_task": task
    }


def normalize_plan(data):

    require_fields(
        data,
        {
            "schema_version",
            "objective",
            "steps"
        }
    )

    if (
        type(data["schema_version"]) is not int
        or data["schema_version"] != SCHEMA_VERSION
    ):

        raise ValueError(
            "Unsupported orchestration schema"
        )

    objective = data["objective"]

    validate_text(
        objective,
        "scientific objective",
        MAX_OBJECTIVE_BYTES
    )

    steps = data["steps"]

    if (
        type(steps) is not list
        or not 1 <= len(steps) <= MAX_STEPS
    ):

        raise ValueError(
            "Invalid orchestration step count"
        )

    normalized = [
        normalize_step(step)
        for step in steps
    ]

    identifiers = [
        step["step_id"]
        for step in normalized
    ]

    if len(set(identifiers)) != len(identifiers):

        raise ValueError(
            "Duplicate orchestration step identifier"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "objective": objective,
        "steps": normalized
    }


@dataclass(frozen=True, slots=True)
class ScientificPlan:

    plan_json: str

    def __post_init__(self):

        if type(self.plan_json) is not str:

            raise ValueError(
                "Plan must contain canonical JSON"
            )

        try:

            raw = self.plan_json.encode("utf-8")

        except UnicodeError as exc:

            raise ValueError(
                "Invalid plan Unicode"
            ) from exc

        data = decode_json(
            raw,
            MAX_PLAN_BYTES
        )

        normalized = normalize_plan(data)

        if canonical_json(normalized) != (
            self.plan_json
        ):

            raise ValueError(
                "Noncanonical scientific plan"
            )

    def to_dict(self):

        return decode_json(
            self.plan_json.encode("utf-8"),
            MAX_PLAN_BYTES
        )

    @property
    def objective(self):

        return self.to_dict()["objective"]

    @property
    def steps(self):

        return tuple(
            self.to_dict()["steps"]
        )

    @property
    def step_count(self):

        return len(self.steps)

    def fingerprint(self):

        envelope = {
            "contract_method": CONTRACT_METHOD,
            "plan": self.to_dict()
        }

        return hashlib.sha256(
            canonical_json(envelope).encode("utf-8")
        ).hexdigest()

    def describe(self):

        return {
            "schema_version": SCHEMA_VERSION,
            "contract_method": CONTRACT_METHOD,
            "plan": self.to_dict(),
            "plan_sha256": self.fingerprint(),
            "step_count": self.step_count,
            "execution_mode": "sequential",
            "explicit_approval_required": True,
            "automatic_execution_authorized": False,
            "scientific_execution_authorized": False,
            "scientific_execution_performed": False
        }


def compile_scientific_plan(data):

    normalized = normalize_plan(data)

    return ScientificPlan(
        canonical_json(normalized)
    )


def parse_scientific_plan(raw):

    return compile_scientific_plan(
        decode_json(
            raw,
            MAX_PLAN_BYTES
        )
    )
