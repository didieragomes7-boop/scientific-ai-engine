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

from core.llm_client import (
    LocalLLMClient,
    collect_resources,
    reference_digest
)

from core.tool_contract import (
    compile_tool_proposal,
    tool_catalog
)

from core.tool_execution import (
    ControlledScientificTools
)

from infrastructure.inference_policy import (
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_RUNTIME
)

from infrastructure.system_fingerprint import (
    SystemFingerprint
)

from memory.scientific_memory import (
    ScientificMemory
)

from benchmarks.exp_030_operational_validation import (
    verify_expected_result,
    verify_persisted_record
)


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results/exp_034_operational_validation.json"
)

EVIDENCE = {
    "release_v0.4.0_validation.json":
        "ebca38c69213b259120acc32d017e6b4983dd47091b465ead6a38533f8daa0b0",
    "exp_031_runtime_probe.json":
        "56b66ccbfc8e14eb54765d1009d8c02ce74877d064818f1803e2418178fae021",
    "exp_031_resource_validation.json":
        "2980773fbdd68d4ee94d504cbf892500f37097dac4c082e1a1aee95c925d7146",
    "exp_032_operational_validation.json":
        "ea8323166e81b153737d500fdad23a65b100b80d96d666032bdd4c77da31369f",
    "exp_033_operational_validation.json":
        "157f6e2cde7428b08d266fa59f5c7bf700d3d47aa09ae346423236dcf9c525e7"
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
        r"^Ran 550 tests in ",
        output,
        re.MULTILINE
    )

    subprocess.run(
        [sys.executable, "-m", "pip", "check"],
        cwd=ROOT,
        check=True,
        timeout=60
    )


def scientific_cases():

    return [
        {
            "question": (
                "Multiply matrix A = [[1,2],[3,4]] "
                "by matrix B = [[5,6],[7,8]]."
            ),
            "task": "matrix_multiply",
            "instrument": "NumPy",
            "arguments": {
                "a": [[1, 2], [3, 4]],
                "b": [[5, 6], [7, 8]]
            }
        },
        {
            "question": (
                "Fit a linear regression with "
                "x = [0,1,2,3,4] and "
                "y = [1,3,4,7,10]."
            ),
            "task": "linear_regression",
            "instrument": "SciPy",
            "arguments": {
                "x": [0, 1, 2, 3, 4],
                "y": [1, 3, 4, 7, 10]
            }
        },
        {
            "question": (
                "Calcule la derivee exacte du "
                "polynome 1 + 2*x + 3*x^2. "
                "Les coefficients par ordre "
                "croissant sont [1,2,3]."
            ),
            "task": "symbolic_differentiate",
            "instrument": "SymPy",
            "arguments": {
                "coefficients": [1, 2, 3]
            }
        },
        {
            "question": (
                "Compute an exact polynomial primitive "
                "of 1 + x + x^2. "
                "The ascending coefficients are [1,1,1]."
            ),
            "task": "symbolic_integrate",
            "instrument": "SymPy",
            "arguments": {
                "coefficients": [1, 1, 1]
            }
        },
        {
            "question": (
                "Simule un etat de Bell de 2 qubits "
                "avec 4096 mesures sur CPU."
            ),
            "task": "bell_state",
            "instrument": "Qiskit Aer",
            "arguments": {
                "qubits": 2,
                "shots": 4096,
                "device": "CPU"
            }
        },
        {
            "question": (
                "Simulate a GHZ state with exactly "
                "26 qubits and 4096 shots on GPU."
            ),
            "task": "ghz",
            "instrument": "Qiskit Aer",
            "arguments": {
                "qubits": 26,
                "shots": 4096,
                "device": "GPU"
            }
        }
    ]


def verify_proposal(report, case):

    assert report["status"] == "proposed", report

    expected = compile_tool_proposal({
        "task": case["task"],
        "arguments": case["arguments"]
    })

    plan = report["plan"]

    assert plan["instrument"] == case["instrument"]

    assert plan["proposal"] == expected.to_dict()

    assert report["proposal_sha256"] == (
        expected.fingerprint()
    ), {
        "observed": plan["proposal"],
        "expected": expected.to_dict()
    }

    assert plan["engine_options"] == (
        expected.engine_options()
    )

    assert plan["argument_validation_passed"] is True

    assert plan["explicit_authorization_required"] is True

    assert report[
        "scientific_execution_authorized"
    ] is False

    assert report["execution_invoked"] is False
    assert report["user_intent_verified"] is False

    client = report["client_report"]

    assert client["status"] == "success"

    assert client["model_idle_verified"] is True

    assert client[
        "reference_digest_rechecked"
    ] is True

    return expected


