import hashlib
import json
import re

from dataclasses import dataclass

from core.llm_contract import (
    compile_request,
    decode_json,
    validate_text
)

from core.tool_execution import MAX_QUESTION_BYTES

from knowledge.rag import compile_rag_request


SCHEMA_VERSION = 1

CONTRACT_METHOD = "unified_scientific_request_v1"

MAX_SESSION_REQUEST_BYTES = 32768

ACTIONS = frozenset({
    "generate",
    "rag",
    "propose",
    "execute",
    "discard"
})


def canonical_json(data):

    return json.dumps(
        data,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    )


def require_fields(payload, fields):

    if (
        type(payload) is not dict
        or set(payload) != set(fields)
    ):

        raise ValueError(
            "Invalid action payload fields"
        )


def validate_proposal_id(value):

    if (
        type(value) is not str
        or re.fullmatch(
            r"[0-9a-f]{32}", value
        ) is None
    ):

        raise ValueError(
            "Invalid proposal identifier"
        )


def validate_proposal_digest(value):

    if (
        type(value) is not str
        or re.fullmatch(
            r"[0-9a-f]{64}", value
        ) is None
    ):

        raise ValueError(
            "Invalid proposal fingerprint"
        )


def normalize_payload(action, payload):

    if (
        type(action) is not str
        or action not in ACTIONS
    ):

        raise ValueError(
            "Unsupported session action"
        )

    if type(payload) is not dict:

        raise ValueError(
            "Action payload must be an object"
        )

    if action == "generate":

        return compile_request(
            payload
        ).to_dict()

    if action == "rag":

        return compile_rag_request(
            payload
        ).to_dict()

    if action == "propose":

        require_fields(
            payload, {"question"}
        )

        validate_text(
            payload["question"],
            "scientific question",
            MAX_QUESTION_BYTES
        )

    elif action == "execute":

        require_fields(
            payload,
            {
                "proposal_id",
                "approved_sha256",
                "approved"
            }
        )

        validate_proposal_id(
            payload["proposal_id"]
        )

        validate_proposal_digest(
            payload["approved_sha256"]
        )

        if payload["approved"] is not True:

            raise ValueError(
                "Explicit approval is required"
            )

    elif action == "discard":

        require_fields(
            payload, {"proposal_id"}
        )

        validate_proposal_id(
            payload["proposal_id"]
        )

    return dict(payload)


@dataclass(frozen=True, slots=True)
class SessionRequest:

    action: str

    payload_json: str

    def __post_init__(self):

        if type(self.payload_json) is not str:

            raise ValueError(
                "Payload must be canonical JSON"
            )

        try:

            raw = self.payload_json.encode(
                "utf-8"
            )

        except UnicodeError as exc:

            raise ValueError(
                "Invalid payload Unicode"
            ) from exc

        payload = decode_json(
            raw,
            MAX_SESSION_REQUEST_BYTES
        )

        normalized = normalize_payload(
            self.action,
            payload
        )

        if canonical_json(normalized) != (
            self.payload_json
        ):

            raise ValueError(
                "Noncanonical session payload"
            )

    @property
    def payload(self):

        return decode_json(
            self.payload_json.encode("utf-8"),
            MAX_SESSION_REQUEST_BYTES
        )

    def to_dict(self):

        return {
            "schema_version": SCHEMA_VERSION,
            "action": self.action,
            "payload": self.payload
        }

    def fingerprint(self):

        data = {
            "contract_method": CONTRACT_METHOD,
            "request": self.to_dict()
        }

        return hashlib.sha256(
            canonical_json(data).encode("utf-8")
        ).hexdigest()


def compile_session_request(data):

    require_fields(
        data,
        {
            "schema_version",
            "action",
            "payload"
        }
    )

    if (
        type(data["schema_version"]) is not int
        or data["schema_version"] != SCHEMA_VERSION
    ):

        raise ValueError(
            "Unsupported session schema"
        )

    action = data["action"]

    payload = normalize_payload(
        action,
        data["payload"]
    )

    return SessionRequest(
        action=action,
        payload_json=canonical_json(payload)
    )


def parse_session_request(raw):

    return compile_session_request(
        decode_json(
            raw,
            MAX_SESSION_REQUEST_BYTES
        )
    )
