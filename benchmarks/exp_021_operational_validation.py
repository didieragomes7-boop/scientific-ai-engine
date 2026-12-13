import hashlib
import json
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from core.engine import ScientificEngine
from core.module_registry import ModuleSpec, TaskSpec
from core.module_runtime import PreparedTask
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_021_operational_validation.json"
)


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    fingerprint = SystemFingerprint()

    before = fingerprint.generate()

    report = {
        "experiment": "EXP 021-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "quantum_executions": [],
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

        report["catalog"] = engine.module_registry.catalog()

        report["bound_modules"] = list(
            engine.module_runtime.bound_modules()
        )

        assert report["catalog"]["module_count"] == 3
        assert report["catalog"]["task_count"] == 6

        assert report["bound_modules"] == [
            "infrastructure", "memory", "quantum"
        ]

        cases = [
            ("bell_state", {"device": "CPU"}),
            ("superposition", {"device": "CPU"}),
            ("ghz", {"device": "CPU"}),
            ("rotation", {"device": "CPU", "theta": 60}),
            ("ghz", {"device": "AUTO", "qubits": 26})
        ]

        try:

            print("=== QUANTUM MODULE ===")

            for task, parameters in cases:

                history_before = memory.history(limit=100)

                cache_before = set(engine.quantum_engines)

                plan = engine.execute(
                    task,
                    shots=4096,
                    plan_only=True,
                    **parameters
                )

                assert plan["status"] == "planned", plan

                assert plan["simulation_executed"] is False

                assert "memory_id" not in plan

                assert memory.history(limit=100) == history_before

                assert set(engine.quantum_engines) == cache_before

                result = engine.execute(
                    task,
                    shots=4096,
                    **parameters
                )

                assert result["status"] == "success", result

                assert result["validation"]["passed"] is True

                assert "memory_error" not in result

                assert result["result"]["shots"] == 4096

                assert result["result"]["device"] == (
                    result["selected_device"]
                )

                assert len(memory.history(limit=100)) == (
                    len(history_before) + 1
                )

                report["quantum_executions"].append({
                    "plan": plan,
                    "execution": result
                })

                print(
                    task,
                    "| Qubits:", result["result"]["qubits"],
                    "| Device:", result["selected_device"],
                    "| Validation: PASS",
                    "| Memory ID:", result["memory_id"],
                    flush=True
                )

            extended = report["quantum_executions"][-1][
                "execution"
            ]

            assert extended["result"]["qubits"] == 26

            assert extended["scaling_policy"][
                extended["selected_device"]
            ] is True

            print("\n=== INFRASTRUCTURE MODULE ===")

            resources = engine.execute("resource_scan")

            assert resources["status"] == "success", resources
            assert isinstance(resources["result"], dict)
            assert "memory_error" not in resources
            assert "memory_id" in resources

            report["resource_scan_passed"] = True

            print("Resource scan: PASS")
            print("Resource scan persistence: PASS")

            print("\n=== MEMORY MODULE ===")

            history_before = memory.history(limit=100)

            history = engine.execute("history")

            assert history["status"] == "success"
            assert history["result"] == history_before
            assert "memory_id" not in history

            assert memory.history(limit=100) == history_before

            report["history_read_only_passed"] = True

            print("History retrieval: PASS")
            print("History remains read-only: PASS")

            print("\n=== EXTENSIBILITY PROOF ===")

            engine.module_registry.register(
                ModuleSpec(
                    name="example",
                    description="Temporary extension demonstration",
                    tasks=(
                        TaskSpec(
                            "example_sum",
                            "Calculate a deterministic sum"
                        ),
                    )
                )
            )

            engine.module_runtime.register(
                "example",
                lambda task: PreparedTask(
                    run=lambda: {
                        "value": sum(range(100))
                    },
                    validate=lambda result: {
                        "passed": result["value"] == 4950
                    }
                )
            )

            cache_before = set(engine.quantum_engines)

            example = engine.execute("example_sum")

            assert example["status"] == "success", example

            assert example["result"]["value"] == 4950

            assert example["validation"]["passed"] is True

            assert "memory_error" not in example

            assert set(engine.quantum_engines) == cache_before

            report["extension_demonstration"] = example

            report["extended_catalog"] = (
                engine.module_registry.catalog()
            )

            assert report["extended_catalog"]["module_count"] == 4
            assert report["extended_catalog"]["task_count"] == 7

            report["extensibility_passed"] = True

            print("Dynamic module registration: PASS")
            print("Generic execution: PASS")
            print("Generic validation: PASS")
            print("Generic persistence: PASS")
            print("Quantum engine not used: PASS")

        except Exception as error:

            report["errors"].append(repr(error))

        report["temporary_history_records"] = len(
            memory.history(limit=100)
        )

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after

    report["fingerprint_verified"] = before == after

    report["validated_simulations"] = len(
        report["quantum_executions"]
    )

    report["validated_simulated_shots"] = sum(
        entry["execution"]["result"]["shots"]
        for entry in report["quantum_executions"]
    )

    report["operational_validation_passed"] = (
        not report["errors"]
        and report["validated_simulations"] == 5
        and report["validated_simulated_shots"] == 20480
        and report.get("resource_scan_passed") is True
        and report.get("history_read_only_passed") is True
        and report.get("extensibility_passed") is True
        and report["temporary_history_records"] == 7
        and report["fingerprint_verified"]
    )

    with DESTINATION.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL OPERATIONAL RESULTS ===")

    print("Built-in modules:", report["catalog"]["module_count"])
    print("Built-in tasks:", report["catalog"]["task_count"])

    print("Bound modules:", report["bound_modules"])

    print(
        "Validated simulations:",
        report["validated_simulations"], "/5"
    )

    print(
        "Validated simulated shots:",
        report["validated_simulated_shots"]
    )

    print(
        "Extensibility:",
        report.get("extensibility_passed")
    )

    print(
        "Temporary memory records:",
        report["temporary_history_records"]
    )

    print(
        "Fingerprint verified:",
        report["fingerprint_verified"]
    )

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
