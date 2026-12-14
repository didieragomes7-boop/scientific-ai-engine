import hashlib
import json
import shutil
import sqlite3
import tempfile

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from infrastructure.system_fingerprint import SystemFingerprint

from knowledge.document import compile_document
from knowledge.importer import KnowledgeImporter
from knowledge.query import compile_query
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage


ROOT = Path(__file__).resolve().parents[1]

CORPUS = (
    ROOT / "examples/knowledge/scientific_foundation_001.json"
)

DESTINATION = (
    ROOT / "results/exp_029_operational_validation.json"
)

EXPECTED_BUNDLE_HASH = (
    "e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e"
)

PREVIOUS_EVIDENCE = {
    "exp_027_operational_validation.json":
        "e0495b900fa350a5fd13aef25f5309494623b8d0257efcdcd3e1fa2f0f2453dc",
    "exp_028_operational_validation.json":
        "a6944d834c47cc18dd498a18307cc998a990048958b6f7463e1308d1bb22f476"
}

CERN = "cern_quark_gluon_plasma_001"
IBM = "ibm_quantum_entanglement_001"
NUMPY = "numpy_matrix_multiplication_001"
SCIPY = "scipy_linear_regression_001"
SYMPY = "sympy_symbolic_calculus_001"


def checksum(path):

    with path.open("rb") as file:

        return hashlib.file_digest(
            file, "sha256"
        ).hexdigest()


def verify_evidence():

    return all(
        checksum(ROOT / "results" / name) == expected
        for name, expected in PREVIOUS_EVIDENCE.items()
    )


def production_snapshot():

    snapshot = {}

    for name in (
        "memory/scientific_memory.db",
        "memory/performance_memory.db",
        "knowledge/scientific_knowledge.db"
    ):

        for suffix in ("", "-wal", "-shm", "-journal"):

            path = ROOT / (name + suffix)

            snapshot[name + suffix] = (
                checksum(path)
                if path.exists()
                else None
            )

    return snapshot


def inspect_database(path):

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as conn:

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        assert integrity == [("ok",)]

        return conn.execute(
            """
            SELECT *
            FROM knowledge_documents
            ORDER BY document_id
            """
        ).fetchall()


def reference_cases():

    # Expected scores are independently calculated
    # from the curated corpus and EXP 028 ranking rules.

    return [
        (
            "particle_physics",
            {"text": "quark gluon plasma"},
            [(CERN, 24)]
        ),
        (
            "quantum_entanglement",
            {"text": "bell states"},
            [(IBM, 6)]
        ),
        (
            "linear_algebra",
            {"text": "matrix multiplication"},
            [(NUMPY, 6)]
        ),
        (
            "statistics",
            {"text": "linear regression"},
            [(SCIPY, 6)]
        ),
        (
            "symbolic_mathematics",
            {"text": "symbolic calculus"},
            [(SYMPY, 11)]
        ),
        (
            "cross_domain_quantum",
            {"text": "quantum"},
            [(IBM, 9), (CERN, 3)]
        ),
        (
            "documentation_filter",
            {
                "text": "quantum",
                "source_type": "documentation"
            },
            [(IBM, 9)]
        ),
        (
            "multiple_domains_any",
            {
                "text": "plasma regression",
                "match_mode": "any"
            },
            [(CERN, 8), (SCIPY, 3)]
        ),
        (
            "ranked_result_limit",
            {
                "text": "quantum",
                "limit": 1
            },
            [(IBM, 9), (CERN, 3)]
        ),
        (
            "knowledge_absence",
            {"text": "cosmology"},
            []
        )
    ]


