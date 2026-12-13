import json
import platform
import statistics

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from infrastructure.resource_manager import ResourceManager
from infrastructure.system_fingerprint import SystemFingerprint
from modules.quantum.quantum_engine import QuantumEngine


QUBITS = [5, 10, 12, 15, 18, 20]
TASKS = ["ghz", "superposition"]
SHOTS = 4096
REPETITIONS = 30
WARMUP = 5
PRECISION = "double"


def execute(engine, task, qubits):

    if task == "ghz":
        result = engine.ghz_state(
            qubits=qubits,
            shots=SHOTS
        )

        if result["correlation_rate"] != 1.0:
            raise RuntimeError("Invalid GHZ correlation")

    elif task == "superposition":
        result = engine.superposition(
            qubits=qubits,
            shots=SHOTS
        )

    else:
        raise ValueError("Unknown benchmark task")

    if result["device"] != engine.device:
        raise RuntimeError("Unexpected execution device")

    if sum(result["counts"].values()) != SHOTS:
        raise RuntimeError("Invalid shot count")

    return result


def summarize(times):

    return {
        "samples_s": times,
        "mean_s": statistics.mean(times),
        "median_s": statistics.median(times),
        "min_s": min(times),
        "max_s": max(times),
        "stdev_s": statistics.stdev(times)
    }


def main():

    manager = ResourceManager()
    system = SystemFingerprint()
    fingerprint_before = system.generate()

    if not {"CPU", "GPU"}.issubset(
        QuantumEngine.available_devices()
    ):
        raise RuntimeError("CPU and GPU required")

    engines = {
        device: QuantumEngine(
            device=device,
            precision=PRECISION
        )
        for device in ("CPU", "GPU")
    }

    report = {
        "benchmark": "CPU GPU performance 003",
        "system_fingerprint": fingerprint_before,
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "platform": platform.platform(),
        "configuration": {
            "qubits": QUBITS,
            "tasks": TASKS,
            "shots": SHOTS,
            "repetitions": REPETITIONS,
            "warmup": WARMUP,
            "precision": PRECISION
        },
        "resources_before": manager.scan(),
        "results": []
    }

    for task in TASKS:

        for qubits in QUBITS:

            resources = manager.assess_feasibility(
                qubits=qubits,
                precision=PRECISION
            )

            if not (
                resources["cpu"]["memory_feasible"] is True
                and len(resources["gpu"]) == 1
                and resources["gpu"][0]["memory_feasible"] is True
            ):
                raise RuntimeError(
                    f"Insufficient memory: {qubits} qubits"
                )

            for device in engines:
                for _ in range(WARMUP):
                    execute(
                        engines[device], task, qubits
                    )

            timings = {"CPU": [], "GPU": []}

            for repetition in range(REPETITIONS):

                order = (
                    ("CPU", "GPU")
                    if repetition % 2 == 0
                    else ("GPU", "CPU")
                )

                for device in order:

                    start = perf_counter()

                    execute(
                        engines[device], task, qubits
                    )

                    elapsed = perf_counter() - start

                    timings[device].append(elapsed)

            cpu = summarize(timings["CPU"])
            gpu = summarize(timings["GPU"])

            speedup = (
                cpu["median_s"] / gpu["median_s"]
            )

            winner = (
                "GPU" if speedup > 1
                else "CPU" if speedup < 1
                else "TIE"
            )

            report["results"].append({
                "task": task,
                "qubits": qubits,
                "cpu": cpu,
                "gpu": gpu,
                "gpu_speedup": speedup,
                "fastest_device": winner
            })

            print(
                f"{task:15s} | "
                f"{qubits:2d} qubits | "
                f"CPU {cpu['median_s'] * 1000:9.3f} ms | "
                f"GPU {gpu['median_s'] * 1000:9.3f} ms | "
                f"x{speedup:7.3f} | "
                f"{winner}",
                flush=True
            )

    report["resources_after"] = manager.scan()

    fingerprint_after = system.generate()
    report["system_fingerprint_after"] = fingerprint_after
    report["fingerprint_verified"] = (
        fingerprint_before == fingerprint_after
    )

    if not report["fingerprint_verified"]:
        raise RuntimeError("System configuration changed")

    print("\nSYSTEM FINGERPRINT: VERIFIED")

    report["total_measurements"] = sum(
        len(row["cpu"]["samples_s"])
        + len(row["gpu"]["samples_s"])
        for row in report["results"]
    )

    report["total_measured_shots"] = (
        report["total_measurements"] * SHOTS
    )

    path = Path("results/benchmark_003.json")
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nTOTAL MEASUREMENTS:",
          report["total_measurements"])

    print("TOTAL MEASURED SHOTS:",
          report["total_measured_shots"])

    print("REPORT:", path)


if __name__ == "__main__":
    main()
