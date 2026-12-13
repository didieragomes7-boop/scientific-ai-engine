import hashlib
import json
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

from core.engine import ScientificEngine
from core.scaling_policy import ScalingPolicy
from infrastructure.system_fingerprint import SystemFingerprint
from memory.scientific_memory import ScientificMemory


ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "results" / "exp_020_memory_scaling.json"

SOURCE_HASH = (
    "6fccded07704ace9d357762272bb642299"
    "f812e448dd5023f50728a5578fc14c"
)

DESTINATION = (
    ROOT / "results" / "exp_020_operational_validation.json"
)


def main():

    if DESTINATION.exists():
        raise FileExistsError(DESTINATION)

    raw = SOURCE.read_bytes()

    assert hashlib.sha256(raw).hexdigest() == SOURCE_HASH

    evidence = json.loads(raw)

    assert evidence["validated_cases"] == 8
    assert evidence["fingerprint_verified"] is True

    fingerprint = SystemFingerprint()
    before = fingerprint.generate()

    assert before == evidence["system_fingerprint"]

    report = {
        "experiment": "EXP 020-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_evidence": str(SOURCE.relative_to(ROOT)),
        "source_sha256": SOURCE_HASH,
        "system_fingerprint": before,
        "scaling_policy": ScalingPolicy.POLICY,
        "plans": [],
        "executions": [],
        "errors": []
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

        def plan(task, expected, parameters):

            previous_history = memory.history(limit=100)
            previous_cache = set(engine.quantum_engines)

            result = engine.execute(
                task,
                plan_only=True,
                **parameters
            )

            report["plans"].append(result)

            assert result["status"] == expected, result
            assert result["simulation_executed"] is False
            assert "memory_id" not in result
            assert "result" not in result

            assert memory.history(limit=100) == previous_history
            assert set(engine.quantum_engines) == previous_cache

            print(
                "PLAN:",
                task,
                parameters,
                "| Status:", result["status"],
                "| Selected:", result.get("selected_device"),
                flush=True
            )

            return result

        def execute(parameters):

            planned = plan(
                "ghz",
                "planned",
                parameters
            )

            assert planned["scaling_policy"][
                planned["selected_device"]
            ] is True

            history_before = len(
                memory.history(limit=100)
            )

            result = engine.execute(
                "ghz",
                **parameters
            )

            report["executions"].append({
                "planned_device": planned["selected_device"],
                "record": result
            })

            assert result["status"] == "success", result
            assert result["validation"]["passed"] is True
            assert "memory_error" not in result
            assert "memory_id" in result

            data = result["result"]
            selected = result["selected_device"]

            assert data["device"] == selected

            if parameters["device"] != "AUTO":

                assert selected == parameters["device"]

            assert data["qubits"] == parameters["qubits"]
            assert data["shots"] == 4096
            assert data["precision"] == "double"
            assert data["method"] == "statevector"
            assert data["cpu_threads_limit"] is None

            assert data["correlation_rate"] == 1.0
            assert sum(data["counts"].values()) == 4096

            assert result["scaling_policy"][selected] is True

            assert len(memory.history(limit=100)) == (
                history_before + 1
            )

            assert memory.history(limit=1)[0]["id"] == (
                result["memory_id"]
            )

            print(
                "EXECUTION:",
                selected,
                "| Qubits:", data["qubits"],
                "| Shots:", data["shots"],
                "| Time:", result["execution_time_s"], "s",
                "| Memory ID:", result["memory_id"],
                "| Scientific validation: PASS",
                flush=True
            )

            if "decision" in result:

                print(
                    "Decision policy:",
                    result["decision"]["policy"]
                )

        try:

            print("\n=== REJECTION SCENARIOS ===")

            rejected = [
                (
                    "ghz",
                    {
                        "device": "CPU",
                        "qubits": 21,
                        "shots": 4096
                    }
                ),
                (
                    "ghz",
                    {
                        "device": "CPU",
                        "qubits": 27,
                        "shots": 4096
                    }
                ),
                (
                    "superposition",
                    {
                        "device": "CPU",
                        "qubits": 26,
                        "shots": 4096
                    }
                ),
                (
                    "ghz",
                    {
                        "device": "CPU",
                        "qubits": 26,
                        "shots": 4096,
                        "precision": "single"
                    }
                )
            ]

            for task, parameters in rejected:

                plan(task, "error", parameters)

            assert not engine.quantum_engines
            assert memory.history() == []

            print("\n=== REAL SCALING EXECUTIONS ===")

            for qubits in (22, 24, 26):

                for device in ("CPU", "GPU"):

                    execute({
                        "device": device,
                        "qubits": qubits,
                        "shots": 4096,
                        "precision": "double"
                    })

            print("\n=== ADAPTIVE EXECUTION ===")

            execute({
                "device": "AUTO",
                "qubits": 26,
                "shots": 4096,
                "precision": "double"
            })

        except Exception as error:

            report["errors"].append(repr(error))

        report["temporary_history_records"] = len(
            memory.history(limit=100)
        )

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after

    report["fingerprint_verified"] = before == after

    report["source_unchanged"] = (
        hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        == SOURCE_HASH
    )

    report["accepted_plans"] = sum(
        plan["status"] == "planned"
        for plan in report["plans"]
    )

    report["rejected_plans"] = sum(
        plan["status"] == "error"
        for plan in report["plans"]
    )

    successful = [
        item["record"]
        for item in report["executions"]
        if item["record"]["status"] == "success"
        and item["record"]["validation"]["passed"] is True
    ]

    report["successful_executions"] = len(successful)

    report["validated_simulated_shots"] = sum(
        record["result"]["shots"]
        for record in successful
    )

    report["maximum_validated_qubits"] = {
        device: max(
            (
                record["result"]["qubits"]
                for record in successful
                if record["selected_device"] == device
            ),
            default=None
        )
        for device in ("CPU", "GPU")
    }

    report["operational_validation_passed"] = (
        not report["errors"]
        and report["accepted_plans"] == 7
        and report["rejected_plans"] == 4
        and report["successful_executions"] == 7
        and report["validated_simulated_shots"] == 28672
        and report["temporary_history_records"] == 7
        and report["fingerprint_verified"]
        and report["source_unchanged"]
        and report["maximum_validated_qubits"] == {
            "CPU": 26,
            "GPU": 26
        }
    )

    with DESTINATION.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL OPERATIONAL RESULTS ===")

    print("Accepted plans:", report["accepted_plans"])
    print("Rejected plans:", report["rejected_plans"])

    print(
        "Successful executions:",
        report["successful_executions"],
        "/7"
    )

    print(
        "Validated simulated shots:",
        report["validated_simulated_shots"]
    )

    print(
        "Maximum validated qubits:",
        report["maximum_validated_qubits"]
    )

    print(
        "Temporary memory records:",
        report["temporary_history_records"]
    )

    print("Fingerprint verified:", report["fingerprint_verified"])
    print("Source unchanged:", report["source_unchanged"])

    print("Errors:", report["errors"])
    print("Report:", DESTINATION)

    print(
        "Report SHA256:",
        hashlib.sha256(
            DESTINATION.read_bytes()
        ).hexdigest()
    )

    print(
        "OPERATIONAL VALIDATION:",
        report["operational_validation_passed"]
    )

    assert report["operational_validation_passed"]


if __name__ == "__main__":
    main()
