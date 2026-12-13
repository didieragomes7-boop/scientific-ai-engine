import json
import math
import statistics
import random

from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter

from infrastructure.system_fingerprint import SystemFingerprint
from infrastructure.resource_manager import ResourceManager
from modules.quantum.quantum_engine import QuantumEngine


THREADS = [1, 2, 4, 6, 12]
QUBITS = [12, 15, 18, 20]
TASKS = ["ghz", "superposition"]

SHOTS = 4096
REPETITIONS = 20
WARMUP = 3


def execute(engine, task, qubits):

    if task == "ghz":
        result = engine.ghz_state(
            qubits=qubits,
            shots=SHOTS
        )

        if result["correlation_rate"] != 1.0:
            raise RuntimeError("Invalid GHZ correlation")

    else:
        result = engine.superposition(
            qubits=qubits,
            shots=SHOTS
        )

    if result["device"] != "CPU":
        raise RuntimeError("Unexpected device")

    if sum(result["counts"].values()) != SHOTS:
        raise RuntimeError("Invalid shot count")


def summarize(samples):

    if not all(
        math.isfinite(x) and x > 0
        for x in samples
    ):
        raise ValueError("Invalid timing samples")

    median = statistics.median(samples)
    mean = statistics.mean(samples)
    stdev = statistics.stdev(samples)

    mad = statistics.median(
        abs(x - median) for x in samples
    )

    return {
        "samples_s": samples,
        "median_s": median,
        "mean_s": mean,
        "stdev_s": stdev,
        "cv_percent": 100 * stdev / mean,
        "relative_mad_percent": 100 * mad / median,
        "p95_s": statistics.quantiles(
            samples, n=100, method="inclusive"
        )[94],
        "max_s": max(samples)
    }


def main():

    system = SystemFingerprint()
    manager = ResourceManager()
    rng = random.Random(42)

    before = system.generate()

    report = {
        "benchmark": "CPU thread scaling 004",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "system_fingerprint": before,
        "resources_before": manager.scan(),
        "configuration": {
            "threads": THREADS,
            "qubits": QUBITS,
            "tasks": TASKS,
            "shots": SHOTS,
            "repetitions": REPETITIONS,
            "warmup": WARMUP,
            "precision": "double",
            "parallel_threshold": 14,
            "order_seed": 42
        },
        "results": []
    }

    engines = {}

    for threads in THREADS:

        engine = QuantumEngine(
            device="CPU",
            precision="double"
        )

        engine.simulator.set_options(
            max_parallel_threads=threads,
            max_parallel_experiments=1,
            max_parallel_shots=1,
            statevector_parallel_threshold=14
        )

        engines[threads] = engine

    for task in TASKS:

        for qubits in QUBITS:

            resources = manager.assess_feasibility(
                qubits=qubits,
                precision="double"
            )

            if resources["cpu"]["memory_feasible"] is not True:
                raise RuntimeError("Insufficient CPU memory")

            print(
                f"\n=== {task.upper()} | {qubits} QUBITS ===",
                flush=True
            )

            samples = {
                threads: [] for threads in THREADS
            }

            execution_orders = []

            for threads in THREADS:

                for _ in range(WARMUP):
                    execute(
                        engines[threads],
                        task,
                        qubits
                    )

            for _ in range(REPETITIONS):

                order = THREADS.copy()
                rng.shuffle(order)
                execution_orders.append(order)

                for threads in order:

                    start = perf_counter()

                    execute(
                        engines[threads],
                        task,
                        qubits
                    )

                    elapsed = perf_counter() - start

                    samples[threads].append(elapsed)

            stats = {
                threads: summarize(samples[threads])
                for threads in THREADS
            }

            baseline = stats[1]["median_s"]

            best = min(
                THREADS,
                key=lambda t: stats[t]["median_s"]
            )

            for threads in THREADS:

                row = stats[threads]

                row["threads"] = threads
                row["speedup_vs_one_thread"] = (
                    baseline / row["median_s"]
                )

                print(
                    f"{threads:2d} threads | "
                    f"Median {row['median_s'] * 1000:8.3f} ms | "
                    f"MAD {row['relative_mad_percent']:6.2f}% | "
                    f"CV {row['cv_percent']:7.2f}% | "
                    f"x{row['speedup_vs_one_thread']:6.3f}",
                    flush=True
                )

            report["results"].append({
                "task": task,
                "qubits": qubits,
                "best_observed_threads": best,
                "execution_orders": execution_orders,
                "thread_results": list(stats.values())
            })

            print("BEST OBSERVED THREAD LIMIT:", best)

    report["resources_after"] = manager.scan()

    after = system.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after

    report["total_measurements"] = sum(
        len(stats["samples_s"])
        for row in report["results"]
        for stats in row["thread_results"]
    )

    report["total_measured_shots"] = (
        report["total_measurements"] * SHOTS
    )

    path = Path("results/benchmark_004.json")

    path.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nFINGERPRINT VERIFIED:",
          report["fingerprint_verified"])

    print("TOTAL MEASUREMENTS:",
          report["total_measurements"])

    print("TOTAL MEASURED SHOTS:",
          report["total_measured_shots"])

    print("REPORT:", path)

    if not report["fingerprint_verified"]:
        raise RuntimeError("System configuration changed")


if __name__ == "__main__":
    main()
