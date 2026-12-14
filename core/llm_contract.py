import json
import math

from dataclasses import dataclass, asdict

from infrastructure.inference_policy import (
    REFERENCE_MODEL,
    REFERENCE_CONTEXT
)


SCHEMA_VERSION = 1

CONTRACT_METHOD = "local_structured_generation_v1"

MAX_PROMPT_BYTES = 4096
MAX_SYSTEM_BYTES = 2048

DEFAULT_OUTPUT_TOKENS = 128
MAX_OUTPUT_TOKENS = 256

MAX_RESPONSE_BYTES = 1024 * 1024
MAX_GENERATED_BYTES = 16384

MAX_JSON_DEPTH = 8
MAX_JSON_NODES = 1024


def validate_text(value, name, maximum, optional=False):

    if type(value) is not str:

        raise ValueError(
            f"{name} must be a string"
        )

    if not (optional and value == ""):

        if not value.strip():

            raise ValueError(
                f"{name} cannot be blank"
            )

    try:

        encoded = value.encode("utf-8")

    except UnicodeError as exc:

        raise ValueError(
            f"{name} contains invalid Unicode"
        ) from exc

    if len(encoded) > maximum:

        raise ValueError(
            f"{name} exceeds byte limit"
        )

    if any(
        ord(char) < 32
        and char not in "\n\r\t"
        for char in value
    ) or "\x7f" in value:

        raise ValueError(
            f"{name} contains control characters"
        )


@dataclass(frozen=True, slots=True)
class LLMRequest:

    prompt: str
    system: str = ""
    max_output_tokens: int = DEFAULT_OUTPUT_TOKENS

    def __post_init__(self):

        validate_text(
            self.prompt,
            "prompt",
            MAX_PROMPT_BYTES
        )

        validate_text(
            self.system,
            "system",
            MAX_SYSTEM_BYTES,
            optional=True
        )

        if (
            type(self.max_output_tokens) is not int
            or not 1 <= self.max_output_tokens
            <= MAX_OUTPUT_TOKENS
        ):

            raise ValueError(
                "Invalid output token limit"
            )

    def to_dict(self):

        return asdict(self)

    def to_payload(self):

        payload = {
            "model": REFERENCE_MODEL,
            "prompt": self.prompt,
            "stream": False,
            "format": "json",
            "keep_alive": 0,
            "options": {
                "temperature": 0,
                "seed": 42,
                "num_ctx": REFERENCE_CONTEXT,
                "num_predict": self.max_output_tokens
            }
        }

        if self.system:

            payload["system"] = self.system

        return payload


def compile_request(data):

    if type(data) is not dict:

        raise ValueError(
            "LLM request must be an object"
        )

    allowed = {
        "prompt",
        "system",
        "max_output_tokens"
    }

    if "prompt" not in data:

        raise ValueError(
            "Missing LLM prompt"
        )

    if not set(data).issubset(allowed):

        raise ValueError(
            "Unsupported LLM request fields"
        )

    return LLMRequest(**data)


def unique_object(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                f"Duplicate JSON key: {key}"
            )

        result[key] = value

    return result


def reject_constant(value):

    raise ValueError(
        f"Invalid JSON constant: {value}"
    )


def finite_float(value):

    number = float(value)

    if not math.isfinite(number):

        raise ValueError(
            "Non-finite JSON number"
        )

    return number


def decode_json(raw, maximum):

    if type(raw) is not bytes:

        raise ValueError(
            "JSON input must contain bytes"
        )

    if not 1 <= len(raw) <= maximum:

        raise ValueError(
            "JSON input exceeds permitted size"
        )

    try:

        return json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant,
            parse_float=finite_float
        )

    except (
        UnicodeError,
        json.JSONDecodeError,
        RecursionError
    ) as exc:

        raise ValueError(
            "Invalid JSON input"
        ) from exc


def validate_json_complexity(value):

    stack = [(value, 0)]
    nodes = 0

    while stack:

        item, depth = stack.pop()

        nodes += 1

        if (
            depth > MAX_JSON_DEPTH
            or nodes > MAX_JSON_NODES
        ):

            raise ValueError(
                "Generated JSON exceeds complexity limits"
            )

        if type(item) is dict:

            stack.extend(
                (child, depth + 1)
                for child in item.values()
            )

            for key in item:

                try:

                    key.encode("utf-8")

                except UnicodeError as exc:

                    raise ValueError(
                        "Invalid Unicode JSON key"
                    ) from exc

        elif type(item) is list:

            stack.extend(
                (child, depth + 1)
                for child in item
            )

        elif type(item) is str:

            try:

                item.encode("utf-8")

            except UnicodeError as exc:

                raise ValueError(
                    "Invalid Unicode JSON value"
                ) from exc


def parse_generation_response(raw, request):

    if type(request) is not LLMRequest:

        raise TypeError(
            "LLMRequest required"
        )

    response = decode_json(
        raw,
        MAX_RESPONSE_BYTES
    )

    if type(response) is not dict:

        raise ValueError(
            "Generation response must be an object"
        )

    if response.get("model") != REFERENCE_MODEL:

        raise ValueError(
            "Unexpected response model"
        )

    if response.get("done") is not True:

        raise ValueError(
            "Incomplete model generation"
        )

    if response.get("done_reason") != "stop":

        raise ValueError(
            "Unqualified generation termination"
        )

    generated = response.get("response")

    if type(generated) is not str:

        raise ValueError(
            "Missing generated JSON"
        )

    try:

        encoded = generated.encode("utf-8")

    except UnicodeError as exc:

        raise ValueError(
            "Invalid generated Unicode"
        ) from exc

    output = decode_json(
        encoded,
        MAX_GENERATED_BYTES
    )

    if type(output) is not dict:

        raise ValueError(
            "Generated JSON must be an object"
        )

    validate_json_complexity(output)

    tokens = response.get("eval_count")
    duration = response.get("eval_duration")

    if (
        type(tokens) is not int
        or not 1 <= tokens
        <= request.max_output_tokens
    ):

        raise ValueError(
            "Invalid generated token count"
        )

    if type(duration) is not int or duration <= 0:

        raise ValueError(
            "Invalid generation duration"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "contract_method": CONTRACT_METHOD,
        "status": "structured",
        "model": REFERENCE_MODEL,
        "output": output,
        "generated_tokens": tokens,
        "generation_duration_ns": duration,
        "generation_tokens_per_second":
            tokens * 1e9 / duration,
        "structure_validated": True,
        "scientific_correctness_validated": False,
        "scientific_execution_authorized": False,
        "tool_execution_performed": False
    }
