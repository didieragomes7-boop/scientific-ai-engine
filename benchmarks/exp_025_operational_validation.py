import hashlib
import json
import math
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from core.workflow import compile_workflow
from core.workflow_executor import execute_workflow
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_025_operational_validation.json"
)

PREVIOUS_EVIDENCE = {
    "exp_021_operational_validation.json":
        "76ac344d7cae6b7db266ed93d6a4c19bec926ae44d272b0dabde9babc50a0f94",
    "exp_022_operational_validation.json":
        "47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e",
    "exp_023_operational_validation.json":
        "97201c0c1affeeecd018b5f5e52ee47e9d69670a1a2409231aec8ec2b7d25f85",
    "exp_024_operational_validation.json":
        "0d713a734bde5ea72595604439101fd3caf25b02e768069c265b40f6657f3be3"
}


def verify_evidence():

    return all(
        hashlib.sha256(
            (ROOT / "results" / name).read_bytes()
        ).hexdigest() == expected
        for name, expected in PREVIOUS_EVIDENCE.items()
    )


def reference(step, path):

    return {
        "$ref": {
            "step": step,
            "path": path
        }
    }


def dependent_workflow():

    return {
        "schema_version": 1,
        "workflow_id": "scientific_dataflow",
        "steps": [
            {
                "id": "matrix",
                "task": "matrix_multiply",
                "inputs": {
                    "a": [[1]],
                    "b": [[0, 1, 2, 3, 4]]
                }
            },
            {
                "id": "regression",
                "task": "linear_regression",
                "inputs": {
                    "x": reference(
                        "matrix",
                        ["matrix", 0]
                    ),
                    "y": [1, 3, 4, 7, 10]
                }
            },
            {
                "id": "residual_analysis",
                "task": "descriptive_statistics",
                "inputs": {
                    "values": reference(
                        "regression",
                        ["metrics", "residuals"]
                    )
                }
            }
        ]
    }


def original_workflow():

    return {
        "schema_version": 1,
        "workflow_id": "optical_calibration",
        "steps": [
            {
                "id": "statistics",
                "task": "descriptive_statistics",
                "inputs": {
                    "values": [98, 99, 100, 101, 102]
                }
            },
            {
                "id": "calibration",
                "task": "linear_regression",
                "inputs": {
                    "x": [0, 1, 2, 3, 4],
                    "y": [1, 3, 4, 7, 10]
                }
            },
            {
                "id": "primitive",
                "task": "symbolic_integrate",
                "inputs": {
                    "coefficients": [0, 0, 1]
                }
            }
        ]
    }


