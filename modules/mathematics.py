import math

import numpy as np
import warnings

from scipy import linalg, integrate

from core.module_runtime import PreparedTask
from modules.symbolic_algebra import (
    ALGEBRAIC_TASKS,
    prepare_algebraic_task
)
from modules.symbolic import (
    SYMBOLIC_TASKS,
    prepare_symbolic_task
)


MAX_DIMENSION = 32
MAX_ABSOLUTE_INPUT = 1_000_000

RELATIVE_TOLERANCE = 1e-12


def parse_matrix(value):

    if (
        type(value) is not list
        or not 1 <= len(value) <= MAX_DIMENSION
    ):
        raise ValueError("Invalid matrix row count")

    width = None
    parsed = []

    for row in value:

        if (
            type(row) is not list
            or not 1 <= len(row) <= MAX_DIMENSION
        ):
            raise ValueError("Invalid matrix column count")

        if width is None:
            width = len(row)

        if len(row) != width:
            raise ValueError("Matrix must be rectangular")

        values = []

        for item in row:

            if (
                type(item) not in (int, float)
                or abs(item) > MAX_ABSOLUTE_INPUT
                or not math.isfinite(item)
            ):
                raise ValueError(
                    "Matrix entries must be bounded finite real numbers"
                )

            values.append(float(item))

        parsed.append(values)

    return parsed


def prepare_matrix_multiply(inputs):

    a = parse_matrix(inputs["a"])
    b = parse_matrix(inputs["b"])

    rows = len(a)
    inner = len(a[0])
    columns = len(b[0])

    if inner != len(b):
        raise ValueError("Incompatible matrix dimensions")

    def run():

        left = np.asarray(a, dtype=np.float64)
        right = np.asarray(b, dtype=np.float64)

        product = left @ right

        if not np.isfinite(product).all():

            raise RuntimeError("Non-finite matrix product")

        return {
            "operation": "matrix_multiply",
            "backend": "numpy",
            "device": "CPU",
            "precision": "float64",
            "shape_a": list(left.shape),
            "shape_b": list(right.shape),
            "shape_result": list(product.shape),
            "matrix": product.tolist()
        }

    def validate(result):

        candidate = result.get("matrix")

        if (
            type(candidate) is not list
            or len(candidate) != rows
            or any(
                type(row) is not list
                or len(row) != columns
                for row in candidate
            )
        ):
            return {
                "passed": False,
                "reason": "Invalid result shape"
            }

        max_error = 0.0
        max_normalized_error = 0.0

        for i in range(rows):

            for j in range(columns):

                products = [
                    a[i][k] * b[k][j]
                    for k in range(inner)
                ]

                reference = math.fsum(products)

                value = candidate[i][j]

                if (
                    type(value) not in (int, float)
                    or not math.isfinite(value)
                ):
                    return {
                        "passed": False,
                        "reason": "Invalid numerical result"
                    }

                error = abs(value - reference)

                tolerance = (
                    RELATIVE_TOLERANCE
                    * max(
                        1.0,
                        math.fsum(
                            abs(item) for item in products
                        )
                    )
                )

                max_error = max(max_error, error)

                max_normalized_error = max(
                    max_normalized_error,
                    error / tolerance
                )

        return {
            "passed": max_normalized_error <= 1.0,
            "method": "python_fsum_reference",
            "checked_elements": rows * columns,
            "relative_tolerance": RELATIVE_TOLERANCE,
            "maximum_absolute_error": max_error,
            "maximum_normalized_error":
                max_normalized_error
        }

    return PreparedTask(
        run=run,
        validate=validate
    )



MAX_CONDITION_NUMBER = 1e8
INTEGRATION_TOLERANCE = 1e-10
MAX_POLYNOMIAL_DEGREE = 8
MAX_INTEGRATION_BOUND = 10


