import json
import platform
import subprocess
import psutil

from datetime import datetime, timezone
from pathlib import Path


class ResourceManager:

    def get_cpu(self):
        return {
            "physical_cores": psutil.cpu_count(logical=False),
            "logical_cores": psutil.cpu_count(logical=True),
            "usage_percent": psutil.cpu_percent(interval=1)
        }

    def get_ram(self):
        ram = psutil.virtual_memory()

        return {
            "total_gib": round(ram.total / 1024**3, 2),
            "available_gib": round(ram.available / 1024**3, 2),
            "usage_percent": ram.percent
        }

    def get_gpu(self):
        command = [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.used,"
            "utilization.gpu,temperature.gpu,power.draw",
            "--format=csv,noheader,nounits"
        ]

        try:
            output = subprocess.check_output(
                command,
                text=True,
                timeout=10
            )

            devices = []

            for line in output.strip().splitlines():
                values = [v.strip() for v in line.split(",")]

                devices.append(dict(zip([
                    "name",
                    "memory_total_mib",
                    "memory_used_mib",
                    "usage_percent",
                    "temperature_c",
                    "power_w"
                ], values)))

            return {
                "available": bool(devices),
                "devices": devices
            }

        except (OSError, subprocess.SubprocessError) as error:
            return {
                "available": False,
                "error": str(error)
            }

    def get_storage(self):
        disk = psutil.disk_usage(str(Path.home()))

        return {
            "total_gib": round(disk.total / 1024**3, 2),
            "free_gib": round(disk.free / 1024**3, 2),
            "usage_percent": disk.percent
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

    destination = Path("results/resource_scan_001.json")
    destination.parent.mkdir(parents=True, exist_ok=True)

    destination.write_text(
        json.dumps(report, indent=4),
        encoding="utf-8"
    )

    print("\nResource scan saved:", destination)
