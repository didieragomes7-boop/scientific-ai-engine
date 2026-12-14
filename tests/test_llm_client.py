import json
import unittest

from dataclasses import replace
from unittest.mock import Mock, patch

from core.llm_contract import (
    compile_request,
    MAX_RESPONSE_BYTES
)

from core.llm_client import (
    LocalLLMClient,
    LocalLLMError,
    OllamaTransport,
    INFERENCE_LOCK,
    HANDOFF_ATTEMPTS,
    reference_digest,
    collect_resources
)

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_GPU,
    REFERENCE_RUNTIME
)


class TestLocalLLMClient(unittest.TestCase):

    def setUp(self):

        self.request = compile_request({
            "prompt": "Calculate 7 times 8 as JSON."
        })

        self.resources = InferenceResources(
            gpu_name=REFERENCE_GPU,
            gpu_total_mib=8192,
            gpu_free_mib=7207,
            host_available_mib=7251,
            runtime_version=REFERENCE_RUNTIME,
            loaded_models=()
        )

        self.transport = Mock(
            spec=OllamaTransport
        )

        self.transport.get_json.return_value = {
            "models": [{
                "name": REFERENCE_MODEL,
                "digest": REFERENCE_DIGEST
            }]
        }

        self.transport.generate.return_value = (
            json.dumps({
                "model": REFERENCE_MODEL,
                "done": True,
                "done_reason": "stop",
                "response": '{"answer": 56}',
                "eval_count": 8,
                "eval_duration": 80000000
            }).encode("utf-8")
        )

        self.reader = Mock(
            return_value=self.resources
        )

        self.client = LocalLLMClient(
            transport=self.transport,
            resource_reader=self.reader
        )

    def test_successful_generation(self):

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "success"
        )

        self.assertEqual(
            report["response"]["output"],
            {"answer": 56}
        )

        self.assertTrue(
            report["model_idle_verified"]
        )

        self.assertTrue(
            report["reference_digest_rechecked"]
        )

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

        self.assertFalse(
            report["scientific_execution_performed"]
        )

        self.assertFalse(
            report["memory_reserved"]
        )

        self.transport.generate.assert_called_once_with(
            self.request
        )

        self.assertEqual(
            self.reader.call_count, 2
        )

    def test_low_memory_blocks_generation(self):

        self.reader.return_value = replace(
            self.resources,
            gpu_free_mib=5557
        )

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertIn(
            "insufficient_free_vram",
            report["preflight"]["reasons"]
        )

        self.transport.generate.assert_not_called()

    def test_resident_model_blocks_generation(self):

        self.reader.return_value = replace(
            self.resources,
            loaded_models=("mistral:latest",)
        )

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.transport.generate.assert_not_called()

    def test_missing_reference_model(self):

        self.transport.get_json.return_value = {
            "models": []
        }

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.transport.generate.assert_not_called()

    def test_unqualified_model_digest(self):

        self.transport.get_json.return_value = {
            "models": [{
                "name": REFERENCE_MODEL,
                "digest": "0" * 64
            }]
        }

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.transport.generate.assert_not_called()

    def test_transport_failure_checks_handoff(self):

        self.transport.generate.side_effect = (
            TimeoutError()
        )

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["error"]["stage"], "generation"
        )

        self.assertTrue(
            report["model_idle_verified"]
        )

        self.assertIsNone(
            report["response"]
        )

    def test_invalid_response_checks_handoff(self):

        self.transport.generate.return_value = (
            b'{"invalid": true}'
        )

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["error"]["stage"],
            "response_contract"
        )

        self.assertTrue(
            report["model_idle_verified"]
        )

        self.assertIsNone(
            report["response"]
        )

    @patch("core.llm_client.time.sleep")
    def test_delayed_model_unload(self, sleep):

        resident = replace(
            self.resources,
            loaded_models=(REFERENCE_MODEL,)
        )

        self.reader.side_effect = [
            self.resources,
            resident,
            self.resources
        ]

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "success"
        )

        sleep.assert_called_once()

    @patch("core.llm_client.time.sleep")
    def test_resident_model_blocks_handoff(self, sleep):

        resident = replace(
            self.resources,
            loaded_models=(REFERENCE_MODEL,)
        )

        self.reader.side_effect = (
            [self.resources]
            + [resident] * HANDOFF_ATTEMPTS
        )

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["error"]["type"],
            "HandoffBlocked"
        )

        self.assertFalse(
            report["model_idle_verified"]
        )

        self.assertIsNone(
            report["response"]
        )

    def test_handoff_probe_failure(self):

        self.reader.side_effect = [
            self.resources,
            RuntimeError()
        ]

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["error"]["stage"], "handoff"
        )

        self.assertFalse(
            report["model_idle_verified"]
        )

    def test_model_identity_change(self):

        self.transport.get_json.side_effect = [
            {
                "models": [{
                    "name": REFERENCE_MODEL,
                    "digest": REFERENCE_DIGEST
                }]
            },
            {
                "models": [{
                    "name": REFERENCE_MODEL,
                    "digest": "0" * 64
                }]
            }
        ]

        report = self.client.generate(
            self.request
        )

        self.assertEqual(
            report["status"], "error"
        )

        self.assertEqual(
            report["error"]["stage"],
            "model_identity"
        )

        self.assertIsNone(
            report["response"]
        )

    def test_concurrent_client_call_blocked(self):

        self.assertTrue(
            INFERENCE_LOCK.acquire(
                blocking=False
            )
        )

        try:

            report = self.client.generate(
                self.request
            )

            self.assertEqual(
                report["status"], "blocked"
            )

            self.assertEqual(
                report["error"]["type"],
                "InferenceBusy"
            )

            self.transport.get_json.assert_not_called()

        finally:

            INFERENCE_LOCK.release()

    def test_invalid_request_rejected(self):

        with self.assertRaises(TypeError):

            self.client.generate({
                "prompt": "Invalid request"
            })

        self.transport.generate.assert_not_called()

    @patch("core.llm_client.http.client.HTTPConnection")
    def test_transport_endpoint_restriction(self, connection):

        transport = OllamaTransport()

        with self.assertRaises(ValueError):

            transport.get_json(
                "https://external.example"
            )

        with self.assertRaises(ValueError):

            transport.get_json("/api/pull")

        connection.assert_not_called()

    @patch("core.llm_client.http.client.HTTPConnection")
    def test_transport_http_and_size_limits(self, connection):

        instance = connection.return_value

        response = instance.getresponse.return_value

        transport = OllamaTransport()

        for status in (302, 400, 500):

            response.status = status

            with self.assertRaises(LocalLLMError):

                transport.get_json("/api/version")

        response.status = 200

        response.read.return_value = (
            b" " * (MAX_RESPONSE_BYTES + 1)
        )

        with self.assertRaises(LocalLLMError):

            transport.get_json("/api/version")

        response.read.return_value = (
            b'{"version": "0.17.7"}'
        )

        self.assertEqual(
            transport.get_json("/api/version"),
            {"version": "0.17.7"}
        )

        self.assertEqual(
            connection.call_args.args,
            ("127.0.0.1", 11434)
        )

        self.assertEqual(
            instance.close.call_count, 5
        )

    @patch(
        "core.llm_client.host_available_mib",
        return_value=7251
    )
    @patch(
        "core.llm_client.subprocess.check_output",
        return_value=(
            "NVIDIA GeForce RTX 3060 Ti, 8192, 7207\n"
        )
    )
    def test_resource_collection(self, gpu, ram):

        self.transport.get_json.side_effect = [
            {"version": REFERENCE_RUNTIME},
            {"models": []}
        ]

        actual = collect_resources(
            self.transport
        )

        self.assertEqual(
            actual,
            self.resources
        )


if __name__ == "__main__":
    unittest.main()
