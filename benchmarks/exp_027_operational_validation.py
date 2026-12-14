import hashlib
import json
import shutil
import sqlite3
import tempfile

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from core.workflow_cli import load_workflow
from core.workflow_executor import execute_archived_workflow

from infrastructure.system_fingerprint import SystemFingerprint

from knowledge.document import compile_document
from knowledge.storage import KnowledgeStorage

from memory.scientific_memory import ScientificMemory
from memory.performance_memory import PerformanceMemory
from memory.profile_importer import ProfileImporter
from memory.workflow_memory import WorkflowMemory


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_027_operational_validation.json"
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
        "f04b453dc8d1fb1bce065ea23534e5529190d8e38a4bb6cea3b4b29fb6da9686"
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


def specifications():

    original = {
        "schema_version": 1,
        "document_id": "synthetic_reference",
        "title": "Synthetic scientific reference",
        "publisher": "Synthetic test fixture",
        "source_url": "https://science.example/reference",
        "source_type": "documentation",
        "published_on": None,
        "retrieved_on": "2026-12-14",
        "content_kind": "summary",
        "content": (
            "Synthetic document for knowledge contract testing. "
            "No authentic scientific source is claimed."
        )
    }

    second = {
        **original,
        "document_id": "synthetic_second_source",
        "publisher": "Second synthetic institution",
        "source_url": "https://other.example/reference",
        "source_type": "institutional_reference"
    }

    unicode_document = {
        **original,
        "document_id": "synthetic_unicode",
        "title": "Référence scientifique synthétique",
        "source_type": "research_paper",
        "published_on": "2026-01-01",
        "content": (
            "Document fictif de validation logicielle.\n"
            "Symboles : λ, μ, ψ, Δ, ∫ et ℏ.\n"
            "Aucune publication réelle n'est revendiquée."
        )
    }

    revised = {
        **original,
        "document_id": "synthetic_reference_v2",
        "content": (
            "Revised synthetic document. "
            "The original document must remain unchanged."
        )
    }

    return [
        original,
        second,
        unicode_document,
        revised
    ]


def verify_sqlite(path):

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as conn:

        integrity = conn.execute(
            "PRAGMA integrity_check"
        ).fetchall()

        foreign_keys = conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall()

    assert integrity == [("ok",)]
    assert foreign_keys == []

    return {
        "integrity": "ok",
        "foreign_key_errors": 0
    }


