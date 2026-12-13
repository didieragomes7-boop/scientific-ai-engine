import math

from fractions import Fraction

import numpy as np

from core.module_runtime import PreparedTask


MIN_SAMPLES = 2
MAX_SAMPLES = 1024

MAX_ABSOLUTE_VALUE = 1e9
MIN_NONZERO_VALUE = 1e-12

RELATIVE_TOLERANCE = 1e-12


def parse_samples(values):

    if (
        type(values) is not list
        or not MIN_SAMPLES <= len(values) <= MAX_SAMPLES
    ):

        raise ValueError("Invalid sample count")

    samples = []

    for value in values:

        if (
            type(value) not in (int, float)
            or abs(value) > MAX_ABSOLUTE_VALUE
            or not math.isfinite(value)
            or (
                value != 0
                and abs(value) < MIN_NONZERO_VALUE
            )
        ):

            raise ValueError(
                "Bounded finite real samples required"
            )

        samples.append(float(value))

    return samples


def reference_statistics(samples):

    values = [
        Fraction(value)
        for value in samples
    ]

    n = len(values)

    mean = sum(values) / n

    squared_deviations = sum(
        (value - mean)**2
        for value in values
    )

    population_variance = (
        squared_deviations / n
    )

    sample_variance = (
        squared_deviations / (n - 1)
    )

    ordered = sorted(values)

    middle = n // 2

    if n % 2:

        median = ordered[middle]

    else:

        median = (
            ordered[middle - 1]
            + ordered[middle]
        ) / 2

    return {
        "count": n,
        "minimum": float(ordered[0]),
        "maximum": float(ordered[-1]),
        "mean": float(mean),
        "median": float(median),
        "population_variance":
            float(population_variance),
        "sample_variance":
            float(sample_variance),
        "population_std":
            math.sqrt(float(population_variance)),
        "sample_std":
            math.sqrt(float(sample_variance)),
        "standard_error_mean":
            math.sqrt(float(sample_variance / n))
    }


def prepare_descriptive_statistics(inputs):

    samples = parse_samples(inputs["values"])

    def run():

        values = np.asarray(
            samples,
            dtype=np.float64
        )

        n = len(values)

        # Translation reduces loss of precision
        # for large offsets with small dispersion.
        shifted = values - values[0]

        population_variance = float(
            np.var(shifted, ddof=0)
        )

        sample_variance = float(
            np.var(shifted, ddof=1)
        )

        sample_std = math.sqrt(sample_variance)

        statistics = {
            "count": n,
            "minimum": float(np.min(values)),
            "maximum": float(np.max(values)),
            "mean": float(np.mean(values)),
            "median": float(np.median(values)),
            "population_variance":
                population_variance,
            "sample_variance":
                sample_variance,
            "population_std":
                math.sqrt(population_variance),
            "sample_std":
                sample_std,
            "standard_error_mean":
                sample_std / math.sqrt(n)
        }

        if not all(
            math.isfinite(value)
            for value in statistics.values()
        ):

            raise RuntimeError(
                "Non-finite statistical result"
            )

        return {
            "operation": "descriptive_statistics",
            "backend": "numpy",
            "backend_version": np.__version__,
            "device": "CPU",
            "precision": "float64",
            "population_ddof": 0,
            "sample_ddof": 1,
            "standard_error_assumption":
                "independent_identically_distributed_samples",
            "statistics": statistics
        }

    def validate(result):

        expected = reference_statistics(samples)

        candidate = result.get("statistics")

        if (
            type(candidate) is not dict
            or set(candidate) != set(expected)
        ):

            return {
                "passed": False,
                "reason": "Invalid statistics structure"
            }

        scale = max(abs(value) for value in samples)

        mean_absolute_tolerance = (
            8 * math.ulp(1.0) * scale
        )

        checks = {}

        for name, reference in expected.items():

            actual = candidate[name]

            if name == "count":

                checks[name] = (
                    type(actual) is int
                    and actual == reference
                )

                continue

            if (
                type(actual) not in (int, float)
                or abs(actual) > 1e20
                or not math.isfinite(actual)
            ):

                checks[name] = False

                continue

            if name in ("minimum", "maximum"):

                checks[name] = actual == reference

                continue

            if name in (
                "population_variance",
                "sample_variance",
                "population_std",
                "sample_std",
                "standard_error_mean"
            ) and actual < 0:

                checks[name] = False

                continue

            absolute_tolerance = (
                mean_absolute_tolerance
                if name == "mean"
                else 0.0
            )

            checks[name] = math.isclose(
                actual,
                reference,
                rel_tol=RELATIVE_TOLERANCE,
                abs_tol=absolute_tolerance
            )

        return {
            "passed": all(checks.values()),
            "method":
                "independent_fraction_statistics",
            "relative_tolerance":
                RELATIVE_TOLERANCE,
            "mean_absolute_tolerance":
                mean_absolute_tolerance,
            "checked_statistics": len(checks),
            "checks": checks,
            "reference_statistics": expected
        }

    return PreparedTask(
        run=run,
        validate=validate
    )


def prepare_data_analysis_task(task, *, inputs):

    if task == "descriptive_statistics":

        return prepare_descriptive_statistics(inputs)

    if task == "linear_regression":

        from modules.linear_regression import (
            prepare_linear_regression
        )

        return prepare_linear_regression(inputs)

    raise ValueError("Unsupported data analysis task")
