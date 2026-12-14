import http.client
import json
import re
import subprocess
import threading
import time

from pathlib import Path

from core.llm_contract import (
    LLMRequest,
    compile_request,
    decode_json,
    parse_generation_response,
    MAX_RESPONSE_BYTES
)

from infrastructure.inference_policy import (
    InferenceResources,
    REFERENCE_MODEL,
    REFERENCE_DIGEST,
    REFERENCE_CONTEXT,
    plan_inference,
    plan_scientific_handoff
)


SCHEMA_VERSION = 1

CLIENT_METHOD = "controlled_local_inference_v1"

HOST = "127.0.0.1"
PORT = 11434

READ_TIMEOUT = 5
GENERATION_TIMEOUT = 180

HANDOFF_ATTEMPTS = 15
HANDOFF_INTERVAL = 1

INFERENCE_LOCK = threading.Lock()

READ_ENDPOINTS = frozenset({
    "/api/version",
    "/api/tags",
    "/api/ps"
})


class LocalLLMError(RuntimeError):
    pass


class OllamaTransport:

    def _exchange(self, method, endpoint, payload=None):

        is_read = (
            method == "GET"
            and endpoint in READ_ENDPOINTS
            and payload is None
        )

        is_generation = (
            method == "POST"
            and endpoint == "/api/generate"
            and type(payload) is dict
        )

        if not (is_read or is_generation):

            raise ValueError(
                "Unsupported Ollama operation"
            )

        body = None

        if is_generation:

            body = json.dumps(
                payload,
                ensure_ascii=False,
                allow_nan=False
            ).encode("utf-8")

        connection = http.client.HTTPConnection(
            HOST,
            PORT,
            timeout=(
                GENERATION_TIMEOUT
                if is_generation
                else READ_TIMEOUT
            )
        )

        try:

            connection.request(
                method,
                endpoint,
                body=body,
                headers={
                    "Content-Type": "application/json",
                    "Accept": "application/json",
                    "Connection": "close"
                }
            )

            response = connection.getresponse()

            if response.status != 200:

                raise LocalLLMError(
                    f"Ollama HTTP status {response.status}"
                )

            raw = response.read(
                MAX_RESPONSE_BYTES + 1
            )

            if len(raw) > MAX_RESPONSE_BYTES:

                raise LocalLLMError(
                    "Ollama response exceeds size limit"
                )

            return raw

        finally:

            connection.close()

    def get_json(self, endpoint):

        result = decode_json(
            self._exchange("GET", endpoint),
            MAX_RESPONSE_BYTES
        )

        if type(result) is not dict:

            raise LocalLLMError(
                "Invalid Ollama response object"
            )

        return result

    def generate(self, request):

        if type(request) is not LLMRequest:

            raise TypeError("LLMRequest required")

        validated = compile_request(
            request.to_dict()
        )

        return self._exchange(
            "POST",
            "/api/generate",
            validated.to_payload()
        )


def model_inventory(transport, endpoint):

    response = transport.get_json(endpoint)

    models = response.get("models")

    if type(models) is not list:

        raise LocalLLMError(
            "Invalid model inventory"
        )

    for model in models:

        if (
            type(model) is not dict
            or type(model.get("name")) is not str
            or not model["name"].strip()
        ):

            raise LocalLLMError(
                "Invalid model inventory entry"
            )

    return models


def reference_digest(transport):

    matches = [
        model
        for model in model_inventory(
            transport, "/api/tags"
        )
        if model["name"] == REFERENCE_MODEL
    ]

    if len(matches) != 1:

        raise LocalLLMError(
            "Reference model inventory mismatch"
        )

    digest = matches[0].get("digest")

    if (
        type(digest) is not str
        or re.fullmatch(
            r"[0-9a-f]{64}", digest
        ) is None
    ):

        raise LocalLLMError(
            "Invalid model digest"
        )

    return digest


def host_available_mib():

    for line in Path(
        "/proc/meminfo"
    ).read_text().splitlines():

        if line.startswith("MemAvailable:"):

            return int(line.split()[1]) // 1024

    raise LocalLLMError(
        "Host memory information unavailable"
    )


