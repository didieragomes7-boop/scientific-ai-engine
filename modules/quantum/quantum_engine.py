import math
import os

from qiskit_aer import AerSimulator
from modules.quantum.circuit_factory import CircuitFactory
from core.scaling_policy import ScalingPolicy
from infrastructure.resource_manager import ResourceManager


class QuantumEngine:

    def __init__(
        self, device="CPU", precision="double", cpu_threads=None
    ):

        self.device = device.upper()
        self.precision = precision
        self.cpu_threads = cpu_threads

        self.validate_cpu_threads(
            self.device, cpu_threads
        )

        if precision not in ("single", "double"):
            raise ValueError("Invalid precision")

        available = AerSimulator().available_devices()

        if self.device not in available:
            raise ValueError(
                f"Device {self.device} unavailable. "
                f"Available devices: {available}"
            )

        self.simulator = AerSimulator(
            method="statevector",
            device=self.device,
            precision=self.precision
        )

        if cpu_threads is not None:

            self.simulator.set_options(
                max_parallel_threads=cpu_threads,
                max_parallel_experiments=1,
                max_parallel_shots=1,
                statevector_parallel_threshold=14
            )

    @staticmethod
    def cpu_thread_capacity():

        try:
            return len(os.sched_getaffinity(0))
        except (AttributeError, OSError):
            return os.cpu_count() or 1

    @staticmethod
    def validate_cpu_threads(device, cpu_threads):

        if cpu_threads is None:
            return

        if device != "CPU":
            raise ValueError(
                "CPU threads require explicit CPU execution"
            )

        if (
            type(cpu_threads) is not int
            or cpu_threads < 1
            or cpu_threads > QuantumEngine.cpu_thread_capacity()
        ):
            raise ValueError("Invalid CPU thread limit")

    @staticmethod
    def available_devices():
        return list(AerSimulator().available_devices())

    def run_circuit(self, circuit, experiment, shots=1024):

        if type(shots) is not int or not 1 <= shots <= 1000000:
            raise ValueError("Shots must be between 1 and 1000000")

        if circuit.num_qubits > ScalingPolicy.BASE_MAX_QUBITS:

            task = (
                "ghz" if experiment == "GHZ state"
                else "unsupported"
            )

            ScalingPolicy.validate(
                task,
                circuit.num_qubits,
                shots,
                self.precision,
                self.cpu_threads
            )

            if circuit != CircuitFactory.ghz(circuit.num_qubits):

                raise ValueError(
                    "Extended execution requires the supported GHZ circuit"
                )

            manager = ResourceManager()

            if self.device == "GPU":

                snapshot = manager.capture_gpu_snapshot()[
                    "resource_gpu"
                ]

            else:

                snapshot = {
                    "available": False,
                    "devices": []
                }

            resources = manager.assess_feasibility(
                qubits=circuit.num_qubits,
                precision=self.precision,
                gpu_snapshot=snapshot
            )

            _, assessment = ScalingPolicy.apply(
                resources,
                circuit.num_qubits
            )

            if assessment.get(self.device) is not True:

                raise RuntimeError(
                    "Insufficient or unverified memory "
                    "for extended execution"
                )

        result = self.simulator.run(
            circuit,
            shots=shots,
            seed_simulator=42
        ).result()

        if not result.success:
            raise RuntimeError(str(result.status))

        metadata = result.results[0].metadata
        actual_device = metadata.get("device")

        if actual_device != self.device:
            raise RuntimeError(
                f"Requested {self.device}, "
                f"but executed on {actual_device}"
            )

        counts = result.get_counts()

        if sum(counts.values()) != shots:
            raise RuntimeError("Unexpected shot count")

        probabilities = {
            state: count / shots
            for state, count in counts.items()
        }

        return {
            "experiment": experiment,
            "qubits": circuit.num_qubits,
            "shots": shots,
            "device": actual_device,
            "requested_device": self.device,
            "cpu_threads_limit": self.cpu_threads,
            "method": metadata.get("method"),
            "precision": self.precision,
            "depth": circuit.depth(),
            "operations": dict(circuit.count_ops()),
            "counts": counts,
            "probabilities": probabilities
        }

    def bell_state(self, shots=1024):

        report = self.run_circuit(
            CircuitFactory.bell(),
            "Bell state",
            shots
        )

        counts = report["counts"]

        report["probabilities"] = {
            state: counts.get(state, 0) / shots
            for state in ("00", "01", "10", "11")
        }

        report["correlation_rate"] = (
            counts.get("00", 0)
            + counts.get("11", 0)
        ) / shots

        return report

    def superposition(self, qubits=1, shots=1024):

        return self.run_circuit(
            CircuitFactory.superposition(qubits),
            "Superposition",
            shots
        )

    def ghz_state(self, qubits=3, shots=1024):

        report = self.run_circuit(
            CircuitFactory.ghz(qubits),
            "GHZ state",
            shots
        )

        counts = report["counts"]

        report["correlation_rate"] = (
            counts.get("0" * qubits, 0)
            + counts.get("1" * qubits, 0)
        ) / shots

        return report

    def rotation(self, theta=math.pi / 2, shots=1024):

        report = self.run_circuit(
            CircuitFactory.rotation(theta),
            "Ry rotation",
            shots
        )

        report["theta_rad"] = theta
        report["theta_deg"] = math.degrees(theta)

        report["theoretical_probabilities"] = {
            "0": math.cos(theta / 2) ** 2,
            "1": math.sin(theta / 2) ** 2
        }

        return report
