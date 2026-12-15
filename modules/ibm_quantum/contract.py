import math
import re
import json
import hashlib

from pathlib import Path


STATES = ("00", "01", "10", "11")
BASES = ("Z", "X")
SHOTS = 1024
LIMIT = 4 * 1024 * 1024

BACKENDS = (
    "ibm_fez",
    "ibm_kingston",
    "ibm_marrakesh"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def checksum(path):

    path = Path(path)

    require(
        path.is_file()
        and 0 < path.stat().st_size <= LIMIT,
        "Missing or oversized evidence"
    )

    return hashlib.sha256(path.read_bytes()).hexdigest()


def validate_request(request):

    require(
        type(request) is dict
        and set(request) == {
            "evidence_path", "evidence_sha256"
        },
        "Invalid IBM request"
    )

    path = request["evidence_path"]
    digest = request["evidence_sha256"]

    require(
        type(path) is str
        and 0 < len(path) <= 4096
        and "\x00" not in path
        and Path(path).is_absolute(),
        "Invalid evidence path"
    )

    require(
        type(digest) is str
        and re.fullmatch("[0-9a-f]{64}", digest) is not None,
        "Invalid evidence digest"
    )

    return dict(request)


def analyze_counts(measurements):

    require(
        type(measurements) is dict
        and set(measurements) == set(BASES),
        "Invalid measurement bases"
    )

    results = {}

    for basis in BASES:

        counts = measurements[basis]

        require(
            type(counts) is dict
            and set(counts) == set(STATES),
            "Invalid measurement outcomes"
        )

        require(
            all(type(n) is int and n >= 0
                for n in counts.values())
            and sum(counts.values()) == SHOTS,
            "Invalid shot accounting"
        )

        probabilities = {
            state: counts[state] / SHOTS
            for state in STATES
        }

        error = (counts["01"] + counts["10"]) / SHOTS

        tvd = 0.5 * sum(
            abs(probabilities[state] - (
                0.5 if state in ("00", "11") else 0
            ))
            for state in STATES
        )

        results[basis] = {
            "counts": dict(counts),
            "probabilities": probabilities,
            "correlation": 1 - 2 * error,
            "parity_error_rate": error,
            "total_variation_distance": tvd
        }

    witness = sum(
        result["correlation"]
        for result in results.values()
    )

    margin = math.sqrt(4 * math.log(20) / SHOTS)

    lower = witness - margin

    return {
        "measurements": results,
        "total_shots": SHOTS * len(BASES),
        "correlation_sum": witness,
        "separable_bound": 1.0,
        "statistical_lower_bound_95": lower,
        "entanglement_witness_detected": lower > 1.0,
        "trusted_measurement_assumption": True,
        "independent_sampling_assumption": True,
        "comparable_state_preparation_assumption": True,
        "bell_inequality_test_performed": False
    }


def load_evidence(request):

    request = validate_request(request)

    logs = (Path.home() / "scientific-lab/logs").resolve()

    path = Path(request["evidence_path"]).resolve(strict=True)

    require(
        path.is_relative_to(logs)
        and path.name == "bell_result.json",
        "Evidence outside permitted workspace"
    )

    require(
        checksum(path) == request["evidence_sha256"],
        "IBM evidence digest mismatch"
    )

    report = json.loads(path.read_text())

    def artifact(name):

        candidate = (path.parent / name).resolve(strict=True)

        require(
            candidate.parent == path.parent
            and candidate.name == name,
            "Unexpected evidence artifact location"
        )

        checksum(candidate)
        return candidate

    plan = json.loads(
        artifact("execution_plan.json").read_text()
    )

    job = json.loads(
        artifact("job.json").read_text()
    )

    require(
        all(report.get(k) == v for k, v in plan.items()),
        "Execution plan mismatch"
    )

    require(
        report["job_id"] == job["job_id"]
        and report["backend"] == job["backend"],
        "Job provenance mismatch"
    )

    require(
        type(report["job_id"]) is str
        and re.fullmatch(
            "[A-Za-z0-9_-]{1,128}", report["job_id"]
        ) is not None,
        "Invalid IBM job identifier"
    )

    require(
        report["backend"] in BACKENDS
        and report["backend_qubits"] == 156,
        "Unexpected QPU"
    )

    pair = report["physical_qubits"]

    require(
        type(pair) is list and len(pair) == 2
        and all(type(q) is int and 0 <= q < 156
                for q in pair)
        and pair[0] != pair[1],
        "Invalid physical qubit mapping"
    )

    require(
        report["bases"] == list(BASES)
        and report["shots_per_basis"] == SHOTS
        and report["total_requested_shots"] == 2048,
        "Unexpected Bell protocol"
    )

    require(
        report["qiskit_version"] == "2.6.3"
        and report["runtime_version"] == "0.52.1"
        and report["sampler"] == "server_side.SamplerV2",
        "Unexpected execution environment"
    )

    require(
        checksum(artifact("bell_circuits.qpy"))
        == report["circuit_sha256"],
        "Circuit integrity mismatch"
    )

    for basis in BASES:

        ideal = report["ideal_probabilities"][basis]

        require(
            set(ideal) == set(STATES),
            "Invalid ideal distribution"
        )

        for state in STATES:

            expected = 0.5 if state in ("00", "11") else 0

            require(
                math.isclose(
                    ideal[state], expected, abs_tol=1e-12
                ),
                "Unexpected ideal probability"
            )

    require(
        report["hardware_execution_completed"] is True
        and report["measurement_accounting_passed"] is True,
        "Incomplete hardware evidence"
    )

    counts = {
        basis: report["measurements"][basis]["counts"]
        for basis in BASES
    }

    calculated = analyze_counts(counts)

    for basis in BASES:

        for key in (
            "correlation",
            "parity_error_rate",
            "total_variation_distance"
        ):

            require(
                math.isclose(
                    calculated["measurements"][basis][key],
                    report["measurements"][basis][key],
                    abs_tol=1e-12
                ),
                "Historical measurement mismatch"
            )

        require(
            calculated["measurements"][basis]["probabilities"]
            == report["measurements"][basis]["probabilities"],
            "Historical probability mismatch"
        )

    for key in (
        "correlation_sum",
        "statistical_lower_bound_95"
    ):

        require(
            math.isclose(
                calculated[key], report[key], abs_tol=1e-12
            ),
            "Historical witness mismatch"
        )

    require(
        calculated["entanglement_witness_detected"]
        is report["entanglement_witness_detected"],
        "Historical witness decision mismatch"
    )

    return report, calculated
