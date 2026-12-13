import json
import hashlib
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint


ROOT = Path(__file__).resolve().parents[1]


def main():

    destination = (
        ROOT / "results" / "exp_019_operational_validation.json"
    )

    if destination.exists():
        raise FileExistsError(destination)

    fingerprint = SystemFingerprint()
    before = fingerprint.generate()

    report = {
        "experiment": "EXP 019-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "plans": [],
        "executions": []
    }

    with tempfile.TemporaryDirectory() as directory:

        memory = ScientificMemory(
            db_path=Path(directory) / "scientific_memory.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):

            engine = ScientificEngine()

        def plan(task, expected_status, **parameters):

            history_before = memory.history(limit=100)
            cache_before = set(engine.quantum_engines)

            result = engine.execute(
                task,
                plan_only=True,
                **parameters
            )

            assert result["status"] == expected_status, result
            assert result["simulation_executed"] is False
            assert "memory_id" not in result
            assert "result" not in result

            assert memory.history(limit=100) == history_before
            assert set(engine.quantum_engines) == cache_before

            report["plans"].append({
                "task": task,
                "parameters": parameters,
                "status": result["status"],
                "selected_device": result.get("selected_device"),
                "workload": result.get("workload"),
                "resource_budget": result.get("resource_budget"),
                "validation_preflight":
                    result.get("validation_preflight"),
                "decision": result.get("decision"),
                "message": result.get("message"),
                "history_unchanged": True
            })

            print(
                "PLAN:",
                task,
                parameters,
                "| Status:",
                result["status"],
                "| Device:",
                result.get("selected_device")
            )

            return result

        def execute(task, planned, **parameters):

            assert planned["status"] == "planned"

            history_before = len(memory.history(limit=100))

            result = engine.execute(
                task,
                **parameters
            )

            assert result["status"] in (
                "success", "validation_failed"
            ), result

            assert "memory_error" not in result
            assert "memory_id" in result

            data = result["result"]

            assert data["qubits"] == parameters["qubits"]
            assert data["shots"] == parameters["shots"]
            assert sum(data["counts"].values()) == data["shots"]

            assert len(memory.history(limit=100)) == (
                history_before + 1
            )

            selected = result["selected_device"]

            assert data["device"] == selected

            if parameters["device"] != "AUTO":
                assert selected == parameters["device"]

            execution = {
                "task": task,
                "parameters": parameters,
                "status": result["status"],
                "planned_device": planned["selected_device"],
                "executed_device": selected,
                "device_matches_plan": (
                    planned["selected_device"] == selected
                ),
                "shots": data["shots"],
                "distinct_outcomes": len(data["counts"]),
                "cpu_threads_limit": data["cpu_threads_limit"],
                "validation": result["validation"],
                "execution_time_s": result["execution_time_s"],
                "temporary_memory_id": result["memory_id"]
            }

            report["executions"].append(execution)

            print(
                "EXECUTION:",
                task,
                "| Device:", selected,
                "| Shots:", data["shots"],
                "| Validation:", result["validation"]["passed"],
                "| Memory ID:", result["memory_id"]
            )

            return result

        # Scenario 1: adaptive CPU/GPU planning.

        auto = {
            "device": "AUTO",
            "qubits": 20,
            "shots": 4096
        }

        planned = plan("ghz", "planned", **auto)

        execute("ghz", planned, **auto)

        # Scenario 2: explicit CPU configuration.

        cpu = {
            "device": "CPU",
            "qubits": 20,
            "shots": 4096,
            "cpu_threads": 6
        }

        planned = plan("ghz", "planned", **cpu)

        result = execute("ghz", planned, **cpu)

        assert result["result"]["cpu_threads_limit"] == 6

        # Scenario 3: scientific parameter correction.

        superposition = {
            "device": "CPU",
            "qubits": 12,
            "shots": 4096
        }

        rejected = plan(
            "superposition",
            "error",
            **superposition
        )

        suggested = rejected["workload"]["sampling"][
            "suggested_shots"
        ]

        assert suggested == 20480

        print("SUGGESTED CORRECTION:", suggested, "shots")

        superposition["shots"] = suggested

        planned = plan(
            "superposition",
            "planned",
            **superposition
        )

        execute(
            "superposition",
            planned,
            **superposition
        )

        # Scenario 4: impossible statistical workload.

        rejected = plan(
            "superposition",
            "error",
            device="CPU",
            qubits=20,
            shots=1000000
        )

        assert rejected["workload"]["sampling"][
            "possible_within_shot_limit"
        ] is False

        report["temporary_history_records"] = len(
            memory.history(limit=100)
        )

        assert report["temporary_history_records"] == 3

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after

    report["total_plans"] = len(report["plans"])
    report["total_executions"] = len(report["executions"])

    report["accepted_plans"] = sum(
        item["status"] == "planned"
        for item in report["plans"]
    )

    report["rejected_plans"] = sum(
        item["status"] == "error"
        for item in report["plans"]
    )

    report["total_simulated_shots"] = sum(
        item["shots"]
        for item in report["executions"]
    )

    report["scientific_validation_passed"] = sum(
        item["validation"]["passed"] is True
        for item in report["executions"]
    )

    assert report["total_plans"] == 5
    assert report["accepted_plans"] == 3
    assert report["rejected_plans"] == 2
    assert report["total_executions"] == 3
    assert report["total_simulated_shots"] == 28672

    report["operational_validation_passed"] = (
        report["scientific_validation_passed"] == 3
        and report["fingerprint_verified"]
    )

    with destination.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL OPERATIONAL RESULTS ===")
    print("Plans:", report["total_plans"])
    print("Accepted:", report["accepted_plans"])
    print("Rejected:", report["rejected_plans"])
    print("Real executions:", report["total_executions"])
    print("Simulated shots:", report["total_simulated_shots"])

    print(
        "Scientific validation:",
        f'{report["scientific_validation_passed"]}/3'
    )

    print("Planning history writes: 0")
    print("Temporary execution records: 3")

    print(
        "Fingerprint verified:",
        report["fingerprint_verified"]
    )

    print("Report:", destination)

    print(
        "Report SHA256:",
        hashlib.sha256(destination.read_bytes()).hexdigest()
    )

    assert report["operational_validation_passed"], (
        "Inspect scientific validation in the saved report"
    )


if __name__ == "__main__":
    main()
