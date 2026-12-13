import unittest

from unittest.mock import patch

from core.engine import ScientificEngine
from modules.quantum.quantum_engine import QuantumEngine


class TestCPUExecutionControl(unittest.TestCase):

    def test_default_configuration(self):

        engine = QuantumEngine(device="CPU")

        self.assertIsNone(engine.cpu_threads)

    def test_explicit_cpu_configuration(self):

        engine = QuantumEngine(
            device="CPU",
            cpu_threads=1
        )

        options = engine.simulator.options

        self.assertEqual(
            options.max_parallel_threads, 1
        )

        self.assertEqual(
            options.max_parallel_experiments, 1
        )

        self.assertEqual(
            options.max_parallel_shots, 1
        )

        self.assertEqual(
            options.statevector_parallel_threshold, 14
        )

    def test_invalid_thread_limits(self):

        invalid = (
            True,
            False,
            0,
            -1,
            1.5,
            "4",
            QuantumEngine.cpu_thread_capacity() + 1
        )

        for value in invalid:

            with self.subTest(cpu_threads=value):

                with self.assertRaisesRegex(
                    ValueError,
                    "Invalid CPU thread limit"
                ):

                    QuantumEngine(
                        device="CPU",
                        cpu_threads=value
                    )

    def test_non_cpu_configuration_rejected(self):

        for device in ("GPU", "AUTO"):

            with self.subTest(device=device):

                with self.assertRaisesRegex(
                    ValueError,
                    "CPU threads require explicit CPU execution"
                ):

                    QuantumEngine.validate_cpu_threads(
                        device, 1
                    )

    def test_configuration_cache_isolation(self):

        with patch("core.engine.ScientificMemory"):

            engine = ScientificEngine()

        default = engine.get_quantum_engine("CPU")

        configured = engine.get_quantum_engine(
            "CPU", cpu_threads=1
        )

        reused = engine.get_quantum_engine(
            "CPU", cpu_threads=1
        )

        self.assertIsNot(default, configured)
        self.assertIs(configured, reused)

        with self.assertRaises(ValueError):

            engine.get_quantum_engine(
                "CPU", cpu_threads=True
            )

    def test_real_cpu_execution(self):

        engine = QuantumEngine(
            device="CPU",
            cpu_threads=1
        )

        result = engine.ghz_state(
            qubits=3,
            shots=1024
        )

        self.assertEqual(result["device"], "CPU")
        self.assertEqual(result["cpu_threads_limit"], 1)
        self.assertEqual(sum(result["counts"].values()), 1024)
        self.assertEqual(result["correlation_rate"], 1.0)


if __name__ == "__main__":
    unittest.main()
