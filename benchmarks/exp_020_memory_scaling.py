import hashlib
import json
import resource
import subprocess
import sys
import tempfile
import time

from pathlib import Path
from datetime import datetime, timezone

import psutil

from infrastructure.system_fingerprint import SystemFingerprint
from infrastructure.resource_manager import ResourceManager
from modules.quantum.quantum_engine import QuantumEngine
from modules.quantum.circuit_factory import CircuitFactory
from validation.scientific_validator import ScientificValidator


ROOT = Path(__file__).resolve().parents[1]

MIB = 1024**2

QUBITS = (20, 22, 24, 26)
SHOTS = 4096
PRECISION = "double"

MEMORY_FACTOR = 3
EXTRA_HEADROOM = 512 * MIB
MIN_FREE_MEMORY = 512 * MIB

TIMEOUT = 120
POLL_INTERVAL = 0.05


def gpu_memory():

    output = subprocess.check_output(
        [
            "nvidia-smi",
            "--query-gpu=memory.total,memory.used,memory.free",
            "--format=csv,noheader,nounits"
        ],
        text=True,
        timeout=2
    )

    rows = output.strip().splitlines()

    if len(rows) != 1:
        raise RuntimeError("Single GPU required")

    total, used, free = [
        int(value.strip()) * MIB
        for value in rows[0].split(",")
    ]

    if not (
        total > 0
        and 0 <= used <= total
        and 0 <= free <= total
    ):
        raise RuntimeError("Invalid GPU memory telemetry")

    return {
        "total_bytes": total,
        "used_bytes": used,
        "free_bytes": free
    }


def peak_rss():

    # Linux / WSL: ru_maxrss is expressed in KiB.
    return resource.getrusage(
        resource.RUSAGE_SELF
    ).ru_maxrss * 1024


def child(device, qubits, destination):

    if device not in ("CPU", "GPU"):
        raise ValueError("Invalid probe device")

    if qubits not in QUBITS:
        raise ValueError("Invalid probe qubit count")

    engine = QuantumEngine(
        device=device,
        precision=PRECISION
    )

    estimate = ResourceManager.estimate_statevector_memory(
        qubits,
        PRECISION
    )

    required = estimate["required_bytes"]

    conservative_requirement = (
        MEMORY_FACTOR * required + EXTRA_HEADROOM
    )

    if conservative_requirement > (
        0.8 * psutil.virtual_memory().available
    ):
        raise RuntimeError("Insufficient host memory")

    if device == "GPU":

        if conservative_requirement > (
            0.8 * gpu_memory()["free_bytes"]
        ):
            raise RuntimeError("Insufficient GPU memory")

    circuit = CircuitFactory.ghz(qubits)

    initial_rss = psutil.Process().memory_info().rss
    initial_peak = peak_rss()

    # Experimental direct simulator access.
    # Production QuantumEngine limits remain unchanged.

    start = time.perf_counter()

    result = engine.simulator.run(
        circuit,
        shots=SHOTS,
        seed_simulator=42
    ).result()

    elapsed = time.perf_counter() - start

    simulation_peak = peak_rss()

    if not result.success:
        raise RuntimeError(str(result.status))

    metadata = result.results[0].metadata

    if metadata.get("device") != device:
        raise RuntimeError("Unexpected execution device")

    if metadata.get("method") != "statevector":
        raise RuntimeError("Unexpected simulation method")

    counts = result.get_counts()

    validation = ScientificValidator().validate_ghz({
        "qubits": qubits,
        "shots": SHOTS,
        "counts": counts,
        "probabilities": {
            state: count / SHOTS
            for state, count in counts.items()
        }
    })

    report = {
        "device": device,
        "qubits": qubits,
        "shots": SHOTS,
        "precision": PRECISION,
        "method": metadata.get("method"),
        "statevector_bytes": required,
        "simulation_time_s": elapsed,
        "initial_process_rss_bytes": initial_rss,
        "initial_process_peak_rss_bytes": initial_peak,
        "simulation_process_peak_rss_bytes":
            simulation_peak,
        "final_process_peak_rss_bytes": peak_rss(),
        "validation": validation,
        "counts": counts
    }

    with destination.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )


