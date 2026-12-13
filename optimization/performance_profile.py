import json
import math

from pathlib import Path
from datetime import datetime, timezone


class PerformanceProfile:

    def __init__(
        self,
        minimum_speedup=1.10,
        maximum_cv=20.0
    ):

        if not math.isfinite(minimum_speedup) or minimum_speedup <= 1:
            raise ValueError("Invalid speedup threshold")

        if not math.isfinite(maximum_cv) or maximum_cv <= 0:
            raise ValueError("Invalid CV threshold")

        self.minimum_speedup = minimum_speedup
        self.maximum_cv = maximum_cv

    @staticmethod
    def coefficient_of_variation(stats):

        mean = stats["mean_s"]
        stdev = stats["stdev_s"]

        if not math.isfinite(mean) or mean <= 0:
            raise ValueError("Invalid mean")

        if not math.isfinite(stdev) or stdev < 0:
            raise ValueError("Invalid standard deviation")

        return 100 * stdev / mean

    def analyze(self, row):

        cpu_cv = self.coefficient_of_variation(row["cpu"])
        gpu_cv = self.coefficient_of_variation(row["gpu"])

        speedup = (
            row["cpu"]["median_s"]
            / row["gpu"]["median_s"]
        )

        if not math.isfinite(speedup) or speedup <= 0:
            raise ValueError("Invalid speedup")

        stable = (
            cpu_cv <= self.maximum_cv
            and gpu_cv <= self.maximum_cv
        )

        if speedup >= self.minimum_speedup:
            candidate = "GPU"

        elif speedup <= 1 / self.minimum_speedup:
            candidate = "CPU"

        else:
            candidate = None

        recommended = candidate if stable else None

        if candidate is None:
            reason = "Insufficient performance advantage"

        elif not stable:
            reason = "Excessive timing variability"

        else:
            reason = "Performance and stability criteria met"

        return {
            "task": row["task"],
            "qubits": row["qubits"],
            "cpu_median_s": row["cpu"]["median_s"],
            "gpu_median_s": row["gpu"]["median_s"],
            "cpu_cv_percent": cpu_cv,
            "gpu_cv_percent": gpu_cv,
            "gpu_speedup": speedup,
            "stable": stable,
            "candidate_device": candidate,
            "recommended_device": recommended,
            "reason": reason
        }

    def build(self, benchmark):

        entries = [
            self.analyze(row)
            for row in benchmark["results"]
        ]

        return {
            "profile_version": "0.1.0",
            "created_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "source_benchmark": benchmark["benchmark"],
            "source_timestamp": benchmark["timestamp"],
            "platform": benchmark["platform"],
            "configuration": benchmark["configuration"],
            "hardware": benchmark["resources_before"],
            "policy": {
                "minimum_speedup": self.minimum_speedup,
                "maximum_cv_percent": self.maximum_cv
            },
            "entries": entries,
            "total_entries": len(entries),
            "recommended_entries": sum(
                entry["recommended_device"] is not None
                for entry in entries
            )
        }


def main():

    source = Path("results/benchmark_002.json")

    benchmark = json.loads(
        source.read_text(encoding="utf-8")
    )

    profile = PerformanceProfile().build(benchmark)

    destination = Path(
        "results/performance_profile_001.json"
    )

    destination.write_text(
        json.dumps(profile, indent=4),
        encoding="utf-8"
    )

    for entry in profile["entries"]:

        print(
            f"{entry['task']:15s} | "
            f"{entry['qubits']:2d} qubits | "
            f"x{entry['gpu_speedup']:6.3f} | "
            f"{str(entry['recommended_device']):5s} | "
            f"{entry['reason']}"
        )

    print("\nPROFILE ENTRIES:", profile["total_entries"])
    print("RECOMMENDATIONS:", profile["recommended_entries"])
    print("PROFILE SAVED:", destination)


if __name__ == "__main__":
    main()
