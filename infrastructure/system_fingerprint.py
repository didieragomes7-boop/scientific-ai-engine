import hashlib
import json
import platform
import subprocess
import psutil

from pathlib import Path
from importlib.metadata import version, PackageNotFoundError


class SystemFingerprint:

    @staticmethod
    def package_version(package):

        try:
            return version(package)
        except PackageNotFoundError:
            return None

    @staticmethod
    def cpu_model():

        path = Path("/proc/cpuinfo")

        if path.exists():
            for line in path.read_text().splitlines():
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()

        return platform.processor() or None

    @staticmethod
    def gpu_information():

        command = [
            "nvidia-smi",
            "--query-gpu=name,memory.total,driver_version",
            "--format=csv,noheader,nounits"
        ]

        try:
            output = subprocess.check_output(
                command,
                text=True,
                timeout=10
            )

            devices = []

            for line in output.splitlines():

                values = [
                    value.strip()
                    for value in line.split(",")
                ]

                if len(values) != 3:
                    continue

                devices.append({
                    "name": values[0],
                    "memory_mib": int(values[1]),
                    "driver": values[2]
                })

            return devices

        except (
            OSError,
            ValueError,
            subprocess.SubprocessError
        ):
            return []

    def capture(self, gpu_information=None):

        return {
            "schema_version": "1.0",
            "platform": platform.platform(),
            "architecture": platform.machine(),
            "cpu": {
                "model": self.cpu_model(),
                "physical_cores": psutil.cpu_count(
                    logical=False
                ),
                "logical_cores": psutil.cpu_count(
                    logical=True
                )
            },
            "ram_total_bytes": psutil.virtual_memory().total,
            "gpu": (
                self.gpu_information()
                if gpu_information is None
                else gpu_information
            ),
            "software": {
                "python": platform.python_version(),
                "qiskit": self.package_version("qiskit"),
                "qiskit_aer": self.package_version(
                    "qiskit-aer"
                ),
                "qiskit_aer_gpu": self.package_version(
                    "qiskit-aer-gpu"
                ),
                "numpy": self.package_version("numpy"),
                "scipy": self.package_version("scipy")
            }
        }

    @staticmethod
    def digest(configuration):

        canonical = json.dumps(
            configuration,
            sort_keys=True,
            separators=(",", ":")
        )

        return hashlib.sha256(
            canonical.encode("utf-8")
        ).hexdigest()

    def generate(self, gpu_information=None):

        configuration = (
            self.capture()
            if gpu_information is None
            else self.capture(
                gpu_information=gpu_information
            )
        )

        return {
            "configuration": configuration,
            "sha256": self.digest(configuration)
        }


if __name__ == "__main__":

    fingerprint = SystemFingerprint().generate()

    print(json.dumps(fingerprint, indent=4))
