from dataclasses import dataclass


SCHEMA_VERSION = 1

POLICY_METHOD = "sequential_local_inference_v1"

REFERENCE_MODEL = (
    "qwen3:4b-instruct-2507-q4_K_M"
)

REFERENCE_DIGEST = (
    "0edcdef34593eac1aa2be9c7d06c432dcf81945adca5eca2f27662c18f168ba0"
)

REFERENCE_RUNTIME = "0.17.7"

REFERENCE_GPU = "NVIDIA GeForce RTX 3060 Ti"

REFERENCE_GPU_TOTAL_MIB = 8192

REFERENCE_CONTEXT = 4096

OBSERVED_MODEL_VRAM_BYTES = 3571659904

MIB = 1024**2

MODEL_VRAM_MIB = (
    OBSERVED_MODEL_VRAM_BYTES + MIB - 1
) // MIB

EXTRA_MARGIN_MIB = 512

MIN_HOST_AVAILABLE_MIB = 3072


@dataclass(frozen=True, slots=True)
class InferenceResources:

    gpu_name: str
    gpu_total_mib: int
    gpu_free_mib: int
    host_available_mib: int
    runtime_version: str
    loaded_models: tuple[str, ...]

    def __post_init__(self):

        for name in (
            "gpu_name",
            "runtime_version"
        ):

            value = getattr(self, name)

            if type(value) is not str or not value.strip():

                raise ValueError(
                    f"Invalid resource field: {name}"
                )

        for name in (
            "gpu_total_mib",
            "gpu_free_mib",
            "host_available_mib"
        ):

            value = getattr(self, name)

            if type(value) is not int or value < 0:

                raise ValueError(
                    f"Invalid memory field: {name}"
                )

        if (
            self.gpu_total_mib == 0
            or self.gpu_free_mib > self.gpu_total_mib
        ):

            raise ValueError(
                "Inconsistent GPU memory"
            )

        if (
            type(self.loaded_models) is not tuple
            or any(
                type(name) is not str
                or not name.strip()
                for name in self.loaded_models
            )
        ):

            raise ValueError(
                "Invalid loaded model inventory"
            )


def require_resources(resources):

    if type(resources) is not InferenceResources:

        raise TypeError(
            "InferenceResources required"
        )


def qualified_gpu(resources):

    return (
        resources.gpu_name == REFERENCE_GPU
        and resources.gpu_total_mib
        == REFERENCE_GPU_TOTAL_MIB
    )


def plan_inference(
    resources,
    *,
    model_digest,
    num_ctx=REFERENCE_CONTEXT
):

    require_resources(resources)

    if type(model_digest) is not str:

        raise TypeError("Invalid model digest")

    if type(num_ctx) is not int or num_ctx < 1:

        raise ValueError("Invalid context length")

    reserve_mib = (
        resources.gpu_total_mib + 4
    ) // 5

    required_free_mib = (
        MODEL_VRAM_MIB
        + EXTRA_MARGIN_MIB
        + reserve_mib
    )

    reasons = []

    if not qualified_gpu(resources):

        reasons.append(
            "unqualified_gpu"
        )

    if (
        resources.runtime_version
        != REFERENCE_RUNTIME
    ):

        reasons.append(
            "unqualified_runtime"
        )

    if model_digest != REFERENCE_DIGEST:

        reasons.append(
            "unqualified_model_digest"
        )

    if num_ctx != REFERENCE_CONTEXT:

        reasons.append(
            "unqualified_context_length"
        )

    if resources.loaded_models:

        reasons.append(
            "model_already_resident"
        )

    if (
        resources.gpu_free_mib
        < required_free_mib
    ):

        reasons.append(
            "insufficient_free_vram"
        )

    if (
        resources.host_available_mib
        < MIN_HOST_AVAILABLE_MIB
    ):

        reasons.append(
            "insufficient_available_host_ram"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "policy_method": POLICY_METHOD,
        "status": (
            "blocked" if reasons
            else "eligible"
        ),
        "reasons": reasons,
        "model": REFERENCE_MODEL,
        "model_digest": model_digest,
        "context_length": num_ctx,
        "observed_model_vram_mib": MODEL_VRAM_MIB,
        "extra_margin_mib": EXTRA_MARGIN_MIB,
        "gpu_reserve_mib": reserve_mib,
        "required_free_vram_mib": required_free_mib,
        "available_free_vram_mib":
            resources.gpu_free_mib,
        "minimum_host_available_mib":
            MIN_HOST_AVAILABLE_MIB,
        "host_available_mib":
            resources.host_available_mib,
        "loaded_models": list(
            resources.loaded_models
        ),
        "memory_reserved": False,
        "concurrent_execution_qualified": False,
        "fresh_resource_check_required": True
    }


def plan_scientific_handoff(resources):

    require_resources(resources)

    reasons = []

    if not qualified_gpu(resources):

        reasons.append(
            "unqualified_gpu"
        )

    if (
        resources.runtime_version
        != REFERENCE_RUNTIME
    ):

        reasons.append(
            "unqualified_runtime"
        )

    if resources.loaded_models:

        reasons.append(
            "model_still_resident"
        )

    return {
        "schema_version": SCHEMA_VERSION,
        "policy_method": POLICY_METHOD,
        "status": (
            "blocked" if reasons
            else "eligible"
        ),
        "reasons": reasons,
        "inference_models_idle": (
            not resources.loaded_models
        ),
        "scientific_resource_check_required": True,
        "scientific_execution_authorized": False,
        "memory_reserved": False
    }
