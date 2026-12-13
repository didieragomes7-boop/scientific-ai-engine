import math
import json
import hashlib
import statistics

from pathlib import Path


class EvidenceValidator:

    def __init__(self, benchmark_path=None):

        self.path = (
            Path(benchmark_path)
            if benchmark_path is not None
            else Path(__file__).resolve().parents[1]
            / "results" / "benchmark_005.json"
        )

    @staticmethod
    def close(a, b):

        return math.isclose(
            a, b,
            rel_tol=1e-9,
            abs_tol=1e-12
        )

    @staticmethod
    def summarize(samples):

        if len(samples) < 2:
            raise ValueError("Insufficient samples")

        if not all(
            type(x) in (int, float)
            and math.isfinite(x)
            and x > 0
            for x in samples
        ):
            raise ValueError("Invalid timing samples")

        mean = statistics.mean(samples)
        median = statistics.median(samples)
        stdev = statistics.stdev(samples)

        return {
            "median_s": median,
            "mean_s": mean,
            "stdev_s": stdev,
            "cv_percent": 100 * stdev / mean
        }

    def validate(self, knowledge):

        checks = {}

        try:

            raw = self.path.read_bytes()
            source = json.loads(raw)

            checks["benchmark_hash"] = (
                hashlib.sha256(raw).hexdigest()
                == knowledge["benchmark_sha256"]
            )

            checks["system_fingerprint"] = (
                source["system_fingerprint"]["sha256"]
                == knowledge["system_sha256"]
                == source["system_fingerprint_after"]["sha256"]
                and source["fingerprint_verified"] is True
            )

            config = source["configuration"]

            checks["configuration"] = (
                config["shots"] == knowledge["shots"]
                and config["precision"] == knowledge["precision"]
            )

            matches = [
                row for row in source["results"]
                if row["task"] == knowledge["task"]
                and row["qubits"] == knowledge["qubits"]
            ]

            if len(matches) != 1:
                raise ValueError("Ambiguous source evidence")

            row = matches[0]
            entry = knowledge["entry"]

            cpu_samples = row["cpu"]["samples_s"]
            gpu_samples = row["gpu"]["samples_s"]

            checks["sample_count"] = (
                len(cpu_samples)
                == len(gpu_samples)
                == config["repetitions"]
            )

            cpu = self.summarize(cpu_samples)
            gpu = self.summarize(gpu_samples)

            for device, computed in (
                ("cpu", cpu),
                ("gpu", gpu)
            ):

                checks[f"{device}_source_statistics"] = all(
                    self.close(value, row[device][key])
                    for key, value in computed.items()
                )

                checks[f"{device}_profile_statistics"] = (
                    self.close(
                        computed["median_s"],
                        entry[f"{device}_median_s"]
                    )
                    and self.close(
                        computed["cv_percent"],
                        entry[f"{device}_cv_percent"]
                    )
                )

            speedup = cpu["median_s"] / gpu["median_s"]

            checks["median_speedup"] = (
                self.close(speedup, row["gpu_speedup"])
                and self.close(speedup, entry["gpu_speedup"])
            )

            paired_speedup = statistics.median([
                c / g
                for c, g in zip(cpu_samples, gpu_samples)
            ])

            checks["paired_speedup"] = (
                self.close(
                    paired_speedup,
                    row["paired_speedup"]
                )
                and self.close(
                    paired_speedup,
                    entry["paired_speedup"]
                )
            )

            gpu_wins = sum(
                g < c
                for c, g in zip(cpu_samples, gpu_samples)
            )

            cpu_wins = sum(
                c < g
                for c, g in zip(cpu_samples, gpu_samples)
            )

            ties = sum(
                c == g
                for c, g in zip(cpu_samples, gpu_samples)
            )

            checks["paired_wins"] = (
                gpu_wins == row["gpu_wins"]
                == entry["gpu_wins"]
                and cpu_wins == row["cpu_wins"]
                == entry["cpu_wins"]
                and ties == row["ties"]
            )

            checks["cpu_threads"] = (
                row["cpu_threads"] == entry["cpu_threads"]
            )

            return {
                "passed": all(checks.values()),
                "checks": checks,
                "passed_checks": sum(checks.values()),
                "total_checks": len(checks),
                "recomputed_gpu_speedup": speedup,
                "recomputed_paired_speedup": paired_speedup,
                "cpu_cv_percent": cpu["cv_percent"],
                "gpu_cv_percent": gpu["cv_percent"]
            }

        except Exception as error:

            return {
                "passed": False,
                "checks": checks,
                "error": str(error)
            }
