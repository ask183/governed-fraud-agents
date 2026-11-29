"""Asks OPA whether an agent may send this data to this model. Fails closed."""
import os

import requests

OPA_URL = os.getenv("OPA_URL", "http://localhost:8181/v1/data/agent/authz")


def check(request: dict) -> tuple[bool, list[str]]:
    try:
        resp = requests.post(OPA_URL, json={"input": request}, timeout=2)
        resp.raise_for_status()
        result = resp.json().get("result", {})
        return bool(result.get("allow", False)), sorted(result.get("reasons", []))
    except requests.RequestException as e:
        return False, [f"policy engine unreachable: {e.__class__.__name__}"]
