from fractions import Fraction

import sympy as sp

from core.module_runtime import PreparedTask


MAX_DEGREE = 16
MAX_COEFFICIENT = 1_000_000

SYMBOLIC_TASKS = (
    "symbolic_differentiate",
    "symbolic_integrate"
)


def normalize(coefficients):

    result = list(coefficients)

    while len(result) > 1 and result[-1] == 0:

        result.pop()

    return result or [Fraction(0)]


def parse_coefficients(value):

    if (
        type(value) is not list
        or not 1 <= len(value) <= MAX_DEGREE + 1
    ):

        raise ValueError("Invalid polynomial degree")

    coefficients = []

    for item in value:

        if (
            type(item) is not int
            or abs(item) > MAX_COEFFICIENT
        ):

            raise ValueError(
                "Bounded integer coefficients required"
            )

        coefficients.append(Fraction(item))

    return normalize(coefficients)


def encode_coefficients(coefficients):

    return [
        [value.numerator, value.denominator]
        for value in coefficients
    ]


def reference_coefficients(task, coefficients):

    if task == "symbolic_differentiate":

        return normalize([
            index * coefficient
            for index, coefficient in enumerate(coefficients)
            if index > 0
        ])

    if task == "symbolic_integrate":

        return normalize(
            [Fraction(0)] + [
                coefficient / (index + 1)
                for index, coefficient
                in enumerate(coefficients)
            ]
        )

    raise ValueError("Unsupported symbolic task")


def prepare_symbolic_task(task, *, inputs):

    if task not in SYMBOLIC_TASKS:

        raise ValueError("Unsupported symbolic task")

    coefficients = parse_coefficients(
        inputs["coefficients"]
    )

    def run():

        x = sp.Symbol("x")

        polynomial = sp.Poly(
            sum(
                sp.Rational(
                    value.numerator,
                    value.denominator
                ) * x**index

                for index, value
                in enumerate(coefficients)
            ),
            x,
            domain=sp.QQ
        )

        if task == "symbolic_differentiate":

            computed = polynomial.diff()

        else:

            computed = polynomial.integrate()

        exact = normalize([
            Fraction(
                int(value.p),
                int(value.q)
            )
            for value in reversed(
                computed.all_coeffs()
            )
        ])

        return {
            "operation": task,
            "backend": "sympy",
            "backend_version": sp.__version__,
            "device": "CPU",
            "precision": "exact_rational",
            "variable": "x",
            "expression": str(computed.as_expr()),
            "coefficients": encode_coefficients(exact),
            "integration_constant": (
                0 if task == "symbolic_integrate"
                else None
            )
        }

    def validate(result):

        expected = encode_coefficients(
            reference_coefficients(
                task,
                coefficients
            )
        )

        candidate = result.get("coefficients")

        valid_format = (
            type(candidate) is list
            and len(candidate) == len(expected)
            and all(
                type(pair) is list
                and len(pair) == 2
                and type(pair[0]) is int
                and type(pair[1]) is int
                and pair[1] > 0
                for pair in candidate
            )
        )

        return {
            "passed": (
                valid_format
                and candidate == expected
            ),
            "method": "independent_fraction_reference",
            "exact_comparison": True,
            "checked_coefficients": len(expected),
            "reference_coefficients": expected
        }

    return PreparedTask(
        run=run,
        validate=validate
    )
