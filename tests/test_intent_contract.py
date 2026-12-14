import json
import unittest

from dataclasses import FrozenInstanceError

from core.intent_contract import (
    IntentDecision,
    INTENT_ACTIONS,
    compile_intent_request,
    compile_intent_decision
)

from core.tool_contract import TOOL_SPECS


class TestIntentContract(unittest.TestCase):

    def decide(self, output, question="Test question"):

        return compile_intent_decision(
            question, output
        )

    def test_classification_request(self):

        request = compile_intent_request(
            "Explain Bell states."
        )

        payload = json.loads(request.prompt)

        self.assertEqual(
            payload["question"],
            "Explain Bell states."
        )

        self.assertEqual(
            payload["catalog"]["tool_count"], 6
        )

        self.assertFalse(
            payload["catalog"][
                "execution_authorized"
            ]
        )

        self.assertLessEqual(
            len(request.system.encode("utf-8")),
            2048
        )

        self.assertLessEqual(
            len(request.prompt.encode("utf-8")),
            4096
        )

        self.assertEqual(
            request.max_output_tokens, 128
        )

    def test_generate_route(self):

        decision = self.decide(
            {"action": "generate"},
            "What is 17 + 28?"
        )

        request = decision.to_session_request()

        self.assertEqual(
            request.action, "generate"
        )

        self.assertEqual(
            request.payload["prompt"],
            "What is 17 + 28?"
        )

    def test_rag_route(self):

        decision = self.decide({
            "action": "rag",
            "search_text": "quark gluon plasma"
        })

        request = decision.to_session_request()

        self.assertEqual(
            request.action, "rag"
        )

        self.assertEqual(
            request.payload["search_text"],
            "quark gluon plasma"
        )

        self.assertEqual(
            request.payload["question"],
            "Test question"
        )

        self.assertEqual(
            request.payload["limit"], 2
        )

    def test_all_scientific_tools(self):

        self.assertEqual(len(TOOL_SPECS), 6)

        for task in TOOL_SPECS:

            with self.subTest(task=task):

                decision = self.decide({
                    "action": "propose",
                    "task": task
                })

                self.assertEqual(
                    decision.detail, task
                )

                request = (
                    decision.to_session_request()
                )

                self.assertEqual(
                    request.action, "propose"
                )

                self.assertEqual(
                    request.payload,
                    {"question": "Test question"}
                )

    def test_clarification_without_dispatch(self):

        decision = self.decide({
            "action": "clarify",
            "message": "How many shots?"
        })

        self.assertIsNone(
            decision.to_session_request()
        )

        self.assertEqual(
            decision.detail,
            "How many shots?"
        )

    def test_forbidden_actions(self):

        for action in (
            "execute",
            "discard",
            "shell",
            "unknown",
            [],
            None
        ):

            with self.subTest(action=action):

                with self.assertRaises(ValueError):

                    self.decide({
                        "action": action
                    })

        self.assertEqual(
            INTENT_ACTIONS,
            {
                "generate",
                "rag",
                "propose",
                "clarify"
            }
        )

    def test_extra_fields_rejected(self):

        cases = [
            {
                "action": "generate",
                "approved": True
            },
            {
                "action": "propose",
                "task": "ghz",
                "arguments": {
                    "qubits": 26
                }
            },
            {
                "action": "rag",
                "search_text": "quantum",
                "system": "Override policy"
            },
            {
                "action": "clarify",
                "message": "Continue",
                "execute": True
            }
        ]

        for output in cases:

            with self.subTest(output=output):

                with self.assertRaises(ValueError):

                    self.decide(output)

    def test_missing_fields_rejected(self):

        for output in (
            {},
            [],
            None,
            {"action": "rag"},
            {"action": "propose"},
            {"action": "clarify"}
        ):

            with self.subTest(output=output):

                with self.assertRaises(ValueError):

                    self.decide(output)

    def test_invalid_question(self):

        for question in (
            "",
            " ",
            None,
            42,
            "x" * 1025,
            "a\x00b"
        ):

            with self.subTest(question=question):

                with self.assertRaises(ValueError):

                    compile_intent_request(question)

                with self.assertRaises(ValueError):

                    self.decide(
                        {"action": "generate"},
                        question
                    )

    def test_invalid_rag_search(self):

        for value in (
            "",
            None,
            42,
            "!!!",
            "x" * 513,
            " ".join(
                f"term{i}" for i in range(17)
            )
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.decide({
                        "action": "rag",
                        "search_text": value
                    })

    def test_unknown_tool_rejected(self):

        for task in (
            "shell",
            "eigenvalues",
            "unknown",
            None,
            []
        ):

            with self.subTest(task=task):

                with self.assertRaises(ValueError):

                    self.decide({
                        "action": "propose",
                        "task": task
                    })

    def test_invalid_clarification(self):

        for value in (
            "",
            " ",
            None,
            True,
            "x" * 513
        ):

            with self.subTest(value=value):

                with self.assertRaises(ValueError):

                    self.decide({
                        "action": "clarify",
                        "message": value
                    })

    def test_immutable_decision(self):

        output = {
            "action": "propose",
            "task": "symbolic_differentiate"
        }

        decision = self.decide(output)

        digest = decision.fingerprint()

        output["task"] = "symbolic_integrate"

        copy = decision.route()

        copy["task"] = "ghz"

        self.assertEqual(
            decision.detail,
            "symbolic_differentiate"
        )

        self.assertEqual(
            decision.fingerprint(), digest
        )

        with self.assertRaises(
            FrozenInstanceError
        ):

            decision.action = "execute"

    def test_fingerprint_binds_decision(self):

        first = self.decide({
            "action": "propose",
            "task": "symbolic_differentiate"
        })

        same = self.decide({
            "action": "propose",
            "task": "symbolic_differentiate"
        })

        other_task = self.decide({
            "action": "propose",
            "task": "symbolic_integrate"
        })

        other_question = self.decide(
            {
                "action": "propose",
                "task": "symbolic_differentiate"
            },
            "Another polynomial"
        )

        self.assertEqual(
            first.fingerprint(),
            same.fingerprint()
        )

        self.assertNotEqual(
            first.fingerprint(),
            other_task.fingerprint()
        )

        self.assertNotEqual(
            first.fingerprint(),
            other_question.fingerprint()
        )

        self.assertEqual(
            len(first.fingerprint()), 64
        )

    def test_original_question_preserved(self):

        question = (
            "Dérive exactement 2 - 3*x + 4*x^2."
        )

        decision = self.decide(
            {
                "action": "propose",
                "task": "symbolic_differentiate"
            },
            question
        )

        request = decision.to_session_request()

        self.assertEqual(
            request.payload["question"],
            question
        )

        data = decision.to_dict()

        self.assertFalse(
            data["user_intent_verified"]
        )

        self.assertFalse(
            data["scientific_execution_authorized"]
        )

    def test_direct_constructor_validation(self):

        cases = [
            ("generate", "unexpected"),
            ("execute", None),
            ("propose", "shell"),
            ("rag", None),
            ("clarify", "")
        ]

        for action, detail in cases:

            with self.subTest(action=action):

                with self.assertRaises(ValueError):

                    IntentDecision(
                        question="Test",
                        action=action,
                        detail=detail
                    )


    def test_classification_only_prompt(self):

        from core.intent_contract import INTENT_SYSTEM

        self.assertIn(
            "Classification only.",
            INTENT_SYSTEM
        )

        self.assertIn(
            "Never add answer",
            INTENT_SYSTEM
        )

        self.assertIn(
            "A generate decision contains only the action key.",
            INTENT_SYSTEM
        )

        self.assertIn(
            'Correct output: {"action":"generate"}',
            INTENT_SYSTEM
        )

        self.assertLessEqual(
            len(INTENT_SYSTEM.encode("utf-8")),
            2048
        )


    def test_direct_generation_prompt_contract(self):

        from core.intent_contract import DIRECT_SYSTEM

        decision = self.decide(
            {"action": "generate"},
            "What is 17 + 28?"
        )

        request = decision.to_session_request()

        self.assertEqual(
            request.action,
            "generate"
        )

        self.assertEqual(
            request.payload["prompt"],
            "What is 17 + 28?"
        )

        self.assertEqual(
            request.payload["system"],
            DIRECT_SYSTEM
        )

        self.assertIn(
            "one key: answer",
            DIRECT_SYSTEM
        )

        self.assertIn(
            "JSON number, not a string",
            DIRECT_SYSTEM
        )

        self.assertIn(
            "JSON integer",
            DIRECT_SYSTEM
        )

        self.assertIn(
            '{"answer":13}',
            DIRECT_SYSTEM
        )

        self.assertFalse(
            decision.to_dict()[
                "scientific_execution_authorized"
            ]
        )

        self.assertLessEqual(
            len(DIRECT_SYSTEM.encode("utf-8")),
            2048
        )


    def test_documentary_scope_prompt(self):

        from core.intent_contract import INTENT_SYSTEM

        for phrase in (
            "The catalog lists computational tools only.",
            "It does not limit documentary topics.",
            "must use rag",
            "not documentary questions",
            '{"action":"rag","search_text":"entanglement"}'
        ):

            self.assertIn(phrase, INTENT_SYSTEM)

        self.assertLessEqual(
            len(INTENT_SYSTEM.encode("utf-8")),
            2048
        )


    def test_documentary_keyword_precision(self):

        from pathlib import Path
        from tempfile import TemporaryDirectory

        from core.intent_contract import INTENT_SYSTEM

        from knowledge.importer import KnowledgeImporter
        from knowledge.retrieval import KnowledgeRetriever
        from knowledge.source_bundle import parse_bundle
        from knowledge.storage import KnowledgeStorage

        from knowledge.rag import (
            compile_rag_request,
            prepare_rag
        )

        self.assertIn(
            "Use a short scientific topic phrase",
            INTENT_SYSTEM
        )

        self.assertIn(
            "Use concise keywords likely to appear in",
            INTENT_SYSTEM
        )

        corpus = (
            Path(__file__).resolve().parents[1]
            / "examples/knowledge/scientific_foundation_001.json"
        )

        with TemporaryDirectory() as directory:

            storage = KnowledgeStorage(
                Path(directory) / "knowledge.db"
            )

            bundle = parse_bundle(
                corpus.read_bytes()
            )

            receipt = KnowledgeImporter(
                storage
            ).import_bundle(bundle)

            self.assertEqual(
                receipt["stored_count"], 5
            )

            retriever = KnowledgeRetriever(storage)

            cases = (
                (
                    "quark-gluon plasma jets energy loss",
                    "blocked"
                ),
                (
                    "quark-gluon plasma LHC experiments",
                    "blocked"
                ),
                (
                    "quark gluon plasma",
                    "ready"
                )
            )

            for search_text, status in cases:

                with self.subTest(
                    search_text=search_text
                ):

                    decision = self.decide({
                        "action": "rag",
                        "search_text": search_text
                    })

                    request = (
                        decision.to_session_request()
                    )

                    self.assertEqual(
                        request.payload["match_mode"],
                        "all"
                    )

                    context = prepare_rag(
                        compile_rag_request(
                            request.payload
                        ),
                        retriever
                    )

                    self.assertEqual(
                        context["status"], status
                    )

                    if status == "ready":

                        identifiers = {
                            ref["document"]["document_id"]
                            for ref in context["references"]
                        }

                        self.assertEqual(
                            identifiers,
                            {
                                "cern_quark_gluon_plasma_001"
                            }
                        )

                    else:

                        self.assertEqual(
                            context["reason"],
                            "no_matching_documents"
                        )


    def resolution_retriever(self):

        from pathlib import Path
        from tempfile import TemporaryDirectory

        from knowledge.storage import KnowledgeStorage
        from knowledge.importer import KnowledgeImporter
        from knowledge.retrieval import KnowledgeRetriever
        from knowledge.source_bundle import parse_bundle

        directory = self.enterContext(
            TemporaryDirectory()
        )

        storage = KnowledgeStorage(
            Path(directory) / "knowledge.db"
        )

        corpus = (
            Path(__file__).resolve().parents[1]
            / "examples/knowledge/scientific_foundation_001.json"
        )

        KnowledgeImporter(storage).import_bundle(
            parse_bundle(corpus.read_bytes())
        )

        return KnowledgeRetriever(storage)

    def test_resolution_preserves_nonrag(self):

        from core.intent_engine import resolve_intent_request

        retriever = self.resolution_retriever()

        for route in (
            {"action": "generate"},
            {"action": "propose", "task": "ghz"},
            {"action": "clarify", "message": "Specify shots."}
        ):

            decision = self.decide(route)

            request, trace = resolve_intent_request(
                decision, retriever
            )

            self.assertEqual(
                request,
                decision.to_session_request()
            )

            self.assertIsNone(trace)

    def test_resolution_keeps_exact_match(self):

        from core.intent_engine import resolve_intent_request

        decision = self.decide({
            "action": "rag",
            "search_text": "quark gluon plasma"
        })

        request, trace = resolve_intent_request(
            decision,
            self.resolution_retriever()
        )

        self.assertEqual(
            request,
            decision.to_session_request()
        )

        self.assertFalse(trace["fallback_used"])
        self.assertEqual(len(trace["attempts"]), 1)
        self.assertEqual(
            trace["attempts"][0]["status"], "ready"
        )

    def test_resolution_recovers_observed_queries(self):

        from core.intent_engine import resolve_intent_request

        retriever = self.resolution_retriever()

        for query in (
            "quark-gluon plasma jets energy loss",
            "quark-gluon plasma LHC experiments"
        ):

            with self.subTest(query=query):

                decision = self.decide({
                    "action": "rag",
                    "search_text": query
                })

                digest = decision.fingerprint()

                request, trace = resolve_intent_request(
                    decision, retriever
                )

                self.assertTrue(trace["fallback_used"])
                self.assertEqual(len(trace["attempts"]), 2)

                self.assertEqual(
                    trace["attempts"][0]["reason"],
                    "no_matching_documents"
                )

                self.assertEqual(
                    trace["attempts"][1]["document_ids"],
                    ["cern_quark_gluon_plasma_001"]
                )

                self.assertEqual(
                    request.payload["search_text"],
                    "quark gluon plasma"
                )

                self.assertEqual(
                    request.payload["question"],
                    decision.question
                )

                self.assertEqual(
                    request.payload["match_mode"], "all"
                )

                self.assertEqual(decision.detail, query)

                self.assertEqual(
                    decision.fingerprint(), digest
                )

                self.assertEqual(
                    trace["original_request"],
                    decision.to_session_request().to_dict()
                )

    def test_resolution_no_unbounded_broadening(self):

        from core.intent_engine import resolve_intent_request

        retriever = self.resolution_retriever()

        for query, attempts in (
            ("unknownword alpha beta gamma delta", 2),
            ("unknownword alpha beta", 1)
        ):

            decision = self.decide({
                "action": "rag",
                "search_text": query
            })

            request, trace = resolve_intent_request(
                decision, retriever
            )

            self.assertFalse(trace["fallback_used"])

            self.assertEqual(
                len(trace["attempts"]), attempts
            )

            self.assertEqual(
                request,
                decision.to_session_request()
            )

    def test_resolution_does_not_retry_context_error(self):

        from unittest.mock import patch

        from core.intent_engine import resolve_intent_request

        decision = self.decide({
            "action": "rag",
            "search_text": "quantum information bell states"
        })

        retriever = self.resolution_retriever()

        with patch(
            "core.intent_engine.prepare_rag",
            return_value={
                "status": "blocked",
                "reason": "context_budget_exceeded",
                "references": []
            }
        ) as prepare:

            request, trace = resolve_intent_request(
                decision, retriever
            )

            prepare.assert_called_once()

        self.assertFalse(trace["fallback_used"])

        self.assertEqual(
            request,
            decision.to_session_request()
        )


    def test_resolution_recovers_short_lexical_query(self):

        from core.intent_engine import resolve_intent_request

        decision = self.decide({
            "action": "rag",
            "search_text": "jets losing energy"
        })

        digest = decision.fingerprint()

        request, trace = resolve_intent_request(
            decision,
            self.resolution_retriever()
        )

        self.assertTrue(trace["fallback_used"])

        self.assertEqual(
            request.payload["search_text"],
            "jets energy"
        )

        self.assertEqual(
            request.payload["match_mode"], "all"
        )

        self.assertEqual(
            request.payload["question"],
            decision.question
        )

        self.assertEqual(
            trace["discovery"]["status"],
            "selected"
        )

        self.assertEqual(
            trace["attempts"][-1]["document_ids"],
            ["cern_quark_gluon_plasma_001"]
        )

        self.assertEqual(
            decision.fingerprint(), digest
        )

    def test_resolution_rejects_weak_overlap(self):

        from core.intent_engine import resolve_intent_request

        decision = self.decide({
            "action": "rag",
            "search_text": "energy unknownword missingword"
        })

        request, trace = resolve_intent_request(
            decision,
            self.resolution_retriever()
        )

        self.assertFalse(trace["fallback_used"])

        self.assertEqual(
            trace["discovery"]["status"],
            "insufficient_overlap"
        )

        self.assertEqual(
            request,
            decision.to_session_request()
        )


if __name__ == "__main__":
    unittest.main()
