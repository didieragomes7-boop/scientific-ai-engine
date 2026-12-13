import hashlib
import json
import random
import subprocess
import sys
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch

from core.engine import ScientificEngine
from memory.scientific_memory import ScientificMemory
from infrastructure.system_fingerprint import SystemFingerprint

from benchmarks.benchmark_006 import (
    execute,
    compare,
    simulator_options
)


ROOT = Path(__file__).resolve().parents[1]

SOURCE = ROOT / "results" / "benchmark_006.json"

EXPECTED_HASH = (
    "1d7b9b9ccb2ce34f155b0c911c3f25464"
    "d51fa345c8ee93310d4052fe5d2ac64"
)

QUBITS = 12
THREADS = 4
REPETITIONS = 30
WARMUP = 3
SHOTS = 4096

SEEDS = (43, 44)


def verify_source():

    raw = SOURCE.read_bytes()

    assert hashlib.sha256(raw).hexdigest() == EXPECTED_HASH

    source = json.loads(raw)

    assert source["fingerprint_verified"] is True

    matches = [
        row for row in source["results"]
        if row["task"] == "ghz"
        and row["qubits"] == QUBITS
    ]

    assert len(matches) == 1

    candidate = matches[0]

    assert candidate["configured_cpu_threads"] == THREADS
    assert candidate["wall_time"]["optimization_candidate"]

    return source


def run_session(seed, destination):

    source = verify_source()

    fingerprint = SystemFingerprint()

    before = fingerprint.generate()

    assert before == source["system_fingerprint"]

    limits = {
        "DEFAULT": None,
        "CONFIGURED": THREADS
    }

    wall = {
        mode: [] for mode in limits
    }

    internal = {
        mode: [] for mode in limits
    }

    orders = (
        [("DEFAULT", "CONFIGURED")] * 15
        + [("CONFIGURED", "DEFAULT")] * 15
    )

    random.Random(seed).shuffle(orders)

    with tempfile.TemporaryDirectory() as directory:

        memory = ScientificMemory(
            db_path=Path(directory) / "scientific_memory.db"
        )

        with patch(
            "core.engine.ScientificMemory",
            return_value=memory
        ):
            engine = ScientificEngine()

        options = {
            mode: simulator_options(engine, limit)
            for mode, limit in limits.items()
        }

        assert (
            options["CONFIGURED"]["max_parallel_threads"]
            == THREADS
        )

        for mode in limits:

            for _ in range(WARMUP):

                execute(
                    engine,
                    QUBITS,
                    limits[mode]
                )

        for index, order in enumerate(orders, 1):

            for mode in order:

                elapsed, engine_time = execute(
                    engine,
                    QUBITS,
                    limits[mode]
                )

                wall[mode].append(elapsed)
                internal[mode].append(engine_time)

            if index % 10 == 0:

                print(
                    f"Session {seed}: "
                    f"{index}/{REPETITIONS} pairs",
                    flush=True
                )

    after = fingerprint.generate()

    assert before == after

    wall_result = compare(
        wall["DEFAULT"],
        wall["CONFIGURED"]
    )

    engine_result = compare(
        internal["DEFAULT"],
        internal["CONFIGURED"]
    )

    qualified = (
        wall_result["optimization_candidate"]
        and engine_result["optimization_candidate"]
    )

    report = {
        "seed": seed,
        "system_fingerprint": before,
        "system_fingerprint_after": after,
        "fingerprint_verified": True,
        "simulator_options": options,
        "execution_orders": orders,
        "wall_time": wall_result,
        "engine_time": engine_result,
        "qualified": qualified,
        "measured_executions": 2 * REPETITIONS,
        "total_executions": 2 * (REPETITIONS + WARMUP)
    }

    with destination.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print(
        f"Session {seed} | "
        f"Wall x{wall_result['speedup']:.4f} | "
        f"Engine x{engine_result['speedup']:.4f} | "
        f"Qualified: {qualified}",
        flush=True
    )


def main():

    source = verify_source()

    destination = ROOT / "results" / "benchmark_007.json"

    if destination.exists():

        raise FileExistsError(destination)

    sessions = []

    with tempfile.TemporaryDirectory() as directory:

        for seed in SEEDS:

            path = Path(directory) / f"session_{seed}.json"

            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "benchmarks.benchmark_007",
                    "--session",
                    str(seed),
                    str(path)
                ],
                cwd=ROOT,
                check=True
            )

            sessions.append(
                json.loads(path.read_text())
            )

    verify_source()

    qualified = all(
        session["qualified"]
        for session in sessions
    )

    measured = sum(
        session["measured_executions"]
        for session in sessions
    )

    executions = sum(
        session["total_executions"]
        for session in sessions
    )

    report = {
        "experiment": "EXP 018-C",
        "benchmark": "CPU optimization confirmation 007",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "source_benchmark": "results/benchmark_006.json",
        "source_sha256": EXPECTED_HASH,
        "configuration": {
            "task": "ghz",
            "qubits": QUBITS,
            "cpu_threads": THREADS,
            "shots": SHOTS,
            "precision": "double",
            "repetitions_per_session": REPETITIONS,
            "warmup_per_mode": WARMUP
        },
        "qualification_policy": {
            "required_sessions": len(SEEDS),
            "minimum_median_speedup": 1.10,
            "minimum_paired_speedup": 1.10,
            "maximum_cv_percent": 20.0,
            "minimum_win_rate_percent": 70.0,
            "require_wall_and_engine_qualification": True
        },
        "system_fingerprint": source["system_fingerprint"],
        "sessions": sessions,
        "total_measurements": measured,
        "total_executions": executions,
        "total_measured_shots": measured * SHOTS,
        "total_simulated_shots": executions * SHOTS,
        "eligible_for_integration": qualified,
        "decision": (
            "CANDIDATE_CONFIRMED"
            if qualified
            else "ABSTAIN_KEEP_CPU_DEFAULT"
        )
    }

    assert measured == 120
    assert executions == 132

    with destination.open("x", encoding="utf-8") as file:

        json.dump(
            report,
            file,
            indent=4,
            allow_nan=False
        )

    print("\n=== FINAL QUALIFICATION ===")

    for session in sessions:

        print("\nSESSION:", session["seed"])

        for metric in ("wall_time", "engine_time"):

            result = session[metric]

            print(
                metric,
                "| Speedup:",
                round(result["speedup"], 4),
                "| Paired:",
                round(result["paired_speedup"], 4),
                "| Wins:",
                result["configured_wins"],
                "/30"
            )

            print("Checks:", result["checks"])

    print("\nScientific executions:", executions)
    print("Measured executions:", measured)
    print("Total simulated shots:", executions * SHOTS)
    print("Scientific validation: PASS")
    print("Source integrity: PASS")
    print("DECISION:", report["decision"])
    print("Report:", destination)

    print(
        "Report SHA256:",
        hashlib.sha256(destination.read_bytes()).hexdigest()
    )


if __name__ == "__main__":

    if len(sys.argv) == 4 and sys.argv[1] == "--session":

        run_session(
            int(sys.argv[2]),
            Path(sys.argv[3])
        )

    else:

        main()