def prepare_linear_solve(inputs):

    a = parse_matrix(inputs["a"])
    b = parse_matrix([inputs["b"]])[0]

    n = len(a)

    if len(a[0]) != n:
        raise ValueError("Square matrix required")

    if len(b) != n:
        raise ValueError("Incompatible vector dimension")

    def run():

        matrix = np.asarray(a, dtype=np.float64)
        vector = np.asarray(b, dtype=np.float64)

        condition = float(np.linalg.cond(matrix))

        if (
            not math.isfinite(condition)
            or condition > MAX_CONDITION_NUMBER
        ):
            raise ValueError(
                "Singular or excessively ill-conditioned system"
            )

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                linalg.LinAlgWarning
            )

            solution = linalg.solve(
                matrix,
                vector,
                assume_a="gen",
                check_finite=True
            )

        if not np.isfinite(solution).all():
            raise RuntimeError("Non-finite linear solution")

        return {
            "operation": "linear_solve",
            "backend": "scipy.linalg",
            "device": "CPU",
            "precision": "float64",
            "dimension": n,
            "condition_number": condition,
            "solution": solution.tolist()
        }

    def validate(result):

        x = result.get("solution")

        if (
            type(x) is not list
            or len(x) != n
        ):
            return {
                "passed": False,
                "reason": "Invalid solution dimension"
            }

        try:

            if any(
                type(value) not in (int, float)
                or not math.isfinite(value)
                for value in x
            ):
                raise ValueError("Invalid solution")

            residuals = []
            normalized = []

            for row, target in zip(a, b):

                products = [
                    coefficient * value
                    for coefficient, value in zip(row, x)
                ]

                residual = abs(
                    math.fsum(products) - target
                )

                scale = max(
                    abs(target),
                    math.fsum(
                        abs(value) for value in products
                    )
                )

                if not (
                    math.isfinite(residual)
                    and math.isfinite(scale)
                ):
                    raise ValueError("Non-finite residual scale")

                scaled = (
                    residual / scale
                    if scale > 0.0
                    else 0.0
                )

                residuals.append(residual)
                normalized.append(scaled)

            maximum = max(normalized)

            if not math.isfinite(maximum):
                raise ValueError("Non-finite residual")

        except (ValueError, OverflowError):

            return {
                "passed": False,
                "reason": "Invalid numerical solution"
            }

        return {
            "passed": maximum <= RELATIVE_TOLERANCE,
            "method": "independent_linear_residual",
            "checked_equations": n,
            "maximum_absolute_residual": max(residuals),
            "maximum_scaled_residual": maximum,
            "relative_tolerance": RELATIVE_TOLERANCE
        }

    return PreparedTask(
        run=run,
        validate=validate
    )


def prepare_polynomial_integrate(inputs):

    coefficients = parse_matrix([
        inputs["coefficients"]
    ])[0]

    if len(coefficients) > MAX_POLYNOMIAL_DEGREE + 1:
        raise ValueError("Polynomial degree exceeds limit")

    lower = inputs["lower"]
    upper = inputs["upper"]

    for bound in (lower, upper):

        if (
            type(bound) not in (int, float)
            or abs(bound) > MAX_INTEGRATION_BOUND
            or not math.isfinite(bound)
        ):
            raise ValueError("Invalid integration bound")

    if lower >= upper:
        raise ValueError(
            "Lower bound must be smaller than upper bound"
        )

    def polynomial(x):

        # Horner evaluation.
        value = 0.0

        for coefficient in reversed(coefficients):

            value = value * x + coefficient

        return value

    def run():

        with warnings.catch_warnings():

            warnings.simplefilter(
                "error",
                integrate.IntegrationWarning
            )

            value, estimated_error = integrate.quad(
                polynomial,
                lower,
                upper,
                epsabs=INTEGRATION_TOLERANCE,
                epsrel=INTEGRATION_TOLERANCE
            )

        if not (
            math.isfinite(value)
            and math.isfinite(estimated_error)
            and estimated_error >= 0
        ):
            raise RuntimeError("Invalid integration result")

        return {
            "operation": "polynomial_integrate",
            "backend": "scipy.integrate.quad",
            "device": "CPU",
            "precision": "float64",
            "lower": lower,
            "upper": upper,
            "integral": float(value),
            "estimated_absolute_error":
                float(estimated_error)
        }

    def validate(result):

        candidate = result.get("integral")
        estimated_error = result.get(
            "estimated_absolute_error"
        )

        for value in (candidate, estimated_error):

            if (
                type(value) not in (int, float)
                or not math.isfinite(value)
            ):
                return {
                    "passed": False,
                    "reason": "Invalid integral"
                }

        reference = math.fsum(
            coefficient
            * (upper**(k + 1) - lower**(k + 1))
            / (k + 1)
            for k, coefficient in enumerate(coefficients)
        )

        radius = max(abs(lower), abs(upper))

        scale = max(
            1.0,
            (upper - lower) * math.fsum(
                abs(coefficient) * radius**k
                for k, coefficient in enumerate(coefficients)
            )
        )

        tolerance = INTEGRATION_TOLERANCE * scale
        error = abs(candidate - reference)

        return {
            "passed": (
                error <= tolerance
                and 0 <= estimated_error <= tolerance
            ),
            "method": "analytical_polynomial_reference",
            "reference_integral": reference,
            "absolute_error": error,
            "absolute_tolerance": tolerance
        }

    return PreparedTask(
        run=run,
        validate=validate
    )


def prepare_mathematical_task(task, *, inputs):

    if task == "matrix_multiply":

        return prepare_matrix_multiply(inputs)

    if task == "linear_solve":

        return prepare_linear_solve(inputs)

    if task == "polynomial_integrate":

        return prepare_polynomial_integrate(inputs)

    if task in SYMBOLIC_TASKS:

        return prepare_symbolic_task(
            task,
            inputs=inputs
        )

    if task in ALGEBRAIC_TASKS:

        return prepare_algebraic_task(
            task,
            inputs=inputs
        )

    raise ValueError("Unsupported mathematical task")
