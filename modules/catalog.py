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


MATHEMATICAL_MODULE = ModuleSpec(
    name="mathematics",
    description="Scientific numerical and symbolic computation",
    tasks=(
        TaskSpec(
            name="matrix_multiply",
            description="Multiply two real matrices",
            input_names=("a", "b")
        ),
        TaskSpec(
            name="linear_solve",
            description="Solve a real linear system",
            input_names=("a", "b")
        ),
        TaskSpec(
            name="polynomial_integrate",
            description="Numerically integrate a real polynomial",
            input_names=(
                "coefficients",
                "lower",
                "upper"
            )
        ),
        TaskSpec(
            name="symbolic_differentiate",
            description="Differentiate a polynomial exactly",
            input_names=("coefficients",)
        ),
        TaskSpec(
            name="symbolic_integrate",
            description="Compute an exact polynomial primitive",
            input_names=("coefficients",)
        ),
        TaskSpec(
            name="symbolic_simplify",
            description="Collect polynomial terms exactly",
            input_names=("terms",)
        ),
        TaskSpec(
            name="symbolic_solve",
            description="Solve linear and quadratic real equations",
            input_names=("coefficients",)
        ),
    )
)


DATA_ANALYSIS_MODULE = ModuleSpec(
    name="data_analysis",
    description="Scientific measurement and data analysis",
    tasks=(
        TaskSpec(
            name="descriptive_statistics",
            description="Compute descriptive sample statistics",
            input_names=("values",)
        ),
        TaskSpec(
            name="linear_regression",
            description="Fit and validate a linear regression model",
            input_names=("x", "y")
        ),
    )
)


def build_registry():

    registry = ModuleRegistry()

    for module in (
        QUANTUM_MODULE,
        INFRASTRUCTURE_MODULE,
        MEMORY_MODULE,
        MATHEMATICAL_MODULE,
        DATA_ANALYSIS_MODULE
    ):

        registry.register(module)

    return registry
