from infrastructure.resource_manager import ResourceManager
from memory.scientific_memory import ScientificMemory
from modules.quantum.quantum_engine import QuantumEngine
from validation.scientific_validator import ScientificValidator
from time import perf_counter


class ScientificEngine:

    def __init__(self):
        self.resource_manager = ResourceManager()
        self.memory = ScientificMemory()
        self.validator = ScientificValidator()
        self.quantum_engines = {}

        self.tasks = {
            "resource_scan": self.resource_manager.scan
        }

    def get_quantum_engine(self, device="CPU"):
        device = device.upper()

        if device not in self.quantum_engines:
            self.quantum_engines[device] = QuantumEngine(
                device=device
            )

        return self.quantum_engines[device]

    def execute(self, task, device="CPU"):

        if task == "history":
            return {
                "status": "success",
                "task": task,
                "result": self.memory.history()
            }

        start = perf_counter()

        try:
            if task == "bell_state":
                quantum = self.get_quantum_engine(device)
                result = quantum.bell_state()

            elif task in self.tasks:
                result = self.tasks[task]()

            else:
                raise ValueError("Unknown task")

            record = {
                "status": "success",
                "task": task,
                "result": result
            }

            if task == "bell_state":
                record["validation"] = (
                    self.validator.validate_bell(result)
                )

                if not record["validation"]["passed"]:
                    record["status"] = "validation_failed"

        except Exception as error:
            record = {
                "status": "error",
                "task": task,
                "message": str(error)
            }

            if task == "bell_state":
                record["requested_device"] = device

        record["execution_time_s"] = round(
            perf_counter() - start, 6
        )

        try:
            record["memory_id"] = self.memory.save(record)
        except Exception as error:
            record["memory_error"] = str(error)

        return record
