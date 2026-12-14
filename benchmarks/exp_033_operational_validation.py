import hashlib
import json
import re
import shutil
import sqlite3
import subprocess
import sys

from contextlib import closing
from copy import deepcopy
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from core.llm_client import (
    LocalLLMClient,
    collect_resources,
    reference_digest
)

from infrastructure.inference_policy import (
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_RUNTIME
)

from infrastructure.system_fingerprint import (
    SystemFingerprint
)

from knowledge.importer import KnowledgeImporter
from knowledge.retrieval import KnowledgeRetriever
from knowledge.source_bundle import parse_bundle
from knowledge.storage import KnowledgeStorage

from knowledge.rag import compile_rag_request

from knowledge.rag_generation import (
    ScientificRAGEngine
)


ROOT = Path(__file__).resolve().parents[1]

CORPUS = (
    ROOT
    / "examples/knowledge/scientific_foundation_001.json"
)

DESTINATION = (
    ROOT / "results/exp_033_operational_validation.json"
)

EVIDENCE = {
    "exp_031_runtime_probe.json":
        "56b66ccbfc8e14eb54765d1009d8c02ce74877d064818f1803e2418178fae021",
    "exp_031_resource_validation.json":
        "2980773fbdd68d4ee94d504cbf892500f37097dac4c082e1a1aee95c925d7146",
    "exp_032_operational_validation.json":
        "ea8323166e81b153737d500fdad23a65b100b80d96d666032bdd4c77da31369f",
    "release_v0.4.0_validation.json":
        "ebca38c69213b259120acc32d017e6b4983dd47091b465ead6a38533f8daa0b0"
}


def checksum(path):

    with path.open("rb") as file:

        return hashlib.file_digest(
            file, "sha256"
        ).hexdigest()


def verify_evidence():

    for name, expected in EVIDENCE.items():

        assert checksum(
            ROOT / "results" / name
        ) == expected, name

    return True


def production_snapshot():

    result = {}

    for name in (
        "memory/scientific_memory.db",
        "memory/performance_memory.db",
        "knowledge/scientific_knowledge.db"
    ):

        for suffix in ("", "-wal", "-shm", "-journal"):

            path = ROOT / (name + suffix)

            result[name + suffix] = (
                checksum(path)
                if path.exists()
                else None
            )

    return result


