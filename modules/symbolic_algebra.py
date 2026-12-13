import math

from fractions import Fraction

import sympy as sp

from core.module_runtime import PreparedTask

from modules.symbolic import (
    MAX_DEGREE,
    MAX_COEFFICIENT,
    normalize,
    parse_coefficients,
    encode_coefficients
)


ALGEBRAIC_TASKS = (
    "symbolic_simplify",
    "symbolic_solve"
)

MAX_TERMS = 64


def encode_rational(value):

    value = Fraction(value)

    return [
        value.numerator,
        value.denominator
    ]


def from_sympy_rational(value):

    if value.is_Rational is not True:

        raise ValueError(
            "Expected exact rational value"
        )

    return Fraction(
        int(value.p),
        int(value.q)
    )


def valid_rational(value):

    return (
        type(value) is list
        and len(value) == 2
        and type(value[0]) is int
        and type(value[1]) is int
        and value[1] > 0
    )


def prepare_simplify(inputs):

    raw = inputs["terms"]

    if (
        type(raw) is not list
        or not 1 <= len(raw) <= MAX_TERMS
    ):

        raise ValueError("Invalid polynomial terms")

    terms = []

    for term in raw:

        if (
            type(term) is not list
            or len(term) != 2
        ):

            raise ValueError("Invalid polynomial term")

        coefficient, power = term

        if (
            type(coefficient) is not int
            or abs(coefficient) > MAX_COEFFICIENT
            or type(power) is not int
            or not 0 <= power <= MAX_DEGREE
        ):

            raise ValueError(
                "Invalid coefficient or polynomial power"
            )

        terms.append((coefficient, power))

    def run():

        x = sp.Symbol("x")

        expression = sp.Add(*[
            sp.Integer(coefficient) * x**power
            for coefficient, power in terms
        ])

        polynomial = sp.Poly(
            expression,
            x,
            domain=sp.QQ
        )

        coefficients = normalize([
            from_sympy_rational(value)
            for value in reversed(
                polynomial.all_coeffs()
            )
        ])

        return {
            "operation": "symbolic_simplify",
            "backend": "sympy",
            "backend_version": sp.__version__,
            "device": "CPU",
            "precision": "exact_rational",
            "variable": "x",
            "expression": str(polynomial.as_expr()),
            "coefficients": encode_coefficients(
                coefficients
            )
        }

    def validate(result):

        reference = [
            Fraction(0)
            for _ in range(MAX_DEGREE + 1)
        ]

        for coefficient, power in terms:

            reference[power] += coefficient

        expected = encode_coefficients(
            normalize(reference)
        )

        candidate = result.get("coefficients")

        passed = (
            type(candidate) is list
            and all(
                valid_rational(value)
                for value in candidate
            )
            and candidate == expected
        )

        return {
            "passed": passed,
            "method": "independent_term_collection",
            "exact_comparison": True,
            "reference_coefficients": expected
        }

    return PreparedTask(
        run=run,
        validate=validate
    )


def encode_root(offset, multiplier=0, radicand=0):

    return {
        "rational_part": encode_rational(offset),
        "radical_multiplier": encode_rational(multiplier),
        "radicand": radicand
    }


def valid_root(root):

    return (
        type(root) is dict
        and set(root) == {
            "rational_part",
            "radical_multiplier",
            "radicand"
        }
        and valid_rational(root["rational_part"])
        and valid_rational(root["radical_multiplier"])
        and type(root["radicand"]) is int
        and root["radicand"] >= 0
    )


def quadratic_discriminant(coefficients):

    if len(coefficients) != 3:

        return None

    c, b, a = coefficients

    return int(b*b - 4*a*c)


def reference_solutions(coefficients):

    degree = len(coefficients) - 1

    if degree == 0:

        return (
            "all_real"
            if coefficients[0] == 0
            else "empty",
            []
        )

    if degree == 1:

        c, b = coefficients

        return (
            "finite",
            [encode_root(-c / b)]
        )

    c, b, a = coefficients

    discriminant = quadratic_discriminant(
        coefficients
    )

    if discriminant < 0:

        return "empty", []

    root = math.isqrt(discriminant)

    if root * root == discriminant:

        values = sorted([
            (-b - root) / (2*a),
            (-b + root) / (2*a)
        ])

        return (
            "finite",
            [encode_root(value) for value in values]
        )

    offset = -b / (2*a)

    multiplier = abs(
        Fraction(1) / (2*a)
    )

    return (
        "finite",
        [
            encode_root(
                offset,
                -multiplier,
                discriminant
            ),
            encode_root(
                offset,
                multiplier,
                discriminant
            )
        ]
    )


def prepare_solve(inputs):

    coefficients = parse_coefficients(
        inputs["coefficients"]
    )

    if len(coefficients) > 3:

        raise ValueError(
            "Only linear and quadratic equations supported"
        )

    discriminant = quadratic_discriminant(
        coefficients
    )

    def run():

        x = sp.Symbol("x")

        polynomial = sp.Poly(
            sum(
                sp.Rational(
                    coefficient.numerator,
                    coefficient.denominator
                ) * x**power

                for power, coefficient
                in enumerate(coefficients)
            ),
            x,
            domain=sp.QQ
        )

        if polynomial.is_zero:

            solution_set = "all_real"
            roots = []

        elif polynomial.degree() == 0:

            solution_set = "empty"
            roots = []

        else:

            roots = polynomial.real_roots()

            solution_set = (
                "finite" if roots else "empty"
            )

        encoded = []

        for root in roots:

            if root.is_Rational is True:

                encoded.append(
                    encode_root(
                        from_sympy_rational(root)
                    )
                )

            else:

                if discriminant is None or discriminant <= 0:

                    raise RuntimeError(
                        "Unsupported algebraic root"
                    )

                offset, radical = root.as_coeff_Add()

                multiplier = sp.simplify(
                    radical / sp.sqrt(discriminant)
                )

                encoded.append(
                    encode_root(
                        from_sympy_rational(offset),
                        from_sympy_rational(multiplier),
                        discriminant
                    )
                )

        return {
            "operation": "symbolic_solve",
            "backend": "sympy",
            "backend_version": sp.__version__,
            "device": "CPU",
            "precision": "exact_algebraic",
            "variable": "x",
            "domain": "real",
            "equation": str(polynomial.as_expr()) + " = 0",
            "discriminant": discriminant,
            "solution_set": solution_set,
            "root_expressions": [
                str(root) for root in roots
            ],
            "roots": encoded,
            "multiplicities_preserved": True
        }

    def validate(result):

        expected_set, expected_roots = (
            reference_solutions(coefficients)
        )

        candidate = result.get("roots")
        candidate_discriminant = result.get(
            "discriminant"
        )

        discriminant_valid = (
            candidate_discriminant is None
            if discriminant is None
            else (
                type(candidate_discriminant) is int
                and candidate_discriminant == discriminant
            )
        )

        passed = (
            result.get("solution_set") == expected_set
            and discriminant_valid
            and type(candidate) is list
            and all(
                valid_root(root)
                for root in candidate
            )
            and candidate == expected_roots
        )

        return {
            "passed": passed,
            "method": "independent_exact_quadratic_formula",
            "exact_comparison": True,
            "reference_solution_set": expected_set,
            "reference_roots": expected_roots
        }

    return PreparedTask(
        run=run,
        validate=validate
    )


def prepare_algebraic_task(task, *, inputs):

    if task == "symbolic_simplify":

        return prepare_simplify(inputs)

    if task == "symbolic_solve":

        return prepare_solve(inputs)

    raise ValueError("Unsupported algebraic task")