def probe(device, qubits):

    estimate = ResourceManager.estimate_statevector_memory(
        qubits,
        PRECISION
    )

    required = estimate["required_bytes"]

    conservative_requirement = (
        MEMORY_FACTOR * required + EXTRA_HEADROOM
    )

    row = {
        "device": device,
        "qubits": qubits,
        "statevector_bytes": required,
        "conservative_requirement_bytes":
            conservative_requirement,
        "status": "pending"
    }

    try:

        host_before = psutil.virtual_memory().available

        gpu_before = (
            gpu_memory()
            if device == "GPU" else None
        )

        row["host_available_before_bytes"] = host_before
        row["gpu_before"] = gpu_before

        if conservative_requirement > 0.8 * host_before:

            row["status"] = "skipped"
            row["reason"] = "Conservative host memory limit"

            return row

        if (
            gpu_before is not None
            and conservative_requirement
            > 0.8 * gpu_before["free_bytes"]
        ):

            row["status"] = "skipped"
            row["reason"] = "Conservative GPU memory limit"

            return row

        minimum_host_available = host_before

        peak_gpu_used = (
            gpu_before["used_bytes"]
            if gpu_before is not None else None
        )

        gpu_samples = 0

        with tempfile.TemporaryDirectory() as directory:

            directory = Path(directory)

            destination = directory / "child_report.json"
            logfile = directory / "process.log"

            with logfile.open("w") as log:

                process = subprocess.Popen(
                    [
                        sys.executable,
                        "-m",
                        "benchmarks.exp_020_memory_scaling",
                        "--child",
                        device,
                        str(qubits),
                        str(destination)
                    ],
                    cwd=ROOT,
                    stdout=log,
                    stderr=subprocess.STDOUT
                )

                start = time.monotonic()

                try:

                    while process.poll() is None:

                        if time.monotonic() - start > TIMEOUT:
                            raise RuntimeError("Probe timeout")

                        available = (
                            psutil.virtual_memory().available
                        )

                        minimum_host_available = min(
                            minimum_host_available,
                            available
                        )

                        if available < MIN_FREE_MEMORY:
                            raise RuntimeError(
                                "Host memory safety threshold"
                            )

                        if device == "GPU":

                            sample = gpu_memory()

                            gpu_samples += 1

                            peak_gpu_used = max(
                                peak_gpu_used,
                                sample["used_bytes"]
                            )

                            if (
                                sample["free_bytes"]
                                < MIN_FREE_MEMORY
                            ):
                                raise RuntimeError(
                                    "GPU memory safety threshold"
                                )

                        time.sleep(POLL_INTERVAL)

                finally:

                    if process.poll() is None:

                        process.terminate()

                        try:
                            process.wait(timeout=3)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait()

            if process.returncode != 0:

                raise RuntimeError(
                    "Child process failed: "
                    + logfile.read_text()[-2000:]
                )

            data = json.loads(destination.read_text())

        row.update(data)

        row["minimum_observed_host_available_bytes"] = (
            minimum_host_available
        )

        row["gpu_telemetry_samples"] = gpu_samples

        row["peak_observed_gpu_used_bytes"] = peak_gpu_used

        row["peak_observed_gpu_delta_bytes"] = (
            max(
                0,
                peak_gpu_used - gpu_before["used_bytes"]
            )
            if gpu_before is not None else None
        )

        row["status"] = (
            "passed"
            if data["validation"]["passed"] is True
            else "validation_failed"
        )

    except Exception as error:

        row["status"] = "error"
        row["reason"] = str(error)

    return row


def main():

    destination = (
        ROOT / "results" / "exp_020_memory_scaling.json"
    )

    if destination.exists():
        raise FileExistsError(destination)

    fingerprint = SystemFingerprint()

    before = fingerprint.generate()

    available_devices = QuantumEngine.available_devices()

    report = {
        "experiment": "EXP 020-A",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "configuration": {
            "qubits": QUBITS,
            "shots": SHOTS,
            "precision": PRECISION,
            "task": "ghz",
            "memory_factor": MEMORY_FACTOR,
            "extra_headroom_bytes": EXTRA_HEADROOM,
            "minimum_free_memory_bytes": MIN_FREE_MEMORY,
            "timeout_s": TIMEOUT,
            "poll_interval_s": POLL_INTERVAL
        },
        "available_devices": available_devices,
        "results": []
    }

    for device in ("CPU", "GPU"):

        if device not in available_devices:

            print(device, "UNAVAILABLE", flush=True)
            continue

        for qubits in QUBITS:

            print(
                f"\n=== {device} | {qubits} Q ===",
                flush=True
            )

            row = probe(device, qubits)

            report["results"].append(row)

            print("Status:", row["status"])

            print(
                "Statevector:",
                row["statevector_bytes"] / MIB,
                "MiB"
            )

            if row["status"] != "passed":

                print("Reason:", row.get("reason"))
                print("Scaling stopped for", device)
                break

            print(
                "Process peak RSS:",
                round(
                    row["simulation_process_peak_rss_bytes"]
                    / MIB, 2
                ),
                "MiB"
            )

            if device == "GPU":

                print(
                    "Observed GPU memory delta:",
                    round(
                        row["peak_observed_gpu_delta_bytes"]
                        / MIB, 2
                    ),
                    "MiB"
                )

                print(
                    "GPU telemetry samples:",
                    row["gpu_telemetry_samples"]
                )

            print(
                "Simulation time:",
                round(row["simulation_time_s"], 6),
                "s"
            )

            print("Scientific validation: PASS")

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after

    report["validated_cases"] = sum(
        row["status"] == "passed"
        for row in report["results"]
    )

    report["maximum_validated_qubits"] = {
        device: max(
            (
                row["qubits"]
                for row in report["results"]
                if row["device"] == device
                and row["status"] == "passed"
            ),
            default=None
        )
        for device in ("CPU", "GPU")
    }

    with destination.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL SCALING RESULTS ===")
    print("Validated cases:", report["validated_cases"], "/8")

    print(
        "Maximum validated qubits:",
        report["maximum_validated_qubits"]
    )

    print(
        "Fingerprint verified:",
        report["fingerprint_verified"]
    )

    print("Report:", destination)

    print(
        "Report SHA256:",
        hashlib.sha256(destination.read_bytes()).hexdigest()
    )

    print("Production execution limit: UNCHANGED")

    if not report["fingerprint_verified"]:
        raise RuntimeError("System fingerprint changed")


if __name__ == "__main__":

    if len(sys.argv) == 5 and sys.argv[1] == "--child":

        child(
            sys.argv[2],
            int(sys.argv[3]),
            Path(sys.argv[4])
        )

    else:

        main()