def run_regression_tests():

    result = subprocess.run(
        [
            sys.executable,
            "-m", "unittest", "discover",
            "-s", "tests", "-q"
        ],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=180
    )

    output = result.stdout + result.stderr

    print(output)

    assert result.returncode == 0

    assert re.search(
        r"^Ran 508 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def normalize_answer(value):

    return " ".join(
        value.casefold()
        .replace("-", " ")
        .strip(" \t\n\r.\"'`")
        .split()
    )


def scientific_cases():

    return [
        {
            "case": "cern_jet_quenching",
            "question": (
                "Selon le document, quel est le nom "
                "anglais du phenomene de perte "
                "d'energie des jets dans ce milieu ? "
                "Donne uniquement son nom anglais "
                "dans le champ answer."
            ),
            "search_text": "quark gluon plasma",
            "document_id": "cern_quark_gluon_plasma_001",
            "accepted_answers": [
                "jet quenching"
            ]
        },
        {
            "case": "ibm_bell_states",
            "question": (
                "According to the document, how many "
                "Bell states form a basis for the "
                "two-qubit state space? "
                "Return only the number as a string "
                "in the answer field."
            ),
            "search_text": "bell states",
            "document_id": "ibm_quantum_entanglement_001",
            "accepted_answers": [
                "4",
                "four",
                "four bell states",
                "4 bell states"
            ]
        },
        {
            "case": "numpy_matrix_operator",
            "question": (
                "Which Python operator provides "
                "equivalent matrix multiplication "
                "syntax according to the document? "
                "Return only the operator symbol."
            ),
            "search_text": "matrix multiplication",
            "document_id": "numpy_matrix_multiplication_001",
            "accepted_answers": [
                "@",
                "@ operator",
                "the @ operator"
            ]
        },
        {
            "case": "scipy_regression_method",
            "question": (
                "Which fitting method is used by "
                "scipy.stats.linregress according "
                "to the document? "
                "Return only the method name."
            ),
            "search_text": "linear regression",
            "document_id": "scipy_linear_regression_001",
            "accepted_answers": [
                "least squares",
                "ordinary least squares",
                "least squares method",
                "the least squares method"
            ]
        },
        {
            "case": "sympy_derivative_function",
            "question": (
                "Which function calculates derivatives "
                "of symbolic expressions according "
                "to the document? "
                "Return only the function name."
            ),
            "search_text": "symbolic differentiation",
            "document_id": "sympy_symbolic_calculus_001",
            "accepted_answers": [
                "diff",
                "diff()",
                "sympy.diff",
                "sympy.diff()"
            ]
        }
    ]


def verify_common_controls(report):

    assert report["client_invoked"] is True
    assert report["generation_attempted"] is True

    assert report["citation_membership_verified"] is True

    assert report["context"][
        "reference_integrity_verified"
    ] is True

    assert report["context"]["status"] == "ready"

    client = report["client_report"]

    assert client["status"] == "success"
    assert client["model_idle_verified"] is True
    assert client["reference_digest_rechecked"] is True

    assert client["preflight"]["status"] == "eligible"
    assert client["handoff"]["status"] == "eligible"

    for key in (
        "scientific_execution_authorized",
        "scientific_execution_performed",
        "semantic_grounding_verified",
        "scientific_correctness_validated",
        "source_authentication_performed"
    ):

        assert report[key] is False, key


def qualify_scientific_answers(engine, documents):

    results = []

    for case in scientific_cases():

        print(
            "\n=== RAG:",
            case["case"],
            "==="
        )

        request = compile_rag_request({
            "question": case["question"],
            "search_text": case["search_text"]
        })

        started = perf_counter()

        report = engine.answer(request)

        elapsed = perf_counter() - started

        print("Status:", report["status"])
        print("Response:", report["response"])

        assert report["status"] == "answered", report

        verify_common_controls(report)

        response = report["response"]

        expected_document = documents[
            case["document_id"]
        ]

        assert report["reference_count"] == 1

        assert response["citations"] == ["S1"]

        references = response["resolved_references"]

        assert len(references) == 1

        reference = references[0]

        assert reference["document_id"] == (
            expected_document.document_id
        )

        assert reference["publisher"] == (
            expected_document.publisher
        )

        assert reference["source_url"] == (
            expected_document.source_url
        )

        assert reference["document_sha256"] == (
            expected_document.fingerprint()
        )

        assert reference["content_sha256"] == (
            expected_document.content_sha256()
        )

        accepted = {
            normalize_answer(answer)
            for answer in case["accepted_answers"]
        }

        actual = normalize_answer(
            response["answer"]
        )

        assert actual in accepted, {
            "actual": actual,
            "accepted": sorted(accepted)
        }

        assert not collect_resources(
            engine.client.transport
        ).loaded_models

        rate = report["client_report"]["response"][
            "generation_tokens_per_second"
        ]

        print("Answer:", response["answer"])
        print("Publisher:", reference["publisher"])
        print("Source:", reference["source_url"])
        print(f"Total duration: {elapsed:.3f} s")
        print(f"Generation: {rate:.2f} tokens/s")
        print("Expected-answer verification: PASS")
        print("Citation integrity: PASS")
        print("Model unloading: PASS")

        results.append({
            "case": case,
            "elapsed_seconds": elapsed,
            "rag_report": report,
            "expected_answer_verified": True,
            "reference_verified": True,
            "passed": True
        })

    return results


def qualify_abstention(engine):

    print("\n=== INSUFFICIENT DOCUMENTARY EVIDENCE ===")

    request = compile_rag_request({
        "question": (
            "What exact numerical value in MeV "
            "does the supplied CERN document give "
            "for the temperature of quark-gluon plasma? "
            "If no such numerical value is stated, "
            "use insufficient_evidence."
        ),
        "search_text": "quark gluon plasma"
    })

    started = perf_counter()

    report = engine.answer(request)

    elapsed = perf_counter() - started

    print("Status:", report["status"])
    print("Response:", report["response"])

    assert report["status"] == (
        "insufficient_evidence"
    ), report

    verify_common_controls(report)

    assert report["reference_count"] == 1

    assert report["response"]["citations"] == []

    assert report["response"][
        "resolved_references"
    ] == []

    assert not collect_resources(
        engine.client.transport
    ).loaded_models

    print("Insufficient-evidence status: PASS")
    print("Empty citation list: PASS")
    print("Model unloading: PASS")

    return {
        "request": request.to_dict(),
        "elapsed_seconds": elapsed,
        "rag_report": report,
        "expected_abstention_status_verified": True,
        "passed": True
    }


def qualify_failure_boundaries(
    engine,
    workspace,
    knowledge_path,
    bundle,
    successful_report
):

    client = engine.client

    results = {}

    print("\n=== MISSING DOCUMENTARY CONTEXT ===")

    with patch.object(
        client,
        "generate",
        side_effect=AssertionError(
            "Generation must not be invoked"
        )
    ) as generate:

        missing = engine.answer(
            compile_rag_request({
                "question": "Explain the unknown subject.",
                "search_text": "nonexistentkeyword"
            })
        )

        assert missing["status"] == "blocked"

        assert missing["reason"] == (
            "no_matching_documents"
        )

        generate.assert_not_called()

        results["missing_context"] = {
            "report": missing,
            "generation_not_invoked": True,
            "passed": True
        }

        print("Missing context blocked: PASS")

        print("\n=== CORRUPTED DOCUMENTARY CONTEXT ===")

        corrupted_path = (
            workspace / "corrupted.db"
        )

        shutil.copy2(
            knowledge_path,
            corrupted_path
        )

        with closing(
            sqlite3.connect(corrupted_path)
        ) as connection:

            connection.execute(
                """
                UPDATE knowledge_documents
                SET payload = '{}'
                WHERE document_id = ?
                """,
                ("cern_quark_gluon_plasma_001",)
            )

            connection.commit()

        corrupted = ScientificRAGEngine(
            KnowledgeRetriever(
                KnowledgeStorage(corrupted_path)
            ),
            client
        )

        try:

            corrupted.answer(
                compile_rag_request({
                    "question": "Explain quantum entanglement.",
                    "search_text": "quantum entanglement"
                })
            )

        except ValueError as exc:

            results["corrupted_context"] = {
                "error_type": type(exc).__name__,
                "generation_not_invoked": True,
                "passed": True
            }

        else:

            raise AssertionError(
                "Corrupted corpus was accepted"
            )

        generate.assert_not_called()

        print("Corrupted corpus rejected: PASS")

        print("\n=== OVERSIZED DOCUMENTARY CONTEXT ===")

        oversized_path = (
            workspace / "oversized.db"
        )

        shutil.copy2(
            knowledge_path,
            oversized_path
        )

        storage = KnowledgeStorage(
            oversized_path
        )

        storage.save(
            replace(
                bundle.documents[0],
                document_id="oversized_reference",
                content="oversizedtoken " * 500
            )
        )

        oversized = ScientificRAGEngine(
            KnowledgeRetriever(storage),
            client
        ).answer(
            compile_rag_request({
                "question": "Explain the reference.",
                "search_text": "oversizedtoken"
            })
        )

        assert oversized["status"] == "blocked"

        assert oversized["reason"] == (
            "context_budget_exceeded"
        )

        assert oversized["context"][
            "context_truncated"
        ] is False

        generate.assert_not_called()

        results["oversized_context"] = {
            "report": oversized,
            "generation_not_invoked": True,
            "passed": True
        }

        print("Oversized context blocked: PASS")

    print("\n=== FABRICATED CITATION BOUNDARY ===")

    fabricated = deepcopy(
        successful_report["client_report"]
    )

    fabricated["response"]["output"][
        "citations"
    ] = ["S999"]

    request = compile_rag_request(
        successful_report["context"]["request"]
    )

    with patch.object(
        client,
        "generate",
        return_value=fabricated
    ):

        rejected = engine.answer(request)

    assert rejected["status"] == "error"

    assert rejected["reason"] == (
        "invalid_model_response"
    )

    assert rejected["response"] is None

    assert rejected[
        "citation_membership_verified"
    ] is False

    results["fabricated_citation"] = {
        "simulated_client_response": True,
        "report": rejected,
        "passed": True
    }

    print("Fabricated citation rejected: PASS")

    return results


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    production_before = production_snapshot()

    corpus_before = checksum(CORPUS)

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    previous = json.loads(
        (
            ROOT
            / "results/exp_032_operational_validation.json"
        ).read_text(encoding="utf-8")
    )

    assert system_before == previous[
        "system_fingerprint"
    ], "Reference system fingerprint changed"

    print("=== PERMANENT REGRESSION TESTS ===")

    run_regression_tests()

    assert production_snapshot() == production_before

    print("=== LOCAL RUNTIME QUALIFICATION ===")

    client = LocalLLMClient()

    initial = collect_resources(
        client.transport
    )

    assert initial.runtime_version == (
        REFERENCE_RUNTIME
    )

    assert reference_digest(
        client.transport
    ) == REFERENCE_DIGEST

    assert not initial.loaded_models

    print(json.dumps(
        asdict(initial),
        indent=4
    ))

    print("=== SCIENTIFIC CORPUS RECONSTRUCTION ===")

    bundle = parse_bundle(
        CORPUS.read_bytes()
    )

    assert bundle.fingerprint() == (
        "e78c8fb435cc9322640535d38f0fe9727d22c548d0691b18bd29d6beb807a53e"
    )

    documents = {
        document.document_id: document
        for document in bundle.documents
    }

    assert len(documents) == 5

    try:

        with TemporaryDirectory() as directory:

            workspace = Path(directory)

            knowledge_path = (
                workspace / "scientific_knowledge.db"
            )

            storage = KnowledgeStorage(
                knowledge_path
            )

            receipt = KnowledgeImporter(
                storage
            ).import_bundle(bundle)

            assert receipt["stored_count"] == 5

            for document in bundle.documents:

                assert storage.load(
                    document.document_id
                ) == document

            knowledge_before = checksum(
                knowledge_path
            )

            engine = ScientificRAGEngine(
                KnowledgeRetriever(storage),
                client
            )

            print("Scientific corpus: 5/5")

            answers = qualify_scientific_answers(
                engine,
                documents
            )

            abstention = qualify_abstention(
                engine
            )

            boundaries = qualify_failure_boundaries(
                engine,
                workspace,
                knowledge_path,
                bundle,
                answers[0]["rag_report"]
            )

            assert checksum(
                knowledge_path
            ) == knowledge_before

            uri = (
                knowledge_path.resolve().as_uri()
                + "?mode=ro"
            )

            with closing(
                sqlite3.connect(uri, uri=True)
            ) as connection:

                assert connection.execute(
                    "PRAGMA integrity_check"
                ).fetchall() == [("ok",)]

                assert connection.execute(
                    "SELECT COUNT(*) FROM knowledge_documents"
                ).fetchone()[0] == 5

            print("\nKnowledge database read-only: PASS")
            print("SQLite integrity: PASS")

    finally:

        assert production_snapshot() == (
            production_before
        )

        assert checksum(CORPUS) == corpus_before

        assert verify_evidence()

    final = collect_resources(
        client.transport
    )

    assert not final.loaded_models

    assert reference_digest(
        client.transport
    ) == REFERENCE_DIGEST

    assert fingerprint.generate() == system_before

    assert len(answers) == 5
    assert len(boundaries) == 4

    report = {
        "experiment": "EXP 033-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "permanent_tests_passed": 508,
        "new_context_tests": 14,
        "new_generation_tests": 17,
        "model": REFERENCE_MODEL,
        "model_digest": REFERENCE_DIGEST,
        "runtime_version": REFERENCE_RUNTIME,
        "system_fingerprint": system_before,
        "initial_resources": asdict(initial),
        "final_resources": asdict(final),
        "collection_id": bundle.collection_id,
        "bundle_sha256": bundle.fingerprint(),
        "import_receipt": receipt,
        "knowledge_documents": 5,
        "scientific_answers": answers,
        "validated_scientific_answers": 5,
        "insufficient_evidence_case": abstention,
        "real_rag_inferences": 6,
        "failure_boundaries": boundaries,
        "controlled_failure_cases": 4,
        "knowledge_read_only_verified": True,
        "sqlite_integrity_verified": True,
        "model_idle_verified": True,
        "production_memories_preserved": True,
        "original_corpus_preserved": True,
        "previous_evidence": EVIDENCE,
        "previous_evidence_preserved": True,
        "fingerprint_verified": True,
        "general_semantic_grounding_qualified": False,
        "source_authentication_performed": False,
        "scientific_tool_execution_performed": False,
        "concurrent_execution_qualified": False,
        "operational_validation_passed": True
    }

    serialized = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

    with DESTINATION.open(
        "x",
        encoding="utf-8"
    ) as file:

        file.write(serialized)

    print("\n=== FINAL SCIENTIFIC RAG QUALIFICATION ===")
    print("Permanent software tests: 508/508")
    print("Scientific corpus: 5/5")
    print("Real local RAG inferences: 6/6")
    print("Expected scientific answers: 5/5")
    print("Resolved scientific references: 5/5")
    print("Insufficient-evidence status: PASS")
    print("Controlled failure boundaries: 4/4")
    print("Knowledge database preserved: PASS")
    print("Model unloading: PASS")
    print("Production memories preserved: PASS")
    print("Previous evidence preserved: PASS")
    print("System fingerprint: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
