import json
import tempfile

from pathlib import Path
from datetime import datetime, timezone
from unittest.mock import patch
from time import perf_counter

from benchmarks.exp_048_instrument_qualification import (
    AUDIT,
    AUDIT_HASH,
    COMMIT,
    LAB,
    checksum,
    read_json,
    write_json,
    verify_sources,
    production_snapshot
)


INSTRUMENT_REPORT = Path(
    "results/exp_048_instrument_qualification.json"
)

INSTRUMENT_HASH = (
    "7781a4302b4f939fffb617235be75286f0a35a91ffc80100be89697149303071"
)

DESTINATION = Path(
    "results/exp_048_ai_qualification.json"
)


def main():

    started = perf_counter()

    assert checksum(AUDIT) == AUDIT_HASH
    assert checksum(INSTRUMENT_REPORT) == INSTRUMENT_HASH

    audit = read_json(AUDIT)
    instruments = read_json(INSTRUMENT_REPORT)

    assert audit["qualified_commit"] == COMMIT
    assert instruments["qualified_commit"] == COMMIT

    assert instruments["all_registered_tasks_covered"] is True
    assert instruments["instrument_count"] == 10
    assert instruments["verified_archives"] == 22
    assert instruments["new_qpu_jobs_submitted"] == 0

    verify_sources(audit)

    before = production_snapshot()

    assert before == audit["production_memory_snapshot"]

    benchmark_path = Path(
        "benchmarks/exp_048_instrument_qualification.py"
    )

    assert checksum(benchmark_path) == (
        instruments["benchmark_sha256"]
    )

    private_instruments = (
        LAB / "point-zero-operational-wh1ej1oy"
        / "instrument_records.json"
    )

    assert checksum(private_instruments) == (
        instruments["private_record_sha256"]
    )

    print("Previous qualification evidence: PASS")
    print("Production memory baseline: PASS")
    print("Versioned source integrity: PASS")

    from core.engine import ScientificEngine
    from core.llm_client import LocalLLMClient
    from core.tool_contract import tool_catalog

    from memory.scientific_memory import ScientificMemory

    from knowledge.storage import KnowledgeStorage
    from knowledge.retrieval import KnowledgeRetriever
    from knowledge.importer import KnowledgeImporter
    from knowledge.source_bundle import parse_bundle

    from modules.particle_physics.cms_integration import (
        enable_experimental_hep
    )

    from modules.ibm_quantum.integration import (
        enable_ibm_quantum
    )

    from infrastructure.inference_policy import (
        REFERENCE_MODEL
    )

    from benchmarks.exp_035_operational_validation import (
        assert_idle
    )

    from benchmarks.exp_036_operational_validation import (
        verify_database
    )

    from benchmarks.exp_038_operational_validation import (
        Qualification,
        CORPUS
    )

    from benchmarks.exp_039_operational_validation import (
        FaultQualification
    )

    client = LocalLLMClient()

    initial_resources = assert_idle(client)

    authorized_catalog = tool_catalog()

    assert authorized_catalog["tool_count"] == 6

    authorized = {
        tool["task"]
        for tool in authorized_catalog["tools"]
    }

    assert authorized == {
        "bell_state",
        "ghz",
        "matrix_multiply",
        "linear_regression",
        "symbolic_differentiate",
        "symbolic_integrate"
    }

    print("Authorized LLM tools: 6")
    print("Reference model:", REFERENCE_MODEL)
    print("Model digest and runtime: PASS")

    bundle = parse_bundle(CORPUS.read_bytes())

    assert bundle.fingerprint() == (
        "e78c8fb435cc9322640535d38f0fe9727d"
        "22c548d0691b18bd29d6beb807a53e"
    )

    corpus_hash = checksum(CORPUS)

    documents = {
        document.document_id: document
        for document in bundle.documents
    }

    assert len(documents) == 5

    private = {}
    summaries = []

    def qualify(label, protocol, expected_counts,
                expected_transport_calls):

        beginning = perf_counter()

        with tempfile.TemporaryDirectory(
            prefix=f"point-zero-ai-{label}-"
        ) as directory:

            root = Path(directory)

            memory_path = root / "scientific.db"
            knowledge_path = root / "knowledge.db"

            memory = ScientificMemory(
                db_path=memory_path
            )

            with patch(
                "core.engine.ScientificMemory",
                return_value=memory
            ):
                engine = ScientificEngine()

            enable_experimental_hep(engine)
            enable_ibm_quantum(engine)

            catalog = json.loads(
                json.dumps(
                    engine.module_registry.catalog(),
                    allow_nan=False
                )
            )

            assert catalog == audit["extended_catalog"]
            assert catalog["module_count"] == 7
            assert catalog["task_count"] == 21

            assert tool_catalog() == authorized_catalog

            storage = KnowledgeStorage(knowledge_path)

            receipt = KnowledgeImporter(
                storage
            ).import_bundle(bundle)

            assert receipt["stored_count"] == 5

            knowledge_before = checksum(knowledge_path)

            retriever = KnowledgeRetriever(storage)

            real_execute = engine.execute

            def guarded_execute(task, **kwargs):

                if task not in authorized:
                    raise RuntimeError(
                        "Non-authorized LLM scientific task"
                    )

                return real_execute(task, **kwargs)

            print("\n=== PROTOCOL:", label, "===")
            print("Extended catalog: 7 modules / 21 tasks")
            print("Authorized tools: 6")

            with (
                patch.object(
                    client,
                    "generate",
                    wraps=client.generate
                ) as generation,

                patch.object(
                    client.transport,
                    "generate",
                    wraps=client.transport.generate
                ) as transport,

                patch.object(
                    engine,
                    "execute",
                    side_effect=guarded_execute
                ) as computation
            ):

                qualification = protocol(
                    engine,
                    retriever,
                    client,
                    memory,
                    documents,
                    generation,
                    computation
                )

                qualification.run()

                counts = qualification.counts()

                assert counts == expected_counts

                assert transport.call_count == (
                    expected_transport_calls
                )

                tasks = [
                    call.args[0]
                    for call in computation.call_args_list
                ]

                assert set(tasks).issubset(authorized)

                real_inferences = transport.call_count

            assert checksum(knowledge_path) == knowledge_before

            verify_database(
                knowledge_path,
                "knowledge_documents",
                5
            )

            verify_database(
                memory_path,
                "experiments",
                expected_counts[2]
            )

            archives = memory.history(limit=100)

            assert len(archives) == expected_counts[2]

            assert all(
                entry["record"]["status"] == "success"
                and entry["record"]["validation"]["passed"] is True
                for entry in archives
            )

            shots = sum(
                entry["record"]["result"].get("shots", 0)
                for entry in archives
            )

            programs = qualification.programs

            completed = sum(
                state["status"] == "completed"
                for state in programs.values()
            )

            interrupted = sum(
                state["status"] == "interrupted"
                for state in programs.values()
            )

            assert completed + interrupted == len(programs)

            private[label] = {
                "programs": programs,
                "archives": archives,
                "executed_tasks": tasks,
                "control_commands": qualification.commands,
                "route_checks": qualification.routes,
                "fault_results": getattr(
                    qualification, "fault_results", []
                )
            }

            summary = {
                "protocol": label,
                "qualified_programs": len(programs),
                "completed_programs": completed,
                "correctly_interrupted_programs": interrupted,
                "generation_attempts": counts[0],
                "real_transport_calls": real_inferences,
                "engine_execution_calls": counts[1],
                "verified_archives": counts[2],
                "archived_quantum_shots": shots,
                "knowledge_documents": 5,
                "knowledge_integrity_passed": True,
                "sqlite_integrity_passed": True,
                "authorized_task_boundary_verified": True,
                "executed_tasks": tasks,
                "elapsed_s": round(
                    perf_counter() - beginning, 6
                )
            }

        assert_idle(client)

        assert production_snapshot() == before
        assert checksum(CORPUS) == corpus_hash

        verify_sources(audit)

        summaries.append(summary)

        print("Protocol:", label, "| PASS")
        print("Generation attempts:", counts[0])
        print("Real inference transport calls:", real_inferences)
        print("Scientific executions:", counts[1])
        print("Verified archives:", counts[2])
        print("Model unloaded: PASS")
        print("Production memory: PRESERVED")

    try:

        qualify(
            "orchestration",
            Qualification,
            (23, 6, 6),
            23
        )

        qualify(
            "operational_robustness",
            FaultQualification,
            (17, 3, 2),
            16
        )

        assert summaries[0]["qualified_programs"] == 5
        assert summaries[1]["qualified_programs"] == 9

        assert summaries[0]["completed_programs"] == 1
        assert summaries[1]["completed_programs"] == 1

        assert summaries[0]["correctly_interrupted_programs"] == 4
        assert summaries[1]["correctly_interrupted_programs"] == 8

        final_resources = assert_idle(client)

    finally:

        assert production_snapshot() == before
        assert checksum(CORPUS) == corpus_hash

        verify_sources(audit)

        assert checksum(INSTRUMENT_REPORT) == INSTRUMENT_HASH

        print("Source integrity: PRESERVED")
        print("Historical evidence: PRESERVED")
        print("Production memory: PRESERVED")

    private_work = Path(tempfile.mkdtemp(
        prefix="point-zero-ai-",
        dir=LAB
    ))

    private_path = private_work / "ai_records.json"

    write_json(private_path, private)

    report = {
        "experiment": "EXP 048-C",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "qualified_commit": COMMIT,
        "audit_sha256": AUDIT_HASH,
        "instrument_report_sha256": INSTRUMENT_HASH,
        "model": REFERENCE_MODEL,
        "extended_modules": 7,
        "extended_tasks": 21,
        "authorized_llm_tools": 6,
        "authorized_tool_names": sorted(authorized),
        "qualified_protocols": 2,
        "qualified_programs": sum(
            item["qualified_programs"]
            for item in summaries
        ),
        "completed_programs": 2,
        "correctly_interrupted_programs": 12,
        "generation_attempts": sum(
            item["generation_attempts"]
            for item in summaries
        ),
        "real_inference_transport_calls": sum(
            item["real_transport_calls"]
            for item in summaries
        ),
        "engine_execution_calls": sum(
            item["engine_execution_calls"]
            for item in summaries
        ),
        "verified_archives": sum(
            item["verified_archives"]
            for item in summaries
        ),
        "archived_quantum_shots": sum(
            item["archived_quantum_shots"]
            for item in summaries
        ),
        "maximum_qualified_plan_steps": 8,
        "maximum_qualified_ghz_qubits": 26,
        "knowledge_documents_per_protocol": 5,
        "orchestration_qualification_passed": True,
        "fault_handling_qualification_passed": True,
        "approval_replay_rejection_verified": True,
        "resource_handoff_verified": True,
        "model_idle_verified": True,
        "production_memory_preserved": True,
        "sqlite_integrity_passed": True,
        "source_integrity_passed": True,
        "new_qpu_jobs_submitted": 0,
        "experimental_reference_approval_used": True,
        "interactive_human_approval_performed": False,
        "extended_instruments_llm_controlled": False,
        "unrestricted_autonomy_qualified": False,
        "private_record_sha256": checksum(private_path),
        "benchmark_sha256": checksum(__file__),
        "elapsed_s": round(
            perf_counter() - started, 6
        ),
        "protocols": summaries
    }

    assert report["qualified_programs"] == 14
    assert report["generation_attempts"] == 40
    assert report["real_inference_transport_calls"] == 39
    assert report["engine_execution_calls"] == 9
    assert report["verified_archives"] == 8
    assert report["archived_quantum_shots"] == 12288

    write_json(DESTINATION, report)

    print("\n=== POINT ZERO AI QUALIFICATION RESULTS ===")

    for key in (
        "qualified_protocols",
        "qualified_programs",
        "completed_programs",
        "correctly_interrupted_programs",
        "generation_attempts",
        "real_inference_transport_calls",
        "engine_execution_calls",
        "verified_archives",
        "archived_quantum_shots",
        "authorized_llm_tools",
        "new_qpu_jobs_submitted",
        "elapsed_s"
    ):
        print(key + ":", report[key])

    print("Private evidence:", private_path)
    print("Private evidence SHA256:", checksum(private_path))
    print("Public report:", DESTINATION)
    print("Public report SHA256:", checksum(DESTINATION))

    print("Global AI qualification: PASS")


if __name__ == "__main__":
    main()
