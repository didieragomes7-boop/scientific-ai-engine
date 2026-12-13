import io
import json
import unittest

from contextlib import redirect_stdout
from unittest.mock import patch

from core.engine import ScientificEngine

from core.module_registry import (
    ModuleRegistry,
    ModuleSpec,
    TaskSpec
)

from modules.catalog import build_registry
from main import main


class TestModuleRegistry(unittest.TestCase):

    def setUp(self):

        self.registry = build_registry()

    def test_builtin_catalog(self):

        report = self.registry.catalog()

        self.assertEqual(report["module_count"], 5)
        self.assertEqual(report["task_count"], 15)

        self.assertEqual(
            {module["name"] for module in report["modules"]},
            {"quantum", "infrastructure", "memory", "mathematics", "data_analysis"}
        )

    def test_quantum_task_resolution(self):

        module, task = self.registry.resolve("ghz")

        self.assertEqual(module.name, "quantum")
        self.assertEqual(task.default_qubits, 3)
        self.assertTrue(task.supports_planning)

    def test_unknown_task(self):

        self.assertIsNone(
            self.registry.resolve("unknown")
        )

    def test_nonquantum_capability(self):

        module, task = self.registry.resolve("resource_scan")

        self.assertEqual(module.name, "infrastructure")
        self.assertFalse(task.supports_planning)
        self.assertIsNone(task.default_qubits)

    def test_duplicate_module_rejected(self):

        original = self.registry.catalog()

        with self.assertRaises(ValueError):

            self.registry.register(
                self.registry.modules()[0]
            )

        self.assertEqual(
            self.registry.catalog(), original
        )

    def test_duplicate_task_registration_atomic(self):

        original = self.registry.catalog()

        candidate = ModuleSpec(
            "example",
            "Example module",
            (
                TaskSpec("new_task", "New task"),
                TaskSpec("ghz", "Conflicting task")
            )
        )

        with self.assertRaises(ValueError):

            self.registry.register(candidate)

        self.assertEqual(
            self.registry.catalog(), original
        )

        self.assertIsNone(
            self.registry.resolve("new_task")
        )

    def test_invalid_descriptors(self):

        with self.assertRaises(ValueError):

            TaskSpec("Invalid Name", "Invalid task")

        with self.assertRaises(ValueError):

            TaskSpec(
                "example",
                "Example task",
                default_qubits=True
            )

        with self.assertRaises(ValueError):

            ModuleSpec(
                "example",
                "Duplicate tasks",
                (
                    TaskSpec("task", "First"),
                    TaskSpec("task", "Second")
                )
            )

    def test_catalog_isolated_from_registry(self):

        first = self.registry.catalog()

        first["modules"][0]["name"] = "modified"

        self.assertNotEqual(
            self.registry.catalog()["modules"][0]["name"],
            "modified"
        )

    def test_registry_instances_are_independent(self):

        other = build_registry()

        self.registry.register(
            ModuleSpec(
                "example",
                "Example module",
                (TaskSpec("example_task", "Example"),)
            )
        )

        self.assertIsNone(
            other.resolve("example_task")
        )

    def test_engine_default_qubits(self):

        with patch("core.engine.ScientificMemory"):

            engine = ScientificEngine()

        with patch(
            "core.engine.QuantumEngine.available_devices",
            return_value=["CPU"]
        ), patch.object(
            engine.resource_manager,
            "assess_feasibility",
            return_value={
                "estimate": {"qubits": 3},
                "cpu": {
                    "memory_feasible": True,
                    "budget_bytes": 1024**3
                },
                "gpu": []
            }
        ), patch.object(
            engine,
            "get_quantum_engine"
        ) as quantum:

            report = engine.execute(
                "ghz",
                plan_only=True
            )

        self.assertEqual(report["status"], "planned")
        self.assertEqual(report["parameters"]["qubits"], 3)

        quantum.assert_not_called()

    def test_cli_catalog_without_engine_creation(self):

        output = io.StringIO()

        with patch(
            "sys.argv",
            ["main.py", "--list-modules"]
        ), patch(
            "main.ScientificEngine"
        ) as engine, redirect_stdout(output):

            self.assertEqual(main(), 0)

        catalog = json.loads(output.getvalue())

        self.assertEqual(catalog["module_count"], 5)
        self.assertEqual(catalog["task_count"], 15)

        engine.assert_not_called()


if __name__ == "__main__":
    unittest.main()
