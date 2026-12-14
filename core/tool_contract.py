import hashlib
import json
import math

from dataclasses import dataclass
from types import MappingProxyType

from core.llm_contract import decode_json
from core.scaling_policy import ScalingPolicy
from modules.catalog import build_registry


SCHEMA_VERSION = 1

CONTRACT_METHOD = "controlled_scientific_tool_proposal_v1"

MAX_ARGUMENT_BYTES = 8192

MAX_MATRIX_DIMENSION = 8
MAX_REGRESSION_SAMPLES = 32
MAX_POLYNOMIAL_COEFFICIENTS = 17
MAX_NUMERIC_MAGNITUDE = 1000000

MIN_SHOTS = 1024
MAX_SHOTS = 4096

QUANTUM_TASKS = frozenset({
    "bell_state",
    "ghz"
})

SYMBOLIC_TASKS = frozenset({
    "symbolic_differentiate",
    "symbolic_integrate"
})

TOOL_SPECS = MappingProxyType({
    "bell_state": (
        "quantum",
        "Qiskit Aer",
        ("qubits", "shots", "device"),
        "Simulate a two-qubit Bell state."
    ),
    "ghz": (
        "quantum",
        "Qiskit Aer",
        ("qubits", "shots", "device"),
        "Simulate a GHZ quantum state."
    ),
    "matrix_multiply": (
        "mathematics",
        "NumPy",
        ("a", "b"),
        "Multiply compatible real matrices."
    ),
    "linear_regression": (
        "data_analysis",
        "SciPy",
        ("x", "y"),
        "Fit paired observations by linear regression."
    ),
    "symbolic_differentiate": (
        "mathematics",
        "SymPy",
        ("coefficients",),
        "Differentiate a polynomial exactly."
    ),
    "symbolic_integrate": (
        "mathematics",
        "SymPy",
        ("coefficients",),
        "Compute an exact polynomial primitive."
    )
})


def canonical_json(value):

    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False
    )


def resolve_tool(task):

    if (
        type(task) is not str
        or task not in TOOL_SPECS
    ):

        raise ValueError(
            "Scientific tool is not permitted"
        )

    spec = TOOL_SPECS[task]

    resolved = build_registry().resolve(task)

    if resolved is None:

        raise RuntimeError(
            "Scientific registry mismatch"
        )

    module, capability = resolved

    if module.name != spec[0]:

        raise RuntimeError(
            "Scientific module mismatch"
        )

    if task in QUANTUM_TASKS:

        if (
            not capability.supports_planning
            or capability.input_names
        ):

            raise RuntimeError(
                "Quantum capability mismatch"
            )

    elif capability.input_names != spec[2]:

        raise RuntimeError(
            "Scientific input contract mismatch"
        )

    return spec


def validate_number(value):

    if type(value) not in (int, float):

        raise ValueError(
            "Real numeric value required"
        )

    if abs(value) > MAX_NUMERIC_MAGNITUDE:

        raise ValueError(
            "Numeric magnitude exceeds policy"
        )

    if not math.isfinite(value):

        raise ValueError(
            "Non-finite numeric value"
        )

    if value != 0 and abs(value) < 1e-12:

        raise ValueError(
            "Nonzero magnitude below policy limit"
        )


def matrix_shape(matrix):

    if (
        type(matrix) is not list
        or not 1 <= len(matrix)
        <= MAX_MATRIX_DIMENSION
    ):

        raise ValueError(
            "Invalid matrix row count"
        )

    if (
        type(matrix[0]) is not list
        or not 1 <= len(matrix[0])
        <= MAX_MATRIX_DIMENSION
    ):

        raise ValueError(
            "Invalid matrix column count"
        )

    columns = len(matrix[0])

    for row in matrix:

        if (
            type(row) is not list
            or len(row) != columns
        ):

            raise ValueError(
                "Non-rectangular matrix"
            )

        for value in row:

            validate_number(value)

    return len(matrix), columns


def validate_quantum_arguments(task, arguments):

    qubits = arguments["qubits"]
    shots = arguments["shots"]
    device = arguments["device"]

    if (
        type(qubits) is not int
        or qubits < 2
    ):

        raise ValueError(
            "Invalid quantum tool qubit count"
        )

    if (
        type(shots) is not int
        or not MIN_SHOTS <= shots <= MAX_SHOTS
    ):

        raise ValueError(
            "Invalid quantum tool shot count"
        )

    if (
        type(device) is not str
        or device not in ("CPU", "GPU", "AUTO")
    ):

        raise ValueError(
            "Invalid quantum tool device"
        )

    if task == "bell_state" and qubits != 2:

        raise ValueError(
            "Bell state requires two qubits"
        )

    extended = ScalingPolicy.validate(
        task,
        qubits,
        shots,
        "double",
        None
    )

    if extended and device != "GPU":

        raise ValueError(
            "Extended tool simulation requires GPU"
        )


