import os
import sys
import json
import math
import hashlib

from pathlib import Path
from datetime import datetime, timezone
from importlib.metadata import version

from qiskit import QuantumCircuit, transpile, qpy
from qiskit.quantum_info import Statevector

from qiskit_ibm_runtime import QiskitRuntimeService
from qiskit_ibm_runtime.server_side.sampler import SamplerV2


WORK = Path(os.environ["WORK"])
SHOTS = 1024
BASES = ("Z", "X")
STATES = ("00", "01", "10", "11")

assert version("qiskit") == "2.6.3"
assert version("qiskit-ibm-runtime") == "0.52.1"


def timestamp():
    return datetime.now(timezone.utc).isoformat()


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save_json(name, data):

    path = WORK / name

    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
        stream.flush()
        os.fsync(stream.fileno())

    return path


def connect():

    accounts = QiskitRuntimeService.saved_accounts()

    compatible = [
        a for a in accounts.values()
        if a.get("channel") in (
            "ibm_quantum_platform", "ibm_cloud"
        )
        and a.get("token")
    ]

    assert len(compatible) == 1, "Ambiguous saved IBM account"

    return QiskitRuntimeService(
        channel="ibm_quantum_platform",
        token=compatible[0]["token"],
        instance="open-instance",
        region="us-east"
    )


def bell_circuit(basis):

    circuit = QuantumCircuit(2, name=f"bell_{basis}")

    circuit.h(0)
    circuit.cx(0, 1)
    circuit.barrier()

    if basis == "X":
        circuit.h(0)
        circuit.h(1)

    circuit.measure_all()

    return circuit


def measurement_mapping(circuit):

    mapping = {}

    for instruction in circuit.data:

        if instruction.operation.name == "measure":

            physical = circuit.find_bit(
                instruction.qubits[0]
            ).index

            classical = circuit.find_bit(
                instruction.clbits[0]
            ).index

            mapping[classical] = physical

    assert set(mapping) == {0, 1}

    return [mapping[0], mapping[1]]


def submit(service):

    assert not (WORK / "submission_started.json").exists(), (
        "Submission already attempted. Do not resubmit."
    )

    candidates = []

    for backend in service.backends(simulator=False):

        if backend.name not in (
            "ibm_fez", "ibm_marrakesh", "ibm_kingston"
        ):
            continue

        status = backend.status()

        if status.operational and backend.num_qubits >= 2:
            candidates.append((status.pending_jobs, backend))

    assert candidates, "No qualified QPU available"

    pending, backend = min(
        candidates, key=lambda item: item[0]
    )

    print("Selected QPU:", backend.name)
    print("Pending jobs:", pending)

    circuits = [bell_circuit(basis) for basis in BASES]

    ideal = {}

    for basis, circuit in zip(BASES, circuits):

        state = Statevector.from_instruction(
            circuit.remove_final_measurements(inplace=False)
        )

        probabilities = state.probabilities_dict()

        ideal[basis] = {
            key: float(probabilities.get(key, 0))
            for key in STATES
        }

        assert math.isclose(ideal[basis]["00"], 0.5)
        assert math.isclose(ideal[basis]["11"], 0.5)
        assert ideal[basis]["01"] < 1e-12
        assert ideal[basis]["10"] < 1e-12

    print("Ideal statevector simulation: PASS")

    first = transpile(
        circuits[0],
        backend=backend,
        optimization_level=1,
        seed_transpiler=42
    )

    pair = measurement_mapping(first)

    compiled = [
        transpile(
            circuit,
            backend=backend,
            initial_layout=pair,
            optimization_level=1,
            seed_transpiler=42
        )
        for circuit in circuits
    ]

    assert all(
        measurement_mapping(circuit) == pair
        for circuit in compiled
    ), "Physical measurement mapping differs"

    print("Physical qubits:", pair)
    print("Identical measurement mapping: PASS")

    sampler = SamplerV2(mode=backend)

    sampler.options.twirling.enable_gates = False
    sampler.options.twirling.enable_measure = False
    sampler.options.dynamical_decoupling.enable = False

    qpy_path = WORK / "bell_circuits.qpy"

    with qpy_path.open("xb") as stream:
        qpy.dump(compiled, stream)

    plan = {
        "experiment": "EXP 047-B",
        "timestamp": timestamp(),
        "backend": backend.name,
        "backend_qubits": backend.num_qubits,
        "physical_qubits": pair,
        "bases": list(BASES),
        "shots_per_basis": SHOTS,
        "total_requested_shots": SHOTS * len(BASES),
        "ideal_probabilities": ideal,
        "circuit_sha256": checksum(qpy_path),
        "qiskit_version": version("qiskit"),
        "runtime_version": version("qiskit-ibm-runtime"),
        "sampler": "server_side.SamplerV2"
    }

    save_json("execution_plan.json", plan)

    print("Requested shots:", SHOTS * len(BASES))
    print("Remote quantum jobs requested: 1")

    # Durable guard against accidental repeated submission.
    save_json("submission_started.json", {
        "timestamp": timestamp(),
        "automatic_retry": False
    })

    job = sampler.run(compiled, shots=SHOTS)

    save_json("job.json", {
        "job_id": job.job_id(),
        "backend": backend.name,
        "timestamp": timestamp()
    })

    print("IBM Job ID:", job.job_id(), flush=True)

    return job


