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
import sympy
import mpmath

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint


ROOT = Path(__file__).resolve().parents[1]

DESTINATION = (
    ROOT / "results" / "exp_023_operational_validation.json"
)

PREVIOUS_EVIDENCE = {
    "exp_021_operational_validation.json":
        "76ac344d7cae6b7db266ed93d6a4c19bec926ae44d272b0dabde9babc50a0f94",
    "exp_022_operational_validation.json":
        "47a28c73731df7a0171054aad0cef496e69cd379ee7456a7c09026d28bd89b7e"
}


def verify_evidence():

    return all(
        hashlib.sha256(
            (ROOT / "results" / name).read_bytes()
        ).hexdigest() == expected

        for name, expected in PREVIOUS_EVIDENCE.items()
    )


def decode(pair):

    assert type(pair) is list
    assert len(pair) == 2
    assert type(pair[0]) is int
    assert type(pair[1]) is int
    assert pair[1] > 0

    return Fraction(pair[0], pair[1])


def encode(value):

    value = Fraction(value)

    return [
        value.numerator,
        value.denominator
    ]


def evaluate_polynomial(coefficients, x):

    result = Fraction(0)

    for coefficient in reversed(coefficients):

        result = result * x + coefficient

    return result


def decode_root(root):

    return (
        decode(root["rational_part"]),
        decode(root["radical_multiplier"]),
        root["radicand"]
    )


def verify_exact_root(coefficients, root):

    c, b, a = (
        list(map(Fraction, coefficients)) + [0, 0]
    )[:3]

    r, s, d = decode_root(root)

    # Substitute x = r + s*sqrt(d).
    rational_residual = (
        a * (r*r + s*s*d)
        + b*r
        + c
    )

    radical_residual = (
        2*a*r*s
        + b*s
    )

    assert rational_residual == 0
    assert radical_residual == 0

    return {
        "rational_residual": encode(rational_residual),
        "radical_residual": encode(radical_residual)
    }


