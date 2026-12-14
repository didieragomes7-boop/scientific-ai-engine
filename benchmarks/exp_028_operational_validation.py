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
from knowledge.query import compile_query

from knowledge.retrieval import (
    KnowledgeRetriever,
    MAX_CORPUS_DOCUMENTS,
    RANKING_METHOD
)

from knowledge.storage import KnowledgeStorage


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_028_operational_validation.json"
)

PREVIOUS_EVIDENCE = {
    "exp_021_operational_validation.json":
        "76ac344d7cae6b7db266ed93d6a4c19bec926ae44d272b0dabde9babc50a0f94",
    "exp_022_operational_validation.json":
        "47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e",
    "exp_023_operational_validation.json":
        "97201c0c1affeeecd018b5f5e52ee47e9d69670a1a2409231aec8ec2b7d25f85",
    "exp_024_operational_validation.json":
        "0d713a734bde5ea72595604439101fd3caf25b02e768069c265b40f6657f3be3",
    "exp_025_operational_validation.json":
        "9589eda7cffdfefedb2bd8707771acb1bb422a73d583530d87ad5a2235363e48",
    "exp_026_operational_validation.json":
        "f04b453dc8d1fb1bce065ea23534e5529190d8e38a4bb6cea3b4b29fb6da9686",
    "exp_027_operational_validation.json":
        "e0495b900fa350a5fd13aef25f5309494623b8d0257efcdcd3e1fa2f0f2453dc"
}


def sha256_file(path):

    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()


def verify_evidence():

    return all(
        sha256_file(ROOT / "results" / name) == expected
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
                sha256_file(path)
                if path.exists()
                else None
            )

    return snapshot


def document(
    identifier,
    title,
    content,
    source_type="documentation"
):

    return compile_document({
        "schema_version": 1,
        "document_id": identifier,
        "title": title,
        "publisher": "Synthetic test institution",
        "source_url": (
            "https://science.example/" + identifier
        ),
        "source_type": source_type,
        "published_on": None,
        "retrieved_on": "2026-12-14",
        "content_kind": "summary",
        "content": content
    })


def reference_corpus():

    return [
        document(
            "quantum_entanglement",
            "Quantum Entanglement",
            "Synthetic quantum entanglement states.",
            "research_paper"
        ),
        document(
            "quantum_simulation",
            "Quantum Simulation",
            "Synthetic quantum simulation and entanglement."
        ),
        document(
            "quantum_basics",
            "Quantum Basics",
            "Synthetic quantum states."
        ),
        document(
            "qcd_reference",
            "Quantum Chromodynamics",
            "Synthetic quark gluon plasma."
        ),
        document(
            "optical_reference",
            "Optical Systems",
            "Synthetic énergie λ."
        ),
        document(
            "linear_regression",
            "Linear Regression",
            "Synthetic residual variance."
        ),
        document(
            "photon_reference_b",
            "Photon",
            "Synthetic optical reference."
        ),
        document(
            "photon_reference_a",
            "Photon",
            "Synthetic optical reference."
        )
    ]


def reference_cases():

    # Expected rankings are specified independently
    # of the retrieval implementation.

    return [
        (
            "all_terms",
            {"text": "Quantum Entanglement"},
            [
                ("quantum_entanglement", 16),
                ("quantum_simulation", 11)
            ]
        ),
        (
            "any_terms",
            {
                "text": "quantum entanglement",
                "match_mode": "any"
            },
            [
                ("quantum_entanglement", 16),
                ("quantum_simulation", 11),
                ("quantum_basics", 8),
                ("qcd_reference", 5)
            ]
        ),
        (
            "source_filter",
            {
                "text": "quantum entanglement",
                "source_type": "research_paper"
            },
            [
                ("quantum_entanglement", 16)
            ]
        ),
        (
            "result_limit",
            {
                "text": "quantum entanglement",
                "limit": 1
            },
            [
                ("quantum_entanglement", 16),
                ("quantum_simulation", 11)
            ]
        ),
        (
            "unicode",
            {"text": "E\u0301NERGIE λ"},
            [
                ("optical_reference", 6)
            ]
        ),
        (
            "mathematics",
            {"text": "linear regression"},
            [
                ("linear_regression", 10)
            ]
        ),
        (
            "deterministic_tie",
            {"text": "photon"},
            [
                ("photon_reference_a", 5),
                ("photon_reference_b", 5)
            ]
        ),
        (
            "whole_token_boundary",
            {"text": "photonic"},
            []
        ),
        (
            "no_match",
            {"text": "cosmology"},
            []
        ),
        (
            "particle_physics",
            {"text": "quark gluon plasma"},
            [
                ("qcd_reference", 9)
            ]
        )
    ]


