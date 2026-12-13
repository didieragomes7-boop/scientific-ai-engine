import hashlib
import json
import math
import random
import statistics
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from time import perf_counter
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint
from modules.quantum.quantum_engine import QuantumEngine


ROOT = Path(__file__).resolve().parents[1]

SHOTS = 4096
REPETITIONS = 30
WARMUP = 3
PRECISION = "double"

MIN_SPEEDUP = 1.10
MAX_CV = 20.0
MIN_WIN_RATE = 70.0


def summarize(samples):

    mean = statistics.mean(samples)
    median = statistics.median(samples)
    stdev = statistics.stdev(samples)

    return {
        "samples_s": samples,
        "median_s": median,
        "mean_s": mean,
        "stdev_s": stdev,
        "cv_percent": 100 * stdev / mean,
        "min_s": min(samples),
        "max_s": max(samples)
    }


def execute(engine, qubits, threads):

    start = perf_counter()

    record = engine.execute(
        task="ghz",
        device="CPU",
        qubits=qubits,
        shots=SHOTS,
        precision=PRECISION,
        cpu_threads=threads
    )

    elapsed = perf_counter() - start

    if record["status"] != "success":
        raise RuntimeError(str(record))

    if record["validation"]["passed"] is not True:
        raise RuntimeError("Scientific validation failed")

    if "memory_error" in record or "memory_id" not in record:
        raise RuntimeError("Scientific memory failure")

    result = record["result"]

    assert result["device"] == "CPU"
    assert result["qubits"] == qubits
    assert result["shots"] == SHOTS
    assert result["precision"] == PRECISION
    assert result["cpu_threads_limit"] == threads
    assert result["correlation_rate"] == 1.0
    assert sum(result["counts"].values()) == SHOTS

    engine_time = record["execution_time_s"]

    assert math.isfinite(elapsed) and elapsed > 0
    assert math.isfinite(engine_time) and engine_time > 0

    return elapsed, engine_time


def simulator_options(engine, threads):

    quantum = engine.get_quantum_engine(
        device="CPU",
        precision=PRECISION,
        cpu_threads=threads
    )

    options = quantum.simulator.options

    return {
        "max_parallel_threads": options.max_parallel_threads,
        "max_parallel_experiments": options.max_parallel_experiments,
        "max_parallel_shots": options.max_parallel_shots,
        "statevector_parallel_threshold":
            options.statevector_parallel_threshold
    }


def compare(default, configured):

    baseline = summarize(default)
    optimized = summarize(configured)

    speedup = (
        baseline["median_s"]
        / optimized["median_s"]
    )

    paired = statistics.median(
        a / b for a, b in zip(default, configured)
    )

    wins = sum(
        b < a for a, b in zip(default, configured)
    )

    ties = sum(
        a == b for a, b in zip(default, configured)
    )

    win_rate = 100 * wins / len(default)

    checks = {
        "stable_default":
            baseline["cv_percent"] <= MAX_CV,
        "stable_configured":
            optimized["cv_percent"] <= MAX_CV,
        "median_speedup":
            speedup >= MIN_SPEEDUP,
        "paired_speedup":
            paired >= MIN_SPEEDUP,
        "configured_win_rate":
            win_rate >= MIN_WIN_RATE
    }

    return {
        "default": baseline,
        "configured": optimized,
        "speedup": speedup,
        "paired_speedup": paired,
        "configured_wins": wins,
        "default_wins": len(default) - wins - ties,
        "ties": ties,
        "configured_win_rate_percent": win_rate,
        "time_reduction_percent": 100 * (1 - 1 / speedup),
        "checks": checks,
        "optimization_candidate": all(checks.values())
    }


