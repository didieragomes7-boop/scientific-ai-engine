import json
import statistics

from pathlib import Path
from time import perf_counter
from datetime import datetime, timezone

from core.engine import ScientificEngine


def main():
    engine = ScientificEngine()

    repetitions = 30
    timings = []
    internal_timings = []
    successful = 0

    # Warm-up
    warmup = engine.execute("bell_state")

    if warmup["status"] != "success":
        raise RuntimeError("Warm-up failed")

    for i in range(repetitions):
        start = perf_counter()

        record = engine.execute("bell_state")

        elapsed = perf_counter() - start

        timings.append(elapsed)
        internal_timings.append(
            record["execution_time_s"]
        )

        if (
            record["status"] == "success"
            and record.get("validation", {}).get("passed")
            and "memory_id" in record
        ):
            successful += 1

        print(
            f"Run {i+1:02d}/{repetitions} | "
            f"{elapsed*1000:.3f} ms | "
            f"{record['status']}"
        )

    report = {
        "benchmark": "BENCHMARK_001",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "task": "bell_state",
        "device": "CPU",
        "repetitions": repetitions,
        "successful_runs": successful,
        "success_rate": successful / repetitions,
        "total_shots": repetitions * 1024,
        "mean_time_ms": statistics.mean(timings) * 1000,
        "median_time_ms": statistics.median(timings) * 1000,
        "min_time_ms": min(timings) * 1000,
        "max_time_ms": max(timings) * 1000,
        "std_time_ms": statistics.stdev(timings) * 1000,
        "mean_internal_time_ms": (
            statistics.mean(internal_timings) * 1000
        ),
        "individual_times_ms": [
            t * 1000 for t in timings
        ]
    }

    destination = Path("results/benchmark_001.json")

    destination.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nBENCHMARK REPORT")
    print(json.dumps(report, indent=4))
    print("\nSaved:", destination)


if __name__ == "__main__":
    main()
