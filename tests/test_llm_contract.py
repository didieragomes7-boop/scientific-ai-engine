import json
import unittest

from dataclasses import FrozenInstanceError

from core.llm_contract import (
    LLMRequest,
    compile_request,
    parse_generation_response,
    MAX_RESPONSE_BYTES,
    MAX_GENERATED_BYTES
)

from infrastructure.inference_policy import (
    REFERENCE_MODEL,
    REFERENCE_CONTEXT
)


class TestLLMContract(unittest.TestCase):

    def setUp(self):

        self.request = compile_request({
            "prompt": "Return the answer as JSON."
        })

    def response(self, **updates):

        data = {
            "model": REFERENCE_MODEL,
            "done": True,
            "done_reason": "stop",
            "response": '{"answer": 56}',
            "eval_count": 8,
            "eval_duration": 80000000
        }

        data.update(updates)

        return json.dumps(data).encode("utf-8")

    def parse(self, **updates):

        return parse_generation_response(
            self.response(**updates),
            self.request
        )

    def test_default_payload(self):

        payload = self.request.to_payload()

        self.assertEqual(
            payload["model"], REFERENCE_MODEL
        )

        self.assertEqual(
            payload["options"]["num_ctx"],
            REFERENCE_CONTEXT
        )

        self.assertEqual(
            payload["options"]["num_predict"],
            128
        )

        self.assertEqual(
            payload["format"], "json"
        )

        self.assertFalse(payload["stream"])

        self.assertEqual(
            payload["keep_alive"], 0
        )

        self.assertNotIn("system", payload)

    def test_explicit_system_and_limit(self):

        request = compile_request({
            "prompt": "Explique la superposition.",
            "system": "Return a JSON object.",
            "max_output_tokens": 256
        })

        payload = request.to_payload()

        self.assertEqual(
            payload["system"],
            request.system
        )

        self.assertEqual(
            payload["options"]["num_predict"],
            256
        )

        self.assertEqual(
            compile_request(request.to_dict()),
            request
        )

    def test_unknown_or_missing_request_fields(self):

        for data in (
            {},
            [],
            {"prompt": "Test", "model": "other"},
            {"prompt": "Test", "tools": []},
            {"prompt": "Test", "options": {}}
        ):

            with self.subTest(data=data):

                with self.assertRaises(ValueError):

                    compile_request(data)

    def test_invalid_prompt(self):

        for prompt in (
            "",
            " ",
            123,
            "\x00",
            "\x7f",
            "a" * 4097,
            "\u00e9" * 2049,
            "\ud800"
        ):

            with self.subTest(prompt_type=type(prompt)):

                with self.assertRaises(ValueError):

                    LLMRequest(prompt)

    def test_invalid_system(self):

        for system in (
            None,
            True,
            " ",
            "\x00",
            "a" * 2049
        ):

            with self.assertRaises(ValueError):

                LLMRequest(
                    "Test",
                    system=system
                )

    def test_invalid_output_token_limits(self):

        for limit in (
            True, 0, -1, 257, 1.5, "128"
        ):

            with self.assertRaises(ValueError):

                LLMRequest(
                    "Test",
                    max_output_tokens=limit
                )

    def test_immutable_request(self):

        with self.assertRaises(FrozenInstanceError):

            self.request.prompt = "Modified"

    def test_valid_structured_response(self):

        report = self.parse()

        self.assertEqual(
            report["status"], "structured"
        )

        self.assertEqual(
            report["output"],
            {"answer": 56}
        )

        self.assertEqual(
            report["generation_tokens_per_second"],
            100.0
        )

        self.assertTrue(
            report["structure_validated"]
        )

        for key in (
            "scientific_correctness_validated",
            "scientific_execution_authorized",
            "tool_execution_performed"
        ):

            self.assertFalse(report[key])

    def test_unexpected_response_model(self):

        with self.assertRaises(ValueError):

            self.parse(model="different-model")

    def test_incomplete_or_truncated_generation(self):

        for update in (
            {"done": False},
            {"done": 1},
            {"done_reason": "length"},
            {"done_reason": None}
        ):

            with self.assertRaises(ValueError):

                self.parse(**update)

    def test_invalid_generation_metrics(self):

        for update in (
            {"eval_count": True},
            {"eval_count": 0},
            {"eval_count": 129},
            {"eval_duration": 0},
            {"eval_duration": -1},
            {"eval_duration": "80"}
        ):

            with self.assertRaises(ValueError):

                self.parse(**update)

    def test_invalid_generated_json(self):

        for output in (
            "not JSON",
            "[]",
            "42",
            "null",
            '{"answer": NaN}',
            '{"answer": 1e999}',
            '{"answer": 1, "answer": 2}',
            '{"text": "\\ud800"}'
        ):

            with self.subTest(output=output):

                with self.assertRaises(ValueError):

                    self.parse(response=output)

    def test_invalid_transport_json(self):

        for raw in (
            b"",
            b"\xff",
            b'{"model": 1, "model": 2}',
            b'{"value": Infinity}',
            b" " * (MAX_RESPONSE_BYTES + 1)
        ):

            with self.assertRaises(ValueError):

                parse_generation_response(
                    raw,
                    self.request
                )

    def test_generated_output_bounds(self):

        oversized = json.dumps({
            "text": "a" * MAX_GENERATED_BYTES
        })

        deep = {"value": 1}

        for _ in range(10):

            deep = {"nested": deep}

        many_nodes = json.dumps({
            "values": [0] * 1024
        })

        for output in (
            oversized,
            json.dumps(deep),
            many_nodes
        ):

            with self.assertRaises(ValueError):

                self.parse(response=output)


if __name__ == "__main__":
    unittest.main()