def detect_corruption(
    source,
    target,
    document_id,
    column,
    replacement
):

    assert column in (
        "payload",
        "content_sha256"
    )

    shutil.copy2(source, target)

    with closing(
        sqlite3.connect(target)
    ) as conn:

        with conn:

            conn.execute(
                f"""
                UPDATE knowledge_documents
                SET {column} = ?
                WHERE document_id = ?
                """,
                (replacement, document_id)
            )

    corrupted = KnowledgeStorage(target)

    before = sha256_file(target)

    try:

        corrupted.load(document_id)

    except ValueError as error:

        assert "checksum mismatch" in str(error)

        result = {
            "field": column,
            "detected": True,
            "reason": str(error)
        }

    else:

        raise AssertionError(
            "Corrupted document accepted"
        )

    assert sha256_file(target) == before

    return result


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    production_before = production_snapshot()

    fingerprint = SystemFingerprint()
    system_before = fingerprint.generate()

    documents = [
        compile_document(specification)
        for specification in specifications()
    ]

    original = documents[0]

    assert original.fingerprint() == (
        "5482f9c61e44be78bebc19744f6cc368e"
        "7f1f3ad3b2cf70254ae3555dc5fc7dc"
    )

    assert original.content_sha256() == (
        "746f3509cd541f79d3546a9a52219b788"
        "09306f6a9058f64044e794d3893b94e"
    )

    report = {
        "experiment": "EXP 027-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data_origin": "synthetic_test_fixtures",
        "source_verified": False,
        "source_authenticity_claimed": False,
        "network_accessed": False,
        "system_fingerprint": system_before,
        "documents": [],
        "corruption_checks": []
    }

    with tempfile.TemporaryDirectory() as directory:

        workspace = Path(directory)

        knowledge_path = (
            workspace / "scientific_knowledge.db"
        )

        scientific_path = (
            workspace / "scientific_memory.db"
        )

        performance_path = (
            workspace / "performance_memory.db"
        )

        storage = KnowledgeStorage(knowledge_path)

        print("\n=== KNOWLEDGE PERSISTENCE ===")

        assert storage.load(
            "missing_document"
        ) is None

        assert not knowledge_path.exists()

        for document in documents:

            receipt = storage.save(document)

            assert receipt["status"] == "stored"

            assert receipt["document_sha256"] == (
                document.fingerprint()
            )

            assert receipt["content_sha256"] == (
                document.content_sha256()
            )

            report["documents"].append({
                "document": document.to_dict(),
                "receipt": receipt
            })

            print(
                document.document_id,
                "| Stored: PASS"
            )

        print("\n=== IDEMPOTENCE ===")

        with closing(
            sqlite3.connect(knowledge_path)
        ) as conn:

            rows_before = conn.execute(
                """
                SELECT *
                FROM knowledge_documents
                ORDER BY document_id
                """
            ).fetchall()

        for document in documents:

            receipt = storage.save(document)

            assert receipt["status"] == "already_stored"

        with closing(
            sqlite3.connect(knowledge_path)
        ) as conn:

            rows_after = conn.execute(
                """
                SELECT *
                FROM knowledge_documents
                ORDER BY document_id
                """
            ).fetchall()

        assert rows_after == rows_before
        assert len(rows_after) == 4

        report["idempotent_imports"] = 4

        print("Duplicate imports rejected: 4/4")
        print("Stored document count: 4")

        print("\n=== PROVENANCE AND RETRIEVAL ===")

        reopened = KnowledgeStorage(knowledge_path)

        before = sha256_file(knowledge_path)

        for document in documents:

            restored = reopened.load(
                document.document_id
            )

            assert restored == document

            assert restored.fingerprint() == (
                document.fingerprint()
            )

        assert sha256_file(knowledge_path) == before

        assert (
            documents[0].content_sha256()
            == documents[1].content_sha256()
        )

        assert (
            documents[0].fingerprint()
            != documents[1].fingerprint()
        )

        assert (
            documents[0].source_url
            != documents[1].source_url
        )

        assert (
            documents[0].source_url
            == documents[3].source_url
        )

        assert (
            documents[0].fingerprint()
            != documents[3].fingerprint()
        )

        assert "ℏ" in reopened.load(
            "synthetic_unicode"
        ).content

        report["retrieved_documents"] = 4
        report["distinct_provenance_preserved"] = True
        report["unicode_preserved"] = True
        report["separate_revision_preserved"] = True
        report["read_only_retrieval"] = True
        report["original_fingerprint_preserved"] = True

        print("Document retrieval: 4/4")
        print("Distinct provenance: PASS")
        print("Unicode scientific notation: PASS")
        print("Separate document revision: PASS")
        print("Read-only retrieval: PASS")

        print("\n=== IDENTIFIER CONFLICT ===")

        conflicting = compile_document({
            **original.to_dict(),
            "content": "Conflicting replacement content."
        })

        try:

            storage.save(conflicting)

        except ValueError as error:

            assert "identifier conflict" in str(error)

        else:

            raise AssertionError(
                "Identifier conflict accepted"
            )

        assert storage.load(
            original.document_id
        ) == original

        assert sha256_file(knowledge_path) == before

        report["identifier_conflict_rejected"] = True

        print("Existing document protected: PASS")

        print("\n=== CORRUPTION DETECTION ===")

        for column, replacement in (
            ("payload", "{}"),
            ("content_sha256", "0" * 64)
        ):

            result = detect_corruption(
                knowledge_path,
                workspace / f"corrupted_{column}.db",
                original.document_id,
                column,
                replacement
            )

            report["corruption_checks"].append(result)

            print(column, "| Corruption detected: PASS")

        assert sha256_file(knowledge_path) == before

        report["knowledge_integrity"] = (
            verify_sqlite(knowledge_path)
        )

        print("\n=== PERFORMANCE MEMORY RECONSTRUCTION ===")

        performance = PerformanceMemory(
            db_path=performance_path
        )

        importer = ProfileImporter(
            memory=performance
        )

        for name, kind, benchmark in (
            (
                "performance_profile_001.json",
                "device",
                None
            ),
            (
                "cpu_optimization_profile_001.json",
                "cpu_threads",
                None
            ),
            (
                "performance_profile_002.json",
                "device",
                "benchmark_005.json"
            )
        ):

            imported = importer.import_profile(
                ROOT / "results" / name,
                kind,
                (
                    ROOT / "results" / benchmark
                    if benchmark else None
                )
            )

            assert imported["status"] == "imported"

        summary = performance.summary()

        assert summary == {
            "schema_version": 1,
            "profiles": 3,
            "entries": 28,
            "integrity": "ok",
            "foreign_key_errors": 0
        }

        report["performance_memory"] = summary

        performance_before = sha256_file(
            performance_path
        )

        assert sha256_file(knowledge_path) == before

        print("Performance profiles: 3")
        print("Performance entries: 28")
        print("Knowledge memory unchanged: PASS")

        print("\n=== SCIENTIFIC WORKFLOW NON-REGRESSION ===")

        memory = ScientificMemory(
            db_path=scientific_path
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):

            engine = ScientificEngine()

        catalog = engine.module_registry.catalog()

        assert catalog["module_count"] == 5
        assert catalog["task_count"] == 15

        report["catalog"] = catalog

        workflow = execute_archived_workflow(
            engine,
            load_workflow(
                ROOT / "examples/workflows/scientific_dataflow.json"
            )
        )

        assert workflow["status"] == "success"
        assert workflow["completed_steps"] == 3

        assert workflow["workflow_persistence"][
            "status"
        ] == "saved"

        assert workflow["workflow_persistence"][
            "linked_experiments"
        ] == 3

        archive = WorkflowMemory(scientific_path)

        assert archive.load(workflow["run_id"]) == {
            key: value
            for key, value in workflow.items()
            if key != "workflow_persistence"
        }

        assert len(memory.history(limit=100)) == 3
        assert not engine.quantum_engines

        report["workflow_regression"] = workflow

        print("Scientific workflow: 3/3")
        print("Workflow archive: PASS")

        print("\n=== QUANTUM NON-REGRESSION ===")

        quantum = engine.execute(
            "ghz",
            device="GPU",
            qubits=26,
            shots=4096
        )

        assert quantum["status"] == "success", quantum
        assert quantum["validation"]["passed"] is True

        assert quantum["result"]["device"] == "GPU"
        assert quantum["result"]["qubits"] == 26
        assert quantum["result"]["shots"] == 4096
        assert quantum["result"]["correlation_rate"] == 1.0

        assert type(quantum["memory_id"]) is int
        assert "memory_error" not in quantum

        assert len(memory.history(limit=100)) == 4

        report["quantum_regression"] = quantum

        print("GHZ 26 | GPU | 4096 shots | PASS")

        print("\n=== THREE-MEMORY ISOLATION ===")

        assert sha256_file(knowledge_path) == before

        assert sha256_file(performance_path) == (
            performance_before
        )

        report["scientific_memory_integrity"] = (
            verify_sqlite(scientific_path)
        )

        report["performance_memory_integrity"] = (
            verify_sqlite(performance_path)
        )

        report["memory_isolation_verified"] = True

        report["temporary_records"] = {
            "knowledge_documents": 4,
            "performance_profiles": 3,
            "performance_entries": 28,
            "scientific_experiments": 4,
            "archived_workflows": 1
        }

        print("Knowledge memory isolated: PASS")
        print("Performance memory isolated: PASS")
        print("Scientific memory integrity: PASS")

    report["production_memories_unchanged"] = (
        production_snapshot() == production_before
    )

    report["fingerprint_verified"] = (
        fingerprint.generate() == system_before
    )

    report["previous_evidence_unchanged"] = (
        verify_evidence()
    )

    assert report["production_memories_unchanged"]
    assert report["fingerprint_verified"]
    assert report["previous_evidence_unchanged"]

    assert len(report["documents"]) == 4
    assert len(report["corruption_checks"]) == 2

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
    print("Knowledge documents: 4/4")
    print("Document retrieval: 4/4")
    print("Idempotent imports: 4/4")
    print("Corruption detection: 2/2")
    print("Original document fingerprint: PASS")
    print("Identifier conflict protection: PASS")
    print("Scientific workflow regression: PASS")
    print("Quantum GPU regression: PASS")
    print("Three-memory isolation: PASS")
    print("Production databases preserved: PASS")
    print("System fingerprint verification: PASS")
    print("Previous experimental evidence: PASS")
    print("Authenticated external sources: 0")
    print("Report SHA256:", sha256_file(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
