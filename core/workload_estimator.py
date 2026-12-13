from infrastructure.resource_manager import ResourceManager
from core.scaling_policy import ScalingPolicy
from validation.scientific_validator import ScientificValidator


class WorkloadEstimator:

    MAX_QUBITS = 20
    MAX_SHOTS = 1_000_000

    @classmethod
    def estimate(
        cls,
        task,
        qubits,
        shots,
        precision="double"
    ):

        if task not in (
            "ghz",
            "bell_state",
            "rotation",
            "superposition"
        ):
            raise ValueError("Unsupported workload")

        extended = ScalingPolicy.validate(
            task,
            qubits,
            shots,
            precision
        )

        if (
            type(shots) is not int
            or not 1 <= shots <= cls.MAX_SHOTS
        ):
            raise ValueError("Invalid shot count")

        if task == "ghz" and qubits < 2:
            raise ValueError("GHZ requires at least 2 qubits")

        if task == "bell_state" and qubits != 2:
            raise ValueError("Bell requires 2 qubits")

        if task == "rotation" and qubits != 1:
            raise ValueError("Rotation requires 1 qubit")

        memory = ResourceManager.estimate_statevector_memory(
            qubits,
            precision
        )

        dimension = memory["amplitudes"]

        ideal_support = (
            dimension if task == "superposition"
            else 2
        )

        minimum_shots = None
        expected_count = None
        suggested_shots = None
        max_qubits_at_current_shots = None

        if task == "superposition":

            minimum_shots = (
                ScientificValidator
                .minimum_superposition_shots(qubits)
            )

            expected_count = shots / dimension

            max_qubits_at_current_shots = min(
                cls.MAX_QUBITS,
                max(0, (shots // 5).bit_length() - 1)
            )

            if minimum_shots <= cls.MAX_SHOTS:

                suggested_shots = max(
                    shots, minimum_shots
                )

        return {
            "task": task,
            "qubits": qubits,
            "shots": shots,
            "precision": precision,
            "state_space": {
                "dimension": dimension,
                "possible_bitstrings": dimension,
                "ideal_support_upper_bound": ideal_support
            },
            "memory": {
                "statevector_bytes": memory["required_bytes"],
                "statevector_mib": memory["required_mib"],
                "bytes_per_amplitude": (
                    memory["required_bytes"] // dimension
                ),
                "includes_simulator_overhead": False,
                "conservative_requirement_bytes": (
                    ScalingPolicy.required_bytes(qubits)
                    if extended else None
                )
            },
            "measurement": {
                "logical_measured_bits": shots * qubits,
                "maximum_distinct_observed_bitstrings": min(
                    shots, dimension
                ),
                "ideal_distinct_bitstrings_upper_bound": min(
                    shots, ideal_support
                )
            },
            "sampling": {
                "minimum_shots": minimum_shots,
                "expected_count_per_outcome": expected_count,
                "current_sampling_feasible": (
                    minimum_shots is None
                    or shots >= minimum_shots
                ),
                "possible_within_shot_limit": (
                    minimum_shots is None
                    or minimum_shots <= cls.MAX_SHOTS
                ),
                "suggested_shots": suggested_shots,
                "maximum_qubits_at_current_shots":
                    max_qubits_at_current_shots
            },
            "limits": {
                "maximum_qubits": (
                    ScalingPolicy.MAX_QUBITS
                    if extended else cls.MAX_QUBITS
                ),
                "extended_configuration": extended,
                "supported_extended_qubits": (
                    list(ScalingPolicy.EXTENDED_QUBITS)
                    if extended else []
                ),
                "maximum_shots": cls.MAX_SHOTS
            },
            "runtime_prediction_available": False
        }

    @classmethod
    def assess_budget(cls, workload, resource):

        budget = resource.get("budget_bytes")

        if type(budget) is not int or budget < 0:

            return {
                "status": "unknown",
                "memory_feasible": None
            }

        statevector = workload["memory"]["statevector_bytes"]

        conservative = workload["memory"].get(
            "conservative_requirement_bytes"
        )

        required = (
            conservative
            if conservative is not None
            else statevector
        )

        bytes_per_amplitude = workload[
            "memory"
        ]["bytes_per_amplitude"]

        maximum_qubits = max(
            0,
            (budget // bytes_per_amplitude).bit_length() - 1
        )

        return {
            "status": "estimated",
            "budget_bytes": budget,
            "required_statevector_bytes": statevector,
            "required_budget_bytes": required,
            "remaining_budget_bytes": budget - required,
            "memory_feasible": (
                required <= budget
                and (
                    conservative is None
                    or resource.get("memory_feasible") is True
                )
            ),
            "budget_usage_percent": (
                100 * required / budget
                if budget > 0 else None
            ),
            "maximum_qubits_by_statevector_budget":
                maximum_qubits,
            "maximum_qubits_within_engine_limit": min(
                maximum_qubits,
                workload["limits"]["maximum_qubits"]
            ),
            "memory_estimate_only": True
        }

    @classmethod
    def assess_resources(
        cls,
        workload,
        resources,
        available_devices
    ):

        cpu = (
            cls.assess_budget(
                workload,
                resources.get("cpu", {})
            )
            if "CPU" in available_devices
            else {"status": "unavailable"}
        )

        gpu_resources = resources.get("gpu", [])

        if "GPU" not in available_devices:

            gpu = {"status": "unavailable"}

        elif len(gpu_resources) != 1:

            gpu = {
                "status": "unknown",
                "reason": "Single GPU budget required"
            }

        else:

            gpu = cls.assess_budget(
                workload,
                gpu_resources[0]
            )

        return {
            "CPU": cpu,
            "GPU": gpu
        }
