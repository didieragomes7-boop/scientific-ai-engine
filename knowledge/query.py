import unicodedata

from dataclasses import dataclass, asdict

from knowledge.document import (
    SOURCE_TYPES,
    validate_text
)


MAX_QUERY_BYTES = 512
MAX_QUERY_TERMS = 16

DEFAULT_RESULT_LIMIT = 5
MAX_RESULT_LIMIT = 20

MATCH_MODES = frozenset({
    "all",
    "any"
})


def normalize_text(value):

    if type(value) is not str:

        raise TypeError("Text string required")

    normalized = unicodedata.normalize(
        "NFC",
        value
    )

    return unicodedata.normalize(
        "NFC",
        normalized.casefold()
    )


def tokenize(value):

    normalized = normalize_text(value)

    tokens = []
    current = []

    for character in normalized:

        category = unicodedata.category(character)

        if category[0] in ("L", "N"):

            current.append(character)

        elif category[0] == "M" and current:

            current.append(character)

        else:

            if current:

                tokens.append(
                    "".join(current)
                )

                current = []

    if current:

        tokens.append(
            "".join(current)
        )

    return tuple(tokens)


@dataclass(frozen=True, slots=True)
class KnowledgeQuery:

    text: str

    match_mode: str = "all"

    source_type: str | None = None

    limit: int = DEFAULT_RESULT_LIMIT

    def __post_init__(self):

        validate_text(
            self.text,
            "query text",
            MAX_QUERY_BYTES
        )

        if any(
            unicodedata.category(character)
            in ("Cc", "Cf", "Cs")
            for character in self.text
        ):

            raise ValueError(
                "Invalid query control character"
            )

        if (
            type(self.match_mode) is not str
            or self.match_mode not in MATCH_MODES
        ):

            raise ValueError(
                "Unsupported query match mode"
            )

        if self.source_type is not None:

            if (
                type(self.source_type) is not str
                or self.source_type not in SOURCE_TYPES
            ):

                raise ValueError(
                    "Unsupported query source type"
                )

        if (
            type(self.limit) is not int
            or not 1 <= self.limit <= MAX_RESULT_LIMIT
        ):

            raise ValueError(
                "Invalid query result limit"
            )

        if not 1 <= len(self.terms) <= MAX_QUERY_TERMS:

            raise ValueError(
                "Invalid number of distinct query terms"
            )

    @property
    def terms(self):

        return tuple(sorted(
            set(tokenize(self.text))
        ))

    def to_dict(self):

        return asdict(self)


def compile_query(specification):

    allowed_fields = {
        "text",
        "match_mode",
        "source_type",
        "limit"
    }

    if (
        type(specification) is not dict
        or "text" not in specification
        or not set(specification).issubset(
            allowed_fields
        )
    ):

        raise ValueError(
            "Invalid knowledge query structure"
        )

    return KnowledgeQuery(
        **specification
    )
