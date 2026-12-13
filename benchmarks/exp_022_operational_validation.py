import hashlib
import json
import math
import tempfile

from datetime import datetime, timezone
from fractions import Fraction
from pathlib import Path
from unittest.mock import patch

import numpy as np
import scipy

from core.engine import ScientificEngine
from infrastructure.system_fingerprint import SystemFingerprint
from memory.scientific_memory import ScientificMemory


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_022_operational_validation.json"
)

SOURCE = (
    ROOT / "results" / "exp_021_operational_validation.json"
)

SOURCE_HASH = (
    "76ac344d7cae6b7db266ed93d6a4c19bec"
    "926ae44d272b0dabde9babc50a0f94"
)


def exact_matrix_product(a, b):

    return [
        [
            float(sum(
                Fraction(a[i][k]) * Fraction(b[k][j])
                for k in range(len(b))
            ))
            for j in range(len(b[0]))
        ]
        for i in range(len(a))
    ]


def exact_polynomial_integral(coefficients, lower, upper):

    a = Fraction(lower)
    b = Fraction(upper)

    return float(sum(
        Fraction(coefficient)
        * (b**(k + 1) - a**(k + 1))
        / (k + 1)
        for k, coefficient in enumerate(coefficients)
    ))


def assert_close(actual, expected):

    assert math.isclose(
        actual,
        expected,
        rel_tol=1e-10,
        abs_tol=1e-12
    ), (actual, expected)


def check_matrix(actual, expected):

    assert len(actual) == len(expected)

    for actual_row, expected_row in zip(actual, expected):

        assert len(actual_row) == len(expected_row)

        for value, reference in zip(
            actual_row, expected_row
        ):

            assert_close(value, reference)


