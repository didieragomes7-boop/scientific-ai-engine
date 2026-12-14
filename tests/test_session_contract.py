import json
import unittest

from dataclasses import FrozenInstanceError

from core.session_contract import (
    SessionRequest,
    compile_session_request,
    parse_session_request,
    MAX_SESSION_REQUEST_BYTES
)


PROPOSAL_ID = "a" * 32

PROPOSAL_DIGEST = "b" * 64


class TestSessionContract(unittest.TestCase):

    def compile(self, action, payload):

        return compile_session_request({
            "schema_version": 1,
            "action": action,
            "payload": payload
        })

    def approval(self):

        return {
            "proposal_id": PROPOSAL_ID,
            "approved_sha256": PROPOSAL_DIGEST,
            "approved": True
        }

    def test_generate(self):

        request = self.compile(
            "generate",
            {"prompt": "Return a JSON object."}
        )

        self.assertEqual(
            request.payload,
            {
                "prompt": "Return a JSON object.",
                "system": "",
                "max_output_tokens": 128
            }
        )

    def test_rag(self):

        request = self.compile(
            "rag",
            {
                "question": "Explain Bell states.",
                "search_text": "quantum"
            }
        )

        self.assertEqual(
            request.payload["limit"], 2
        )

        self.assertEqual(
            request.payload["match_mode"], "all"
        )

        self.assertIsNone(
            request.payload["source_type"]
        )

    def test_propose(self):

        request = self.compile(
            "propose",
            {"question": "Multiply two matrices."}
        )

        self.assertEqual(
            request.payload["question"],
            "Multiply two matrices."
        )

    def test_execute(self):

        request = self.compile(
            "execute", self.approval()
        )

        self.assertEqual(
            request.payload, self.approval()
        )

    def test_discard(self):

        request = self.compile(
            "discard",
            {"proposal_id": PROPOSAL_ID}
        )

        self.assertEqual(
            request.payload,
            {"proposal_id": PROPOSAL_ID}
        )

    def test_immutability(self):

        payload = {"question": "Original"}

        request = self.compile(
            "propose", payload
        )

        digest = request.fingerprint()

        payload["question"] = "Changed"

        copy = request.payload

        copy["question"] = "Changed again"

        self.assertEqual(
            request.payload["question"],
            "Original"
        )

        self.assertEqual(
            request.fingerprint(), digest
        )

        with self.assertRaises(
            FrozenInstanceError
        ):

            request.action = "execute"

    def test_invalid_envelopes(self):

        cases = [
            [],
            {},
            {
                "schema_version": True,
                "action": "generate",
                "payload": {"prompt": "Test"}
            },
            {
                "schema_version": 2,
                "action": "generate",
                "payload": {"prompt": "Test"}
            },
            {
                "schema_version": 1,
                "action": [],
                "payload": {}
            },
            {
                "schema_version": 1,
                "action": "unknown",
                "payload": {}
            },
            {
                "schema_version": 1,
                "action": "generate",
                "payload": {"prompt": "Test"},
                "unexpected": True
            }
        ]

        for data in cases:

            with self.subTest(data=data):

                with self.assertRaises(
                    ValueError
                ):

                    compile_session_request(data)

    def test_invalid_payloads(self):

        cases = [
            ("generate", {"prompt": ""}),
            ("generate", {"prompt": "x" * 4097}),
            ("generate", {
                "prompt": "Test",
                "max_output_tokens": True
            }),
            ("rag", {"question": "Test"}),
            ("rag", {
                "question": "Test",
                "search_text": "quantum",
                "limit": 4
            }),
            ("propose", {"question": " "}),
            ("propose", {"question": "x" * 1025}),
            ("propose", {
                "question": "Test",
                "approved": True
            }),
            ("discard", {
                "proposal_id": PROPOSAL_ID,
                "approved": True
            }),
            ("generate", [])
        ]

        for action, payload in cases:

            with self.subTest(
                action=action,
                payload=payload
            ):

                with self.assertRaises(
                    ValueError
                ):

                    self.compile(action, payload)

    def test_explicit_approval_required(self):

        for value in (False, None, 1, "true"):

            payload = self.approval()

            payload["approved"] = value

            with self.subTest(value=value):

                with self.assertRaises(
                    ValueError
                ):

                    self.compile(
                        "execute", payload
                    )

        payload = self.approval()

        del payload["approved"]

        with self.assertRaises(ValueError):

            self.compile(
                "execute", payload
            )

    def test_invalid_proposal_identifiers(self):

        for value in (
            "",
            "a" * 31,
            "G" * 32,
            "A" * 32,
            None
        ):

            with self.subTest(value=value):

                with self.assertRaises(
                    ValueError
                ):

                    self.compile(
                        "discard",
                        {"proposal_id": value}
                    )

        for value in (
            "",
            "b" * 63,
            "z" * 64,
            "B" * 64,
            42
        ):

            payload = self.approval()

            payload["approved_sha256"] = value

            with self.subTest(value=value):

                with self.assertRaises(
                    ValueError
                ):

                    self.compile(
                        "execute", payload
                    )

    def test_json_roundtrip(self):

        request = self.compile(
            "execute", self.approval()
        )

        parsed = parse_session_request(
            json.dumps(
                request.to_dict()
            ).encode("utf-8")
        )

        self.assertEqual(parsed, request)

        self.assertEqual(
            parsed.fingerprint(),
            request.fingerprint()
        )

    def test_strict_json(self):

        cases = [
            b'{"schema_version":1,'
            b'"schema_version":1,'
            b'"action":"generate",'
            b'"payload":{"prompt":"Test"}}',

            b'{"schema_version":1,'
            b'"action":"propose",'
            b'"payload":{"question":"A",'
            b'"question":"B"}}',

            b'{"schema_version":1,'
            b'"action":"generate",'
            b'"payload":{"prompt":NaN}}',

            b"not json",

            b"\xff",

            b" " * (
                MAX_SESSION_REQUEST_BYTES + 1
            )
        ]

        for raw in cases:

            with self.subTest(raw=raw[:100]):

                with self.assertRaises(
                    ValueError
                ):

                    parse_session_request(raw)

    def test_noncanonical_payload_rejected(self):

        with self.assertRaises(ValueError):

            SessionRequest(
                action="propose",
                payload_json=(
                    '{"question": "Test"}'
                )
            )

        with self.assertRaises(ValueError):

            SessionRequest(
                action="unknown",
                payload_json="{}"
            )


if __name__ == "__main__":

    unittest.main()
