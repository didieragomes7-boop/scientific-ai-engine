import unittest

from dataclasses import replace

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_DIGEST,
    REFERENCE_GPU,
    REFERENCE_RUNTIME,
    plan_inference,
    plan_scientific_handoff
)


class TestInferencePolicy(unittest.TestCase):

    def setUp(self):

        self.resources = InferenceResources(
            gpu_name=REFERENCE_GPU,
            gpu_total_mib=8192,
            gpu_free_mib=7326,
            host_available_mib=7000,
            runtime_version=REFERENCE_RUNTIME,
            loaded_models=()
        )

    def plan(self, resources=None, **options):

        defaults = {
            "model_digest": REFERENCE_DIGEST,
            "num_ctx": 4096
        }

        defaults.update(options)

        return plan_inference(
            self.resources
            if resources is None else resources,
            **defaults
        )

    def test_reference_configuration(self):

        report = self.plan()

        self.assertEqual(
            report["status"], "eligible"
        )

        self.assertEqual(
            report["required_free_vram_mib"],
            5558
        )

        self.assertEqual(
            report["observed_model_vram_mib"],
            3407
        )

    def test_exact_vram_boundary(self):

        for free, expected in (
            (5557, "blocked"),
            (5558, "eligible")
        ):

            report = self.plan(
                replace(
                    self.resources,
                    gpu_free_mib=free
                )
            )

            self.assertEqual(
                report["status"], expected
            )

    def test_host_ram_boundary(self):

        for available, expected in (
            (3071, "blocked"),
            (3072, "eligible")
        ):

            report = self.plan(
                replace(
                    self.resources,
                    host_available_mib=available
                )
            )

            self.assertEqual(
                report["status"], expected
            )

    def test_resident_model_blocks_inference(self):

        report = self.plan(
            replace(
                self.resources,
                loaded_models=("mistral:latest",)
            )
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertIn(
            "model_already_resident",
            report["reasons"]
        )

    def test_unqualified_model(self):

        report = self.plan(
            model_digest="0" * 64
        )

        self.assertIn(
            "unqualified_model_digest",
            report["reasons"]
        )

        self.assertEqual(
            report["status"], "blocked"
        )

    def test_unqualified_context(self):

        for context in (2048, 8192, 262144):

            report = self.plan(
                num_ctx=context
            )

            self.assertIn(
                "unqualified_context_length",
                report["reasons"]
            )

    def test_unqualified_gpu(self):

        report = self.plan(
            replace(
                self.resources,
                gpu_name="Other GPU"
            )
        )

        self.assertIn(
            "unqualified_gpu",
            report["reasons"]
        )

    def test_unqualified_runtime(self):

        report = self.plan(
            replace(
                self.resources,
                runtime_version="unknown"
            )
        )

        self.assertIn(
            "unqualified_runtime",
            report["reasons"]
        )

        self.assertEqual(
            report["status"], "blocked"
        )

    def test_invalid_resource_snapshot(self):

        for options in (
            {"gpu_free_mib": 8193},
            {"gpu_free_mib": -1},
            {"gpu_total_mib": 0},
            {"host_available_mib": True},
            {"loaded_models": []}
        ):

            with self.subTest(options=options):

                with self.assertRaises(ValueError):

                    replace(
                        self.resources,
                        **options
                    )

    def test_scientific_handoff_idle(self):

        report = plan_scientific_handoff(
            self.resources
        )

        self.assertEqual(
            report["status"], "eligible"
        )

        self.assertTrue(
            report["scientific_resource_check_required"]
        )

        self.assertFalse(
            report["scientific_execution_authorized"]
        )

    def test_scientific_handoff_resident_model(self):

        report = plan_scientific_handoff(
            replace(
                self.resources,
                loaded_models=("qwen3",)
            )
        )

        self.assertEqual(
            report["status"], "blocked"
        )

        self.assertIn(
            "model_still_resident",
            report["reasons"]
        )

    def test_deterministic_advisory_policy(self):

        first = self.plan()
        second = self.plan()

        self.assertEqual(first, second)

        self.assertFalse(
            first["memory_reserved"]
        )

        self.assertFalse(
            first["concurrent_execution_qualified"]
        )

        self.assertTrue(
            first["fresh_resource_check_required"]
        )


if __name__ == "__main__":
    unittest.main()
