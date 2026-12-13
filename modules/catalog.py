from core.module_registry import (
    ModuleRegistry,
    ModuleSpec,
    TaskSpec
)


QUANTUM_MODULE = ModuleSpec(
    name="quantum",
    description="Quantum circuit simulation with Qiskit Aer",
    tasks=(
        TaskSpec(
            "bell_state",
            "Bell state simulation",
            True,
            2
        ),
        TaskSpec(
            "superposition",
            "Uniform quantum superposition",
            True,
            1
        ),
        TaskSpec(
            "ghz",
            "GHZ state simulation",
            True,
            3
        ),
        TaskSpec(
            "rotation",
            "Single-qubit Ry rotation",
            True,
            1
        )
    )
)


INFRASTRUCTURE_MODULE = ModuleSpec(
    name="infrastructure",
    description="Computational resource assessment",
    tasks=(
        TaskSpec(
            "resource_scan",
            "Inspect available hardware resources"
        ),
    )
)


MEMORY_MODULE = ModuleSpec(
    name="memory",
    description="Scientific experiment history",
    tasks=(
        TaskSpec(
            "history",
            "Retrieve stored scientific experiments"
        ),
    )
)


def build_registry():

    registry = ModuleRegistry()

    for module in (
        QUANTUM_MODULE,
        INFRASTRUCTURE_MODULE,
        MEMORY_MODULE
    ):

        registry.register(module)

    return registry
