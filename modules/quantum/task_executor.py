import math

from core.module_runtime import PreparedTask


def prepare_quantum_task(
    task,
    *,
    quantum,
    validator,
    qubits,
    shots,
    theta
):

    if task == "bell_state":

        return PreparedTask(
            run=lambda: quantum.bell_state(
                shots=shots
            ),
            validate=validator.validate_bell
        )

    if task == "superposition":

        return PreparedTask(
            run=lambda: quantum.superposition(
                qubits=qubits,
                shots=shots
            ),
            validate=validator.validate_superposition
        )

    if task == "ghz":

        return PreparedTask(
            run=lambda: quantum.ghz_state(
                qubits=qubits,
                shots=shots
            ),
            validate=validator.validate_ghz
        )

    if task == "rotation":

        return PreparedTask(
            run=lambda: quantum.rotation(
                theta=math.radians(theta),
                shots=shots
            ),
            validate=validator.validate_rotation
        )

    raise ValueError("Unsupported quantum task")
