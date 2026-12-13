import unittest

from validation.scientific_validator import ScientificValidator


class TestScientificValidator(unittest.TestCase):

    def setUp(self):
        self.validator = ScientificValidator()

    def make_result(self, counts):
        return {
            "shots": 1024,
            "counts": counts,
            "probabilities": {
                s: counts.get(s, 0) / 1024
                for s in ["00", "01", "10", "11"]
            }
        }

    def test_valid_bell(self):
        result = self.make_result({
            "00": 521, "11": 503
        })
        self.assertTrue(
            self.validator.validate_bell(result)["passed"]
        )

    def test_wrong_shot_count(self):
        result = self.make_result({
            "00": 400, "11": 400
        })
        self.assertFalse(
            self.validator.validate_bell(result)["passed"]
        )

    def test_wrong_correlation(self):
        result = self.make_result({
            "00": 256, "01": 256,
            "10": 256, "11": 256
        })
        self.assertFalse(
            self.validator.validate_bell(result)["passed"]
        )

    def test_biased_distribution(self):
        result = self.make_result({
            "00": 900, "11": 124
        })
        self.assertFalse(
            self.validator.validate_bell(result)["passed"]
        )

    def test_wrong_probabilities(self):
        result = self.make_result({
            "00": 512, "11": 512
        })
        result["probabilities"]["00"] = 0.9
        self.assertFalse(
            self.validator.validate_bell(result)["passed"]
        )


if __name__ == "__main__":
    unittest.main()