def verify_sqlite(path):

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as conn:

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]

    return "ok"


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

    assert result["ranking_method"] == RANKING_METHOD

    assert result["corpus_document_count"] == 8

    eligible = sum(
        query.source_type is None
        or item.source_type == query.source_type
        for item in documents.values()
    )

    assert result["eligible_document_count"] == eligible

    assert result["matched_document_count"] == len(
        expected
    )

    expected_returned = expected[:query.limit]

    observed = [
        (
            item["document"]["document_id"],
            item["score"]
        )
        for item in result["results"]
    ]

    assert observed == expected_returned, {
        "case": name,
        "expected": expected_returned,
        "observed": observed
    }

    assert result["returned_document_count"] == len(
        observed
    )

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

    assert retriever.search(query) == result

    relevant_ids = {
        identifier
        for identifier, score in expected
    }

    returned_ids = {
        identifier
        for identifier, score in observed
    }

    true_positives = len(
        relevant_ids & returned_ids
    )

    precision = (
        true_positives / len(returned_ids)
        if returned_ids else None
    )

    recall = (
        true_positives / len(relevant_ids)
        if relevant_ids else None
    )

    return {
        "case": name,
        "query": query.to_dict(),
        "expected_matches": expected,
        "observed_matches": observed,
        "precision_at_returned": precision,
        "recall_at_returned": recall,
        "elapsed_ms": elapsed_ms,
        "deterministic": True,
        "provenance_verified": True,
        "passed": True
    }


