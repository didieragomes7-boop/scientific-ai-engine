import hashlib
import json
import re
import sqlite3
import subprocess
import sys

from contextlib import closing
from dataclasses import asdict, replace
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine

from core.llm_contract import compile_request

from core.llm_client import (
    LocalLLMClient,
    OllamaTransport,
    collect_resources,
    reference_digest
)

from infrastructure.inference_policy import (
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_RUNTIME,
    plan_scientific_handoff
)

from infrastructure.system_fingerprint import (
    SystemFingerprint
)

from memory.scientific_memory import (
    ScientificMemory
)


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results/exp_032_operational_validation.json"
)

EVIDENCE = {
    "exp_031_runtime_probe.json":
        "56b66ccbfc8e14eb54765d1009d8c02ce74877d064818f1803e2418178fae021",
    "exp_031_resource_validation.json":
        "2980773fbdd68d4ee94d504cbf892500f37097dac4c082e1a1aee95c925d7146",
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


def memory_snapshot():

    result = {}

    for name in (
        "memory/scientific_memory.db",
        "memory/performance_memory.db",
        "knowledge/scientific_knowledge.db"
    ):

        for suffix in (
            "", "-wal", "-shm", "-journal"
        ):

            path = ROOT / (name + suffix)

            result[name + suffix] = (
                checksum(path)
                if path.exists()
                else None
            )

    return result


def regression_tests():

    process = subprocess.run(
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

    output = process.stdout + process.stderr

    print(output)

    assert process.returncode == 0

    assert re.search(
        r"^Ran 477 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def verify_answer(output, expected):

    assert type(output) is dict

    assert set(output) == set(expected)

    if "answer" in expected:

        assert type(output["answer"]) is int
        assert output == expected

    elif "outcomes" in expected:

        outcomes = output["outcomes"]

        assert type(outcomes) is list
        assert len(outcomes) == 2
        assert all(
            type(item) is str
            for item in outcomes
        )

        assert sorted(outcomes) == sorted(
            expected["outcomes"]
        )

    else:

        raise ValueError(
            "Unsupported qualification case"
        )


def qualify_inference(client):

    cases = [
        (
            "english_arithmetic",
            "Calculate 12 times 9. "
            "Return only a JSON object "
            "with the integer field answer.",
            {"answer": 108}
        ),
        (
            "french_linear_algebra",
            "Calcule le produit scalaire des "
            "vecteurs (3, 2) et (4, 5). "
            "Retourne uniquement un objet JSON "
            "avec le champ entier answer.",
            {"answer": 22}
        ),
        (
            "quantum_bell_support",
            "Start with two qubits in state |00>. "
            "Apply a Hadamard gate to qubit 0 "
            "and then a CNOT with qubit 0 as control "
            "and qubit 1 as target. "
            "Which two computational basis outcomes "
            "have nonzero probability in an ideal "
            "measurement? Return only a JSON object "
            "with the field outcomes containing "
            "a list of two binary strings.",
            {"outcomes": ["00", "11"]}
        )
    ]

    results = []

    for name, prompt, expected in cases:

        print(f"\n=== INFERENCE: {name} ===")

        request = compile_request({
            "prompt": prompt,
            "system": "Return only a valid JSON object.",
            "max_output_tokens": 128
        })

        started = perf_counter()

        report = client.generate(request)

        elapsed = perf_counter() - started

        assert report["status"] == "success", report

        assert report["preflight"]["status"] == "eligible"

        assert report["generation_attempted"] is True
        assert report["generation_completed"] is True

        assert report["model_idle_verified"] is True

        assert report[
            "reference_digest_rechecked"
        ] is True

        assert report["handoff"]["status"] == "eligible"

        assert report[
            "scientific_execution_authorized"
        ] is False

        assert report[
            "scientific_execution_performed"
        ] is False

        response = report["response"]

        assert response["structure_validated"] is True

        assert response[
            "scientific_correctness_validated"
        ] is False

        verify_answer(
            response["output"],
            expected
        )

        assert not collect_resources(
            client.transport
        ).loaded_models

        rate = response[
            "generation_tokens_per_second"
        ]

        print("Output:", response["output"])
        print("Expected:", expected)
        print(f"Total duration: {elapsed:.3f} s")
        print(f"Generation: {rate:.2f} tokens/s")
        print("Structured response: PASS")
        print("Independent answer check: PASS")
        print("Model unloading: PASS")

        results.append({
            "case": name,
            "request": request.to_dict(),
            "expected": expected,
            "elapsed_seconds": elapsed,
            "client_report": report,
            "expected_answer_verified": True,
            "passed": True
        })

    return results


def qualify_resource_refusal(transport):

    def constrained_reader(active_transport):

        actual = collect_resources(
            active_transport
        )

        return replace(
            actual,
            gpu_free_mib=5557
        )

    client = LocalLLMClient(
        transport=transport,
        resource_reader=constrained_reader
    )

    request = compile_request({
        "prompt": "Return an integer answer as JSON."
    })

    with patch.object(
        transport,
        "generate",
        side_effect=AssertionError(
            "Blocked generation must not execute"
        )
    ) as generation:

        report = client.generate(request)

        generation.assert_not_called()

    assert report["status"] == "blocked"

    assert "insufficient_free_vram" in (
        report["preflight"]["reasons"]
    )

    assert report["generation_attempted"] is False

    assert report["response"] is None

    assert not collect_resources(
        transport
    ).loaded_models

    print("Simulated free VRAM: 5557 MiB")
    print("Required free VRAM: 5558 MiB")
    print("Inference request blocked: PASS")
    print("Generation endpoint not invoked: PASS")

    return {
        "resource_constraint_simulated": True,
        "actual_gpu_memory_modified": False,
        "generation_endpoint_not_invoked": True,
        "client_report": report,
        "passed": True
    }


def qualify_scientific_execution(transport):

    results = []

    with TemporaryDirectory() as directory:

        path = (
            Path(directory)
            / "scientific_memory.db"
        )

        memory = ScientificMemory(
            db_path=path
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):

            engine = ScientificEngine()

        assert engine.memory is memory

        for task, qubits in (
            ("bell_state", 2),
            ("ghz", 26)
        ):

            resources = collect_resources(
                transport
            )

            handoff = plan_scientific_handoff(
                resources
            )

            assert handoff["status"] == "eligible"

            assert handoff[
                "scientific_resource_check_required"
            ] is True

            started = perf_counter()

            record = engine.execute(
                task,
                device="GPU",
                qubits=qubits,
                shots=4096
            )

            elapsed = perf_counter() - started

            assert record["status"] == "success", record

            assert record["validation"]["passed"] is True

            result = record["result"]

            assert result["device"] == "GPU"
            assert result["qubits"] == qubits
            assert result["shots"] == 4096

            assert set(result["counts"]) == {
                "0" * qubits,
                "1" * qubits
            }

            assert sum(
                result["counts"].values()
            ) == 4096

            memory_id = record["memory_id"]

            assert type(memory_id) is int
            assert memory_id > 0

            matching = [
                item
                for item in memory.history(limit=10)
                if item["id"] == memory_id
            ]

            assert len(matching) == 1

            expected_record = {
                key: value
                for key, value in record.items()
                if key != "memory_id"
            }

            assert matching[0]["record"] == json.loads(
                json.dumps(
                    expected_record,
                    allow_nan=False
                )
            )

            results.append({
                "task": task,
                "qubits": qubits,
                "elapsed_seconds": elapsed,
                "handoff": handoff,
                "scientific_record": record,
                "persisted_record_verified": True,
                "passed": True
            })

            print(
                f"{task:16s} | "
                f"{qubits:2d} qubits | "
                f"GPU | "
                f"{elapsed * 1000:.3f} ms | PASS"
            )

            print("Independent scientific validation: PASS")
            print("Temporary scientific archive: PASS")

        with closing(
            sqlite3.connect(path)
        ) as connection:

            assert connection.execute(
                "PRAGMA integrity_check"
            ).fetchall() == [("ok",)]

            count = connection.execute(
                "SELECT COUNT(*) FROM experiments"
            ).fetchone()[0]

        assert count == 2

        print("Temporary SQLite integrity: PASS")

    return results


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    before = memory_snapshot()

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    probe = json.loads(
        (
            ROOT
            / "results/exp_031_runtime_probe.json"
        ).read_text(encoding="utf-8")
    )

    assert system_before == probe[
        "system_fingerprint"
    ], "Reference system fingerprint changed"

    print("=== PERMANENT REGRESSION TESTS ===")

    regression_tests()

    assert memory_snapshot() == before

    transport = OllamaTransport()

    client = LocalLLMClient(
        transport=transport
    )

    print("=== REFERENCE RUNTIME INVENTORY ===")

    initial = collect_resources(transport)

    assert initial.runtime_version == REFERENCE_RUNTIME

    assert reference_digest(
        transport
    ) == REFERENCE_DIGEST

    assert not initial.loaded_models

    print(json.dumps(
        asdict(initial),
        indent=4
    ))

    try:

        print("=== REAL LOCAL LLM INFERENCES ===")

        inferences = qualify_inference(client)

        print("\n=== CONTROLLED RESOURCE REFUSAL ===")

        refusal = qualify_resource_refusal(
            transport
        )

        print("\n=== QUANTUM GPU EXECUTION AFTER LLM ===")

        scientific = qualify_scientific_execution(
            transport
        )

        final_resources = collect_resources(
            transport
        )

        assert not final_resources.loaded_models

        assert reference_digest(
            transport
        ) == REFERENCE_DIGEST

    finally:

        assert memory_snapshot() == before, (
            "Production scientific memories changed"
        )

        assert verify_evidence()

    assert fingerprint.generate() == system_before

    assert len(inferences) == 3
    assert len(scientific) == 2

    report = {
        "experiment": "EXP 032-C",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "permanent_tests_passed": 477,
        "new_contract_tests": 14,
        "new_client_tests": 16,
        "runtime_version": REFERENCE_RUNTIME,
        "model": REFERENCE_MODEL,
        "model_digest": REFERENCE_DIGEST,
        "system_fingerprint": system_before,
        "initial_resources": asdict(initial),
        "final_resources": asdict(final_resources),
        "inferences": inferences,
        "validated_inference_cases": 3,
        "controlled_resource_refusal": refusal,
        "scientific_executions": scientific,
        "validated_scientific_executions": 2,
        "maximum_qualified_ghz_qubits": 26,
        "quantum_shots": 8192,
        "temporary_scientific_archives": 2,
        "model_idle_verified_after_each_inference": True,
        "production_memories_preserved": True,
        "previous_evidence": EVIDENCE,
        "previous_evidence_preserved": True,
        "fingerprint_verified": True,
        "scientific_tool_execution_by_llm": False,
        "concurrent_execution_qualified": False,
        "operational_validation_passed": True
    }

    with DESTINATION.open(
        "x", encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
            allow_nan=False
        )

    print("\n=== FINAL OPERATIONAL QUALIFICATION ===")
    print("Permanent software tests: 477/477")
    print("Real structured LLM inferences: 3/3")
    print("Controlled resource refusal: PASS")
    print("Scientific GPU executions: 2/2")
    print("Scientific archives: 2/2")
    print("Quantum shots: 8192")
    print("Maximum qualified GHZ qubits: 26")
    print("Model unloading: PASS")
    print("Production memories preserved: PASS")
    print("Previous evidence preserved: PASS")
    print("System fingerprint: PASS")
    print("Report SHA256:", checksum(DESTINATION))
    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
