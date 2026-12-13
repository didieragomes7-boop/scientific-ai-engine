import json

from pathlib import Path


class PerformanceAdvisor:

    def __init__(
        self,
        profile_path="results/performance_profile_001.json"
    ):

        self.profile_path = Path(profile_path)
        self.profile = json.loads(
            self.profile_path.read_text(encoding="utf-8")
        )

        if self.profile["profile_version"] != "0.1.0":
            raise ValueError("Unsupported profile version")

        self.configuration = self.profile["configuration"]

        self.entries = {
            (entry["task"], entry["qubits"]): entry
            for entry in self.profile["entries"]
        }

        if len(self.entries) != len(self.profile["entries"]):
            raise ValueError("Duplicate profile entries")

    def advise(
        self,
        task,
        qubits,
        shots=4096,
        precision="double"
    ):

        report = {
            "task": task,
            "qubits": qubits,
            "shots": shots,
            "precision": precision,
            "recommended_device": None,
            "source": self.profile["source_benchmark"]
        }

        if (
            shots != self.configuration["shots"]
            or precision != self.configuration["precision"]
        ):

            report["status"] = "abstained"
            report["reason"] = "Unmeasured configuration"

            return report

        entry = self.entries.get((task, qubits))

        if entry is None:

            report["status"] = "abstained"
            report["reason"] = "No matching performance data"

            return report

        report["gpu_speedup"] = entry["gpu_speedup"]
        report["cpu_cv_percent"] = entry["cpu_cv_percent"]
        report["gpu_cv_percent"] = entry["gpu_cv_percent"]

        device = entry["recommended_device"]

        if device not in ("CPU", "GPU"):

            report["status"] = "abstained"
            report["reason"] = entry["reason"]

            return report

        report["status"] = "recommended"
        report["recommended_device"] = device
        report["reason"] = entry["reason"]

        return report
