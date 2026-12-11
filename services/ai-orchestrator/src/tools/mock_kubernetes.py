import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class PodStatusArgs(BaseModel):
    model_config = ConfigDict(extra="forbid")

    namespace: str = Field(min_length=1, max_length=63)
    service_name: str = Field(min_length=1, max_length=63)


MOCK_PODS = {
    ("payments", "payment-service"): {
        "source": "mock_fixture",
        "namespace": "payments",
        "service_name": "payment-service",
        "pods": [
            {
                "name": "payment-service-7d9d8f6c4b-k2m5p",
                "phase": "Running",
                "ready": True,
                "restart_count": 2,
            }
        ],
        "note": "Synthetic development data; not queried from a live cluster.",
    }
}


def get_pod_status(namespace: str, service_name: str) -> dict[str, Any]:
    """Return the status of pods for a given namespace and service name."""
    key = (namespace, service_name)
    result = MOCK_PODS.get(key)

    if result is None:
        return {
            "source": "mock_fixture",
            "namespace": namespace,
            "service_name": service_name,
            "pods": [],
            "note": "No mock data available for this namespace and service name.",
        }

    return result


def execute_tool(name: str, raw_arguments: str) -> str:
    """Simulate executing a tool with the given name and arguments."""
    if name != "get_pod_status":
        raise ValueError(f"Unsupported tool name: {name}")

    args = PodStatusArgs.model_validate_json(raw_arguments)
    result = get_pod_status(
        namespace=args.namespace,
        service_name=args.service_name,
    )

    return json.dumps(result)
    
