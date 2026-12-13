from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


class QuantumEngine:

    def __init__(self, device="CPU"):

        self.device = device.upper()

        available = AerSimulator().available_devices()

        if self.device not in available:
            raise ValueError(
                f"Device {self.device} unavailable. "
                f"Available devices: {available}"
            )

        self.simulator = AerSimulator(
            method="statevector",
            device=self.device
        )

    @staticmethod
    def available_devices():
        return list(
            AerSimulator().available_devices()
        )

    def bell_state(self, shots=1024):

        circuit = QuantumCircuit(2, 2)

        circuit.h(0)
        circuit.cx(0, 1)
        circuit.measure([0, 1], [0, 1])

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

        probabilities = {
            state: counts.get(state, 0) / shots
            for state in ("00", "01", "10", "11")
        }

        correlation_rate = (
            counts.get("00", 0)
            + counts.get("11", 0)
        ) / shots

        return {
            "experiment": "Bell state",
            "qubits": 2,
            "shots": shots,
            "device": actual_device,
            "requested_device": self.device,
            "method": metadata.get("method"),
            "counts": counts,
            "probabilities": probabilities,
            "correlation_rate": correlation_rate
        }