def evaluate_case(
    retriever,
    documents,
    name,
    specification,
    expected
):

    query = compile_query(specification)

    start = perf_counter()

    result = retriever.search(query)

    elapsed_ms = (
        perf_counter() - start
    ) * 1000

    assert result["status"] == "success"

    assert result["corpus_document_count"] == 5

    eligible_count = sum(
        query.source_type is None
        or item.source_type == query.source_type
        for item in documents.values()
    )

    assert result["eligible_document_count"] == (
        eligible_count
    )

    assert result["matched_document_count"] == (
        len(expected)
    )

    observed = [
        (
            item["document"]["document_id"],
            item["score"]
        )
        for item in result["results"]
    ]

    expected_returned = expected[:query.limit]

    assert observed == expected_returned, {
        "case": name,
        "expected": expected_returned,
        "observed": observed
    }

    assert result["returned_document_count"] == (
        len(observed)
    )

    references = []

    for item in result["results"]:

        identifier = item["document"]["document_id"]

        original = documents[identifier]

        assert item["document"] == original.to_dict()

        assert item["document_sha256"] == (
            original.fingerprint()
        )

        assert item["content_sha256"] == (
            original.content_sha256()
        )

        references.append({
            "document_id": identifier,
            "publisher": original.publisher,
            "title": original.title,
            "source_url": original.source_url,
            "retrieved_on": original.retrieved_on,
            "document_sha256": original.fingerprint(),
            "content_sha256": original.content_sha256(),
            "score": item["score"],
            "matched_terms": item["matched_terms"]
        })

    assert retriever.search(query) == result

    print(
        f"{name:26s} | "
        f"{len(observed)} results | "
        f"{elapsed_ms:.3f} ms | PASS"
    )

    return {
        "case": name,
        "query": query.to_dict(),
        "expected_matches": expected,
        "observed_matches": observed,
        "references": references,
        "elapsed_ms": elapsed_ms,
        "deterministic": True,
        "source_metadata_preserved": True,
        "passed": True
    }


def qualify_rollback(workspace, bundle):

    path = workspace / "conflict.db"

    storage = KnowledgeStorage(path)

    final_document = bundle.documents[-1]

    conflict = compile_document({
        **final_document.to_dict(),
        "content": "Conflicting qualification document."
    })

    storage.save(conflict)

    rows_before = inspect_database(path)
    before = checksum(path)

    try:

        KnowledgeImporter(
            storage
        ).import_bundle(bundle)

    except ValueError as error:

        assert "identifier conflict" in str(error)

        rejection = str(error)

    else:

        raise AssertionError(
            "Conflicting collection accepted"
        )

    assert inspect_database(path) == rows_before
    assert checksum(path) == before

    assert len(rows_before) == 1

    assert storage.load(
        final_document.document_id
    ) == conflict

    for document in bundle.documents[:-1]:

        assert storage.load(
            document.document_id
        ) is None

    print("Late identifier conflict: PASS")
    print("Partial document import prevented: PASS")

    return {
        "rejected": True,
        "reason": rejection,
        "preserved_documents": 1,
        "partial_imports": 0,
        "database_unchanged": True
    }