def main():

    if DESTINATION.exists():

        raise FileExistsError(DESTINATION)

    assert verify_evidence()

    assert sympy.__version__ == "1.14.0"
    assert mpmath.__version__ == "1.3.0"

    fingerprint = SystemFingerprint()

    before = fingerprint.generate()

    report = {
        "experiment": "EXP 023-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "dependencies": {
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "sympy": sympy.__version__,
            "mpmath": mpmath.__version__
        },
        "symbolic_executions": [],
        "cross_validations": [],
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

        assert catalog["module_count"] == 4
        assert catalog["task_count"] == 13

        report["catalog"] = catalog

        def execute(task, inputs):

            count_before = len(
                memory.history(limit=100)
            )

            cache_before = set(
                engine.quantum_engines
            )

            result = engine.execute(
                task,
                task_inputs=inputs
            )

            assert result["status"] == "success", result

            assert result["validation"]["passed"] is True
            assert "memory_error" not in result
            assert result["result"]["device"] == "CPU"

            assert set(
                engine.quantum_engines
            ) == cache_before

            history = memory.history(limit=100)

            assert len(history) == count_before + 1
            assert history[0]["id"] == result["memory_id"]

            json.dumps(result, allow_nan=False)

            return result

        def archive(name, record, reference):

            report["symbolic_executions"].append({
                "case": name,
                "record": record,
                "reference": reference
            })

            print(
                name,
                "| Exact validation: PASS",
                "| Memory ID:", record["memory_id"],
                flush=True
            )

        print("\n=== EXACT DIFFERENTIATION ===")

        derivative = execute(
            "symbolic_differentiate",
            {"coefficients": [1, 5, 2, 3]}
        )

        expected = [
            [5, 1], [4, 1], [9, 1]
        ]

        assert derivative["result"]["coefficients"] == expected

        archive(
            "polynomial_derivative",
            derivative,
            expected
        )

        print("\n=== SYMBOLIC / NUMERICAL INTEGRATION ===")

        integral_cases = (
            (
                "quadratic_integral",
                [0, 0, 1],
                0,
                3
            ),
            (
                "mixed_polynomial_integral",
                [1, -2, 0, 3],
                -2,
                1
            )
        )

        for name, coefficients, lower, upper in integral_cases:

            symbolic = execute(
                "symbolic_integrate",
                {"coefficients": coefficients}
            )

            primitive = [
                decode(pair)
                for pair in symbolic["result"]["coefficients"]
            ]

            reference = (
                [Fraction(0)]
                + [
                    Fraction(coefficient, degree + 1)
                    for degree, coefficient
                    in enumerate(coefficients)
                ]
            )

            assert primitive == reference

            exact_integral = (
                evaluate_polynomial(
                    primitive,
                    Fraction(upper)
                )
                - evaluate_polynomial(
                    primitive,
                    Fraction(lower)
                )
            )

            analytical_integral = sum(
                Fraction(coefficient, degree + 1)
                * (
                    Fraction(upper)**(degree + 1)
                    - Fraction(lower)**(degree + 1)
                )
                for degree, coefficient
                in enumerate(coefficients)
            )

            assert exact_integral == analytical_integral

            numerical = execute(
                "polynomial_integrate",
                {
                    "coefficients": coefficients,
                    "lower": lower,
                    "upper": upper
                }
            )

            numerical_value = numerical["result"]["integral"]

            absolute_error = abs(
                numerical_value - float(exact_integral)
            )

            assert math.isclose(
                numerical_value,
                float(exact_integral),
                rel_tol=1e-10,
                abs_tol=1e-12
            )

            archive(
                name,
                symbolic,
                [encode(value) for value in reference]
            )

            report["cross_validations"].append({
                "case": name,
                "exact_integral": encode(exact_integral),
                "numerical_execution": numerical,
                "absolute_error": absolute_error,
                "passed": True
            })

            print(
                name,
                "| Exact:", str(exact_integral),
                "| Numerical:", numerical_value,
                "| Error:", absolute_error,
                "| Cross-validation: PASS",
                flush=True
            )

        print("\n=== SYMBOLIC SIMPLIFICATION ===")

        simplified = execute(
            "symbolic_simplify",
            {
                "terms": [
                    [3, 2], [2, 1],
                    [-1, 2], [4, 1]
                ]
            }
        )

        expected = [
            [0, 1], [6, 1], [2, 1]
        ]

        assert simplified["result"]["coefficients"] == expected

        archive(
            "polynomial_simplification",
            simplified,
            expected
        )

        print("\n=== EXACT ALGEBRAIC EQUATIONS ===")

        root_cases = (
            (
                "rational_linear_root",
                [-1, 3],
                "finite",
                [(Fraction(1, 3), Fraction(0), 0)]
            ),
            (
                "symmetric_irrational_roots",
                [-2, 0, 1],
                "finite",
                [
                    (Fraction(0), Fraction(-1, 2), 8),
                    (Fraction(0), Fraction(1, 2), 8)
                ]
            ),
            (
                "irrational_roots_with_offset",
                [1, 3, -2],
                "finite",
                [
                    (Fraction(3, 4), Fraction(-1, 4), 17),
                    (Fraction(3, 4), Fraction(1, 4), 17)
                ]
            ),
            (
                "double_root",
                [1, -2, 1],
                "finite",
                [
                    (Fraction(1), Fraction(0), 0),
                    (Fraction(1), Fraction(0), 0)
                ]
            ),
            (
                "no_real_roots",
                [1, 0, 1],
                "empty",
                []
            ),
            (
                "all_real_solutions",
                [0],
                "all_real",
                []
            )
        )

        for name, coefficients, solution_set, expected in root_cases:

            solved = execute(
                "symbolic_solve",
                {"coefficients": coefficients}
            )

            result = solved["result"]

            assert result["solution_set"] == solution_set

            roots = result["roots"]

            assert [
                decode_root(root)
                for root in roots
            ] == expected

            exact_residuals = [
                verify_exact_root(
                    coefficients,
                    root
                )
                for root in roots
            ]

            archive(
                name,
                solved,
                {
                    "solution_set": solution_set,
                    "root_count": len(expected),
                    "exact_residuals": exact_residuals
                }
            )

        print("\n=== EXPECTED INPUT REJECTIONS ===")

        rejected_cases = (
            (
                "symbolic_solve",
                {"coefficients": [1, 0, 0, 1]}
            ),
            (
                "symbolic_integrate",
                {"coefficients": ["x"]}
            ),
            (
                "symbolic_simplify",
                {"terms": [[1, -1]]}
            )
        )

        for task, inputs in rejected_cases:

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

        report["mathematics_without_quantum_engine"] = True

        print("\n=== QUANTUM NON-REGRESSION ===")

        history_before = memory.history(limit=100)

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

        print("\n=== SCIENTIFIC MEMORY INTEGRITY ===")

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

    report["validated_symbolic_cases"] = len(
        report["symbolic_executions"]
    )

    report["validated_cross_comparisons"] = len(
        report["cross_validations"]
    )

    report["rejected_cases"] = len(
        report["expected_rejections"]
    )

    report["operational_validation_passed"] = (
        report["validated_symbolic_cases"] == 10
        and report["validated_cross_comparisons"] == 2
        and report["rejected_cases"] == 3
        and report["temporary_history_records"] == 16
        and report["fingerprint_verified"]
        and report["previous_evidence_unchanged"]
        and report["history_read_only"]
        and report["mathematics_without_quantum_engine"]
    )

    assert report["operational_validation_passed"]

    with DESTINATION.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL OPERATIONAL RESULTS ===")

    print(
        "Validated symbolic cases:",
        report["validated_symbolic_cases"], "/10"
    )

    print(
        "Symbolic / numerical comparisons:",
        report["validated_cross_comparisons"], "/2"
    )

    print(
        "Expected rejections:",
        report["rejected_cases"], "/3"
    )

    print("Exact root substitution: PASS")
    print("Quantum regression: PASS")

    print(
        "Temporary history records:",
        report["temporary_history_records"]
    )

    print(
        "Fingerprint verified:",
        report["fingerprint_verified"]
    )

    print(
        "Previous evidence unchanged:",
        report["previous_evidence_unchanged"]
    )

    print("Report:", DESTINATION)

    print(
        "Report SHA256:",
        hashlib.sha256(
            DESTINATION.read_bytes()
        ).hexdigest()
    )

    print("OPERATIONAL VALIDATION: True")


if __name__ == "__main__":
    main()
