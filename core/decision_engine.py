class DecisionEngine:

    def __init__(self, gpu_threshold=15):

        if type(gpu_threshold) is not int or gpu_threshold < 1:
            raise ValueError("Invalid GPU threshold")

        self.gpu_threshold = gpu_threshold

    def decide(self, resources, available_devices):

        qubits = resources["estimate"]["qubits"]

        cpu_feasible = (
            "CPU" in available_devices
            and resources["cpu"]["memory_feasible"] is True
        )

        gpu_feasible = (
            "GPU" in available_devices
            and len(resources["gpu"]) == 1
            and resources["gpu"][0]["memory_feasible"] is True
        )

        preferred = (
            "GPU" if qubits >= self.gpu_threshold
            else "CPU"
        )

        candidates = {
            "CPU": cpu_feasible,
            "GPU": gpu_feasible
        }

        if candidates[preferred]:

            selected = preferred
            reason = "Preferred device is feasible"

        elif any(candidates.values()):

            selected = (
                "CPU" if cpu_feasible else "GPU"
            )

            reason = "Fallback to feasible device"

        else:

            selected = None
            reason = "No feasible execution device"

        return {
            "status": (
                "accepted" if selected else "rejected"
            ),
            "policy": "qubit_threshold_v1",
            "qubits": qubits,
            "gpu_threshold": self.gpu_threshold,
            "preferred_device": preferred,
            "selected_device": selected,
            "candidates": candidates,
            "reason": reason
        }
