import hashlib
import json
import math
import shutil
import sqlite3
import tempfile

from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine
from infrastructure.system_fingerprint import SystemFingerprint
from memory.scientific_memory import ScientificMemory

from knowledge.context import compile_context, TASK_CONTEXTS
from knowledge.importer import KnowledgeImporter
from knowledge.integration import ContextualScientificEngine
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage


ROOT = Path(__file__).resolve().parents[1]

CORPUS = (
    ROOT / "examples/knowledge/scientific_foundation_001.json"
)

DESTINATION = (
    ROOT / "results/exp_030_operational_validation.json"
)

EXPECTED_BUNDLE_HASH = (
    "e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e"
)

PREVIOUS_EVIDENCE = {
    "exp_027_operational_validation.json":
        "e0495b900fa350a5fd13aef25f5309494623b8d0257efcdcd3e1fa2f0f2453dc",
    "exp_028_operational_validation.json":
        "a6944d834c47cc18dd498a18307cc998a990048958b6f7463e1308d1bb22f476",
    "exp_029_operational_validation.json":
        "57cd9fbbb8aa711d7ee36406befeb7493a7033d2082ea687e84ec056adae6ab9"
}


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


def verify_sqlite(path):

    uri = path.resolve().as_uri() + "?mode=ro"

    with closing(
        sqlite3.connect(uri, uri=True)
    ) as conn:

        assert conn.execute(
            "PRAGMA integrity_check"
        ).fetchall() == [("ok",)]

        assert conn.execute(
            "PRAGMA foreign_key_check"
        ).fetchall() == []

    return "ok"


def scientific_cases():

    return [
        (
            "matrix_multiply",
            "NumPy",
            "numpy_matrix_multiplication_001",
            {
                "task_inputs": {
                    "a": [[1, 2], [3, 4]],
                    "b": [[5, 6], [7, 8]]
                }
            }
        ),
        (
            "linear_regression",
            "SciPy",
            "scipy_linear_regression_001",
            {
                "task_inputs": {
                    "x": [0, 1, 2, 3, 4],
                    "y": [1, 3, 4, 7, 10]
                }
            }
        ),
        (
            "symbolic_differentiate",
            "SymPy",
            "sympy_symbolic_calculus_001",
            {
                "task_inputs": {
                    "coefficients": [1, 2, 3]
                }
            }
        ),
        (
            "symbolic_integrate",
            "SymPy",
            "sympy_symbolic_calculus_001",
            {
                "task_inputs": {
                    "coefficients": [1, 1, 1]
                }
            }
        ),
        (
            "bell_state",
            "Qiskit Aer",
            "ibm_quantum_entanglement_001",
            {
                "device": "CPU",
                "qubits": 2,
                "shots": 4096
            }
        ),
        (
            "ghz",
            "Qiskit Aer",
            "ibm_quantum_entanglement_001",
            {
                "device": "GPU",
                "qubits": 26,
                "shots": 4096
            }
        )
    ]


def verify_expected_result(task, result):

    if task == "matrix_multiply":

        assert result["matrix"] == [
            [19.0, 22.0],
            [43.0, 50.0]
        ]

        assert result["backend"] == "numpy"

    elif task == "linear_regression":

        metrics = result["metrics"]

        for key, expected in (
            ("slope", 2.2),
            ("intercept", 0.6),
            ("r_squared", 0.968),
            ("residual_sum_squares", 1.6)
        ):

            assert math.isclose(
                metrics[key],
                expected,
                rel_tol=1e-12,
                abs_tol=1e-12
            )

        assert result["backend"] == (
            "scipy.stats.linregress"
        )

    elif task == "symbolic_differentiate":

        assert result["coefficients"] == [
            [2, 1],
            [6, 1]
        ]

        assert result["backend"] == "sympy"
        assert result["precision"] == "exact_rational"

    elif task == "symbolic_integrate":

        assert result["coefficients"] == [
            [0, 1],
            [1, 1],
            [1, 2],
            [1, 3]
        ]

        assert result["integration_constant"] == 0
        assert result["backend"] == "sympy"

    elif task in ("bell_state", "ghz"):

        qubits = 2 if task == "bell_state" else 26
        device = "CPU" if task == "bell_state" else "GPU"

        assert result["device"] == device
        assert result["qubits"] == qubits
        assert result["shots"] == 4096

        assert set(result["counts"]) == {
            "0" * qubits,
            "1" * qubits
        }

        assert sum(
            result["counts"].values()
        ) == 4096

        assert result["correlation_rate"] == 1.0

    else:

        raise ValueError(
            "Unexpected qualification task"
        )


