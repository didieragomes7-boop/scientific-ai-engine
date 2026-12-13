import hashlib
import json
import math
import tempfile

from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import numpy as np
import scipy

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_024_operational_validation.json"
)

PREVIOUS_EVIDENCE = {
    "exp_021_operational_validation.json":
        "76ac344d7cae6b7db266ed93d6a4c19bec926ae44d272b0dabde9babc50a0f94",
    "exp_022_operational_validation.json":
        "47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e",
    "exp_023_operational_validation.json":
        "97201c0c1affeeecd018b5f5e52ee47e9d69670a1a2409231aec8ec2b7d25f85"
}


def verify_evidence():

    return all(
        hashlib.sha256(
            (ROOT / "results" / name).read_bytes()
        ).hexdigest() == expected

        for name, expected in PREVIOUS_EVIDENCE.items()
    )


def assert_close(actual, expected, absolute=0.0):

    assert math.isclose(
        actual,
        expected,
        rel_tol=1e-12,
        abs_tol=absolute
    ), (actual, expected)


def main():

    if DESTINATION.exists():
        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    fingerprint = SystemFingerprint()
    before = fingerprint.generate()

    report = {
        "experiment": "EXP 024-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "data_origin": "synthetic_validation_datasets",
        "system_fingerprint": before,
        "dependencies": {
            "numpy": np.__version__,
            "scipy": scipy.__version__
        },
        "statistical_executions": [],
        "regression_executions": [],
        "expected_rejections": []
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

        catalog = engine.module_registry.catalog()

        assert catalog["module_count"] == 5
        assert catalog["task_count"] == 15

        report["catalog"] = catalog

        assert engine.module_runtime.bound_modules() == (
            "data_analysis",
            "infrastructure",
            "mathematics",
            "memory",
            "quantum"
        )

        def execute(task, inputs):

            count_before = len(
                memory.history(limit=100)
            )

            cache_before = set(
                engine.quantum_engines
            )

            record = engine.execute(
                task,
                task_inputs=inputs
            )

            assert record["status"] == "success", record
            assert record["validation"]["passed"] is True
            assert all(
                record["validation"]["checks"].values()
            )

            assert record["result"]["device"] == "CPU"
            assert "memory_error" not in record

            assert set(
                engine.quantum_engines
            ) == cache_before

            history = memory.history(limit=100)

            assert len(history) == count_before + 1
            assert history[0]["id"] == record["memory_id"]

            # Verify the actual persisted payload.
            expected_payload = {
                key: value
                for key, value in record.items()
                if key != "memory_id"
            }

            assert history[0]["record"] == expected_payload

            json.dumps(record, allow_nan=False)

            return record

        print("\n=== DESCRIPTIVE STATISTICS ===")

        calibration_y = [1, 3, 4, 7, 10]

        statistics_cases = (
            (
                "synthetic_optical_measurements",
                [98, 99, 100, 101, 102],
                100.0,
                2.5
            ),
            (
                "calibration_response",
                calibration_y,
                5.0,
                12.5
            ),
            (
                "constant_series",
                [7, 7, 7],
                7.0,
                0.0
            ),
            (
                "small_scale",
                [1e-12, 2e-12, 3e-12],
                2e-12,
                1e-24
            ),
            (
                "large_offset",
                [1e9 - 0.5, 1e9 - 0.25, 1e9],
                1e9 - 0.25,
                0.0625
            ),
            (
                "maximum_sample_count",
                [0, 1] * 512,
                0.5,
                256 / 1023
            )
        )

        statistical_results = {}

        for name, values, mean, variance in statistics_cases:

            record = execute(
                "descriptive_statistics",
                {"values": values}
            )

            metrics = record["result"]["statistics"]

            assert metrics["count"] == len(values)

            assert_close(metrics["mean"], mean)

            assert_close(
                metrics["sample_variance"],
                variance
            )

            assert_close(
                metrics["population_variance"],
                variance * (len(values) - 1) / len(values)
            )

            statistical_results[name] = metrics

            report["statistical_executions"].append({
                "case": name,
                "reference_mean": mean,
                "reference_sample_variance": variance,
                "record": record
            })

            print(
                name,
                "| Validation: PASS",
                "| Samples:", len(values)
            )

        print("\n=== LINEAR REGRESSION ===")

        regression_cases = (
            (
                "synthetic_calibration",
                [0, 1, 2, 3, 4],
                calibration_y,
                2.2, 0.6, 0.968
            ),
            (
                "negative_slope",
                [0, 1, 2],
                [5, 3, 1],
                -2.0, 5.0, 1.0
            ),
            (
                "zero_slope",
                [-1, 0, 1],
                [1, 2, 1],
                0.0, 4 / 3, 0.0
            ),
            (
                "small_scale",
                [1e-12, 2e-12, 3e-12],
                [3e-12, 5e-12, 7e-12],
                2.0, 1e-12, 1.0
            ),
            (
                "large_offset",
                [1e9 - 2, 1e9 - 1, 1e9],
                [1, 3, 5],
                2.0, -1999999995.0, 1.0
            ),
            (
                "maximum_sample_count",
                list(range(1024)),
                [2*i + 1 for i in range(1024)],
                2.0, 1.0, 1.0
            )
        )

        regression_results = {}

        for name, x, y, slope, intercept, r_squared in regression_cases:

            record = execute(
                "linear_regression",
                {"x": x, "y": y}
            )

            metrics = record["result"]["metrics"]

            assert metrics["count"] == len(x)

            assert_close(
                metrics["slope"],
                slope,
                absolute=1e-12 if slope == 0 else 0.0
            )

            assert_close(
                metrics["intercept"],
                intercept
            )

            assert_close(
                metrics["r_squared"],
                r_squared,
                absolute=1e-12
            )

            regression_results[name] = metrics

            report["regression_executions"].append({
                "case": name,
                "reference": {
                    "slope": slope,
                    "intercept": intercept,
                    "r_squared": r_squared
                },
                "record": record
            })

            print(
                name,
                "| Validation: PASS",
                "| Samples:", len(x)
            )

        print("\n=== CROSS-INSTRUMENT CONSISTENCY ===")

        statistics = statistical_results[
            "calibration_response"
        ]

        fit = regression_results[
            "synthetic_calibration"
        ]

        residuals = fit["residuals"]

        sst = (
            (statistics["count"] - 1)
            * statistics["sample_variance"]
        )

        sse = math.fsum(
            value**2 for value in residuals
        )

        derived_r_squared = 1 - sse / sst

        assert_close(sst, 50.0)
        assert_close(sse, 1.6)

        assert_close(
            fit["residual_sum_squares"],
            sse
        )

        assert_close(
            derived_r_squared,
            fit["r_squared"]
        )

        # Ordinary least-squares normal equations.
        residual_sum = math.fsum(residuals)

        predictor_residual_sum = math.fsum(
            (x - 2) * residual
            for x, residual in enumerate(residuals)
        )

        assert abs(residual_sum) <= 1e-12
        assert abs(predictor_residual_sum) <= 1e-12

        report["cross_validation"] = {
            "case": "synthetic_calibration",
            "total_sum_squares": sst,
            "residual_sum_squares": sse,
            "derived_r_squared": derived_r_squared,
            "reported_r_squared": fit["r_squared"],
            "residual_sum": residual_sum,
            "centered_predictor_residual_sum":
                predictor_residual_sum,
            "passed": True
        }

        print("NumPy / SciPy consistency: PASS")
        print("Total sum of squares:", sst)
        print("Residual sum of squares:", sse)
        print("Reconstructed R squared:", derived_r_squared)
        print("Least-squares normal equations: PASS")

        print("\n=== EXPECTED INPUT REJECTIONS ===")

        rejected = (
            (
                "descriptive_statistics",
                {"values": [1]}
            ),
            (
                "linear_regression",
                {"x": [1, 1, 1], "y": [1, 2, 3]}
            ),
            (
                "linear_regression",
                {"x": [1, 2, 3], "y": [2, 2, 2]}
            ),
            (
                "linear_regression",
                {"x": [1, 2, 3], "y": [1, 2]}
            )
        )

        for task, inputs in rejected:

            record = engine.execute(
                task,
                task_inputs=inputs
            )

            assert record["status"] == "error", record
            assert "result" not in record
            assert "memory_error" not in record
            assert "memory_id" in record

            report["expected_rejections"].append(record)

            print(
                task,
                "| Expected rejection: PASS",
                "| Reason:", record["message"]
            )

        assert not engine.quantum_engines

        report["analysis_without_quantum_engine"] = True

        print("\n=== PLANNING BOUNDARY ===")

        history_before = memory.history(limit=100)

        for task, inputs in (
            (
                "descriptive_statistics",
                {"values": [1, 2, 3]}
            ),
            (
                "linear_regression",
                {"x": [1, 2, 3], "y": [2, 4, 6]}
            )
        ):

            plan = engine.execute(
                task,
                task_inputs=inputs,
                plan_only=True
            )

            assert plan["status"] == "error"
            assert "memory_id" not in plan
            assert memory.history(limit=100) == history_before

        report["unsupported_planning_rejected"] = True

        print("Unsupported data analysis planning: PASS")

        print("\n=== QUANTUM NON-REGRESSION ===")

        plan = engine.execute(
            "ghz",
            device="AUTO",
            qubits=26,
            shots=4096,
            plan_only=True
        )

        assert plan["status"] == "planned", plan
        assert plan["simulation_executed"] is False
        assert memory.history(limit=100) == history_before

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

        assert quantum["result"]["device"] == (
            quantum["selected_device"]
        )

        assert quantum["scaling_policy"][
            quantum["selected_device"]
        ] is True

        assert "memory_error" not in quantum

        report["quantum_regression"] = {
            "plan": plan,
            "execution": quantum
        }

        print(
            "GHZ 26",
            "| Device:", quantum["selected_device"],
            "| Validation: PASS"
        )

        print("\n=== MEMORY INTEGRITY ===")

        history_before = memory.history(limit=100)

        history = engine.execute("history")

        assert history["status"] == "success"
        assert "memory_id" not in history
        assert memory.history(limit=100) == history_before

        report["history_read_only"] = True

        report["temporary_history_records"] = len(
            history_before
        )

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after
    report["previous_evidence_unchanged"] = verify_evidence()

    report["validated_statistical_cases"] = len(
        report["statistical_executions"]
    )

    report["validated_regression_cases"] = len(
        report["regression_executions"]
    )

    report["rejected_cases"] = len(
        report["expected_rejections"]
    )

    report["operational_validation_passed"] = (
        report["validated_statistical_cases"] == 6
        and report["validated_regression_cases"] == 6
        and report["cross_validation"]["passed"]
        and report["rejected_cases"] == 4
        and report["temporary_history_records"] == 17
        and report["fingerprint_verified"]
        and report["previous_evidence_unchanged"]
        and report["history_read_only"]
        and report["analysis_without_quantum_engine"]
        and report["unsupported_planning_rejected"]
        and report["quantum_regression"]["execution"][
            "status"
        ] == "success"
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
