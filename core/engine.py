from infrastructure.resource_manager import ResourceManager
from memory.scientific_memory import ScientificMemory
from modules.quantum.quantum_engine import QuantumEngine
from validation.scientific_validator import ScientificValidator
from time import perf_counter


class ScientificEngine:

    def __init__(self):
        self.resource_manager = ResourceManager()
        self.memory = ScientificMemory()
        self.quantum = QuantumEngine()
        self.validator = ScientificValidator()

        self.tasks = {
            "resource_scan": self.resource_manager.scan,
            "bell_state": self.quantum.bell_state
        }

    def execute(self, task):
        if task == "history":
            return {
                "status": "success",
                "task": task,
                "result": self.memory.history()
            }

        start = perf_counter()

        try:
            if task not in self.tasks:
                raise ValueError("Unknown task")

            result = self.tasks[task]()

            record = {
                "status": "success",
                "task": task,
                "result": result
            }

            if task == "bell_state":
                record["validation"] = self.validator.validate_bell(result)
                if not record["validation"]["passed"]:
                    record["status"] = "validation_failed"

        except Exception as error:
            record = {
                "status": "error",
                "task": task,
                "message": str(error)
            }

        record["execution_time_s"] = round(
            perf_counter() - start, 6
        )

        try:
            record["memory_id"] = self.memory.save(record)
        except Exception as error:
            record["memory_error"] = str(error)

        return record
