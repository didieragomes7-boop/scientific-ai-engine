import unittest

from dataclasses import FrozenInstanceError

from knowledge.query import (
    compile_query,
    normalize_text,
    tokenize,
    MAX_QUERY_BYTES,
    MAX_QUERY_TERMS,
    MAX_RESULT_LIMIT
)


class TestKnowledgeQuery(unittest.TestCase):

    def test_default_query(self):

        query = compile_query({
            "text": "Quantum Entanglement"
        })

        self.assertEqual(
            query.terms,
            ("entanglement", "quantum")
        )

        self.assertEqual(query.match_mode, "all")
        self.assertEqual(query.limit, 5)
        self.assertIsNone(query.source_type)

    def test_explicit_options(self):

        query = compile_query({
            "text": "Quantum simulation",
            "match_mode": "any",
            "source_type": "research_paper",
            "limit": 10
        })

        self.assertEqual(query.match_mode, "any")
        self.assertEqual(
            query.source_type,
            "research_paper"
        )
        self.assertEqual(query.limit, 10)

    def test_unicode_normalization(self):

        query = compile_query({
            "text": "ÉTAT état E\u0301TAT"
        })

        self.assertEqual(
            query.terms,
            ("état",)
        )

        self.assertEqual(
            normalize_text("E\u0301TAT"),
            "état"
        )

    def test_accents_preserved(self):

        self.assertEqual(
            tokenize("energie énergie"),
            ("energie", "énergie")
        )

    def test_token_boundaries(self):

        self.assertEqual(
            tokenize(
                "quantum-mechanics, QCD_model."
            ),
            (
                "quantum",
                "mechanics",
                "qcd",
                "model"
            )
        )

    def test_repeated_terms(self):

        query = compile_query({
            "text": "Quantum quantum QUANTUM physics"
        })

        self.assertEqual(
            query.terms,
            ("physics", "quantum")
        )

    def test_scientific_notation(self):

        self.assertEqual(
            tokenize("λ ψ μ ℏ"),
            ("λ", "ψ", "μ", "ℏ")
        )

        self.assertEqual(
            tokenize("Δ δ"),
            ("δ", "δ")
        )

    def test_immutable_query(self):

        query = compile_query({
            "text": "scientific computing"
        })

        with self.assertRaises(FrozenInstanceError):

            query.limit = 20

    def test_query_snapshot_and_roundtrip(self):

        specification = {
            "text": "linear regression",
            "limit": 3
        }

        query = compile_query(
            specification
        )

        specification["text"] = "changed"

        returned = query.to_dict()

        self.assertEqual(
            compile_query(returned),
            query
        )

        returned["limit"] = 20

        self.assertEqual(query.limit, 3)

        self.assertEqual(
            query.terms,
            ("linear", "regression")
        )

    def test_invalid_query_structure(self):

        for specification in (
            {},
            [],
            None,
            {
                "text": "physics",
                "unexpected": True
            }
        ):

            with self.subTest(value=specification):

                with self.assertRaises(ValueError):

                    compile_query(specification)

    def test_invalid_query_text(self):

        for value in (
            "",
            " ",
            "...",
            "∫ + =",
            None,
            123,
            "quantum\x00physics",
            "quantum\nphysics",
            "quantum\u202ephysics"
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    compile_query({
                        "text": value
                    })

    def test_query_byte_limit(self):

        valid = "é" * (
            MAX_QUERY_BYTES // 2
        )

        query = compile_query({
            "text": valid
        })

        self.assertEqual(
            len(query.text.encode("utf-8")),
            MAX_QUERY_BYTES
        )

        with self.assertRaises(ValueError):

            compile_query({
                "text": valid + "é"
            })

    def test_distinct_term_limit(self):

        terms = [
            f"term{index}"
            for index in range(
                MAX_QUERY_TERMS
            )
        ]

        query = compile_query({
            "text": " ".join(terms)
        })

        self.assertEqual(
            len(query.terms),
            MAX_QUERY_TERMS
        )

        with self.assertRaises(ValueError):

            compile_query({
                "text": " ".join(
                    terms + ["extra"]
                )
            })

    def test_invalid_options(self):

        invalid = {
            "match_mode": [
                "unknown",
                "ALL",
                None,
                []
            ],
            "source_type": [
                "unknown",
                True,
                []
            ],
            "limit": [
                0,
                -1,
                MAX_RESULT_LIMIT + 1,
                True,
                1.5,
                "5",
                None
            ]
        }

        for field, values in invalid.items():

            for value in values:

                with self.subTest(
                    field=field,
                    value=value
                ):

                    with self.assertRaises(ValueError):

                        compile_query({
                            "text": "physics",
                            field: value
                        })


if __name__ == "__main__":
    unittest.main()
