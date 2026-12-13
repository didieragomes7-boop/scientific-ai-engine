import json
import random
import statistics

from pathlib import Path
from datetime import datetime, timezone
from time import perf_counter

from infrastructure.system_fingerprint import SystemFingerprint
from infrastructure.resource_manager import ResourceManager
from modules.quantum.quantum_engine import QuantumEngine
from benchmarks.benchmark_004 import summarize


SHOTS = 4096
REPETITIONS = 30
WARMUP = 3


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
        raise ValueError("Unsupported task")

    if result["device"] != engine.device:
        raise RuntimeError("Unexpected device")

    if sum(result["counts"].values()) != SHOTS:
        raise RuntimeError("Invalid shot count")


def main():

    system = SystemFingerprint()
    manager = ResourceManager()
    rng = random.Random(42)

    profile = json.loads(
        Path(
            "results/cpu_optimization_profile_001.json"
        ).read_text(encoding="utf-8")
    )

    before = system.generate()

    assert profile["system_fingerprint"] == before
    assert profile["configuration"]["shots"] == SHOTS
    assert profile["configuration"]["precision"] == "double"

    print("CPU PROFILE COMPATIBILITY: PASS")

    report = {
        "benchmark": "Optimized CPU vs GPU 005",
        "timestamp": datetime.now(
            timezone.utc
        ).isoformat(),
        "system_fingerprint": before,
        "resources_before": manager.scan(),
        "cpu_profile": profile,
        "configuration": {
            "shots": SHOTS,
            "repetitions": REPETITIONS,
            "warmup": WARMUP,
            "precision": "double",
            "order_seed": 42
        },
        "results": []
    }

    gpu = QuantumEngine(
        device="GPU",
        precision="double"
    )

    for entry in profile["entries"]:

        task = entry["task"]
        qubits = entry["qubits"]
        threads = entry["recommended_threads"]

        if threads is None:
            raise RuntimeError("Missing CPU recommendation")

        resources = manager.assess_feasibility(
            qubits=qubits,
            precision="double"
        )

        assert resources["cpu"]["memory_feasible"] is True
        assert len(resources["gpu"]) == 1
        assert resources["gpu"][0]["memory_feasible"] is True

        cpu = QuantumEngine(
            device="CPU",
            precision="double"
        )

        cpu.simulator.set_options(
            max_parallel_threads=threads,
            max_parallel_experiments=1,
            max_parallel_shots=1,
            statevector_parallel_threshold=14
        )

        engines = {
            "CPU": cpu,
            "GPU": gpu
        }

        samples = {
            "CPU": [],
            "GPU": []
        }

        for engine in engines.values():
            for _ in range(WARMUP):
                execute(engine, task, qubits)

        orders = []

        for _ in range(REPETITIONS):

            order = ["CPU", "GPU"]
            rng.shuffle(order)
            orders.append(order)

            for device in order:

                start = perf_counter()

                execute(
                    engines[device],
                    task,
                    qubits
                )

                samples[device].append(
                    perf_counter() - start
                )

        cpu_stats = summarize(samples["CPU"])
        gpu_stats = summarize(samples["GPU"])

        speedup = (
            cpu_stats["median_s"]
            / gpu_stats["median_s"]
        )

        paired_speedup = statistics.median(
            c / g
            for c, g in zip(
                samples["CPU"],
                samples["GPU"]
            )
        )

        gpu_wins = sum(
            g < c
            for c, g in zip(
                samples["CPU"],
                samples["GPU"]
            )
        )

        cpu_wins = sum(
            c < g
            for c, g in zip(
                samples["CPU"],
                samples["GPU"]
            )
        )

        report["results"].append({
            "task": task,
            "qubits": qubits,
            "cpu_threads": threads,
            "cpu": cpu_stats,
            "gpu": gpu_stats,
            "gpu_speedup": speedup,
            "paired_speedup": paired_speedup,
            "gpu_wins": gpu_wins,
            "cpu_wins": cpu_wins,
            "ties": REPETITIONS - gpu_wins - cpu_wins,
            "gpu_win_rate_percent": (
                100 * gpu_wins / REPETITIONS
            ),
            "execution_orders": orders
        })

        print(
            f"\n{task.upper()} | {qubits} Q | "
            f"CPU {threads} threads"
        )

        for device, stats in (
            ("CPU", cpu_stats),
            ("GPU", gpu_stats)
        ):
            print(
                f"  {device} | "
                f"Median {stats['median_s']*1000:8.3f} ms | "
                f"CV {stats['cv_percent']:6.2f}% | "
                f"MAD {stats['relative_mad_percent']:6.2f}%"
            )

        print(f"  GPU SPEEDUP: x{speedup:.3f}")
        print(f"  PAIRED SPEEDUP: x{paired_speedup:.3f}")
        print(f"  GPU WINS: {gpu_wins}/{REPETITIONS}")
        print(f"  CPU WINS: {cpu_wins}/{REPETITIONS}")

    report["resources_after"] = manager.scan()

    after = system.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after

    report["total_measurements"] = sum(
        len(row[device]["samples_s"])
        for row in report["results"]
        for device in ("cpu", "gpu")
    )

    report["total_measured_shots"] = (
        report["total_measurements"] * SHOTS
    )

    destination = Path("results/benchmark_005.json")

    destination.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nFINGERPRINT VERIFIED:",
          report["fingerprint_verified"])
    print("TOTAL MEASUREMENTS:",
          report["total_measurements"])
    print("TOTAL MEASURED SHOTS:",
          report["total_measured_shots"])
    print("REPORT:", destination)

    if not report["fingerprint_verified"]:
        raise RuntimeError("System configuration changed")


if __name__ == "__main__":
    main()