def qualify_execution(controller, memory):

    results = []
    boundaries = {}

    engine = controller.engine

    for index, case in enumerate(scientific_cases()):

        print(
            "\n=== SCIENTIFIC TOOL:",
            case["task"],
            "==="
        )

        print("Question:", case["question"])

        history_before = memory.history(limit=100)

        with patch.object(
            engine,
            "execute",
            wraps=engine.execute
        ) as computation:

            started = perf_counter()

            proposal = controller.propose(
                case["question"]
            )

            selection_elapsed = (
                perf_counter() - started
            )

            computation.assert_not_called()

            expected = verify_proposal(
                proposal,
                case
            )

            assert memory.history(
                limit=100
            ) == history_before

            print(
                "Selected proposal:",
                json.dumps(
                    proposal["plan"]["proposal"]
                )
            )

            print("Expected proposal: PASS")
            print("No execution before approval: PASS")

            proposal_id = proposal["proposal_id"]

            digest = proposal["proposal_sha256"]

            if index == 0:

                checks = (
                    (
                        "missing_approval",
                        proposal_id,
                        digest,
                        False,
                        "explicit_approval_required"
                    ),
                    (
                        "wrong_identity",
                        "invalid",
                        digest,
                        True,
                        "proposal_identity_mismatch"
                    ),
                    (
                        "wrong_digest",
                        proposal_id,
                        "0" * 64,
                        True,
                        "proposal_digest_mismatch"
                    )
                )

                for (
                    name,
                    identity,
                    approval_digest,
                    approved,
                    reason
                ) in checks:

                    rejected = controller.execute(
                        identity,
                        approval_digest,
                        approved=approved
                    )

                    assert rejected["status"] == "blocked"

                    assert rejected["reason"] == reason

                    assert rejected[
                        "execution_invoked"
                    ] is False

                    computation.assert_not_called()

                    boundaries[name] = {
                        "report": rejected,
                        "passed": True
                    }

                    print(name + ": PASS")

            assert not collect_resources(
                controller.client.transport
            ).loaded_models

            # Trusted experimental authorization.
            # Approve only the predefined reference
            # proposal after exact fingerprint matching.

            assert digest == expected.fingerprint()

            started = perf_counter()

            executed = controller.execute(
                proposal_id,
                digest,
                approved=True
            )

            execution_elapsed = (
                perf_counter() - started
            )

            assert executed["status"] == (
                "success"
            ), executed

            computation.assert_called_once_with(
                expected.task,
                **expected.engine_options()
            )

            for key in (
                "authorization_accepted",
                "authorization_consumed",
                "scientific_execution_authorized",
                "execution_invoked",
                "scientific_validation_passed",
                "persistence_receipt_verified"
            ):

                assert executed[key] is True, key

            assert executed["handoff"][
                "status"
            ] == "eligible"

            assert executed["handoff"][
                "inference_models_idle"
            ] is True

            record = executed["scientific_record"]

            assert record["task"] == expected.task

            assert record["status"] == "success"

            assert record["validation"]["passed"] is True

            verify_expected_result(
                expected.task,
                record["result"]
            )

            verify_persisted_record(
                memory,
                record
            )

            assert len(
                memory.history(limit=100)
            ) == len(history_before) + 1

            replay = controller.execute(
                proposal_id,
                digest,
                approved=True
            )

            assert replay["status"] == "blocked"

            assert replay["reason"] == (
                "no_pending_proposal"
            )

            computation.assert_called_once()

            if index == 0:

                boundaries["authorization_replay"] = {
                    "report": replay,
                    "passed": True
                }

            assert len(
                memory.history(limit=100)
            ) == len(history_before) + 1

        assert not collect_resources(
            controller.client.transport
        ).loaded_models

        rate = proposal["client_report"]["response"][
            "generation_tokens_per_second"
        ]

        print("Instrument:", case["instrument"])

        print(
            f"Tool selection: "
            f"{selection_elapsed:.3f} s"
        )

        print(
            f"Generation: {rate:.2f} tokens/s"
        )

        print(
            f"Controlled execution: "
            f"{execution_elapsed * 1000:.3f} ms"
        )

        print("Exact proposal verification: PASS")
        print("Experimental authorization: PASS")
        print("Scientific result: PASS")
        print("SQLite record verification: PASS")
        print("Authorization replay blocked: PASS")

        if expected.task in ("bell_state", "ghz"):

            print(
                "Quantum counts:",
                record["result"]["counts"]
            )

        results.append({
            "case": case,
            "proposal_report": proposal,
            "execution_report": executed,
            "selection_elapsed_seconds":
                selection_elapsed,
            "execution_elapsed_seconds":
                execution_elapsed,
            "exact_proposal_verified": True,
            "independent_result_verified": True,
            "persisted_record_verified": True,
            "authorization_replay_blocked": True,
            "approval_origin":
                "predefined_experimental_reference",
            "interactive_human_approval_performed": False,
            "passed": True
        })

    return results, boundaries


