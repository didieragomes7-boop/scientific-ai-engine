from qiskit import QuantumCircuit
from qiskit_aer import AerSimulator


class QuantumEngine:

    def __init__(self):
        self.simulator = AerSimulator(device="CPU")

    def bell_state(self, shots=1024):
        circuit = QuantumCircuit(2, 2)

        circuit.h(0)
        circuit.cx(0, 1)
        circuit.measure([0, 1], [0, 1])

        job = self.simulator.run(
            circuit,
            shots=shots,
            seed_simulator=42
        )

        result = job.result()

        if not result.success:
            raise RuntimeError("Simulation failed")

        counts = result.get_counts()

        probabilities = {
            state: counts.get(state, 0) / shots
            for state in ["00", "01", "10", "11"]
        }

        correlation = (
            counts.get("00", 0)
            + counts.get("11", 0)
        ) / shots

        return {
            "experiment": "Bell state",
            "qubits": 2,
            "shots": shots,
            "device": "CPU",
            "counts": counts,
            "probabilities": probabilities,
            "correlation_rate": correlation
        }
