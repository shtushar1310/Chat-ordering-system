import os
import time
from typing import Any

import httpx

DEFAULT_TIMEOUT_SECONDS = 10.0


def get_backend_url() -> str:
    return os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")


def _format_error(response: httpx.Response) -> str:
    try:
        payload = response.json()
        if isinstance(payload, dict) and "error" in payload:
            return str(payload["error"].get("message", response.text))
    except ValueError:
        pass
    return f"Backend returned status {response.status_code}"


def create_order_request(item: str, quantity: int) -> dict[str, Any]:
    """Send POST /orders to the backend API."""
    url = f"{get_backend_url()}/orders"
    with httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS) as client:
        response = client.post(url, json={"item": item, "quantity": quantity})
    if response.status_code >= 400:
        raise RuntimeError(_format_error(response))
    return response.json()


def get_order_request(order_id: int) -> dict[str, Any]:
    """Send GET /orders/{order_id} to the backend API."""
    url = f"{get_backend_url()}/orders/{order_id}"
    with httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS) as client:
        response = client.get(url)
    if response.status_code >= 400:
        raise RuntimeError(_format_error(response))
    return response.json()


def cancel_order_request(order_id: int) -> dict[str, Any]:
    """Send POST /orders/{order_id}/cancel to the backend API."""
    url = f"{get_backend_url()}/orders/{order_id}/cancel"
    with httpx.Client(timeout=DEFAULT_TIMEOUT_SECONDS) as client:
        response = client.post(url)
    if response.status_code >= 400:
        raise RuntimeError(_format_error(response))
    return response.json()


def timed_call(fn, *args, **kwargs):
    start = time.perf_counter()
    result = fn(*args, **kwargs)
    latency_ms = round((time.perf_counter() - start) * 1000, 2)
    return result, latency_ms