def verify_persisted_record(memory, record):

    memory_id = record["memory_id"]

    assert type(memory_id) is int
    assert memory_id > 0

    entries = [
        item
        for item in memory.history(limit=100)
        if item["id"] == memory_id
    ]

    assert len(entries) == 1

    expected = {
        key: value
        for key, value in record.items()
        if key != "memory_id"
    }

    # Compare the actual persisted JSON representation.

    assert entries[0]["record"] == json.loads(
        json.dumps(expected, allow_nan=False)
    )


def qualify_execution(
    integration,
    memory,
    documents,
    task,
    instrument,
    expected_document_id,
    options
):

    start = perf_counter()

    report = integration.execute(
        compile_context({"task": task}),
        **options
    )

    elapsed_ms = (
        perf_counter() - start
    ) * 1000

    assert report["status"] == "success", report
    assert report["instrument"] == instrument

    assert report["execution_invoked"] is True
    assert report["scientific_validation_passed"] is True
    assert report["scientific_record_persisted"] is True

    assert report["reference_role"] == "background_only"
    assert report["references_used_for_validation"] is False
    assert report["source_authentication_performed"] is False

    assert report["reference_count"] == 1

    reference = report["retrieval"]["results"][0]

    original = documents[expected_document_id]

    assert reference["document"] == original.to_dict()

    assert reference["document_sha256"] == (
        original.fingerprint()
    )

    assert reference["content_sha256"] == (
        original.content_sha256()
    )

    record = report["scientific_record"]

    assert record["task"] == task
    assert record["status"] == "success"
    assert record["validation"]["passed"] is True

    verify_expected_result(
        task,
        record["result"]
    )

    verify_persisted_record(
        memory,
        record
    )

    print(
        f"{task:26s} | "
        f"{instrument:12s} | "
        f"{record['result']['device']:3s} | "
        f"{elapsed_ms:.3f} ms | PASS"
    )

    return {
        "task": task,
        "instrument": instrument,
        "expected_result_verified": True,
        "persisted_record_verified": True,
        "reference_integrity_verified": True,
        "elapsed_ms": elapsed_ms,
        "integrated_report": report
    }


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    production_before = production_snapshot()

    corpus_file_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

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

    assert len(documents) == 5

    report = {
        "experiment": "EXP 030-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": system_before,
        "collection_id": bundle.collection_id,
        "bundle_sha256": bundle.fingerprint(),
        "data_origin": "curated_scientific_summaries",
        "source_authentication_performed": False,
        "network_accessed_by_engine": False,
        "references_used_for_validation": False,
        "executions": [],
        "failure_boundaries": {}
    }

    with tempfile.TemporaryDirectory() as directory:

        workspace = Path(directory)

        knowledge_path = (
            workspace / "scientific_knowledge.db"
        )

        scientific_path = (
            workspace / "scientific_memory.db"
        )

        storage = KnowledgeStorage(knowledge_path)

        print("\n=== SCIENTIFIC CORPUS INITIALIZATION ===")

        receipt = KnowledgeImporter(
            storage
        ).import_bundle(bundle)

        assert receipt["stored_count"] == 5
        assert receipt["transaction_committed"] is True

        report["import_receipt"] = receipt

        knowledge_before = checksum(knowledge_path)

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

        integration = ContextualScientificEngine(
            engine,
            KnowledgeRetriever(storage)
        )

        print("Scientific documents: 5/5")
        print("Registered modules: 5")
        print("Registered tasks: 15")

        print("\n=== INTEGRATED SCIENTIFIC EXECUTIONS ===")

        cases = scientific_cases()

        assert {
            case[0] for case in cases
        } == set(TASK_CONTEXTS)

        for case in cases:

            result = qualify_execution(
                integration,
                memory,
                documents,
                *case
            )

            report["executions"].append(result)

            assert checksum(
                knowledge_path
            ) == knowledge_before

        assert len(memory.history(limit=100)) == 6

        instruments = sorted({
            item["instrument"]
            for item in report["executions"]
        })

        assert len(instruments) == 4

        report["qualified_instruments"] = instruments

        report["successful_calculations"] = 6

        report["quantum_shots"] = sum(
            item["integrated_report"]["scientific_record"]
            ["result"].get("shots", 0)
            for item in report["executions"]
        )

        assert report["quantum_shots"] == 8192

        print("\n=== MISSING CONTEXT BOUNDARY ===")

        empty_path = workspace / "empty_knowledge.db"

        scientific_before = checksum(scientific_path)

        blocked = ContextualScientificEngine(
            engine,
            KnowledgeRetriever(
                KnowledgeStorage(empty_path)
            )
        ).execute(
            compile_context({"task": "bell_state"}),
            device="CPU",
            shots=4096
        )

        assert blocked["status"] == "context_unavailable"
        assert blocked["execution_invoked"] is False
        assert blocked["scientific_record"] is None

        assert not empty_path.exists()

        assert checksum(scientific_path) == (
            scientific_before
        )

        report["failure_boundaries"][
            "missing_context"
        ] = blocked

        print("Missing context blocked: PASS")
        print("No scientific record created: PASS")

        print("\n=== CORRUPTED CONTEXT BOUNDARY ===")

        corrupted_path = workspace / "corrupted.db"

        shutil.copy2(
            knowledge_path,
            corrupted_path
        )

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
                    (
                        "{}",
                        "cern_quark_gluon_plasma_001"
                    )
                )

        corrupted_before = checksum(corrupted_path)

        try:

            ContextualScientificEngine(
                engine,
                KnowledgeRetriever(
                    KnowledgeStorage(corrupted_path)
                )
            ).execute(
                compile_context({"task": "bell_state"}),
                device="CPU",
                shots=4096
            )

        except ValueError as error:

            assert "checksum mismatch" in str(error)

            report["failure_boundaries"][
                "corrupted_context"
            ] = {
                "rejected": True,
                "reason": str(error),
                "scientific_memory_unchanged": True
            }

        else:

            raise AssertionError(
                "Corrupted context accepted"
            )

        assert checksum(scientific_path) == (
            scientific_before
        )

        assert checksum(corrupted_path) == (
            corrupted_before
        )

        print("Corrupted context blocked: PASS")
        print("No scientific record created: PASS")

        print("\n=== INVALID CALCULATION BOUNDARY ===")

        failed = integration.execute(
            compile_context({
                "task": "matrix_multiply"
            }),
            task_inputs={
                "a": [[1, 2]],
                "b": [[3]]
            }
        )

        assert failed["status"] == "calculation_failed"

        assert failed["execution_invoked"] is True
        assert failed["reference_count"] == 1

        assert failed["scientific_validation_passed"] is False

        assert failed["scientific_record_persisted"] is True

        assert failed["scientific_record"]["status"] == "error"

        verify_persisted_record(
            memory,
            failed["scientific_record"]
        )

        report["failure_boundaries"][
            "invalid_calculation"
        ] = failed

        print("Invalid matrix dimensions rejected: PASS")
        print("Reference did not override validation: PASS")
        print("Failed calculation archived: PASS")

        print("\n=== PERSISTENCE AND MEMORY ISOLATION ===")

        history = memory.history(limit=100)

        assert len(history) == 7

        assert sum(
            item["record"]["status"] == "success"
            for item in history
        ) == 6

        assert sum(
            item["record"]["status"] == "error"
            for item in history
        ) == 1

        assert checksum(knowledge_path) == knowledge_before

        report["knowledge_read_only_verified"] = True

        report["sqlite_integrity"] = {
            "scientific_memory":
                verify_sqlite(scientific_path),
            "knowledge_memory":
                verify_sqlite(knowledge_path)
        }

        report["temporary_records"] = {
            "knowledge_documents": 5,
            "scientific_experiments": 7,
            "successful_experiments": 6,
            "failed_experiments": 1
        }

        print("Scientific experiment records: 7")
        print("Successful calculations: 6")
        print("Controlled calculation failure: 1")
        print("Knowledge database preserved: PASS")
        print("SQLite integrity: PASS")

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
        checksum(CORPUS) == corpus_file_before
    )

    assert report["production_memories_unchanged"]
    assert report["fingerprint_verified"]
    assert report["previous_evidence_unchanged"]
    assert report["bundle_file_unchanged"]

    assert len(report["executions"]) == 6
    assert len(report["failure_boundaries"]) == 3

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

    print("\n=== FINAL INTEGRATED QUALIFICATION ===")
    print("Contextual scientific calculations: 6/6")
    print("Qualified scientific instruments: 4/4")
    print("Expected scientific results: 6/6")
    print("Documentary reference integrity: 6/6")
    print("Independent scientific validation: 6/6")
    print("Verified scientific archives: 7/7")
    print("Quantum shots: 8192")
    print("Maximum simulated qubits: 26")
    print("Controlled failure boundaries: 3/3")
    print("Knowledge memory read-only: PASS")
    print("Production memories preserved: PASS")
    print("System fingerprint verification: PASS")
    print("Previous experimental evidence: PASS")
    print("Original bundle fingerprint: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