def validate_arguments(task, arguments):

    spec = resolve_tool(task)

    if (
        type(arguments) is not dict
        or set(arguments) != set(spec[2])
    ):

        raise ValueError(
            "Invalid scientific tool arguments"
        )

    if task in QUANTUM_TASKS:

        validate_quantum_arguments(
            task,
            arguments
        )

    elif task == "matrix_multiply":

        rows_a, columns_a = matrix_shape(
            arguments["a"]
        )

        rows_b, columns_b = matrix_shape(
            arguments["b"]
        )

        if columns_a != rows_b:

            raise ValueError(
                "Incompatible matrix dimensions"
            )

    elif task == "linear_regression":

        x = arguments["x"]
        y = arguments["y"]

        if (
            type(x) is not list
            or type(y) is not list
            or len(x) != len(y)
            or not 3 <= len(x)
            <= MAX_REGRESSION_SAMPLES
        ):

            raise ValueError(
                "Invalid regression observations"
            )

        for value in x + y:

            validate_number(value)

        if (
            len(set(x)) < 2
            or len(set(y)) < 2
        ):

            raise ValueError(
                "Constant regression observations"
            )

    elif task in SYMBOLIC_TASKS:

        coefficients = arguments["coefficients"]

        if (
            type(coefficients) is not list
            or not 1 <= len(coefficients)
            <= MAX_POLYNOMIAL_COEFFICIENTS
        ):

            raise ValueError(
                "Invalid polynomial coefficient count"
            )

        for value in coefficients:

            if (
                type(value) is not int
                or abs(value) > MAX_NUMERIC_MAGNITUDE
            ):

                raise ValueError(
                    "Bounded integer coefficient required"
                )

    else:

        raise RuntimeError(
            "Missing scientific tool validator"
        )


@dataclass(frozen=True, slots=True)
class ToolProposal:

    task: str
    arguments_json: str

    def __post_init__(self):

        resolve_tool(self.task)

        if type(self.arguments_json) is not str:

            raise ValueError(
                "Canonical argument JSON required"
            )

        arguments = decode_json(
            self.arguments_json.encode("utf-8"),
            MAX_ARGUMENT_BYTES
        )

        validate_arguments(
            self.task,
            arguments
        )

        if canonical_json(arguments) != self.arguments_json:

            raise ValueError(
                "Noncanonical tool arguments"
            )

    @property
    def arguments(self):

        return decode_json(
            self.arguments_json.encode("utf-8"),
            MAX_ARGUMENT_BYTES
        )

    def to_dict(self):

        return {
            "task": self.task,
            "arguments": self.arguments
        }

    def fingerprint(self):

        payload = canonical_json({
            "schema_version": SCHEMA_VERSION,
            "contract_method": CONTRACT_METHOD,
            "proposal": self.to_dict()
        })

        return hashlib.sha256(
            payload.encode("utf-8")
        ).hexdigest()

    def engine_options(self):

        if self.task in QUANTUM_TASKS:

            return {
                **self.arguments,
                "precision": "double"
            }

        return {
            "task_inputs": self.arguments
        }


def compile_tool_proposal(data):

    if (
        type(data) is not dict
        or set(data) != {
            "task",
            "arguments"
        }
    ):

        raise ValueError(
            "Invalid tool proposal structure"
        )

    task = data["task"]
    arguments = data["arguments"]

    validate_arguments(task, arguments)

    return ToolProposal(
        task=task,
        arguments_json=canonical_json(arguments)
    )


def tool_catalog():

    tools = []

    for task in TOOL_SPECS:

        module, instrument, arguments, description = (
            resolve_tool(task)
        )

        tools.append({
            "task": task,
            "module": module,
            "instrument": instrument,
            "argument_names": list(arguments),
            "description": description
        })

    return {
        "schema_version": SCHEMA_VERSION,
        "contract_method": CONTRACT_METHOD,
        "tool_count": len(tools),
        "tools": tools,
        "limits": {
            "matrix_dimension": MAX_MATRIX_DIMENSION,
            "regression_samples": MAX_REGRESSION_SAMPLES,
            "polynomial_coefficients":
                MAX_POLYNOMIAL_COEFFICIENTS,
            "numeric_magnitude": MAX_NUMERIC_MAGNITUDE,
            "minimum_shots": MIN_SHOTS,
            "maximum_shots": MAX_SHOTS,
            "base_max_qubits":
                ScalingPolicy.BASE_MAX_QUBITS,
            "extended_ghz_qubits":
                list(ScalingPolicy.EXTENDED_QUBITS),
            "extended_ghz_shots":
                ScalingPolicy.EXTENDED_SHOTS,
            "extended_ghz_device": "GPU",
            "quantum_precision": "double"
        },
        "execution_authorized": False
    }


def plan_tool(proposal):

    if type(proposal) is not ToolProposal:

        raise TypeError(
            "Compiled ToolProposal required"
        )

    proposal = compile_tool_proposal(
        proposal.to_dict()
    )

    spec = resolve_tool(proposal.task)

    return {
        "schema_version": SCHEMA_VERSION,
        "contract_method": CONTRACT_METHOD,
        "status": "proposed",
        "module": spec[0],
        "instrument": spec[1],
        "proposal": proposal.to_dict(),
        "proposal_sha256": proposal.fingerprint(),
        "engine_options": proposal.engine_options(),
        "argument_validation_passed": True,
        "explicit_authorization_required": True,
        "fresh_resource_check_required": True,
        "memory_reserved": False,
        "scientific_execution_authorized": False,
        "scientific_execution_performed": False,
        "scientific_correctness_validated": False,
        "user_intent_verified": False
    }
