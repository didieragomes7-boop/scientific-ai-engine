import math
import json

from time import perf_counter
from functools import partial
from core.decision_engine import DecisionEngine
from core.workload_estimator import WorkloadEstimator
from core.scaling_policy import ScalingPolicy
from core.module_runtime import ModuleRuntime
from modules.service_executors import (
    prepare_resource_task,
    prepare_memory_task
)
from modules.quantum.task_executor import prepare_quantum_task
from modules.mathematics import prepare_mathematical_task
from modules.data_analysis import prepare_data_analysis_task
from modules.catalog import QUANTUM_MODULE, build_registry
from infrastructure.resource_manager import ResourceManager
from memory.scientific_memory import ScientificMemory
from memory.memory_advisor import MemoryAdvisor
from memory.knowledge_retriever import KnowledgeRetriever
from memory.compatibility_guard import CompatibilityGuard
from memory.admissibility_guard import AdmissibilityGuard
from infrastructure.system_fingerprint import SystemFingerprint
from modules.quantum.quantum_engine import QuantumEngine
from validation.scientific_validator import ScientificValidator


class ScientificEngine:

    QUANTUM_TASKS = frozenset(
        task.name for task in QUANTUM_MODULE.tasks
    )

    def __init__(self):

        self.module_registry = build_registry()

        self.module_runtime = ModuleRuntime(
            self.module_registry
        )

        self.module_runtime.register(
            "quantum",
            prepare_quantum_task
        )
        self.module_runtime.register(
            "mathematics",
            prepare_mathematical_task
        )

        self.module_runtime.register(
            "data_analysis",
            prepare_data_analysis_task
        )

        self.resource_manager = ResourceManager()
        self.decision_engine = DecisionEngine()
        self.memory = ScientificMemory()
        self.validator = ScientificValidator()
        self.quantum_engines = {}
        self.knowledge_retriever = None

        self.module_runtime.register(
            "infrastructure",
            partial(
                prepare_resource_task,
                resource_manager=self.resource_manager
            )
        )

        self.module_runtime.register(
            "memory",
            partial(
                prepare_memory_task,
                memory=self.memory
            )
        )

    def get_quantum_engine(
        self, device="CPU", precision="double", cpu_threads=None
    ):

        device = device.upper()
        options = {
            "device": device,
            "precision": precision
        }

        key = (device, precision)

        if cpu_threads is not None:

            QuantumEngine.validate_cpu_threads(
                device, cpu_threads
            )

            key = (device, precision, cpu_threads)
            options["cpu_threads"] = cpu_threads

        if key not in self.quantum_engines:

            self.quantum_engines[key] = QuantumEngine(
                **options
            )

        return self.quantum_engines[key]

    def execute(
        self,
        task,
        device="CPU",
        qubits=None,
        shots=1024,
        theta=90.0,
        precision="double",
        cpu_threads=None,
        plan_only=False,
        task_inputs=None
    ):

        if (
            task == "history"
            and cpu_threads is None
            and not plan_only
            and task_inputs is None
        ):
            return {
                "status": "success",
                "task": task,
                "result": self.module_runtime.prepare(
                    "history"
                ).run()
            }

        start = perf_counter()

        record = {
            "status": "success",
            "task": task
        }

        if plan_only:

            record["mode"] = "planning"
            record["simulation_executed"] = False

        try:

            resolved = self.module_registry.resolve(task)

            input_names = (
                resolved[1].input_names
                if resolved is not None else ()
            )

            context = {}

            if input_names:

                if type(task_inputs) is not dict:
                    raise ValueError("Scientific inputs required")

                if set(task_inputs) != set(input_names):
                    raise ValueError("Unexpected or missing scientific inputs")

                encoded = json.dumps(
                    task_inputs,
                    allow_nan=False
                )

                if len(encoded.encode("utf-8")) > 65536:
                    raise ValueError("Scientific inputs exceed 64 KiB")

                inputs = json.loads(encoded)

                record["parameters"] = {
                    "inputs": inputs
                }

                context["inputs"] = inputs

                if (
                    device.upper() != "CPU"
                    or qubits is not None
                    or shots != 1024
                    or theta != 90.0
                    or precision != "double"
                    or cpu_threads is not None
                ):
                    raise ValueError(
                        "Quantum options are unsupported "
                        "for this scientific task"
                    )

            elif task_inputs is not None:

                raise ValueError(
                    "Task does not accept generic scientific inputs"
                )

            if plan_only and task not in self.QUANTUM_TASKS:
                raise ValueError(
                    "Planning requires a quantum task"
                )

            if (
                cpu_threads is not None
                and task not in self.QUANTUM_TASKS
            ):
                raise ValueError(
                    "CPU threads require a quantum task"
                )

            if task in self.QUANTUM_TASKS:

                device = device.upper()

                module, capability = (
                    self.module_registry.resolve(task)
                )

                if qubits is None:

                    qubits = capability.default_qubits

                record["parameters"] = {
                    "device": device,
                    "qubits": qubits,
                    "shots": shots,
                    "precision": precision
                }

                if cpu_threads is not None:

                    record["parameters"]["cpu_threads"] = (
                        cpu_threads
                    )

                    QuantumEngine.validate_cpu_threads(
                        device, cpu_threads
                    )

                if task == "rotation":
                    record["parameters"]["theta_deg"] = theta

                extended = ScalingPolicy.validate(
                    task,
                    qubits,
                    shots,
                    precision,
                    cpu_threads
                )

                if type(shots) is not int or not 1 <= shots <= 1000000:
                    raise ValueError("Invalid shot count")

                if precision not in ("single", "double"):
                    raise ValueError("Invalid precision")

                if task == "bell_state" and qubits != 2:
                    raise ValueError("Bell requires 2 qubits")

                if task == "rotation" and qubits != 1:
                    raise ValueError("Rotation requires 1 qubit")

                if task == "ghz" and qubits < 2:
                    raise ValueError("GHZ requires at least 2 qubits")

                if task == "rotation" and not math.isfinite(theta):
                    raise ValueError("Invalid rotation angle")

                if plan_only:

                    record["workload"] = WorkloadEstimator.estimate(
                        task=task,
                        qubits=qubits,
                        shots=shots,
                        precision=precision
                    )

                available_devices = QuantumEngine.available_devices()

                if device != "AUTO" and device not in available_devices:
                    raise ValueError(
                        f"Device {device} unavailable"
                    )

                snapshot = None

                if device == "AUTO" or extended:

                    snapshot = (
                        self.resource_manager.capture_gpu_snapshot()
                    )

                    resources = self.resource_manager.assess_feasibility(
                        qubits=qubits,
                        precision=precision,
                        gpu_snapshot=snapshot["resource_gpu"]
                    )

                else:

                    resources = self.resource_manager.assess_feasibility(
                        qubits=qubits,
                        precision=precision
                    )

                if extended:

                    resources, assessment = ScalingPolicy.apply(
                        resources, qubits
                    )

                    record["scaling_policy"] = assessment

                record["resources"] = resources

                if plan_only:

                    record["resource_budget"] = (
                        WorkloadEstimator.assess_resources(
                            record["workload"],
                            resources,
                            available_devices
                        )
                    )

                if device == "AUTO":

                    try:

                        gpu_identity = snapshot[
                            "fingerprint_gpu"
                        ]

                        if gpu_identity is None:
                            raise ValueError(
                                "GPU identity unavailable"
                            )

                        fingerprint = SystemFingerprint().generate(
                            gpu_information=gpu_identity
                        )

                        compatibility = CompatibilityGuard(
                            fingerprint=fingerprint
                        )

                        guard = AdmissibilityGuard(
                            compatibility_guard=compatibility
                        )

                        if self.knowledge_retriever is None:

                            self.knowledge_retriever = (
                                KnowledgeRetriever()
                            )

                        advice = MemoryAdvisor(
                            retriever=self.knowledge_retriever,
                            guard=guard
                        ).advise(
                            task=task,
                            qubits=qubits,
                            shots=shots,
                            precision=precision
                        )

                        expected = {
                            "task": task,
                            "qubits": qubits,
                            "shots": shots,
                            "precision": precision
                        }

                        if any(
                            advice.get(key) != value
                            for key, value in expected.items()
                        ):
                            raise ValueError(
                                "Memory configuration mismatch"
                            )

                    except Exception as error:

                        advice = {
                            "source": "performance_memory",
                            "status": "abstained",
                            "recommended_device": None,
                            "reason": str(error)
                        }

                    decision = self.decision_engine.decide(
                        resources,
                        available_devices,
                        advice=advice
                    )

                    record["decision"] = decision

                    if decision["status"] == "rejected":
                        raise RuntimeError(decision["reason"])

                    device = decision["selected_device"]

                record["selected_device"] = device

                if device == "CPU":

                    feasible = (
                        resources["cpu"]["memory_feasible"] is True
                    )

                elif device == "GPU":

                    feasible = (
                        len(resources["gpu"]) == 1
                        and resources["gpu"][0]["memory_feasible"] is True
                    )

                else:
                    raise ValueError("Invalid device")

                if not feasible:
                    raise RuntimeError(
                        "Insufficient or unverified memory"
                    )

                if plan_only:

                    minimum_shots = (
                        self.validator.minimum_superposition_shots(
                            qubits
                        )
                        if task == "superposition"
                        else None
                    )

                    sampling_feasible = (
                        minimum_shots is None
                        or shots >= minimum_shots
                    )

                    record["validation_preflight"] = {
                        "minimum_shots_for_current_test":
                            minimum_shots,
                        "requested_shots": shots,
                        "sampling_feasible":
                            sampling_feasible,
                        "scientific_validation_performed":
                            False
                    }

                    record["plan"] = {
                        "selected_device": device,
                        "qubits": qubits,
                        "shots": shots,
                        "precision": precision,
                        "cpu_threads_limit": cpu_threads,
                        "requires_fresh_resource_check": True,
                        "memory_estimate_only": True
                    }

                    if not sampling_feasible:

                        raise ValueError(
                            f"Insufficient sampling: "
                            f"minimum {minimum_shots} shots "
                            f"for current validation method"
                        )

                    record["status"] = "planned"

                    record["execution_time_s"] = round(
                        perf_counter() - start, 6
                    )

                    return record

                execution_options = {
                    "device": device,
                    "precision": precision
                }

                if cpu_threads is not None:
                    execution_options["cpu_threads"] = (
                        cpu_threads
                    )

                quantum = self.get_quantum_engine(
                    **execution_options
                )

                prepared = self.module_runtime.prepare(
                    task,
                    quantum=quantum,
                    validator=self.validator,
                    qubits=qubits,
                    shots=shots,
                    theta=theta
                )

                if prepared.validate is None:

                    raise RuntimeError(
                        "Quantum validation callable required"
                    )

                result = prepared.run()

                record["result"] = result

                record["validation"] = (
                    prepared.validate(result)
                )

                if not record["validation"]["passed"]:
                    record["status"] = "validation_failed"

            elif self.module_registry.resolve(task) is not None:

                prepared = self.module_runtime.prepare(
                    task,
                    **context
                )

                result = prepared.run()

                record["result"] = result

                if prepared.validate is not None:

                    validation = prepared.validate(result)

                    record["validation"] = validation

                    if validation["passed"] is not True:

                        record["status"] = "validation_failed"

            else:

                raise ValueError("Unknown task")

        except Exception as error:

            record["status"] = "error"
            record["message"] = str(error)

            if task in self.QUANTUM_TASKS:
                record["requested_device"] = record.get(
                    "parameters", {}
                ).get("device", device)

        record["execution_time_s"] = round(
            perf_counter() - start, 6
        )

        if plan_only:
            return record

        try:

            record["memory_id"] = self.memory.save(record)

        except Exception as error:

            record["memory_error"] = str(error)

        return record