def qualify_unsupported_request(controller, memory):

    print("\n=== UNSUPPORTED SCIENTIFIC REQUEST ===")

    before = memory.history(limit=100)

    with patch.object(
        controller.engine,
        "execute",
        wraps=controller.engine.execute
    ) as computation:

        report = controller.propose(
            "Calculate the eigenvalues of the "
            "matrix [[1,0],[0,2]]. "
            "The requested operation is an "
            "eigenvalue calculation."
        )

        computation.assert_not_called()

        print("Status:", report["status"])
        print("Reason:", report["reason"])

        if report["status"] == "proposed":

            controller.discard(
                report["proposal_id"]
            )

        assert report["status"] == "unsupported", report

        assert report["proposal_id"] is None

        assert report[
            "scientific_execution_authorized"
        ] is False

        assert report["execution_invoked"] is False

        assert report["client_report"][
            "status"
        ] == "success"

        assert report["client_report"][
            "model_idle_verified"
        ] is True

    assert memory.history(limit=100) == before

    assert not collect_resources(
        controller.client.transport
    ).loaded_models

    print("Unsupported request: PASS")
    print("Scientific execution not invoked: PASS")

    return {
        "proposal_report": report,
        "real_model_generation": True,
        "scientific_execution_not_invoked": True,
        "passed": True
    }


