import csv
import json
import math
import platform
import subprocess
import psutil

from datetime import datetime, timezone
from pathlib import Path


class ResourceManager:

    @staticmethod
    def parse_number(value):
        try:
            number = float(value.strip())
            return number if math.isfinite(number) else None
        except (ValueError, TypeError, AttributeError):
            return None

    def get_cpu(self):
        return {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "usage_percent": psutil.cpu_percent(interval=1)
        }

    def get_ram(self):
        ram = psutil.virtual_memory()

        return {
            "total_bytes": ram.total,
            "available_bytes": ram.available,
            "total_gib": round(ram.total / 1024**3, 2),
            "available_gib": round(ram.available / 1024**3, 2),
            "usage_percent": ram.percent
        }

    def get_gpu(self):
        command = [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,"
            "memory.free,utilization.gpu,"
            "temperature.gpu,power.draw",
            "--format=csv,noheader,nounits"
        ]

        try:
            output = subprocess.check_output(
                command,
                text=True,
                timeout=10
            )

            devices = []

            for values in csv.reader(output.splitlines()):
                if len(values) != 7:
                    continue

                values = [v.strip() for v in values]

                devices.append({
                    "name": values[0],
                    "memory_total_mib": self.parse_number(values[1]),
                    "memory_used_mib": self.parse_number(values[2]),
                    "memory_free_mib": self.parse_number(values[3]),
                    "usage_percent": self.parse_number(values[4]),
                    "temperature_c": self.parse_number(values[5]),
                    "power_w": self.parse_number(values[6])
                })

            return {
                "available": bool(devices),
                "devices": devices
            }

        except (OSError, subprocess.SubprocessError) as error:
            return {
                "available": False,
                "devices": [],
                "error": str(error)
            }

    def get_storage(self):
        disk = psutil.disk_usage(str(Path.home()))

        return {
            "total_gib": round(disk.total / 1024**3, 2),
            "free_gib": round(disk.free / 1024**3, 2),
            "usage_percent": disk.percent
        }

    @staticmethod
    def estimate_statevector_memory(qubits, precision="double"):
        if type(qubits) is not int or not 1 <= qubits <= 63:
            raise ValueError("Qubits must be an integer from 1 to 63")

        if precision not in ("single", "double"):
            raise ValueError("Precision must be single or double")

        bytes_per_amplitude = 16 if precision == "double" else 8
        amplitudes = 2 ** qubits
        required_bytes = amplitudes * bytes_per_amplitude

        return {
            "qubits": qubits,
            "precision": precision,
            "amplitudes": amplitudes,
            "required_bytes": required_bytes,
            "required_mib": required_bytes / 1024**2,
            "required_gib": required_bytes / 1024**3
        }

    @staticmethod
    def evaluate_memory(required_bytes, available_bytes, reserve):
        if available_bytes is None or available_bytes < 0:
            return {
                "memory_feasible": None,
                "reason": "Memory availability unknown"
            }

        budget = int(available_bytes * (1 - reserve))

        return {
            "available_bytes": available_bytes,
            "budget_bytes": budget,
            "budget_gib": round(budget / 1024**3, 4),
            "memory_feasible": required_bytes <= budget
        }

    def assess_feasibility(
        self, qubits, precision="double", reserve=0.20
    ):
        if not 0 <= reserve < 1:
            raise ValueError("Reserve must be between 0 and 1")

        estimate = self.estimate_statevector_memory(
            qubits, precision
        )

        required = estimate["required_bytes"]
        ram = self.get_ram()
        gpu = self.get_gpu()

        cpu_report = self.evaluate_memory(
            required, ram["available_bytes"], reserve
        )

        gpu_reports = []

        for device in gpu["devices"]:
            free_mib = device["memory_free_mib"]

            available = (
                int(free_mib * 1024**2)
                if free_mib is not None
                else None
            )

            gpu_reports.append({
                "name": device["name"],
                **self.evaluate_memory(
                    required, available, reserve
                )
            })

        return {
            "estimate": estimate,
            "reserve_percent": reserve * 100,
            "cpu": cpu_report,
            "gpu_detected": gpu["available"],
            "gpu": gpu_reports,
            "limitation": (
                "Memory estimate only. Simulator overhead "
                "and GPU backend compatibility are not verified."
            )
        }

    def scan(self):
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "system": platform.system(),
            "architecture": platform.machine(),
            "python": platform.python_version(),
            "cpu": self.get_cpu(),
            "ram": self.get_ram(),
            "gpu": self.get_gpu(),
            "storage": self.get_storage()
        }


if __name__ == "__main__":
    manager = ResourceManager()
    report = manager.scan()

    print(json.dumps(report, indent=4))

    destination = Path("results/resource_scan_002.json")
    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nResource scan saved:", destination)