def collect(job):

    plan = json.loads(
        (WORK / "execution_plan.json").read_text()
    )

    assert checksum(WORK / "bell_circuits.qpy") == (
        plan["circuit_sha256"]
    )

    print("Job status:", job.status(), flush=True)

    result = job.result(timeout=180)

    assert len(result) == 2

    measurements = {}

    for basis, pub in zip(BASES, result):

        bits = pub.data.meas

        assert bits.num_bits == 2
        assert bits.num_shots == SHOTS

        raw = bits.get_counts()

        assert set(raw).issubset(STATES)

        counts = {
            state: int(raw.get(state, 0))
            for state in STATES
        }

        assert sum(counts.values()) == SHOTS

        probabilities = {
            state: count / SHOTS
            for state, count in counts.items()
        }

        correlation = (
            counts["00"] + counts["11"]
            - counts["01"] - counts["10"]
        ) / SHOTS

        tvd = 0.5 * sum(
            abs(
                probabilities[state]
                - plan["ideal_probabilities"][basis][state]
            )
            for state in STATES
        )

        measurements[basis] = {
            "counts": counts,
            "probabilities": probabilities,
            "correlation": correlation,
            "total_variation_distance": tvd,
            "parity_error_rate": (
                counts["01"] + counts["10"]
            ) / SHOTS
        }

        print("\nBasis:", basis)
        print(json.dumps(measurements[basis], indent=2))

    correlation_sum = (
        measurements["Z"]["correlation"]
        + measurements["X"]["correlation"]
    )

    # One-sided Hoeffding bound under independent sampling.
    alpha = 0.05

    margin = math.sqrt(
        4 * math.log(1 / alpha) / SHOTS
    )

    lower_bound = correlation_sum - margin

    report = {
        **plan,
        "completed_at": timestamp(),
        "job_id": job.job_id(),
        "measurements": measurements,
        "correlation_sum": correlation_sum,
        "separable_bound": 1.0,
        "ideal_correlation_sum": 2.0,
        "statistical_lower_bound_95": lower_bound,
        "entanglement_witness_detected": lower_bound > 1.0,
        "trusted_measurement_assumption": True,
        "independent_sampling_assumption": True,
        "hardware_execution_completed": True,
        "measurement_accounting_passed": True,
        "bell_inequality_test_performed": False
    }

    path = save_json("bell_result.json", report)

    print("\n=== QUANTUM SCIENTIFIC RESULTS ===")
    print("<ZZ>:", measurements["Z"]["correlation"])
    print("<XX>:", measurements["X"]["correlation"])
    print("Correlation sum:", correlation_sum)
    print("Statistical lower bound:", lower_bound)
    print("Entanglement witness:",
          report["entanglement_witness_detected"])

    print("Report:", path)
    print("Report SHA256:", checksum(path))
    print("Physical quantum execution: PASS")


if __name__ == "__main__":

    if (WORK / "bell_result.json").exists():

        print("Experiment already completed.")
        print("Existing report:", WORK / "bell_result.json")
        sys.exit(0)

    service = connect()

    if (WORK / "job.json").exists():

        saved = json.loads(
            (WORK / "job.json").read_text()
        )

        print("Retrieving existing job:", saved["job_id"])

        job = service.job(saved["job_id"])

    else:
        job = submit(service)

    collect(job)