def qualify_capacity(workspace):

    assert MAX_CORPUS_DOCUMENTS == 1024

    path = workspace / "capacity.db"

    storage = KnowledgeStorage(path)

    print("\n=== MAXIMUM CORPUS CAPACITY ===")

    start = perf_counter()

    for index in range(MAX_CORPUS_DOCUMENTS):

        item = document(
            f"capacity_{index:04d}",
            "Capacity fixture",
            "Synthetic capacity fixture."
        )

        receipt = storage.save(item)

        assert receipt["status"] == "stored"

    import_time_s = perf_counter() - start

    retriever = KnowledgeRetriever(storage)

    query = compile_query({
        "text": "capacity",
        "limit": 20
    })

    before = sha256_file(path)

    start = perf_counter()

    result = retriever.search(query)

    elapsed_ms = (
        perf_counter() - start
    ) * 1000

    assert result["corpus_document_count"] == 1024
    assert result["matched_document_count"] == 1024
    assert result["returned_document_count"] == 20

    expected = [
        f"capacity_{index:04d}"
        for index in range(20)
    ]

    observed = [
        item["document"]["document_id"]
        for item in result["results"]
    ]

    assert observed == expected

    assert all(
        item["score"] == 8
        for item in result["results"]
    )

    assert retriever.search(query) == result

    assert sha256_file(path) == before

    database_size = path.stat().st_size

    assert verify_sqlite(path) == "ok"

    print("Corpus size: 1024")
    print("Matched documents: 1024")
    print("Returned documents: 20")
    print("Deterministic ordering: PASS")
    print(f"Import time: {import_time_s:.3f} s")
    print(f"Search time: {elapsed_ms:.3f} ms")

    print("\n=== CAPACITY OVERFLOW ===")

    extra = document(
        "capacity_1024",
        "Capacity fixture",
        "Synthetic capacity fixture."
    )

    assert storage.save(extra)["status"] == "stored"

    overflow_before = sha256_file(path)

    try:

        retriever.search(query)

    except ValueError as error:

        assert "corpus exceeds" in str(error)

        rejection = str(error)

    else:

        raise AssertionError(
            "Oversized search corpus accepted"
        )

    assert sha256_file(path) == overflow_before

    with closing(
        sqlite3.connect(
            path.resolve().as_uri() + "?mode=ro",
            uri=True
        )
    ) as conn:

        assert conn.execute(
            "SELECT COUNT(*) FROM knowledge_documents"
        ).fetchone() == (1025,)

    print("Corpus size 1025: correctly rejected")
    print("Overflow database preserved: PASS")

    return {
        "tested_documents": 1024,
        "matched_documents": 1024,
        "returned_documents": 20,
        "import_time_s": import_time_s,
        "search_time_ms": elapsed_ms,
        "database_size_bytes": database_size,
        "document_size_class": "short_synthetic_documents",
        "deterministic": True,
        "read_only_verified": True,
        "overflow_documents": 1025,
        "overflow_rejected": True,
        "overflow_reason": rejection,
        "sqlite_integrity": "ok"
    }


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    production_before = production_snapshot()

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    report = {
        "experiment": "EXP 028-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data_origin": "synthetic_test_fixtures",
        "source_verified": False,
        "network_accessed": False,
        "system_fingerprint": system_before,
        "ranking_method": RANKING_METHOD,
        "cases": []
    }

    with tempfile.TemporaryDirectory() as directory:

        workspace = Path(directory)

        path = workspace / "reference.db"

        storage = KnowledgeStorage(path)

        documents = {
            item.document_id: item
            for item in reference_corpus()
        }

        assert len(documents) == 8

        print("\n=== REFERENCE CORPUS ===")

        for item in documents.values():

            assert storage.save(item)["status"] == "stored"

        report["reference_corpus"] = [
            item.to_dict()
            for item in documents.values()
        ]

        before = sha256_file(path)

        retriever = KnowledgeRetriever(storage)

        print("Reference documents: 8")

        print("\n=== RETRIEVAL QUALIFICATION ===")

        for name, specification, expected in reference_cases():

            result = evaluate_case(
                retriever,
                documents,
                name,
                specification,
                expected
            )

            report["cases"].append(result)

            print(
                f"{name:24s} | "
                f"{len(result['observed_matches'])} results | "
                f"{result['elapsed_ms']:.3f} ms | PASS"
            )

        assert sha256_file(path) == before

        report["reference_database_read_only"] = True

        report["reference_database_integrity"] = (
            verify_sqlite(path)
        )

        print("\n=== CORRUPTION BOUNDARY ===")

        corrupted_path = workspace / "corrupted.db"

        shutil.copy2(path, corrupted_path)

        with closing(
            sqlite3.connect(corrupted_path)
        ) as conn:

            with conn:

                conn.execute(
                    """
                    UPDATE knowledge_documents
                    SET payload = ?
                    WHERE document_id = ?
                    """,
                    ("{}", "optical_reference")
                )

        corrupted_before = sha256_file(
            corrupted_path
        )

        corrupted = KnowledgeRetriever(
            KnowledgeStorage(corrupted_path)
        )

        try:

            corrupted.search(
                compile_query({
                    "text": "quantum entanglement",
                    "source_type": "research_paper"
                })
            )

        except ValueError as error:

            assert "checksum mismatch" in str(error)

            report["corruption_check"] = {
                "detected": True,
                "corrupted_document": "optical_reference",
                "outside_requested_source_type": True,
                "reason": str(error)
            }

        else:

            raise AssertionError(
                "Corrupted corpus accepted"
            )

        assert sha256_file(
            corrupted_path
        ) == corrupted_before

        assert sha256_file(path) == before

        print("Non-matching corrupted document detected: PASS")
        print("Original corpus preserved: PASS")

        report["capacity"] = qualify_capacity(
            workspace
        )

        assert sha256_file(path) == before

    report["production_memories_unchanged"] = (
        production_snapshot() == production_before
    )

    report["fingerprint_verified"] = (
        fingerprint.generate() == system_before
    )

    report["previous_evidence_unchanged"] = (
        verify_evidence()
    )

    report["validated_cases"] = sum(
        case["passed"]
        for case in report["cases"]
    )

    assert report["validated_cases"] == 10

    report["exact_ranking_accuracy"] = (
        report["validated_cases"] / 10
    )

    assert report["production_memories_unchanged"]
    assert report["fingerprint_verified"]
    assert report["previous_evidence_unchanged"]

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

    print("\n=== FINAL QUALIFICATION ===")
    print("Reference documents: 8")
    print("Validated retrieval cases: 10/10")
    print("Exact expected ranking: 10/10")
    print("Document provenance: PASS")
    print("Corruption detection: PASS")
    print("Maximum tested corpus: 1024 documents")
    print("Capacity overflow rejection: PASS")
    print("Read-only retrieval: PASS")
    print("Production memories preserved: PASS")
    print("System fingerprint verification: PASS")
    print("Previous experimental evidence: PASS")
    print("Authenticated external sources: 0")
    print("Report SHA256:", sha256_file(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
