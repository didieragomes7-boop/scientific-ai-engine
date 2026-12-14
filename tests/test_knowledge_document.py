import hashlib
import unittest

from dataclasses import FrozenInstanceError

from knowledge.document import (
    compile_document,
    MAX_CONTENT_BYTES
)


def fixture():

    return {
        "schema_version": 1,
        "document_id": "synthetic_reference",
        "title": "Synthetic scientific reference",
        "publisher": "Synthetic test fixture",
        "source_url": "https://science.example/reference",
        "source_type": "documentation",
        "published_on": "2026-01-01",
        "retrieved_on": "2026-12-14",
        "content_kind": "summary",
        "content": (
            "Synthetic content for software validation.\n"
            "This is not an authentic scientific source."
        )
    }


class TestKnowledgeDocument(unittest.TestCase):

    def setUp(self):

        self.specification = fixture()

    def compile(self):

        return compile_document(self.specification)

    def test_valid_document(self):

        document = self.compile()

        self.assertEqual(
            document.to_dict(),
            self.specification
        )

        self.assertEqual(
            document.document_id,
            "synthetic_reference"
        )

        self.assertEqual(
            document.content_sha256(),
            hashlib.sha256(
                document.content.encode("utf-8")
            ).hexdigest()
        )

    def test_immutable_document(self):

        document = self.compile()

        with self.assertRaises(FrozenInstanceError):

            document.content = "changed"

    def test_input_snapshot(self):

        document = self.compile()

        original = document.fingerprint()

        self.specification["content"] = "changed"

        returned = document.to_dict()
        returned["publisher"] = "changed"

        self.assertEqual(
            document.fingerprint(),
            original
        )

    def test_deterministic_fingerprint(self):

        first = self.compile().fingerprint()

        self.specification = dict(
            reversed(
                list(self.specification.items())
            )
        )

        self.assertEqual(
            self.compile().fingerprint(),
            first
        )

    def test_content_change_detected(self):

        first = self.compile()

        self.specification["content"] += "\nNew content."

        second = self.compile()

        self.assertNotEqual(
            first.content_sha256(),
            second.content_sha256()
        )

        self.assertNotEqual(
            first.fingerprint(),
            second.fingerprint()
        )

    def test_metadata_change_detected(self):

        first = self.compile()

        self.specification["title"] = "Updated title"

        second = self.compile()

        self.assertEqual(
            first.content_sha256(),
            second.content_sha256()
        )

        self.assertNotEqual(
            first.fingerprint(),
            second.fingerprint()
        )

    def test_invalid_structure(self):

        for specification in (
            {},
            [],
            {**fixture(), "unexpected": True}
        ):

            with self.subTest(specification=specification):

                with self.assertRaises(ValueError):

                    compile_document(specification)

        del self.specification["publisher"]

        with self.assertRaises(ValueError):

            self.compile()

    def test_invalid_schema_version(self):

        for version in (0, 2, True, "1"):

            with self.subTest(version=version):

                self.specification["schema_version"] = version

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_identifier(self):

        for identifier in (
            "",
            "../document",
            "Invalid Name",
            "a" * 65
        ):

            with self.subTest(identifier=identifier):

                self.specification["document_id"] = identifier

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_metadata(self):

        for value in ("", " ", "x" * 513, "a\x00b", None):

            with self.subTest(value=value):

                self.specification["title"] = value

                with self.assertRaises(ValueError):

                    self.compile()

    def test_invalid_source_url(self):

        for url in (
            "http://science.example",
            "file:///tmp/reference",
            "https://",
            "https://user:secret@science.example",
            "https://science.example/a b",
            "https://science.example:99999"
        ):

            with self.subTest(url=url):

                self.specification["source_url"] = url

                with self.assertRaises(ValueError):

                    self.compile()

    def test_temporal_provenance(self):

        for value in (
            "2026-02-30",
            "2027-01-01",
            "20260101",
            "unknown"
        ):

            with self.subTest(value=value):

                self.specification["published_on"] = value

                with self.assertRaises(ValueError):

                    self.compile()

        self.specification["published_on"] = None

        self.assertIsNone(
            self.compile().published_on
        )

    def test_unsupported_categories(self):

        for field in ("source_type", "content_kind"):

            with self.subTest(field=field):

                specification = fixture()
                specification[field] = "unknown"

                with self.assertRaises(ValueError):

                    compile_document(specification)

    def test_content_boundaries(self):

        self.specification["content"] = (
            "a" * MAX_CONTENT_BYTES
        )

        self.assertEqual(
            len(self.compile().content),
            MAX_CONTENT_BYTES
        )

        for value in (
            "",
            " ",
            "a\x00b",
            "a" * (MAX_CONTENT_BYTES + 1)
        ):

            with self.subTest(value=value[:20]):

                self.specification["content"] = value

                with self.assertRaises(ValueError):

                    self.compile()


if __name__ == "__main__":
    unittest.main()
