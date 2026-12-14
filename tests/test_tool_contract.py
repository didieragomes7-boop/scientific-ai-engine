import unittest

from dataclasses import FrozenInstanceError

from core.tool_contract import (
    ToolProposal,
    compile_tool_proposal,
    plan_tool,
    tool_catalog
)

from modules.catalog import build_registry


class TestToolContract(unittest.TestCase):

    def proposal(self, task, arguments):

        return compile_tool_proposal({
            "task": task,
            "arguments": arguments
        })

    def bell(self):

        return self.proposal(
            "bell_state",
            {
                "qubits": 2,
                "shots": 4096,
                "device": "GPU"
            }
        )

    def test_catalog_matches_registry(self):

        catalog = tool_catalog()

        self.assertEqual(
            catalog["tool_count"], 6
        )

        self.assertEqual(
            len({
                tool["instrument"]
                for tool in catalog["tools"]
            }),
            4
        )

        registry = build_registry()

        for tool in catalog["tools"]:

            module, task = registry.resolve(
                tool["task"]
            )

            self.assertEqual(
                module.name, tool["module"]
            )

            self.assertEqual(
                task.name, tool["task"]
            )

        self.assertFalse(
            catalog["execution_authorized"]
        )

    def test_bell_proposal(self):

        proposal = self.bell()

        report = plan_tool(proposal)

        self.assertEqual(
            report["status"], "proposed"
        )

        self.assertEqual(
            report["instrument"], "Qiskit Aer"
        )

        self.assertEqual(
            report["engine_options"],
            {
                "qubits": 2,
                "shots": 4096,
                "device": "GPU",
                "precision": "double"
            }
        )

    def test_qualified_ghz_scaling(self):

        for qubits in (3, 20, 22, 24, 26):

            proposal = self.proposal(
                "ghz",
                {
                    "qubits": qubits,
                    "shots": 4096,
                    "device": "GPU"
                }
            )

            self.assertEqual(
                proposal.arguments["qubits"],
                qubits
            )

    def test_invalid_quantum_arguments(self):

        cases = (
            ("bell_state", 3, 4096, "GPU"),
            ("bell_state", True, 4096, "GPU"),
            ("ghz", 1, 4096, "GPU"),
            ("ghz", 21, 4096, "GPU"),
            ("ghz", 23, 4096, "GPU"),
            ("ghz", 25, 4096, "GPU"),
            ("ghz", 27, 4096, "GPU"),
            ("ghz", 26, 1024, "GPU"),
            ("ghz", 26, 4096, "CPU"),
            ("ghz", 26, 4096, "AUTO"),
            ("ghz", 3, 1023, "GPU"),
            ("ghz", 3, 4097, "GPU"),
            ("ghz", 3, True, "GPU"),
            ("ghz", 3, 4096, "QPU")
        )

        for task, qubits, shots, device in cases:

            with self.subTest(
                task=task,
                qubits=qubits,
                shots=shots,
                device=device
            ):

                with self.assertRaises(ValueError):

                    self.proposal(task, {
                        "qubits": qubits,
                        "shots": shots,
                        "device": device
                    })

    def test_matrix_multiply_proposal(self):

        arguments = {
            "a": [[1, 2], [3, 4]],
            "b": [[5, 6], [7, 8]]
        }

        report = plan_tool(
            self.proposal(
                "matrix_multiply",
                arguments
            )
        )

        self.assertEqual(
            report["instrument"], "NumPy"
        )

        self.assertEqual(
            report["engine_options"],
            {"task_inputs": arguments}
        )

    def test_invalid_matrix_arguments(self):

        cases = (
            {"a": [], "b": [[1]]},
            {"a": [[1], [1, 2]], "b": [[1]]},
            {"a": [[1, 2]], "b": [[1]]},
            {"a": [[True]], "b": [[1]]},
            {"a": [[float("nan")]], "b": [[1]]},
            {"a": [[float("inf")]], "b": [[1]]},
            {"a": [[1000001]], "b": [[1]]},
            {"a": [[1e-20]], "b": [[1]]},
            {"a": [[1] * 9], "b": [[1]] * 9}
        )

        for arguments in cases:

            with self.assertRaises(ValueError):

                self.proposal(
                    "matrix_multiply",
                    arguments
                )

    def test_regression_proposal(self):

        arguments = {
            "x": [0, 1, 2, 3, 4],
            "y": [1, 3, 4, 7, 10]
        }

        report = plan_tool(
            self.proposal(
                "linear_regression",
                arguments
            )
        )

        self.assertEqual(
            report["instrument"], "SciPy"
        )

        self.assertEqual(
            report["engine_options"],
            {"task_inputs": arguments}
        )

    def test_invalid_regression_arguments(self):

        cases = (
            {"x": [1, 2], "y": [1, 2]},
            {"x": [1, 2, 3], "y": [1, 2]},
            {"x": [1, 1, 1], "y": [1, 2, 3]},
            {"x": [1, 2, 3], "y": [1, 1, 1]},
            {"x": [1, True, 3], "y": [1, 2, 3]},
            {"x": [1, 2, 3], "y": [1, 2, "3"]},
            {
                "x": list(range(33)),
                "y": list(range(33))
            }
        )

        for arguments in cases:

            with self.assertRaises(ValueError):

                self.proposal(
                    "linear_regression",
                    arguments
                )

    def test_symbolic_proposals(self):

        for task in (
            "symbolic_differentiate",
            "symbolic_integrate"
        ):

            report = plan_tool(
                self.proposal(
                    task,
                    {"coefficients": [1, 2, 3]}
                )
            )

            self.assertEqual(
                report["instrument"], "SymPy"
            )

            self.assertEqual(
                report["engine_options"],
                {
                    "task_inputs": {
                        "coefficients": [1, 2, 3]
                    }
                }
            )

    def test_invalid_symbolic_arguments(self):

        for coefficients in (
            [],
            [1] * 18,
            [True],
            [1.5],
            ["x**2"],
            [1000001],
            [[1, 2]]
        ):

            with self.assertRaises(ValueError):

                self.proposal(
                    "symbolic_differentiate",
                    {"coefficients": coefficients}
                )

    def test_unknown_or_unexposed_tools(self):

        for task in (
            "shell",
            "exec",
            "history",
            "resource_scan",
            "linear_solve",
            "unknown",
            None
        ):

            with self.assertRaises(ValueError):

                self.proposal(task, {})

    def test_invalid_proposal_structure(self):

        for data in (
            None,
            [],
            {},
            {"task": "bell_state"},
            {
                "task": "bell_state",
                "arguments": {},
                "authorized": True
            },
            {
                "task": "bell_state",
                "arguments": {
                    "qubits": 2,
                    "shots": 4096,
                    "device": "GPU",
                    "command": "execute"
                }
            }
        ):

            with self.assertRaises(ValueError):

                compile_tool_proposal(data)

    def test_immutable_proposal(self):

        arguments = {
            "a": [[1]],
            "b": [[2]]
        }

        proposal = self.proposal(
            "matrix_multiply",
            arguments
        )

        original = proposal.fingerprint()

        arguments["a"][0][0] = 999

        copy = proposal.arguments
        copy["b"][0][0] = 888

        self.assertEqual(
            proposal.arguments,
            {"a": [[1]], "b": [[2]]}
        )

        self.assertEqual(
            proposal.fingerprint(), original
        )

        with self.assertRaises(FrozenInstanceError):

            proposal.task = "history"

    def test_canonical_proposal_fingerprint(self):

        first = self.bell()

        second = self.proposal(
            "bell_state",
            {
                "device": "GPU",
                "shots": 4096,
                "qubits": 2
            }
        )

        modified = self.proposal(
            "bell_state",
            {
                "device": "CPU",
                "shots": 4096,
                "qubits": 2
            }
        )

        self.assertEqual(
            first.fingerprint(),
            second.fingerprint()
        )

        self.assertNotEqual(
            first.fingerprint(),
            modified.fingerprint()
        )

        self.assertEqual(
            len(first.fingerprint()), 64
        )

    def test_invalid_direct_proposal_construction(self):

        for raw in (
            "{}",
            '{"qubits":2,"qubits":3}',
            '{"device": "GPU", "qubits": 2, "shots": 4096}',
            " " * 8193
        ):

            with self.assertRaises(ValueError):

                ToolProposal(
                    task="bell_state",
                    arguments_json=raw
                )

    def test_proposal_does_not_authorize_execution(self):

        report = plan_tool(self.bell())

        self.assertTrue(
            report["argument_validation_passed"]
        )

        self.assertTrue(
            report["explicit_authorization_required"]
        )

        self.assertTrue(
            report["fresh_resource_check_required"]
        )

        for key in (
            "scientific_execution_authorized",
            "scientific_execution_performed",
            "scientific_correctness_validated",
            "user_intent_verified",
            "memory_reserved"
        ):

            self.assertFalse(report[key])


if __name__ == "__main__":
    unittest.main()