def qualify_corruption(workspace, original_path):

    path = workspace / "corrupted.db"

    shutil.copy2(original_path, path)

    with closing(
        sqlite3.connect(path)
    ) as conn:

        with conn:

            conn.execute(
                """
                UPDATE knowledge_documents
                SET content_sha256 = ?
                WHERE document_id = ?
                """,
                ("0" * 64, SYMPY)
            )

    before = checksum(path)

    retriever = KnowledgeRetriever(
        KnowledgeStorage(path)
    )

    try:

        retriever.search(
            compile_query({
                "text": "bell states"
            })
        )

    except ValueError as error:

        assert "checksum mismatch" in str(error)

        rejection = str(error)

    else:

        raise AssertionError(
            "Corrupted scientific corpus accepted"
        )

    assert checksum(path) == before

    print("Corrupted scientific document detected: PASS")

    return {
        "detected": True,
        "document_id": SYMPY,
        "reason": rejection,
        "database_unchanged": True
    }


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    production_before = production_snapshot()

    fingerprint = SystemFingerprint()
    system_before = fingerprint.generate()

    bundle_file_before = checksum(CORPUS)

    bundle = parse_bundle(
        CORPUS.read_bytes()
    )

    assert bundle.fingerprint() == (
        EXPECTED_BUNDLE_HASH
    )

    documents = {
        item.document_id: item
        for item in bundle.documents
    }

    assert set(documents) == {
        CERN, IBM, NUMPY, SCIPY, SYMPY
    }

    report = {
        "experiment": "EXP 029-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data_origin": "curated_scientific_summaries",
        "collection_id": bundle.collection_id,
        "bundle_sha256": bundle.fingerprint(),
        "bundle_file_sha256": bundle_file_before,
        "provenance_method": bundle.provenance_method,
        "source_authenticity_verified_by_engine": False,
        "network_accessed_by_engine": False,
        "system_fingerprint": system_before,
        "cases": []
    }

    with tempfile.TemporaryDirectory() as directory:

        workspace = Path(directory)

        path = (
            workspace / "scientific_knowledge.db"
        )

        storage = KnowledgeStorage(path)

        importer = KnowledgeImporter(storage)

        print("\n=== SCIENTIFIC COLLECTION IMPORT ===")

        assert not path.exists()

        start = perf_counter()

        receipt = importer.import_bundle(bundle)

        import_time_ms = (
            perf_counter() - start
        ) * 1000

        assert receipt["status"] == "imported"
        assert receipt["stored_count"] == 5
        assert receipt["existing_count"] == 0

        assert receipt["bundle_sha256"] == (
            EXPECTED_BUNDLE_HASH
        )

        assert receipt["transaction_committed"] is True
        assert receipt["source_policy_passed"] is True

        assert len(inspect_database(path)) == 5

        report["import_receipt"] = receipt
        report["import_time_ms"] = import_time_ms

        print("Scientific documents imported: 5/5")
        print(f"Import time: {import_time_ms:.3f} ms")

        print("\n=== IDEMPOTENT COLLECTION REIMPORT ===")

        before = checksum(path)

        duplicate = importer.import_bundle(bundle)

        assert duplicate["status"] == "already_imported"
        assert duplicate["stored_count"] == 0
        assert duplicate["existing_count"] == 5

        assert checksum(path) == before

        report["reimport_receipt"] = duplicate

        print("Idempotent documents: 5/5")

        print("\n=== DOCUMENT PERSISTENCE AND PROVENANCE ===")

        reopened = KnowledgeStorage(path)

        for document in bundle.documents:

            restored = reopened.load(
                document.document_id
            )

            assert restored == document

            assert restored.fingerprint() == (
                document.fingerprint()
            )

            assert restored.content_sha256() == (
                document.content_sha256()
            )

            print(
                document.publisher,
                "| Provenance and integrity: PASS"
            )

        report["verified_documents"] = 5

        print("\n=== SCIENTIFIC RETRIEVAL QUALIFICATION ===")

        retriever = KnowledgeRetriever(reopened)

        for name, specification, expected in reference_cases():

            result = evaluate_case(
                retriever,
                documents,
                name,
                specification,
                expected
            )

            report["cases"].append(result)

        assert checksum(path) == before

        report["read_only_retrieval"] = True

        print("\n=== ATOMIC TRANSACTION QUALIFICATION ===")

        report["rollback"] = qualify_rollback(
            workspace,
            bundle
        )

        print("\n=== CORRUPTION BOUNDARY ===")

        report["corruption_check"] = qualify_corruption(
            workspace,
            path
        )

        assert checksum(path) == before

        assert len(inspect_database(path)) == 5

        report["sqlite_integrity"] = "ok"
        report["corpus_document_count"] = 5
        report["reference_database_preserved"] = True
        report["database_size_bytes"] = path.stat().st_size

    report["validated_cases"] = sum(
        item["passed"]
        for item in report["cases"]
    )

    assert report["validated_cases"] == 10

    report["exact_ranking_accuracy"] = (
        report["validated_cases"] / 10
    )

    report["mean_search_time_ms"] = (
        sum(
            item["elapsed_ms"]
            for item in report["cases"]
        ) / len(report["cases"])
    )

    report["production_memories_unchanged"] = (
        production_snapshot() == production_before
    )

    report["fingerprint_verified"] = (
        fingerprint.generate() == system_before
    )

    report["previous_evidence_unchanged"] = (
        verify_evidence()
    )

    report["bundle_file_unchanged"] = (
        checksum(CORPUS) == bundle_file_before
    )

    assert report["production_memories_unchanged"]
    assert report["fingerprint_verified"]
    assert report["previous_evidence_unchanged"]
    assert report["bundle_file_unchanged"]

    report["operational_validation_passed"] = True

    with DESTINATION.open(
        "x",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    print("\n=== FINAL SCIENTIFIC QUALIFICATION ===")
    print("Scientific sources represented: 5")
    print("Documents imported: 5/5")
    print("Idempotent reimports: 5/5")
    print("Document integrity: 5/5")
    print("Scientific retrieval cases: 10/10")
    print("Exact expected rankings: 10/10")

    print(
        "Mean search time:",
        f"{report['mean_search_time_ms']:.3f} ms"
    )

    print("Source metadata preservation: PASS")
    print("Atomic transaction rollback: PASS")
    print("Corruption detection: PASS")
    print("Read-only retrieval: PASS")
    print("SQLite integrity: PASS")
    print("Original bundle fingerprint: PASS")
    print("Production memories preserved: PASS")
    print("System fingerprint verification: PASS")
    print("Previous experimental evidence: PASS")
    print("External authentication by engine: NONE")
    print("Network acquisition by engine: NONE")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
