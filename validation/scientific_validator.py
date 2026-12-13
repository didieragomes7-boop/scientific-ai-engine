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

    @staticmethod
    def common_checks(result, qubits):

        shots = result["shots"]
        counts = result["counts"]
        probabilities = result["probabilities"]

        if type(shots) is not int or shots <= 0:
            raise ValueError("Invalid shot count")

        states = set(counts) | set(probabilities)

        return {
            "shot_count": sum(counts.values()) == shots,
            "valid_outcomes": all(
                isinstance(s, str)
                and len(s) == qubits
                and set(s) <= {"0", "1"}
                for s in states
            ),
            "nonnegative_counts": all(
                type(n) is int and n >= 0
                for n in counts.values()
            ),
            "valid_probabilities": all(
                math.isfinite(p) and 0 <= p <= 1
                for p in probabilities.values()
            ),
            "normalization": math.isclose(
                sum(probabilities.values()),
                1.0,
                abs_tol=1e-9
            ),
            "probability_consistency": all(
                math.isclose(
                    probabilities.get(s, 0),
                    counts.get(s, 0) / shots,
                    abs_tol=1e-9
                )
                for s in states
            )
        }

    @staticmethod
    def build_report(checks, **metrics):

        return {
            "passed": all(checks.values()),
            "checks": checks,
            "passed_checks": sum(checks.values()),
            "total_checks": len(checks),
            **metrics
        }

    @staticmethod
    def minimum_superposition_shots(qubits):

        if type(qubits) is not int or qubits < 1:
            raise ValueError("Invalid qubits")

        return 5 * (2 ** qubits)

    def validate_superposition(self, result):

        from scipy.stats import chi2

        qubits = result["qubits"]
        shots = result["shots"]
        counts = result["counts"]

        checks = self.common_checks(result, qubits)

        categories = 2 ** qubits
        expected = shots / categories

        checks["sufficient_sampling"] = (
            shots >= self.minimum_superposition_shots(qubits)
        )

        if not all(checks.values()):
            return self.build_report(
                checks,
                statistical_test="not_evaluated",
                expected_count=expected
            )

        # Include unobserved categories without
        # allocating the full outcome space.
        statistic = sum(
            (count - expected) ** 2 / expected
            for count in counts.values()
        )

        statistic += (
            categories - len(counts)
        ) * expected

        p_value = float(
            chi2.sf(statistic, categories - 1)
        )

        checks["statistical_agreement"] = (
            p_value >= 0.01
        )

        return self.build_report(
            checks,
            chi_squared=statistic,
            degrees_of_freedom=categories - 1,
            expected_count=expected,
            p_value=p_value,
            significance_level=0.01
        )

    def validate_ghz(self, result):

        from scipy.stats import binomtest

        qubits = result["qubits"]
        shots = result["shots"]
        counts = result["counts"]

        checks = self.common_checks(result, qubits)

        zeros = counts.get("0" * qubits, 0)
        ones = counts.get("1" * qubits, 0)

        checks["perfect_z_correlation"] = (
            zeros + ones == shots
        )

        if not all(checks.values()):
            return self.build_report(
                checks,
                statistical_test="not_evaluated"
            )

        p_value = float(
            binomtest(ones, shots, 0.5).pvalue
        )

        checks["statistical_agreement"] = (
            p_value >= 0.01
        )

        return self.build_report(
            checks,
            p_value=p_value,
            significance_level=0.01,
            correlation_rate=(zeros + ones) / shots,
            total_variation_distance=abs(
                ones / shots - 0.5
            )
        )

    def validate_rotation(self, result):

        from scipy.stats import binomtest

        shots = result["shots"]
        theta = result["theta_rad"]
        counts = result["counts"]

        checks = self.common_checks(result, 1)

        checks["valid_angle"] = math.isfinite(theta)
        checks["valid_qubits"] = result["qubits"] == 1

        if not all(checks.values()):
            return self.build_report(
                checks,
                statistical_test="not_evaluated"
            )

        expected_one = math.sin(theta / 2) ** 2
        observed_one = counts.get("1", 0) / shots

        p_value = float(
            binomtest(
                counts.get("1", 0),
                shots,
                expected_one
            ).pvalue
        )

        checks["statistical_agreement"] = (
            p_value >= 0.01
        )

        return self.build_report(
            checks,
            theoretical_probability_one=expected_one,
            observed_probability_one=observed_one,
            total_variation_distance=abs(
                observed_one - expected_one
            ),
            p_value=p_value,
            significance_level=0.01
        )
