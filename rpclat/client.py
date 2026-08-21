"""JSON-RPC 2.0 calls over urllib, with wall-clock latency measurement."""

import json
import time
import urllib.request


class RpcError(RuntimeError):
    """Raised when an endpoint answers with a JSON-RPC error object."""


def build_request(method, params, request_id=1):
    """Build a JSON-RPC 2.0 request envelope."""
    return {
        "jsonrpc": "2.0",
        "id": request_id,
        "method": method,
        "params": list(params),
    }


def post_json(url, payload, timeout=5.0):
    """POST a JSON payload and decode the JSON response body."""
    body = json.dumps(payload).encode("utf-8")
    request = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        raw = response.read().decode("utf-8")
    return json.loads(raw)


def call(url, method, params, timeout=5.0, request_id=1):
    """Send one call and return its result, raising on RPC-level errors."""
    payload = build_request(method, params, request_id)
    data = post_json(url, payload, timeout)
    if "error" in data:
        raise RpcError(str(data["error"]))
    return data.get("result")


def measure(url, method="eth_blockNumber", params=(), timeout=5.0):
    """Return (latency_ms, result) for a single call."""
    started = time.perf_counter()
    result = call(url, method, params, timeout=timeout)
    elapsed_ms = (time.perf_counter() - started) * 1000.0
    return elapsed_ms, result


def block_number(result):
    """Coerce a hex quantity or plain integer into a block height."""
    if isinstance(result, str):
        return int(result, 16)
    return int(result)
