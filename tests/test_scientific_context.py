import unittest

from dataclasses import FrozenInstanceError

from modules.catalog import build_registry

from knowledge.context import (
    compile_context,
    TASK_CONTEXTS,
    MAX_CONTEXT_LIMIT
)

from knowledge.query import KnowledgeQuery


class TestScientificContext(unittest.TestCase):

    def test_supported_tasks(self):

        self.assertEqual(
            set(TASK_CONTEXTS),
            {
                "bell_state",
                "ghz",
                "matrix_multiply",
                "linear_regression",
                "symbolic_differentiate",
                "symbolic_integrate"
            }
        )

    def test_registry_consistency(self):

        registry = build_registry()

        for task, binding in TASK_CONTEXTS.items():

            with self.subTest(task=task):

                resolved = registry.resolve(task)

                self.assertIsNotNone(resolved)

                module, capability = resolved

                self.assertEqual(
                    module.name,
                    binding.module
                )

                self.assertEqual(
                    capability.name,
                    task
                )

    def test_bell_context(self):

        context = compile_context({
            "task": "bell_state"
        })

        self.assertEqual(
            context.binding.instrument,
            "Qiskit Aer"
        )

        self.assertEqual(
            context.query.terms,
            ("bell", "states")
        )

        self.assertEqual(context.limit, 3)

    def test_symbolic_contexts(self):

        cases = {
            "symbolic_differentiate":
                ("differentiation", "symbolic"),
            "symbolic_integrate":
                ("integration", "symbolic")
        }

        for task, terms in cases.items():

            context = compile_context({
                "task": task
            })

            self.assertEqual(
                context.binding.instrument,
                "SymPy"
            )

            self.assertEqual(
                context.query.terms,
                terms
            )

    def test_query_contract_for_all_tasks(self):

        for task in TASK_CONTEXTS:

            with self.subTest(task=task):

                context = compile_context({
                    "task": task
                })

                query = context.query

                self.assertIs(
                    type(query),
                    KnowledgeQuery
                )

                self.assertEqual(
                    query.match_mode,
                    "all"
                )

                self.assertEqual(
                    query.source_type,
                    "documentation"
                )

                self.assertEqual(
                    query.limit,
                    context.limit
                )

    def test_limit_options(self):

        for limit in (1, 3, MAX_CONTEXT_LIMIT):

            context = compile_context({
                "task": "matrix_multiply",
                "limit": limit
            })

            self.assertEqual(
                context.query.limit,
                limit
            )

    def test_invalid_limit(self):

        for limit in (
            0,
            -1,
            MAX_CONTEXT_LIMIT + 1,
            True,
            1.5,
            "3",
            None
        ):

            with self.subTest(limit=limit):

                with self.assertRaises(ValueError):

                    compile_context({
                        "task": "ghz",
                        "limit": limit
                    })

    def test_unknown_tasks(self):

        for task in (
            "",
            "../bell_state",
            "unknown_task",
            None
        ):

            with self.assertRaises(ValueError):

                compile_context({
                    "task": task
                })

    def test_unconfigured_tasks(self):

        for task in (
            "history",
            "resource_scan",
            "linear_solve",
            "rotation",
            "superposition"
        ):

            with self.assertRaisesRegex(
                ValueError,
                "no configured context"
            ):

                compile_context({
                    "task": task
                })

    def test_invalid_structure(self):

        for specification in (
            {},
            [],
            None,
            {
                "task": "bell_state",
                "instrument": "Unknown instrument"
            },
            {
                "task": "bell_state",
                "query": "Uncontrolled query"
            }
        ):

            with self.assertRaises(ValueError):

                compile_context(
                    specification
                )

    def test_immutable_request(self):

        context = compile_context({
            "task": "ghz"
        })

        with self.assertRaises(
            FrozenInstanceError
        ):

            context.task = "bell_state"

        with self.assertRaises(TypeError):

            TASK_CONTEXTS["ghz"] = None

    def test_snapshot_and_deterministic_plan(self):

        specification = {
            "task": "linear_regression",
            "limit": 2
        }

        context = compile_context(
            specification
        )

        first = context.plan()

        specification["task"] = "ghz"

        second = context.plan()

        self.assertEqual(first, second)

        self.assertEqual(
            compile_context(context.to_dict()),
            context
        )

        self.assertEqual(
            first["reference_role"],
            "background_only"
        )

        self.assertFalse(
            first["retrieval_executed"]
        )

        self.assertFalse(
            first["calculation_executed"]
        )

        first["query"]["text"] = "Changed"

        self.assertNotEqual(
            first,
            context.plan()
        )


if __name__ == "__main__":
    unittest.main()