def main():

    source = ROOT / "results" / "cpu_optimization_profile_001.json"

    raw = source.read_bytes()
    profile = json.loads(raw)

    source_hash = hashlib.sha256(raw).hexdigest()

    assert profile["configuration"]["shots"] == SHOTS
    assert profile["configuration"]["precision"] == PRECISION

    candidates = sorted(
        [
            entry for entry in profile["entries"]
            if entry["task"] == "ghz"
        ],
        key=lambda entry: entry["qubits"]
    )

    assert [e["qubits"] for e in candidates] == [
        12, 15, 18, 20
    ]

    fingerprint = SystemFingerprint()
    before = fingerprint.generate()

    compatible = (
        before == profile["system_fingerprint"]
    )

    print("Historical profile compatibility:", compatible)
    print("CPU thread capacity:", QuantumEngine.cpu_thread_capacity())

    report = {
        "benchmark": "Operational CPU comparison 006",
        "experiment": "EXP 018-B",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "system_fingerprint": before,
        "historical_profile_compatible": compatible,
        "source_profile": str(source.relative_to(ROOT)),
        "source_profile_sha256": source_hash,
        "configuration": {
            "task": "ghz",
            "shots": SHOTS,
            "precision": PRECISION,
            "repetitions": REPETITIONS,
            "warmup": WARMUP,
            "order_seed": 42,
            "simulator_seed": 42,
            "minimum_speedup": MIN_SPEEDUP,
            "maximum_cv_percent": MAX_CV,
            "minimum_win_rate_percent": MIN_WIN_RATE,
            "primary_metric": "end_to_end_wall_time"
        },
        "results": []
    }

    rng = random.Random(42)

    execution_count = 0
    measured_count = 0

    with tempfile.TemporaryDirectory() as directory:

        temporary_memory = ScientificMemory(
            db_path=Path(directory) / "scientific_memory.db"
        )

        # Redirect only memory construction.
        # Real simulations, validation and SQLite writes
        # remain active.

        with patch(
            "core.engine.ScientificMemory",
            return_value=temporary_memory
        ):
            engine = ScientificEngine()

        for candidate in candidates:

            qubits = candidate["qubits"]
            threads = candidate["recommended_threads"]

            QuantumEngine.validate_cpu_threads(
                "CPU", threads
            )

            limits = {
                "DEFAULT": None,
                "CONFIGURED": threads
            }

            print(
                f"\n=== GHZ {qubits} Q | "
                f"CPU DEFAULT VS {threads} THREADS ===",
                flush=True
            )

            options = {
                mode: simulator_options(engine, limit)
                for mode, limit in limits.items()
            }

            assert (
                options["CONFIGURED"]["max_parallel_threads"]
                == threads
            )

            for mode in limits:

                for _ in range(WARMUP):

                    execute(
                        engine, qubits, limits[mode]
                    )

                    execution_count += 1

            wall = {
                mode: [] for mode in limits
            }

            internal = {
                mode: [] for mode in limits
            }

            # Balanced execution order:
            # half default-first, half configured-first.

            orders = (
                [("DEFAULT", "CONFIGURED")]
                * (REPETITIONS // 2)
                + [("CONFIGURED", "DEFAULT")]
                * (REPETITIONS // 2)
            )

            rng.shuffle(orders)

            for index, order in enumerate(orders, 1):

                for mode in order:

                    elapsed, engine_time = execute(
                        engine, qubits, limits[mode]
                    )

                    wall[mode].append(elapsed)
                    internal[mode].append(engine_time)

                    execution_count += 1
                    measured_count += 1

                if index % 10 == 0:
                    print(
                        f"Completed {index}/{REPETITIONS} pairs",
                        flush=True
                    )

            wall_result = compare(
                wall["DEFAULT"],
                wall["CONFIGURED"]
            )

            engine_result = compare(
                internal["DEFAULT"],
                internal["CONFIGURED"]
            )

            row = {
                "task": "ghz",
                "qubits": qubits,
                "configured_cpu_threads": threads,
                "simulator_options": options,
                "execution_orders": orders,
                "wall_time": wall_result,
                "engine_time": engine_result
            }

            report["results"].append(row)

            print(
                "DEFAULT MEDIAN:",
                round(wall_result["default"]["median_s"] * 1000, 3),
                "ms"
            )

            print(
                "CONFIGURED MEDIAN:",
                round(wall_result["configured"]["median_s"] * 1000, 3),
                "ms"
            )

            print(
                "WALL SPEEDUP:",
                round(wall_result["speedup"], 4)
            )

            print(
                "ENGINE SPEEDUP:",
                round(engine_result["speedup"], 4)
            )

            print(
                "DEFAULT CV:",
                round(wall_result["default"]["cv_percent"], 2),
                "%"
            )

            print(
                "CONFIGURED CV:",
                round(wall_result["configured"]["cv_percent"], 2),
                "%"
            )

            print(
                "CONFIGURED WINS:",
                f'{wall_result["configured_wins"]}/{REPETITIONS}'
            )

            print(
                "OPTIMIZATION CANDIDATE:",
                wall_result["optimization_candidate"]
            )

    after = fingerprint.generate()

    report["system_fingerprint_after"] = after
    report["fingerprint_verified"] = before == after

    report["source_profile_unchanged"] = (
        hashlib.sha256(source.read_bytes()).hexdigest()
        == source_hash
    )

    report["total_executions"] = execution_count
    report["total_measurements"] = measured_count
    report["total_measured_shots"] = measured_count * SHOTS
    report["total_simulated_shots"] = execution_count * SHOTS

    assert measured_count == 240
    assert execution_count == 264

    assert report["fingerprint_verified"]
    assert report["source_profile_unchanged"]

    report["eligible_candidates"] = sum(
        row["wall_time"]["optimization_candidate"]
        for row in report["results"]
    )

    destination = ROOT / "results" / "benchmark_006.json"

    with destination.open("x", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL BENCHMARK RESULTS ===")
    print("Scientific executions:", execution_count)
    print("Measured executions:", measured_count)
    print("Measured shots:", report["total_measured_shots"])
    print("Total simulated shots:", report["total_simulated_shots"])
    print("Scientific validation: PASS")
    print("Fingerprint verified: PASS")
    print("Original CPU profile unchanged: PASS")

    print(
        "Optimization candidates:",
        f'{report["eligible_candidates"]}/4'
    )

    print("\nQUBITS | THREADS | DEFAULT ms | CONFIG ms | SPEEDUP | CANDIDATE")

    for row in report["results"]:

        data = row["wall_time"]

        print(
            f'{row["qubits"]:6d} | '
            f'{row["configured_cpu_threads"]:7d} | '
            f'{data["default"]["median_s"] * 1000:10.3f} | '
            f'{data["configured"]["median_s"] * 1000:9.3f} | '
            f'{data["speedup"]:7.3f} | '
            f'{data["optimization_candidate"]}'
        )

    print("Report:", destination)
    print(
        "Report SHA256:",
        hashlib.sha256(destination.read_bytes()).hexdigest()
    )


if __name__ == "__main__":
    main()
