import json

from dataclasses import dataclass
from urllib.parse import urlsplit

from core.module_registry import validate_identifier

from knowledge.document import (
    KnowledgeDocument,
    compile_document,
    sha256_text,
    MAX_IDENTIFIER_LENGTH
)


SCHEMA_VERSION = 1

MAX_BUNDLE_DOCUMENTS = 32
MAX_BUNDLE_BYTES = 1024 * 1024

PROVENANCE_METHOD = "curated_summary"

SOURCE_POLICY = {
    "CERN": "home.cern",
    "NumPy": "numpy.org",
    "SciPy": "docs.scipy.org",
    "SymPy": "docs.sympy.org",
    "IBM Quantum Learning": "quantum.cloud.ibm.com"
}


def canonical_json(value):

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    )


def validate_source(document):

    expected_host = SOURCE_POLICY.get(
        document.publisher
    )

    if expected_host is None:

        raise ValueError(
            "Publisher outside source policy"
        )

    parsed = urlsplit(
        document.source_url
    )

    if (
        parsed.scheme != "https"
        or parsed.netloc != expected_host
        or parsed.path in ("", "/")
        or parsed.query
        or parsed.fragment
    ):

        raise ValueError(
            "URL outside publisher source policy"
        )

    if document.content_kind != "summary":

        raise ValueError(
            "Curated source bundles require summaries"
        )

    if document.source_type not in (
        "documentation",
        "institutional_reference"
    ):

        raise ValueError(
            "Unsupported curated source category"
        )


@dataclass(frozen=True, slots=True)
class SourceBundle:

    schema_version: int
    collection_id: str
    provenance_method: str
    documents: tuple[KnowledgeDocument, ...]

    def to_dict(self):

        return {
            "schema_version": self.schema_version,
            "collection_id": self.collection_id,
            "provenance_method": self.provenance_method,
            "documents": [
                document.to_dict()
                for document in self.documents
            ]
        }

    def fingerprint(self):

        return sha256_text(
            canonical_json(
                self.to_dict()
            )
        )


def compile_bundle(specification):

    expected = {
        "schema_version",
        "collection_id",
        "provenance_method",
        "documents"
    }

    if (
        type(specification) is not dict
        or set(specification) != expected
    ):

        raise ValueError(
            "Invalid source bundle structure"
        )

    version = specification["schema_version"]

    if type(version) is not int or version != SCHEMA_VERSION:

        raise ValueError(
            "Unsupported source bundle schema"
        )

    collection_id = specification[
        "collection_id"
    ]

    validate_identifier(collection_id)

    if len(collection_id) > MAX_IDENTIFIER_LENGTH:

        raise ValueError(
            "Collection identifier too long"
        )

    if (
        specification["provenance_method"]
        != PROVENANCE_METHOD
    ):

        raise ValueError(
            "Unsupported provenance method"
        )

    entries = specification["documents"]

    if (
        type(entries) is not list
        or not 1 <= len(entries) <= MAX_BUNDLE_DOCUMENTS
    ):

        raise ValueError(
            "Invalid source bundle document count"
        )

    documents = []
    identifiers = set()
    source_urls = set()

    for entry in entries:

        document = compile_document(entry)

        validate_source(document)

        if document.document_id in identifiers:

            raise ValueError(
                "Duplicate document identifier"
            )

        if document.source_url in source_urls:

            raise ValueError(
                "Duplicate source URL"
            )

        identifiers.add(
            document.document_id
        )

        source_urls.add(
            document.source_url
        )

        documents.append(document)

    bundle = SourceBundle(
        schema_version=SCHEMA_VERSION,
        collection_id=collection_id,
        provenance_method=PROVENANCE_METHOD,
        documents=tuple(sorted(
            documents,
            key=lambda item: item.document_id
        ))
    )

    encoded = canonical_json(
        bundle.to_dict()
    ).encode("utf-8")

    if len(encoded) > MAX_BUNDLE_BYTES:

        raise ValueError(
            "Source bundle exceeds size limit"
        )

    return bundle


def unique_object(pairs):

    result = {}

    for key, value in pairs:

        if key in result:

            raise ValueError(
                "Duplicate JSON object key"
            )

        result[key] = value

    return result


def reject_constant(value):

    raise ValueError(
        f"Unsupported JSON constant: {value}"
    )


def parse_bundle(raw):

    if type(raw) is not bytes:

        raise TypeError(
            "Source bundle bytes required"
        )

    if not 1 <= len(raw) <= MAX_BUNDLE_BYTES:

        raise ValueError(
            "Invalid source bundle byte size"
        )

    try:

        specification = json.loads(
            raw.decode("utf-8"),
            object_pairs_hook=unique_object,
            parse_constant=reject_constant
        )

    except RecursionError as error:

        raise ValueError(
            "Source bundle nesting exceeds parser capacity"
        ) from error

    return compile_bundle(
        specification
    )