def collect_resources(transport):

    version = transport.get_json(
        "/api/version"
    ).get("version")

    models = model_inventory(
        transport,
        "/api/ps"
    )

    raw = subprocess.check_output(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total,memory.free",
            "--format=csv,noheader,nounits"
        ],
        text=True,
        timeout=10
    ).strip().splitlines()

    if len(raw) != 1:

        raise LocalLLMError(
            "Reference policy requires exactly one GPU"
        )

    name, total, free = (
        value.strip()
        for value in raw[0].split(",")
    )

    return InferenceResources(
        gpu_name=name,
        gpu_total_mib=int(total),
        gpu_free_mib=int(free),
        host_available_mib=host_available_mib(),
        runtime_version=version,
        loaded_models=tuple(
            sorted(
                model["name"]
                for model in models
            )
        )
    )


class LocalLLMClient:

    def __init__(
        self,
        transport=None,
        resource_reader=None
    ):

        self.transport = (
            OllamaTransport()
            if transport is None
            else transport
        )

        self.resource_reader = (
            collect_resources
            if resource_reader is None
            else resource_reader
        )

    def _verify_handoff(self):

        for attempt in range(HANDOFF_ATTEMPTS):

            resources = self.resource_reader(
                self.transport
            )

            report = plan_scientific_handoff(
                resources
            )

            if (
                report["status"] == "eligible"
                or not resources.loaded_models
            ):

                return report

            if attempt + 1 < HANDOFF_ATTEMPTS:

                time.sleep(HANDOFF_INTERVAL)

        return report

    def generate(self, request):

        if type(request) is not LLMRequest:

            raise TypeError(
                "LLMRequest required"
            )

        request = compile_request(
            request.to_dict()
        )

        report = {
            "schema_version": SCHEMA_VERSION,
            "client_method": CLIENT_METHOD,
            "status": "blocked",
            "model": REFERENCE_MODEL,
            "endpoint": f"http://{HOST}:{PORT}",
            "preflight": None,
            "response": None,
            "handoff": None,
            "generation_attempted": False,
            "generation_completed": False,
            "model_idle_verified": False,
            "reference_digest_rechecked": False,
            "scientific_execution_authorized": False,
            "scientific_execution_performed": False,
            "memory_reserved": False,
            "error": None
        }

        if not INFERENCE_LOCK.acquire(
            blocking=False
        ):

            report["error"] = {
                "stage": "lock",
                "type": "InferenceBusy"
            }

            return report

        stage = "preflight"

        try:

            digest = reference_digest(
                self.transport
            )

            resources = self.resource_reader(
                self.transport
            )

            preflight = plan_inference(
                resources,
                model_digest=digest,
                num_ctx=REFERENCE_CONTEXT
            )

            report["preflight"] = preflight

            if preflight["status"] != "eligible":

                return report

            stage = "generation"

            report["generation_attempted"] = True

            parsed = None

            try:

                raw = self.transport.generate(
                    request
                )

                stage = "response_contract"

                parsed = parse_generation_response(
                    raw,
                    request
                )

                report[
                    "generation_completed"
                ] = True

            except Exception as exc:

                report["error"] = {
                    "stage": stage,
                    "type": type(exc).__name__
                }

            finally:

                stage = "handoff"

                try:

                    handoff = self._verify_handoff()

                    report["handoff"] = handoff

                    report["model_idle_verified"] = (
                        handoff["inference_models_idle"]
                    )

                    if handoff["status"] != "eligible":

                        report["error"] = {
                            "stage": "handoff",
                            "type": "HandoffBlocked"
                        }

                except Exception as exc:

                    report["error"] = {
                        "stage": "handoff",
                        "type": type(exc).__name__
                    }

            report["status"] = "error"

            if report["error"] is not None:

                return report

            if parsed is None:

                raise LocalLLMError(
                    "Missing validated response"
                )

            stage = "model_identity"

            if reference_digest(
                self.transport
            ) != REFERENCE_DIGEST:

                raise LocalLLMError(
                    "Model digest changed during inference"
                )

            report[
                "reference_digest_rechecked"
            ] = True

            report["response"] = parsed

            report["status"] = "success"

            return report

        except Exception as exc:

            report["status"] = "error"

            report["error"] = {
                "stage": stage,
                "type": type(exc).__name__
            }

            return report

        finally:

            INFERENCE_LOCK.release()