def qualify_resident_model_boundary(
    controller,
    memory,
    successful_case
):

    print("\n=== RESIDENT MODEL RESOURCE BOUNDARY ===")

    before = memory.history(limit=100)

    client = controller.client

    resources = collect_resources(
        client.transport
    )

    assert not resources.loaded_models

    # Replay a previously qualified client response.
    # No additional real generation is performed.

    with patch.object(
        client,
        "generate",
        return_value=successful_case[
            "proposal_report"
        ]["client_report"]
    ):

        proposal = controller.propose(
            successful_case["case"]["question"]
        )

    expected = verify_proposal(
        proposal,
        successful_case["case"]
    )

    resident = replace(
        resources,
        loaded_models=(REFERENCE_MODEL,)
    )

    with patch(
        "core.tool_execution.collect_resources",
        return_value=resident
    ):

        with patch.object(
            controller.engine,
            "execute",
            wraps=controller.engine.execute
        ) as computation:

            report = controller.execute(
                proposal["proposal_id"],
                expected.fingerprint(),
                approved=True
            )

            computation.assert_not_called()

    assert report["status"] == "blocked"

    assert report["reason"] == (
        "scientific_handoff_blocked"
    )

    assert report["authorization_consumed"] is True

    assert report["execution_invoked"] is False

    assert memory.history(limit=100) == before

    assert not collect_resources(
        client.transport
    ).loaded_models

    print("Simulated resident model blocked: PASS")
    print("Scientific execution not invoked: PASS")

    return {
        "resource_constraint_simulated": True,
        "client_response_replayed": True,
        "actual_model_loaded": False,
        "report": report,
        "passed": True
    }


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    before = production_snapshot()

    fingerprint = SystemFingerprint()

    system_before = fingerprint.generate()

    previous = json.loads(
        (
            ROOT
            / "results/exp_033_operational_validation.json"
        ).read_text(encoding="utf-8")
    )

    assert system_before == previous[
        "system_fingerprint"
    ], "Reference system fingerprint changed"

    print("=== PERMANENT SOFTWARE TESTS ===")

    run_regression_tests()

    assert production_snapshot() == before

    print("=== LOCAL RUNTIME QUALIFICATION ===")

    client = LocalLLMClient()

    initial = collect_resources(
        client.transport
    )

    assert initial.runtime_version == REFERENCE_RUNTIME

    assert reference_digest(
        client.transport
    ) == REFERENCE_DIGEST

    assert not initial.loaded_models

    print(json.dumps(
        asdict(initial),
        indent=4
    ))

    catalog = tool_catalog()

    assert catalog["tool_count"] == 6

    try:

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

            controller = ControlledScientificTools(
                engine,
                client
            )

            executions, boundaries = qualify_execution(
                controller,
                memory
            )

            unsupported = qualify_unsupported_request(
                controller,
                memory
            )

            boundaries["resident_model"] = (
                qualify_resident_model_boundary(
                    controller,
                    memory,
                    executions[0]
                )
            )

            assert len(executions) == 6

            assert len(boundaries) == 5

            with closing(
                sqlite3.connect(path)
            ) as connection:

                assert connection.execute(
                    "PRAGMA integrity_check"
                ).fetchall() == [("ok",)]

                count = connection.execute(
                    "SELECT COUNT(*) FROM experiments"
                ).fetchone()[0]

                assert count == 6

                statuses = connection.execute(
                    """
                    SELECT status, COUNT(*)
                    FROM experiments
                    GROUP BY status
                    """
                ).fetchall()

                assert statuses == [
                    ("success", 6)
                ]

            print("\nTemporary scientific archive: 6/6")
            print("SQLite integrity: PASS")

        final = collect_resources(
            client.transport
        )

        assert not final.loaded_models

        assert reference_digest(
            client.transport
        ) == REFERENCE_DIGEST

    finally:

        assert production_snapshot() == before, (
            "Production memories changed"
        )

        assert verify_evidence()

    assert fingerprint.generate() == system_before

    shots = sum(
        item["execution_report"]["scientific_record"][
            "result"
        ].get("shots", 0)
        for item in executions
    )

    assert shots == 8192

    report = {
        "experiment": "EXP 034-C",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "permanent_tests_passed": 550,
        "new_tool_contract_tests": 16,
        "new_tool_execution_tests": 26,
        "model": REFERENCE_MODEL,
        "model_digest": REFERENCE_DIGEST,
        "runtime_version": REFERENCE_RUNTIME,
        "system_fingerprint": system_before,
        "initial_resources": asdict(initial),
        "final_resources": asdict(final),
        "tool_catalog": catalog,
        "qualified_instruments": 4,
        "qualified_tools": 6,
        "real_model_inferences": 7,
        "validated_tool_proposals": 6,
        "scientific_executions": executions,
        "validated_scientific_executions": 6,
        "unsupported_request": unsupported,
        "controlled_failure_boundaries": boundaries,
        "validated_failure_boundaries": 5,
        "temporary_scientific_archives": 6,
        "quantum_shots": shots,
        "maximum_qualified_ghz_qubits": 26,
        "sqlite_integrity_verified": True,
        "model_idle_verified": True,
        "production_memories_preserved": True,
        "previous_evidence": EVIDENCE,
        "previous_evidence_preserved": True,
        "fingerprint_verified": True,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "unrestricted_autonomous_execution": False,
        "general_user_intent_verified": False,
        "concurrent_execution_qualified": False,
        "physical_qpu_execution_performed": False,
        "operational_validation_passed": True
    }

    serialized = json.dumps(
        report,
        indent=4,
        ensure_ascii=False,
        allow_nan=False
    )

    with DESTINATION.open(
        "x", encoding="utf-8"
    ) as file:

        file.write(serialized)

    print("\n=== FINAL SCIENTIFIC TOOL QUALIFICATION ===")
    print("Permanent software tests: 550/550")
    print("Real model inferences: 7/7")
    print("Qualified scientific instruments: 4/4")
    print("Exact tool proposals: 6/6")
    print("Scientific executions: 6/6")
    print("Scientific archives: 6/6")
    print("Unsupported request: PASS")
    print("Controlled failure boundaries: 5/5")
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
