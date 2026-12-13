from memory.knowledge_retriever import KnowledgeRetriever
from memory.admissibility_guard import AdmissibilityGuard
from validation.evidence_validator import EvidenceValidator


class MemoryAdvisor:

    def __init__(self, retriever=None, guard=None, evidence_validator=None):

        self.retriever = (
            retriever if retriever is not None
            else KnowledgeRetriever()
        )

        self.guard = (
            guard if guard is not None
            else AdmissibilityGuard()
        )

        self.evidence_validator = (
            evidence_validator
            if evidence_validator is not None
            else EvidenceValidator()
        )

    def advise(
        self,
        task,
        qubits,
        shots=4096,
        precision="double"
    ):

        report = {
            "task": task,
            "qubits": qubits,
            "shots": shots,
            "precision": precision,
            "source": "performance_memory",
            "status": "abstained",
            "recommended_device": None
        }

        entries = self.retriever.find(
            task,
            qubits,
            shots,
            precision,
            profile_type="device"
        )

        candidates = [
            entry for entry in entries
            if entry["profile_version"] == "0.2.0"
        ]

        report["knowledge_matches"] = len(entries)
        report["eligible_profiles"] = len(candidates)

        if not candidates:

            report["reason"] = (
                "No eligible experimental knowledge"
            )

            return report

        if len(candidates) != 1:

            report["reason"] = (
                "Ambiguous experimental knowledge"
            )

            return report

        knowledge = candidates[0]

        evaluation = self.guard.evaluate(
            knowledge
        )

        report["profile_id"] = knowledge["profile_id"]
        report["profile_sha256"] = knowledge["profile_sha256"]
        report["benchmark_sha256"] = knowledge["benchmark_sha256"]
        report["system_sha256"] = knowledge["system_sha256"]
        report["evaluation"] = evaluation
        report["reason"] = evaluation["reason"]

        if not evaluation["admissible"]:

            return report

        evidence = self.evidence_validator.validate(knowledge)

        report["evidence_validation"] = evidence

        if not evidence["passed"]:
            report["reason"] = "Source evidence validation failed"
            return report

        report.update({
            "status": "recommended",
            "recommended_device": evaluation[
                "recommended_device"
            ],
            "gpu_speedup": evaluation["gpu_speedup"],
            "reference_cpu_threads": knowledge[
                "entry"
            ].get("cpu_threads")
        })

        return report
