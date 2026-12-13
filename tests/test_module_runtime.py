import math
import unittest

from unittest.mock import Mock, patch

from core.module_runtime import (
    ModuleRuntime,
    PreparedTask
)

from core.engine import ScientificEngine
from modules.catalog import build_registry

from modules.quantum.task_executor import (
    prepare_quantum_task
)


class TestModuleRuntime(unittest.TestCase):

    def setUp(self):

        self.runtime = ModuleRuntime(
            build_registry()
        )

    def test_valid_binding_and_lazy_execution(self):

        execute = Mock(return_value={"value": 42})

        prepare = Mock(
            return_value=PreparedTask(run=execute)
        )

        self.runtime.register(
            "infrastructure",
            prepare
        )

        prepared = self.runtime.prepare(
            "resource_scan",
            context="test"
        )

        prepare.assert_called_once_with(
            "resource_scan",
            context="test"
        )

        execute.assert_not_called()

        self.assertEqual(
            prepared.run(),
            {"value": 42}
        )

        self.assertEqual(
            self.runtime.bound_modules(),
            ("infrastructure",)
        )

    def test_unknown_module_rejected(self):

        with self.assertRaises(ValueError):

            self.runtime.register(
                "unknown",
                Mock()
            )

    def test_duplicate_binding_rejected(self):

        self.runtime.register(
            "quantum",
            Mock()
        )

        with self.assertRaises(ValueError):

            self.runtime.register(
                "quantum",
                Mock()
            )

    def test_unknown_task_rejected(self):

        with self.assertRaises(ValueError):

            self.runtime.prepare("unknown")

    def test_unbound_module_rejected(self):

        with self.assertRaises(RuntimeError):

            self.runtime.prepare("ghz")

    def test_invalid_contract_rejected(self):

        with self.assertRaises(TypeError):

            PreparedTask(run=None)

        with self.assertRaises(TypeError):

            PreparedTask(
                run=Mock(),
                validate=False
            )

        self.runtime.register(
            "quantum",
            lambda task: {}
        )

        with self.assertRaises(TypeError):

            self.runtime.prepare("ghz")

    def test_all_quantum_task_bindings(self):

        cases = (
            (
                "bell_state",
                "bell_state",
                "validate_bell",
                {"shots": 4096}
            ),
            (
                "superposition",
                "superposition",
                "validate_superposition",
                {"qubits": 3, "shots": 4096}
            ),
            (
                "ghz",
                "ghz_state",
                "validate_ghz",
                {"qubits": 3, "shots": 4096}
            ),
            (
                "rotation",
                "rotation",
                "validate_rotation",
                {
                    "theta": math.pi / 3,
                    "shots": 4096
                }
            )
        )

        self.runtime.register(
            "quantum",
            prepare_quantum_task
        )

        for task, method, check, options in cases:

            with self.subTest(task=task):

                quantum = Mock()
                validator = Mock()

                prepared = self.runtime.prepare(
                    task,
                    quantum=quantum,
                    validator=validator,
                    qubits=3,
                    shots=4096,
                    theta=60
                )

                self.assertEqual(
                    quantum.mock_calls, []
                )

                result = prepared.run()

                getattr(
                    quantum, method
                ).assert_called_once_with(
                    **options
                )

                prepared.validate(result)

                getattr(
                    validator, check
                ).assert_called_once_with(result)

    def test_engine_runtime_binding(self):

        with patch("core.engine.ScientificMemory"):

            engine = ScientificEngine()

        self.assertEqual(
            engine.module_runtime.bound_modules(),
            ("data_analysis", "infrastructure", "mathematics", "memory", "quantum")
        )

        self.assertIs(
            engine.module_runtime.registry,
            engine.module_registry
        )


if __name__ == "__main__":
    unittest.main()