def close(actual, expected):

    assert math.isclose(
        actual,
        expected,
        rel_tol=1e-12,
        abs_tol=1e-12
    ), (actual, expected)


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    fingerprint = SystemFingerprint()
    before = fingerprint.generate()

    report = {
        "experiment": "EXP 025-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "workflows": [],
        "rejected_contracts": []
    }

    with tempfile.TemporaryDirectory() as directory:

        memory = ScientificMemory(
            db_path=Path(directory) / "workflow.db"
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

        def run(specification):

            execution = execute_workflow(
                engine,
                specification
            )

            stored = {
                entry["id"]: entry["record"]
                for entry in memory.history(limit=100)
            }

            for step in execution["steps"]:

                if "record" not in step:

                    continue

                record = step["record"]

                expected = {
                    key: value
                    for key, value in record.items()
                    if key != "memory_id"
                }

                assert stored[record["memory_id"]] == expected

            json.dumps(execution, allow_nan=False)

            report["workflows"].append(execution)

            return execution

        print("\n=== ORIGINAL WORKFLOW REGRESSION ===")

        original = run(original_workflow())

        assert original["status"] == "success"
        assert original["completed_steps"] == 3

        assert original["workflow_fingerprint"] == (
            "6cd7797e5ff3d627022c61a9b5e7c2274"
            "1f13258e79a3f97098fc3482e4a591d"
        )

        assert original["steps"][2]["record"]["result"][
            "coefficients"
        ][-1] == [1, 3]

        report["original_fingerprint_preserved"] = True

        print("Original workflow: 3/3")
        print("Original fingerprint: PASS")

        print("\n=== DEPENDENT WORKFLOW ===")

        chained = run(dependent_workflow())

        assert chained["status"] == "success", chained
        assert chained["completed_steps"] == 3

        matrix, regression, analysis = chained["steps"]

        assert regression["resolved_inputs"]["x"] == (
            matrix["record"]["result"]["matrix"][0]
        )

        fit = regression["record"]["result"]["metrics"]

        assert analysis["resolved_inputs"]["values"] == (
            fit["residuals"]
        )

        stats = analysis["record"]["result"]["statistics"]

        close(fit["slope"], 2.2)
        close(fit["r_squared"], 0.968)
        close(stats["mean"], 0)
        close(stats["sample_variance"], 0.4)

        close(
            stats["population_variance"],
            fit["rmse"]**2
        )

        report["validated_transfers"] = 2

        report["cross_validation"] = {
            "residual_mean": stats["mean"],
            "sample_variance": stats["sample_variance"],
            "population_variance": stats["population_variance"],
            "rmse_squared": fit["rmse"]**2,
            "passed": True
        }

        print("Dependent workflow: 3/3")
        print("Validated result transfers: 2/2")
        print("Residual mean:", stats["mean"])
        print("Residual sample variance:", stats["sample_variance"])
        print("Residual population variance:", stats["population_variance"])
        print("RMSE squared:", fit["rmse"]**2)
        print("Cross-instrument consistency: PASS")

        print("\n=== CONTROLLED WORKFLOW FAILURES ===")

        missing = dependent_workflow()

        missing["steps"][1]["inputs"]["x"] = (
            reference("matrix", ["missing"])
        )

        result = run(missing)

        assert result["status"] == "failed"
        assert result["completed_steps"] == 1
        assert result["attempted_steps"] == 2
        assert result["skipped_steps"] == 1
        assert "record" not in result["steps"][1]
        assert len(memory.history(limit=100)) == 7

        print("Unavailable result path: PASS")

        incompatible = dependent_workflow()

        incompatible["steps"][1]["inputs"]["x"] = (
            reference("matrix", ["matrix"])
        )

        result = run(incompatible)

        assert result["status"] == "failed"
        assert result["completed_steps"] == 1
        assert result["skipped_steps"] == 1
        assert result["steps"][1]["record"]["status"] == "error"
        assert len(memory.history(limit=100)) == 9

        print("Incompatible resolved input: PASS")

        report["controlled_failures"] = 2

        print("\n=== INVALID CONTRACTS ===")

        forward = dependent_workflow()

        forward["steps"][0]["inputs"]["a"] = (
            reference("regression", ["metrics"])
        )

        unknown = dependent_workflow()

        unknown["steps"][1]["inputs"]["x"] = (
            reference("unknown", ["matrix"])
        )

        history_before = memory.history(limit=100)

        for name, specification in (
            ("forward_reference", forward),
            ("unknown_reference", unknown)
        ):

            try:

                execute_workflow(
                    engine,
                    specification
                )

            except ValueError as error:

                report["rejected_contracts"].append({
                    "case": name,
                    "reason": str(error)
                })

            else:

                raise AssertionError(
                    "Invalid contract accepted"
                )

            assert memory.history(limit=100) == history_before

            print(name, "| Rejected: PASS")

        assert not engine.quantum_engines

        report["workflow_without_quantum_engine"] = True

        print("\n=== QUANTUM NON-REGRESSION ===")

        quantum = engine.execute(
            "ghz",
            device="AUTO",
            qubits=26,
            shots=4096
        )

        assert quantum["status"] == "success", quantum
        assert quantum["validation"]["passed"] is True
        assert quantum["result"]["qubits"] == 26
        assert quantum["result"]["shots"] == 4096
        assert quantum["result"]["correlation_rate"] == 1.0

        assert quantum["selected_device"] == (
            quantum["result"]["device"]
        )

        assert "memory_error" not in quantum

        report["quantum_regression"] = quantum

        print(
            "GHZ 26 | Device:",
            quantum["selected_device"],
            "| Validation: PASS"
        )

        history_before = memory.history(limit=100)

        assert len(history_before) == 10

        history = engine.execute("history")

        assert history["status"] == "success"
        assert "memory_id" not in history
        assert memory.history(limit=100) == history_before

        report["history_read_only"] = True
        report["temporary_history_records"] = len(history_before)

    report["fingerprint_verified"] = (
        before == fingerprint.generate()
    )

    report["previous_evidence_unchanged"] = verify_evidence()

    report["successful_workflows"] = sum(
        workflow["status"] == "success"
        for workflow in report["workflows"]
    )

    report["operational_validation_passed"] = (
        report["successful_workflows"] == 2
        and report["controlled_failures"] == 2
        and len(report["rejected_contracts"]) == 2
        and report["validated_transfers"] == 2
        and report["cross_validation"]["passed"]
        and report["temporary_history_records"] == 10
        and report["fingerprint_verified"]
        and report["previous_evidence_unchanged"]
        and report["history_read_only"]
        and report["original_fingerprint_preserved"]
        and report["workflow_without_quantum_engine"]
    )

    assert report["operational_validation_passed"]

    with DESTINATION.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )


if __name__ == "__main__":
    main()
