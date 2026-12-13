import math

from qiskit import QuantumCircuit


class CircuitFactory:

    @staticmethod
    def validate_qubits(qubits, minimum=1):

        if type(qubits) is not int:
            raise ValueError("Qubits must be an integer")

        if not minimum <= qubits <= 30:
            raise ValueError(
                f"Qubits must be between {minimum} and 30"
            )

    @staticmethod
    def bell():

        return CircuitFactory.ghz(2)

    @staticmethod
    def superposition(qubits=1):

        CircuitFactory.validate_qubits(qubits)

        circuit = QuantumCircuit(qubits, qubits)
        circuit.h(range(qubits))
        circuit.measure(range(qubits), range(qubits))

        return circuit

    @staticmethod
    def ghz(qubits=2):

        CircuitFactory.validate_qubits(
            qubits, minimum=2
        )

        circuit = QuantumCircuit(qubits, qubits)

        circuit.h(0)

        for index in range(qubits - 1):
            circuit.cx(index, index + 1)

        circuit.measure(range(qubits), range(qubits))

        return circuit

    @staticmethod
    def rotation(theta=math.pi / 2):

        if isinstance(theta, bool) or not isinstance(
            theta, (int, float)
        ):
            raise ValueError("Theta must be numeric")

        if not math.isfinite(theta):
            raise ValueError("Theta must be finite")

        circuit = QuantumCircuit(1, 1)

        circuit.ry(theta, 0)
        circuit.measure(0, 0)

        return circuit
