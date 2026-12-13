import math


class ScientificValidator:

    def validate_bell(self, result):
        shots = result["shots"]
        counts = result["counts"]
        probabilities = result["probabilities"]

        expected = {
            "00": 0.5,
            "01": 0.0,
            "10": 0.0,
            "11": 0.5
        }

        tvd = 0.5 * sum(
            abs(probabilities[s] - expected[s])
            for s in expected
        )

        tolerance = 3 * math.sqrt(0.25 / shots)

        checks = {
            "shot_count": sum(counts.values()) == shots,
            "valid_outcomes": set(counts) <= set(expected),
            "nonnegative_counts": all(
                n >= 0 for n in counts.values()
            ),
            "normalization": math.isclose(
                sum(probabilities.values()), 1.0
            ),
            "probability_consistency": all(
                math.isclose(
                    probabilities[s],
                    counts.get(s, 0) / shots
                )
                for s in expected
            ),
            "perfect_z_correlation": (
                counts.get("01", 0)
                + counts.get("10", 0) == 0
            ),
            "statistical_agreement": tvd <= tolerance
        }

        return {
            "passed": all(checks.values()),
            "checks": checks,
            "passed_checks": sum(checks.values()),
            "total_checks": len(checks),
            "total_variation_distance": tvd,
            "statistical_tolerance": tolerance
        }