def main():

    if DESTINATION.exists():
        raise FileExistsError(DESTINATION)

    assert hashlib.sha256(
        SOURCE.read_bytes()
    ).hexdigest() == SOURCE_HASH

    fingerprint = SystemFingerprint()

    before = fingerprint.generate()

    report = {
        "experiment": "EXP 022-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "dependencies": {
            "numpy": np.__version__,
            "scipy": scipy.__version__
        },
        "mathematical_executions": [],
        "expected_rejections": [],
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

        def execute(name, task, inputs):

            history_before = len(memory.history(limit=100))

            cache_before = set(engine.quantum_engines)

            result = engine.execute(
                task,
                task_inputs=inputs
            )

            assert result["status"] == "success", result
            assert result["validation"]["passed"] is True
            assert result["result"]["device"] == "CPU"
            assert "memory_error" not in result

            assert set(engine.quantum_engines) == cache_before

            assert len(memory.history(limit=100)) == (
                history_before + 1
            )

            assert memory.history(limit=1)[0]["id"] == (
                result["memory_id"]
            )

            json.dumps(result, allow_nan=False)

            return result

        def archive(name, result, reference):

            report["mathematical_executions"].append({
                "case": name,
                "reference": reference,
                "record": result
            })

            print(
                name,
                "| Validation: PASS",
                "| Memory ID:", result["memory_id"],
                flush=True
            )

        try:

            assert report["catalog"]["module_count"] == 4
            assert report["catalog"]["task_count"] == 9

            print("\n=== MATRIX MULTIPLICATION ===")

            identity = [
                [int(i == j) for j in range(32)]
                for i in range(32)
            ]

            matrix = [
                [i - j for j in range(32)]
                for i in range(32)
            ]

            matrix_cases = (
                (
                    "rectangular",
                    [[1, 2, 3], [4, 5, 6]],
                    [[1], [2], [3]]
                ),
                (
                    "cancellation",
                    [[1_000_000, 1_000_000, 1]],
                    [[1_000_000], [-1_000_000], [1]]
                ),
                (
                    "maximum_dimension_32",
                    matrix,
                    identity
                )
            )

            for name, a, b in matrix_cases:

                expected = exact_matrix_product(a, b)

                result = execute(
                    name,
                    "matrix_multiply",
                    {"a": a, "b": b}
                )

                check_matrix(
                    result["result"]["matrix"],
                    expected
                )

                archive(name, result, expected)

            print("\n=== LINEAR SYSTEMS ===")

            diagonal = [
                [
                    i + 1 if i == j else 0
                    for j in range(32)
                ]
                for i in range(32)
            ]

            expected_vector = [
                i - 16 for i in range(32)
            ]

            linear_cases = (
                (
                    "pivoting",
                    [[0, 2], [3, 1]],
                    [4, 5],
                    [1, 2]
                ),
                (
                    "small_scale",
                    [[3e-18, 2e-18], [1e-18, 2e-18]],
                    [7e-18, 5e-18],
                    [1, 2]
                ),
                (
                    "maximum_linear_dimension_32",
                    diagonal,
                    [
                        (i + 1) * expected_vector[i]
                        for i in range(32)
                    ],
                    expected_vector
                )
            )

            for name, a, b, expected in linear_cases:

                result = execute(
                    name,
                    "linear_solve",
                    {"a": a, "b": b}
                )

                actual = result["result"]["solution"]

                assert len(actual) == len(expected)

                for value, reference in zip(
                    actual, expected
                ):

                    assert_close(value, reference)

                archive(name, result, expected)

            print("\n=== POLYNOMIAL INTEGRATION ===")

            polynomial_cases = (
                ("quadratic", [0, 0, 1], 0, 3),
                ("odd_symmetry", [0, 1], -2, 2),
                ("degree_8", [0] * 8 + [1], -1, 1)
            )

            for name, coefficients, lower, upper in polynomial_cases:

                expected = exact_polynomial_integral(
                    coefficients, lower, upper
                )

                result = execute(
                    name,
                    "polynomial_integrate",
                    {
                        "coefficients": coefficients,
                        "lower": lower,
                        "upper": upper
                    }
                )

                assert_close(
                    result["result"]["integral"],
                    expected
                )

                archive(name, result, expected)

            print("\n=== EXPECTED REJECTIONS ===")

            rejected = (
                (
                    "matrix_multiply",
                    {"a": [[1, 2]], "b": [[1, 2]]}
                ),
                (
                    "linear_solve",
                    {"a": [[1, 2], [2, 4]], "b": [3, 6]}
                ),
                (
                    "linear_solve",
                    {"a": [[1, 0], [0, 1e-10]], "b": [1, 1]}
                ),
                (
                    "polynomial_integrate",
                    {
                        "coefficients": [1] * 10,
                        "lower": 0,
                        "upper": 1
                    }
                )
            )

            for task, inputs in rejected:

                result = engine.execute(
                    task,
                    task_inputs=inputs
                )

                assert result["status"] == "error", result
                assert "result" not in result
                assert "memory_error" not in result
                assert "memory_id" in result

                report["expected_rejections"].append(result)

                print(
                    task,
                    "| Expected rejection: PASS",
                    "| Reason:", result["message"]
                )

            assert not engine.quantum_engines

            report["math_without_quantum_engine"] = True

            print("\n=== PLANNING BOUNDARY ===")

            previous_history = memory.history(limit=100)

            plan = engine.execute(
                "matrix_multiply",
                task_inputs={
                    "a": [[1]],
                    "b": [[2]]
                },
                plan_only=True
            )

            assert plan["status"] == "error"
            assert "memory_id" not in plan
            assert memory.history(limit=100) == previous_history

            report["unsupported_planning_rejected"] = True

            print("Unsupported mathematical planning: PASS")

            print("\n=== QUANTUM NON-REGRESSION ===")

            plan = engine.execute(
                "ghz",
                device="AUTO",
                qubits=26,
                shots=4096,
                plan_only=True
            )

            assert plan["status"] == "planned", plan

            assert memory.history(limit=100) == previous_history

            result = engine.execute(
                "ghz",
                device="AUTO",
                qubits=26,
                shots=4096
            )

            assert result["status"] == "success", result
            assert result["validation"]["passed"] is True
            assert result["result"]["qubits"] == 26
            assert result["result"]["shots"] == 4096
            assert result["result"]["correlation_rate"] == 1.0
            assert result["result"]["device"] == result["selected_device"]

            assert result["scaling_policy"][
                result["selected_device"]
            ] is True

            assert "memory_error" not in result

            report["quantum_regression"] = result

            print(
                "GHZ 26",
                "| Device:", result["selected_device"],
                "| Validation: PASS"
            )

            print("\n=== MEMORY INTEGRITY ===")

            history_before = memory.history(limit=100)

            history = engine.execute("history")

            assert history["status"] == "success"
            assert "memory_id" not in history

            assert memory.history(limit=100) == history_before

            report["history_read_only"] = True

        except Exception as error:

            report["errors"].append(repr(error))

        report["temporary_history_records"] = len(
            memory.history(limit=100)
        )

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after

    report["previous_evidence_unchanged"] = (
        hashlib.sha256(SOURCE.read_bytes()).hexdigest()
        == SOURCE_HASH
    )

    report["validated_mathematical_cases"] = len(
        report["mathematical_executions"]
    )

    report["rejected_cases"] = len(
        report["expected_rejections"]
    )

    report["operational_validation_passed"] = (
        not report["errors"]
        and report["validated_mathematical_cases"] == 9
        and report["rejected_cases"] == 4
        and report.get("math_without_quantum_engine") is True
        and report.get("unsupported_planning_rejected") is True
        and report.get("quantum_regression", {}).get(
            "status"
        ) == "success"
        and report.get("history_read_only") is True
        and report["temporary_history_records"] == 14
        and report["fingerprint_verified"]
        and report["previous_evidence_unchanged"]
    )

    with DESTINATION.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL OPERATIONAL RESULTS ===")

    print(
        "Validated mathematical cases:",
        report["validated_mathematical_cases"], "/9"
    )

    print(
        "Expected rejections:",
        report["rejected_cases"], "/4"
    )

    print(
        "Quantum regression:",
        report.get("quantum_regression", {}).get("status")
    )

    print(
        "Temporary history records:",
        report["temporary_history_records"]
    )

    print("Fingerprint verified:", report["fingerprint_verified"])

    print(
        "Previous evidence unchanged:",
        report["previous_evidence_unchanged"]
    )

    print("Errors:", report["errors"])

    print("Report:", DESTINATION)

    print(
        "Report SHA256:",
        hashlib.sha256(DESTINATION.read_bytes()).hexdigest()
    )

    print(
        "OPERATIONAL VALIDATION:",
        report["operational_validation_passed"]
    )

    assert report["operational_validation_passed"]


if __name__ == "__main__":
    main()
