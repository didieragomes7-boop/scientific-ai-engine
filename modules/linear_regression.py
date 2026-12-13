import math

from fractions import Fraction

import numpy as np
import scipy

from scipy import stats

from core.module_runtime import PreparedTask
from modules.data_analysis import parse_samples


TOLERANCE = 1e-12


def finite_number(value):

    return (
        type(value) in (int, float)
        and abs(value) <= 1e100
        and math.isfinite(value)
    )


def reference_regression(x, y):

    xs = [Fraction(value) for value in x]
    ys = [Fraction(value) for value in y]

    n = len(xs)

    mean_x = sum(xs) / n
    mean_y = sum(ys) / n

    dx = [value - mean_x for value in xs]
    dy = [value - mean_y for value in ys]

    sxx = sum(value**2 for value in dx)
    syy = sum(value**2 for value in dy)

    sxy = sum(
        a * b for a, b in zip(dx, dy)
    )

    slope = sxy / sxx
    intercept = mean_y - slope * mean_x

    residuals = [
        actual - (slope * predictor + intercept)
        for predictor, actual in zip(xs, ys)
    ]

    sse = sum(
        value**2 for value in residuals
    )

    return {
        "count": n,
        "slope": float(slope),
        "intercept": float(intercept),
        "r_squared": float(1 - sse / syy),
        "residuals": [
            float(value) for value in residuals
        ],
        "residual_sum_squares": float(sse),
        "rmse": math.sqrt(float(sse / n)),
        "residual_standard_error": math.sqrt(
            float(sse / (n - 2))
        )
    }


def prepare_linear_regression(inputs):

    x = parse_samples(inputs["x"])
    y = parse_samples(inputs["y"])

    n = len(x)

    if n != len(y) or n < 3:

        raise ValueError(
            "At least three paired observations required"
        )

    spread_x = max(x) - min(x)
    spread_y = max(y) - min(y)

    if spread_x == 0:

        raise ValueError(
            "Predictor values must vary"
        )

    if spread_y == 0:

        raise ValueError(
            "Response must vary to define R squared"
        )

    def run():

        xs = np.asarray(x, dtype=np.float64)
        ys = np.asarray(y, dtype=np.float64)

        # Work in translated coordinates.
        shifted_x = xs - xs[0]
        shifted_y = ys - ys[0]

        fit = stats.linregress(
            shifted_x,
            shifted_y
        )

        slope = float(fit.slope)

        intercept = math.fsum([
            y[0],
            float(fit.intercept),
            -slope * x[0]
        ])

        predicted_shifted = (
            slope * shifted_x
            + float(fit.intercept)
        )

        residuals = (
            shifted_y - predicted_shifted
        ).tolist()

        sse = math.fsum(
            value**2 for value in residuals
        )

        metrics = {
            "count": n,
            "slope": slope,
            "intercept": intercept,
            "r_squared": float(fit.rvalue**2),
            "residuals": residuals,
            "residual_sum_squares": sse,
            "rmse": math.sqrt(sse / n),
            "residual_standard_error": math.sqrt(
                sse / (n - 2)
            )
        }

        for name, value in metrics.items():

            values = (
                value if name == "residuals"
                else [value]
            )

            if not all(
                finite_number(item)
                for item in values
            ):

                raise RuntimeError(
                    "Non-finite regression result"
                )

        return {
            "operation": "linear_regression",
            "backend": "scipy.stats.linregress",
            "backend_version": scipy.__version__,
            "device": "CPU",
            "precision": "float64",
            "model": "ordinary_least_squares",
            "includes_intercept": True,
            "residual_degrees_of_freedom": n - 2,
            "metrics": metrics
        }

    def validate(result):

        expected = reference_regression(x, y)
        candidate = result.get("metrics")

        if (
            type(candidate) is not dict
            or set(candidate) != set(expected)
        ):

            return {
                "passed": False,
                "reason": "Invalid regression structure"
            }

        for name, value in candidate.items():

            if name == "residuals":

                if (
                    type(value) is not list
                    or len(value) != n
                    or not all(
                        finite_number(item)
                        for item in value
                    )
                ):

                    return {
                        "passed": False,
                        "reason": "Invalid residual vector"
                    }

            elif not finite_number(value):

                return {
                    "passed": False,
                    "reason": "Invalid regression metric"
                }

        y_tolerance = TOLERANCE * spread_y

        slope_tolerance = (
            TOLERANCE * spread_y / spread_x
        )

        intercept_tolerance = (
            TOLERANCE
            * max(abs(value) for value in y)
            + slope_tolerance
            * max(abs(value) for value in x)
        )

        def close(actual, reference, absolute):

            return math.isclose(
                actual,
                reference,
                rel_tol=TOLERANCE,
                abs_tol=absolute
            )

        checks = {
            "count": (
                type(candidate["count"]) is int
                and candidate["count"] == n
            ),
            "slope": close(
                candidate["slope"],
                expected["slope"],
                slope_tolerance
            ),
            "intercept": close(
                candidate["intercept"],
                expected["intercept"],
                intercept_tolerance
            ),
            "r_squared": (
                0 <= candidate["r_squared"] <= 1
                and close(
                    candidate["r_squared"],
                    expected["r_squared"],
                    TOLERANCE
                )
            ),
            "residuals": all(
                close(a, b, y_tolerance)
                for a, b in zip(
                    candidate["residuals"],
                    expected["residuals"]
                )
            ),
            "residual_sum_squares": (
                candidate["residual_sum_squares"] >= 0
                and close(
                    math.sqrt(
                        candidate["residual_sum_squares"]
                    ),
                    math.sqrt(
                        expected["residual_sum_squares"]
                    ),
                    math.sqrt(n) * y_tolerance
                )
            ),
            "rmse": (
                candidate["rmse"] >= 0
                and close(
                    candidate["rmse"],
                    expected["rmse"],
                    y_tolerance
                )
            ),
            "residual_standard_error": (
                candidate["residual_standard_error"] >= 0
                and close(
                    candidate["residual_standard_error"],
                    expected["residual_standard_error"],
                    math.sqrt(n / (n - 2)) * y_tolerance
                )
            )
        }

        return {
            "passed": all(checks.values()),
            "method":
                "independent_fraction_least_squares",
            "relative_tolerance": TOLERANCE,
            "residual_absolute_tolerance":
                y_tolerance,
            "slope_absolute_tolerance":
                slope_tolerance,
            "intercept_absolute_tolerance":
                intercept_tolerance,
            "checks": checks,
            "reference_metrics": expected
        }

    return PreparedTask(
        run=run,
        validate=validate
    )
