import hashlib
import json
import math

from dataclasses import dataclass

from core.module_registry import (
    ModuleRegistry,
    validate_identifier
)


SCHEMA_VERSION = 1

MAX_STEPS = 8
MAX_IDENTIFIER_LENGTH = 64
MAX_STEP_INPUT_BYTES = 65536
MAX_WORKFLOW_BYTES = 131072

MAX_JSON_DEPTH = 8
MAX_JSON_NODES = 8192
MAX_STRING_LENGTH = 4096
MAX_INTEGER_BITS = 256

SUPPORTED_MODULES = frozenset({
    "mathematics",
    "data_analysis"
})


def canonical_json(value):

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
        allow_nan=False
    )


def check_identifier(value):

    if (
        type(value) is not str
        or len(value) > MAX_IDENTIFIER_LENGTH
    ):

        raise ValueError("Invalid workflow identifier")

    validate_identifier(value)


def validate_json_value(value, *, allow_references=False):

    nodes = 0

    def visit(item, depth):

        nonlocal nodes

        nodes += 1

        if (
            nodes > MAX_JSON_NODES
            or depth > MAX_JSON_DEPTH
        ):

            raise ValueError(
                "Workflow input complexity limit exceeded"
            )

        kind = type(item)

        if item is None or kind is bool:

            return

        if kind is int:

            if item.bit_length() > MAX_INTEGER_BITS:

                raise ValueError("Integer input too large")

            return

        if kind is float:

            if not math.isfinite(item):

                raise ValueError(
                    "Non-finite workflow input"
                )

            return

        if kind is str:

            if len(item) > MAX_STRING_LENGTH:

                raise ValueError("String input too large")

            return

        if kind is list:

            if len(item) > MAX_JSON_NODES:

                raise ValueError("Input array too large")

            for child in item:

                visit(child, depth + 1)

            return

        if kind is dict:

            if len(item) > MAX_JSON_NODES:

                raise ValueError("Input object too large")

            for key, child in item.items():

                if (
                    type(key) is not str
                    or len(key) > MAX_STRING_LENGTH
                ):

                    raise ValueError("Invalid JSON key")

                if key == "$ref" and not (
                    allow_references and depth == 1
                ):

                    raise ValueError(
                        "References must be direct step inputs"
                    )

                visit(child, depth + 1)

            return

        raise ValueError("Unsupported JSON value")

    visit(value, 0)


def validate_reference(value, previous_steps):

    if set(value) != {"$ref"}:

        raise ValueError("Invalid reference structure")

    reference = value["$ref"]

    if (
        type(reference) is not dict
        or set(reference) != {"step", "path"}
    ):

        raise ValueError("Invalid reference definition")

    source = reference["step"]

    check_identifier(source)

    if source not in previous_steps:

        raise ValueError(
            "Reference requires a preceding workflow step"
        )

    path = reference["path"]

    if (
        type(path) is not list
        or not 1 <= len(path) <= 8
    ):

        raise ValueError("Invalid reference path")

    for component in path:

        if type(component) is str:

            check_identifier(component)

        elif type(component) is int:

            if not 0 <= component < MAX_JSON_NODES:

                raise ValueError("Invalid reference index")

        else:

            raise ValueError("Invalid reference path component")


def resolve_step_inputs(step, completed_results):

    inputs = step.inputs()

    for name, value in inputs.items():

        if type(value) is not dict or "$ref" not in value:

            continue

        validate_reference(value, completed_results)

        reference = value["$ref"]

        current = completed_results[reference["step"]]

        for component in reference["path"]:

            if (
                type(component) is str
                and type(current) is dict
                and component in current
            ):

                current = current[component]

            elif (
                type(component) is int
                and type(current) is list
                and component < len(current)
            ):

                current = current[component]

            else:

                raise ValueError(
                    "Referenced scientific result unavailable"
                )

        validate_json_value(current)

        inputs[name] = json.loads(
            canonical_json(current)
        )

    validate_json_value(inputs)

    encoded = json.dumps(
        inputs,
        allow_nan=False
    )

    if len(encoded.encode("utf-8")) > MAX_STEP_INPUT_BYTES:

        raise ValueError("Resolved inputs exceed 64 KiB")

    return inputs


@dataclass(frozen=True)
class WorkflowStep:

    step_id: str
    module: str
    task: str
    inputs_json: str

    def inputs(self):

        return json.loads(self.inputs_json)

    def to_dict(self):

        return {
            "id": self.step_id,
            "task": self.task,
            "inputs": self.inputs()
        }


@dataclass(frozen=True)
class WorkflowPlan:

    workflow_id: str
    steps: tuple[WorkflowStep, ...]

    def to_dict(self):

        return {
            "schema_version": SCHEMA_VERSION,
            "workflow_id": self.workflow_id,
            "steps": [
                step.to_dict()
                for step in self.steps
            ]
        }

    def fingerprint(self):

        return hashlib.sha256(
            canonical_json(
                self.to_dict()
            ).encode("utf-8")
        ).hexdigest()


def compile_workflow(specification, registry):

    if not isinstance(registry, ModuleRegistry):

        raise TypeError("Module registry required")

    if (
        type(specification) is not dict
        or set(specification) != {
            "schema_version",
            "workflow_id",
            "steps"
        }
    ):

        raise ValueError("Invalid workflow structure")

    version = specification["schema_version"]

    if (
        type(version) is not int
        or version != SCHEMA_VERSION
    ):

        raise ValueError(
            "Unsupported workflow schema version"
        )

    workflow_id = specification["workflow_id"]

    check_identifier(workflow_id)

    raw_steps = specification["steps"]

    if (
        type(raw_steps) is not list
        or not 1 <= len(raw_steps) <= MAX_STEPS
    ):

        raise ValueError("Invalid workflow step count")

    seen = set()
    steps = []

    for raw in raw_steps:

        if (
            type(raw) is not dict
            or set(raw) != {
                "id", "task", "inputs"
            }
        ):

            raise ValueError(
                "Invalid workflow step structure"
            )

        step_id = raw["id"]
        task_name = raw["task"]

        check_identifier(step_id)
        check_identifier(task_name)

        if step_id in seen:

            raise ValueError("Duplicate workflow step")

        resolved = registry.resolve(task_name)

        if resolved is None:

            raise ValueError("Unknown scientific task")

        module, task = resolved

        if (
            module.name not in SUPPORTED_MODULES
            or not task.input_names
        ):

            raise ValueError(
                "Unsupported workflow capability"
            )

        inputs = raw["inputs"]

        if (
            type(inputs) is not dict
            or set(inputs) != set(task.input_names)
        ):

            raise ValueError(
                "Unexpected or missing step inputs"
            )

        validate_json_value(
            inputs,
            allow_references=True
        )

        for value in inputs.values():

            if type(value) is dict and "$ref" in value:

                validate_reference(value, seen)

        # Check the engine's serialization limit.
        engine_json = json.dumps(
            inputs,
            allow_nan=False
        )

        if (
            len(engine_json.encode("utf-8"))
            > MAX_STEP_INPUT_BYTES
        ):

            raise ValueError("Step input exceeds 64 KiB")

        steps.append(
            WorkflowStep(
                step_id=step_id,
                module=module.name,
                task=task.name,
                inputs_json=canonical_json(inputs)
            )
        )

        seen.add(step_id)

    plan = WorkflowPlan(
        workflow_id=workflow_id,
        steps=tuple(steps)
    )

    encoded = canonical_json(plan.to_dict())

    if len(encoded.encode("utf-8")) > MAX_WORKFLOW_BYTES:

        raise ValueError("Workflow exceeds 128 KiB")

    return plan
