import json
import unittest

from dataclasses import FrozenInstanceError
from pathlib import Path

from knowledge.source_bundle import (
    compile_bundle,
    parse_bundle,
    MAX_BUNDLE_BYTES,
    MAX_BUNDLE_DOCUMENTS,
    SOURCE_POLICY
)


ROOT = Path(__file__).resolve().parents[1]

CORPUS = (
    ROOT
    / "examples"
    / "knowledge"
    / "scientific_foundation_001.json"
)


def fixture():

    return json.loads(
        CORPUS.read_text(encoding="utf-8")
    )


class TestSourceBundle(unittest.TestCase):

    def test_reference_corpus(self):

        bundle = parse_bundle(
            CORPUS.read_bytes()
        )

        self.assertEqual(
            bundle.collection_id,
            "scientific_foundation_001"
        )

        self.assertEqual(
            len(bundle.documents),
            5
        )

        self.assertEqual(
            {
                document.publisher
                for document in bundle.documents
            },
            set(SOURCE_POLICY)
        )

    def test_roundtrip(self):

        bundle = compile_bundle(fixture())

        self.assertEqual(
            compile_bundle(bundle.to_dict()),
            bundle
        )

        self.assertEqual(
            len(bundle.fingerprint()),
            64
        )

    def test_order_independent_fingerprint(self):

        specification = fixture()

        first = compile_bundle(
            specification
        )

        specification["documents"].reverse()

        second = compile_bundle(
            specification
        )

        self.assertEqual(first, second)

        self.assertEqual(
            first.fingerprint(),
            second.fingerprint()
        )

    def test_immutable_snapshot(self):

        specification = fixture()

        bundle = compile_bundle(
            specification
        )

        before = bundle.fingerprint()

        specification["documents"][0][
            "content"
        ] = "Changed content."

        self.assertEqual(
            bundle.fingerprint(),
            before
        )

        with self.assertRaises(FrozenInstanceError):

            bundle.collection_id = "changed"

    def test_invalid_structure(self):

        for specification in (
            {},
            None,
            [],
            {
                **fixture(),
                "unexpected": True
            }
        ):

            with self.assertRaises(ValueError):

                compile_bundle(
                    specification
                )

    def test_invalid_schema(self):

        for version in (True, 0, 2, "1"):

            with self.assertRaises(ValueError):

                compile_bundle({
                    **fixture(),
                    "schema_version": version
                })

    def test_invalid_collection_identifier(self):

        for identifier in (
            "../collection",
            "",
            "a" * 65
        ):

            with self.assertRaises(ValueError):

                compile_bundle({
                    **fixture(),
                    "collection_id": identifier
                })

    def test_invalid_provenance_method(self):

        with self.assertRaises(ValueError):

            compile_bundle({
                **fixture(),
                "provenance_method": "authenticated"
            })

    def test_document_count_limits(self):

        for documents in (
            [],
            {},
            [fixture()["documents"][0]]
            * (MAX_BUNDLE_DOCUMENTS + 1)
        ):

            with self.assertRaises(ValueError):

                compile_bundle({
                    **fixture(),
                    "documents": documents
                })

    def test_duplicate_document_identifier(self):

        specification = fixture()

        duplicate = specification["documents"][1]

        duplicate["document_id"] = (
            specification["documents"][0][
                "document_id"
            ]
        )

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate document identifier"
        ):

            compile_bundle(specification)

    def test_duplicate_source_url(self):

        specification = fixture()

        original = specification["documents"][0]

        specification["documents"].append({
            **original,
            "document_id": "different_identifier"
        })

        with self.assertRaisesRegex(
            ValueError,
            "Duplicate source URL"
        ):

            compile_bundle(specification)

    def test_source_policy(self):

        invalid_sources = [
            ("Unknown", "https://home.cern/reference"),
            ("CERN", "https://numpy.org/reference"),
            ("CERN", "https://home.cern.example/reference"),
            ("CERN", "https://home.cern:443/reference"),
            ("CERN", "https://home.cern/reference?x=1"),
            ("CERN", "https://home.cern/reference#section"),
            ("CERN", "http://home.cern/reference")
        ]

        for publisher, url in invalid_sources:

            with self.subTest(
                publisher=publisher,
                url=url
            ):

                specification = fixture()

                specification["documents"][0][
                    "publisher"
                ] = publisher

                specification["documents"][0][
                    "source_url"
                ] = url

                with self.assertRaises(ValueError):

                    compile_bundle(specification)

    def test_curated_content_policy(self):

        for field, value in (
            ("content_kind", "excerpt"),
            ("source_type", "research_paper"),
            ("source_type", "dataset")
        ):

            specification = fixture()

            specification["documents"][0][
                field
            ] = value

            with self.assertRaises(ValueError):

                compile_bundle(specification)

    def test_invalid_json(self):

        for raw in (
            b'{"schema_version":1,"schema_version":1}',
            b'{"value":NaN}',
            b'{"value":Infinity}',
            b'{"unfinished":',
            b'\xff'
        ):

            with self.assertRaises(ValueError):

                parse_bundle(raw)

    def test_byte_limits(self):

        with self.assertRaises(ValueError):

            parse_bundle(b"")

        with self.assertRaises(ValueError):

            parse_bundle(
                b" " * (MAX_BUNDLE_BYTES + 1)
            )

        with self.assertRaises(TypeError):

            parse_bundle("{}")


if __name__ == "__main__":
    unittest.main()
