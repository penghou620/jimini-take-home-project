from __future__ import annotations

import logging
from typing import Any

SENSITIVE_KEYS = {
    "patientid",
    "name",
    "firstname",
    "lastname",
    "dob",
    "ssn",
    "api_key",
    "authorization",
    "x-api-key",
}


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(level=level)


def redact_payload(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for k, v in value.items():
            if k.lower() in SENSITIVE_KEYS:
                redacted[k] = "[REDACTED]"
            else:
                redacted[k] = redact_payload(v)
        return redacted
    if isinstance(value, list):
        return [redact_payload(v) for v in value]
    return value
