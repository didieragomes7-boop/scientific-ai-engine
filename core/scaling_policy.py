class ScalingPolicy:

    BASE_MAX_QUBITS = 20
    EXTENDED_QUBITS = (22, 24, 26)
    MAX_QUBITS = 26

    EXTENDED_SHOTS = 4096
    MEMORY_FACTOR = 3
    EXTRA_HEADROOM_BYTES = 512 * 1024**2

    POLICY = "controlled_scaling_v1"

    @classmethod
    def validate(
        cls,
        task,
        qubits,
        shots,
        precision,
        cpu_threads=None
    ):

        if type(qubits) is not int or qubits < 1:
            raise ValueError("Invalid qubit count")

        if qubits <= cls.BASE_MAX_QUBITS:
            return False

        if (
            qubits not in cls.EXTENDED_QUBITS
            or task != "ghz"
            or precision != "double"
            or type(shots) is not int
            or shots != cls.EXTENDED_SHOTS
            or cpu_threads is not None
        ):

            raise ValueError(
                "Base execution limit: 20 qubits. "
                "Extended execution requires GHZ, "
                "22, 24 or 26 qubits, double precision, "
                "4096 shots and native CPU configuration"
            )

        return True

    @classmethod
    def required_bytes(cls, qubits):

        if (
            type(qubits) is not int
            or qubits not in cls.EXTENDED_QUBITS
        ):
            raise ValueError("Unsupported extended qubit count")

        return (
            cls.MEMORY_FACTOR * 16 * 2**qubits
            + cls.EXTRA_HEADROOM_BYTES
        )

    @staticmethod
    def budget_sufficient(resource, required):

        budget = resource.get("budget_bytes")

        return (
            resource.get("memory_feasible") is True
            and type(budget) is int
            and budget >= required
        )

    @classmethod
    def apply(cls, resources, qubits):

        required = cls.required_bytes(qubits)

        cpu = dict(resources.get("cpu", {}))

        gpus = [
            dict(device)
            for device in resources.get("gpu", [])
        ]

        host_feasible = cls.budget_sufficient(
            cpu, required
        )

        gpu_budget_feasible = (
            len(gpus) == 1
            and cls.budget_sufficient(
                gpus[0], required
            )
        )

        gpu_feasible = (
            host_feasible and gpu_budget_feasible
        )

        cpu["memory_feasible"] = host_feasible

        for gpu in gpus:
            gpu["memory_feasible"] = gpu_feasible

        adjusted = {
            **resources,
            "cpu": cpu,
            "gpu": gpus
        }

        assessment = {
            "policy": cls.POLICY,
            "qubits": qubits,
            "required_budget_bytes": required,
            "memory_factor": cls.MEMORY_FACTOR,
            "extra_headroom_bytes":
                cls.EXTRA_HEADROOM_BYTES,
            "host_budget_feasible": host_feasible,
            "gpu_budget_feasible": gpu_budget_feasible,
            "CPU": host_feasible,
            "GPU": gpu_feasible,
            "memory_estimate_only": True
        }

        return adjusted, assessment
