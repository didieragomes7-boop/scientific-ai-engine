import math
import hashlib

from pathlib import Path

from memory.compatibility_guard import CompatibilityGuard


class AdmissibilityGuard:

    MIN_SPEEDUP = 1.10
    MAX_CV = 20.0

    def __init__(
        self,
        compatibility_guard=None,
        benchmark_path=None
    ):

        self.compatibility_guard = (
            compatibility_guard
            if compatibility_guard is not None
            else CompatibilityGuard()
        )

        self.benchmark_path = (
            Path(benchmark_path)
            if benchmark_path is not None
            else Path(__file__).resolve().parents[1]
            / "results" / "benchmark_005.json"
        )

    def evaluate(self, knowledge):

        report = {
            "profile_id": knowledge["profile_id"],
            "task": knowledge["task"],
            "qubits": knowledge["qubits"],
            "admissible": False,
            "recommended_device": None
        }

        def reject(reason):

            report["status"] = "abstained"
            report["reason"] = reason

            return report

        if knowledge["profile_type"] != "device":

            return reject("Non-device profile")

        if knowledge["profile_version"] != "0.2.0":

            return reject("Historical profile")

        if knowledge["profile_status"] != "experimental":

            return reject("Unsupported profile status")

        compatibility = (
            self.compatibility_guard.evaluate(
                knowledge
            )
        )

        if not compatibility["compatible"]:

            return reject(compatibility["reason"])

        expected_hash = knowledge.get(
            "benchmark_sha256"
        )

        if not expected_hash:

            return reject("Missing benchmark provenance")

        try:

            actual_hash = hashlib.sha256(
                self.benchmark_path.read_bytes()
            ).hexdigest()

        except OSError:

            return reject("Benchmark source unavailable")

        if actual_hash != expected_hash:

            return reject("Benchmark hash mismatch")

        entry = knowledge["entry"]

        values = [
            entry.get("gpu_speedup"),
            entry.get("cpu_cv_percent"),
            entry.get("gpu_cv_percent")
        ]

        if not all(
            type(value) in (int, float)
            and math.isfinite(value)
            for value in values
        ):

            return reject("Invalid statistical data")

        speedup, cpu_cv, gpu_cv = values

        if speedup <= 0 or cpu_cv < 0 or gpu_cv < 0:

            return reject("Invalid statistical range")

        if max(cpu_cv, gpu_cv) > self.MAX_CV:

            return reject("Excessive timing variability")

        if speedup >= self.MIN_SPEEDUP:

            expected_device = "GPU"

        elif speedup <= 1 / self.MIN_SPEEDUP:

            expected_device = "CPU"

        else:

            return reject(
                "Insufficient performance advantage"
            )

        if (
            knowledge["recommended_device"]
            != expected_device
            or entry.get("recommended_device")
            != expected_device
        ):

            return reject(
                "Inconsistent recommendation"
            )

        report.update({
            "status": "admissible",
            "admissible": True,
            "recommended_device": expected_device,
            "gpu_speedup": speedup,
            "cpu_cv_percent": cpu_cv,
            "gpu_cv_percent": gpu_cv,
            "reason": (
                "Compatibility, provenance and "
                "statistical criteria satisfied"
            )
        })

        return report
