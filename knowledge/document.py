import hashlib
import json

from dataclasses import dataclass, asdict, fields
from datetime import date
from urllib.parse import urlsplit

from core.module_registry import validate_identifier


SCHEMA_VERSION = 1

MAX_IDENTIFIER_LENGTH = 64
MAX_METADATA_BYTES = 512
MAX_URL_BYTES = 2048
MAX_CONTENT_BYTES = 65536

SOURCE_TYPES = frozenset({
    "documentation",
    "research_paper",
    "dataset",
    "institutional_reference"
})

CONTENT_KINDS = frozenset({
    "summary",
    "excerpt"
})


def validate_text(
    value,
    field,
    maximum,
    *,
    multiline=False
):

    if type(value) is not str or not value.strip():

        raise ValueError(f"Invalid {field}")

    if any(
        (ord(character) < 32 or ord(character) == 127)
        and not (
            multiline and character in "\n\t"
        )
        for character in value
    ):

        raise ValueError(
            f"Invalid control character in {field}"
        )

    if len(value.encode("utf-8")) > maximum:

        raise ValueError(f"{field} exceeds size limit")


def validate_source_url(value):

    validate_text(
        value,
        "source URL",
        MAX_URL_BYTES
    )

    if any(character.isspace() for character in value):

        raise ValueError("Invalid source URL whitespace")

    parsed = urlsplit(value)

    if (
        parsed.scheme != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
    ):

        raise ValueError(
            "HTTPS source URL without credentials required"
        )

    # Access validates the optional port.
    parsed.port


def parse_date(value, field):

    if type(value) is not str:

        raise ValueError(f"Invalid {field}")

    try:

        parsed = date.fromisoformat(value)

    except ValueError as error:

        raise ValueError(
            f"Invalid {field}"
        ) from error

    if parsed.isoformat() != value:

        raise ValueError(
            f"{field} must use YYYY-MM-DD"
        )

    return parsed


def sha256_text(value):

    return hashlib.sha256(
        value.encode("utf-8")
    ).hexdigest()


@dataclass(frozen=True, slots=True)
class KnowledgeDocument:

    schema_version: int
    document_id: str
    title: str
    publisher: str
    source_url: str
    source_type: str
    published_on: str | None
    retrieved_on: str
    content_kind: str
    content: str

    def __post_init__(self):

        if (
            type(self.schema_version) is not int
            or self.schema_version != SCHEMA_VERSION
        ):

            raise ValueError(
                "Unsupported knowledge schema version"
            )

        validate_identifier(self.document_id)

        if len(self.document_id) > MAX_IDENTIFIER_LENGTH:

            raise ValueError(
                "Document identifier too long"
            )

        validate_text(
            self.title,
            "title",
            MAX_METADATA_BYTES
        )

        validate_text(
            self.publisher,
            "publisher",
            MAX_METADATA_BYTES
        )

        validate_source_url(self.source_url)

        if (
            type(self.source_type) is not str
            or self.source_type not in SOURCE_TYPES
        ):

            raise ValueError("Unsupported source type")

        if (
            type(self.content_kind) is not str
            or self.content_kind not in CONTENT_KINDS
        ):

            raise ValueError("Unsupported content kind")

        retrieved = parse_date(
            self.retrieved_on,
            "retrieval date"
        )

        if self.published_on is not None:

            published = parse_date(
                self.published_on,
                "publication date"
            )

            if published > retrieved:

                raise ValueError(
                    "Publication date follows retrieval date"
                )

        validate_text(
            self.content,
            "scientific content",
            MAX_CONTENT_BYTES,
            multiline=True
        )

    def to_dict(self):

        return asdict(self)

    def content_sha256(self):

        return sha256_text(self.content)

    def fingerprint(self):

        payload = json.dumps(
            self.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=True,
            allow_nan=False
        )

        return sha256_text(payload)


def compile_document(specification):

    expected = {
        field.name
        for field in fields(KnowledgeDocument)
    }

    if (
        type(specification) is not dict
        or set(specification) != expected
    ):

        raise ValueError(
            "Invalid knowledge document structure"
        )

    return KnowledgeDocument(**specification)
