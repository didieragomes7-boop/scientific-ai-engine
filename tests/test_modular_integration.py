import unittest

from unittest.mock import Mock, patch

from core.engine import ScientificEngine

from core.module_registry import (
    ModuleSpec,
    TaskSpec
)

from core.module_runtime import PreparedTask


class TestModularIntegration(unittest.TestCase):

    def setUp(self):

        with patch("core.engine.ScientificMemory") as memory:

            self.engine = ScientificEngine()
            self.memory = memory.return_value

        self.memory.save.return_value = 123

        self.quantum = self.enterContext(
            patch.object(
                self.engine,
                "get_quantum_engine"
            )
        )

    def register_example(self, prepare=None):

        self.engine.module_registry.register(
            ModuleSpec(
                name="example",
                description="Test extension module",
                tasks=(
                    TaskSpec(
                        "example_sum",
                        "Test deterministic calculation"
                    ),
                )
            )
        )

        if prepare is not None:

            self.engine.module_runtime.register(
                "example",
                prepare
            )

    def test_infrastructure_dispatch(self):

        expected = {"hardware": "fixture"}

        with patch.object(
            self.engine.resource_manager,
            "scan",
            return_value=expected
        ) as scan:

            report = self.engine.execute("resource_scan")

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["result"], expected)
        self.assertEqual(report["memory_id"], 123)

        scan.assert_called_once_with()

        self.memory.save.assert_called_once()
        self.quantum.assert_not_called()

    def test_history_remains_read_only(self):

        expected = [{"id": 1, "record": {"status": "success"}}]

        self.memory.history.return_value = expected

        report = self.engine.execute("history")

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["result"], expected)

        self.assertNotIn("memory_id", report)

        self.memory.history.assert_called_once_with()
        self.memory.save.assert_not_called()
        self.quantum.assert_not_called()

    def test_generic_module_execution(self):

        run = Mock(
            return_value={"value": sum(range(10))}
        )

        validate = Mock(
            return_value={"passed": True}
        )

        prepare = Mock(
            return_value=PreparedTask(
                run=run,
                validate=validate
            )
        )

        self.register_example(prepare)

        report = self.engine.execute("example_sum")

        self.assertEqual(report["status"], "success")
        self.assertEqual(report["result"]["value"], 45)
        self.assertTrue(report["validation"]["passed"])
        self.assertEqual(report["memory_id"], 123)

        prepare.assert_called_once_with("example_sum")
        run.assert_called_once_with()
        validate.assert_called_once_with({"value": 45})

        self.memory.save.assert_called_once()
        self.quantum.assert_not_called()

    def test_generic_validation_failure(self):

        self.register_example(
            lambda task: PreparedTask(
                run=lambda: {"value": 44},
                validate=lambda result: {"passed": False}
            )
        )

        report = self.engine.execute("example_sum")

        self.assertEqual(
            report["status"],
            "validation_failed"
        )

        self.memory.save.assert_called_once()
        self.quantum.assert_not_called()

    def test_unbound_extension_rejected(self):

        self.register_example()

        report = self.engine.execute("example_sum")

        self.assertEqual(report["status"], "error")

        self.assertIn(
            "no execution binding",
            report["message"]
        )

        self.memory.save.assert_called_once()
        self.quantum.assert_not_called()

    def test_nonquantum_planning_remains_unsupported(self):

        prepare = Mock()

        self.register_example(prepare)

        for task in (
            "resource_scan",
            "history",
            "example_sum"
        ):

            with self.subTest(task=task):

                report = self.engine.execute(
                    task,
                    plan_only=True
                )

                self.assertEqual(report["status"], "error")

                self.assertFalse(
                    report["simulation_executed"]
                )

                self.assertNotIn("memory_id", report)

        prepare.assert_not_called()

        self.memory.save.assert_not_called()
        self.memory.history.assert_not_called()
        self.quantum.assert_not_called()

    def test_unknown_task_rejected(self):

        report = self.engine.execute("unknown_task")

        self.assertEqual(report["status"], "error")
        self.assertEqual(report["message"], "Unknown task")

        self.memory.save.assert_called_once()
        self.quantum.assert_not_called()

    def test_module_execution_error_preserved(self):

        run = Mock(
            side_effect=RuntimeError("Instrument unavailable")
        )

        validate = Mock()

        self.register_example(
            lambda task: PreparedTask(
                run=run,
                validate=validate
            )
        )

        report = self.engine.execute("example_sum")

        self.assertEqual(report["status"], "error")

        self.assertEqual(
            report["message"],
            "Instrument unavailable"
        )

        validate.assert_not_called()

        self.memory.save.assert_called_once()
        self.quantum.assert_not_called()


if __name__ == "__main__":
    unittest.main()
