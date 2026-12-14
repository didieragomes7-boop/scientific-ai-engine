import sqlite3

from contextlib import closing
from dataclasses import dataclass

from knowledge.document import KnowledgeDocument

from knowledge.query import (
    KnowledgeQuery,
    compile_query,
    tokenize
)

from knowledge.storage import KnowledgeStorage


RANKING_METHOD = "lexical_coverage_weighted_v1"

MAX_CORPUS_DOCUMENTS = 1024

TITLE_WEIGHT = 5
CONTENT_WEIGHT = 3
PUBLISHER_WEIGHT = 1


@dataclass(frozen=True, slots=True)
class KnowledgeMatch:

    document: KnowledgeDocument
    matched_terms: tuple[str, ...]
    title_matches: tuple[str, ...]
    content_matches: tuple[str, ...]
    publisher_matches: tuple[str, ...]
    score: int

    def to_dict(self):

        return {
            "document": self.document.to_dict(),
            "document_sha256": (
                self.document.fingerprint()
            ),
            "content_sha256": (
                self.document.content_sha256()
            ),
            "matched_terms": list(
                self.matched_terms
            ),
            "matched_term_count": len(
                self.matched_terms
            ),
            "score": self.score,
            "field_matches": {
                "title": list(self.title_matches),
                "content": list(self.content_matches),
                "publisher": list(
                    self.publisher_matches
                )
            }
        }


def match_document(document, query):

    if type(document) is not KnowledgeDocument:

        raise TypeError("KnowledgeDocument required")

    if type(query) is not KnowledgeQuery:

        raise TypeError("KnowledgeQuery required")

    if (
        query.source_type is not None
        and document.source_type != query.source_type
    ):

        return None

    terms = set(query.terms)

    title_matches = terms.intersection(
        tokenize(document.title)
    )

    content_matches = terms.intersection(
        tokenize(document.content)
    )

    publisher_matches = terms.intersection(
        tokenize(document.publisher)
    )

    matched_terms = (
        title_matches
        | content_matches
        | publisher_matches
    )

    if not matched_terms:

        return None

    if (
        query.match_mode == "all"
        and matched_terms != terms
    ):

        return None

    score = (
        TITLE_WEIGHT * len(title_matches)
        + CONTENT_WEIGHT * len(content_matches)
        + PUBLISHER_WEIGHT * len(publisher_matches)
    )

    return KnowledgeMatch(
        document=document,
        matched_terms=tuple(sorted(matched_terms)),
        title_matches=tuple(sorted(title_matches)),
        content_matches=tuple(sorted(content_matches)),
        publisher_matches=tuple(sorted(publisher_matches)),
        score=score
    )


class KnowledgeRetriever:

    def __init__(self, storage=None):

        if storage is None:

            storage = KnowledgeStorage()

        if type(storage) is not KnowledgeStorage:

            raise TypeError(
                "KnowledgeStorage required"
            )

        self.storage = storage

    def search(self, query):

        if type(query) is not KnowledgeQuery:

            raise TypeError(
                "Compiled KnowledgeQuery required"
            )

        query = compile_query(
            query.to_dict()
        )

        report = {
            "status": "success",
            "schema_version": 1,
            "ranking_method": RANKING_METHOD,
            "query": query.to_dict(),
            "normalized_terms": list(query.terms),
            "corpus_document_count": 0,
            "eligible_document_count": 0,
            "matched_document_count": 0,
            "returned_document_count": 0,
            "result_limit": query.limit,
            "results": []
        }

        path = self.storage.db_path

        if not path.exists():

            return report

        matches = []

        uri = (
            path.resolve().as_uri()
            + "?mode=ro"
        )

        with closing(
            sqlite3.connect(
                uri,
                uri=True,
                timeout=10
            )
        ) as conn:

            # A single read transaction keeps the
            # count and document scan consistent.

            conn.execute("BEGIN")

            self.storage.check_schema(conn)

            count = conn.execute(
                """
                SELECT COUNT(*)
                FROM knowledge_documents
                """
            ).fetchone()[0]

            if count > MAX_CORPUS_DOCUMENTS:

                raise ValueError(
                    "Knowledge corpus exceeds search capacity"
                )

            report["corpus_document_count"] = count

            rows = conn.execute(
                """
                SELECT document_id,
                       document_sha256,
                       content_sha256,
                       payload
                FROM knowledge_documents
                ORDER BY document_id
                """
            )

            for row in rows:

                # Every document is verified before
                # filtering or relevance assessment.

                document = (
                    self.storage.decode_document(row)
                )

                if (
                    query.source_type is not None
                    and document.source_type
                    != query.source_type
                ):

                    continue

                report["eligible_document_count"] += 1

                match = match_document(
                    document,
                    query
                )

                if match is not None:

                    matches.append(match)

            conn.rollback()

        matches.sort(
            key=lambda match: (
                -len(match.matched_terms),
                -match.score,
                match.document.document_id
            )
        )

        report["matched_document_count"] = len(
            matches
        )

        report["results"] = [
            match.to_dict()
            for match in matches[:query.limit]
        ]

        report["returned_document_count"] = len(
            report["results"]
        )

        return report
