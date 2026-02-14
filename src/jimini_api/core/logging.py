from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any

SENSITIVE_KEYS = {
    "patientid",
    "patient_id",
    "name",
    "firstname",
    "lastname",
    "dob",
    "ssn",
    "mrn",
    "medicalrecordnumber",
    "memberid",
    "subscriberid",
    "email",
    "phone",
    "address",
    "api_key",
    "authorization",
    "x-api-key",
    "token",
    "access_token",
    "refresh_token",
    "cookie",
    "set-cookie",
}

EXTRA_REDACT_FIELDS = {
    "payload",
    "request_json",
    "headers",
    "query",
    "query_params",
    "body",
    "request_headers",
}


class PHIRedactionFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        record.msg = redact_payload(record.msg)

        if isinstance(record.args, tuple):
            record.args = tuple(redact_payload(arg) for arg in record.args)
        elif isinstance(record.args, Mapping):
            record.args = {k: redact_payload(v) for k, v in record.args.items()}

        for field in EXTRA_REDACT_FIELDS:
            if hasattr(record, field):
                setattr(record, field, redact_payload(getattr(record, field)))

        return True


def configure_logging(level: str = "INFO") -> None:
    logging.basicConfig(level=level, force=True)

    redaction_filter = PHIRedactionFilter()
    root_logger = logging.getLogger()
    root_logger.addFilter(redaction_filter)
    for handler in root_logger.handlers:
        handler.addFilter(redaction_filter)


def normalize_key(key: str) -> str:
    return "".join(ch for ch in key.lower() if ch.isalnum())


def is_sensitive_key(key: str) -> bool:
    normalized = normalize_key(key)
    normalized_sensitive = {normalize_key(item) for item in SENSITIVE_KEYS}
    return normalized in normalized_sensitive


def redact_headers(headers: Mapping[str, Any]) -> dict[str, Any]:
    redacted: dict[str, Any] = {}
    for key, value in headers.items():
        if is_sensitive_key(key):
            redacted[key] = "[REDACTED]"
        else:
            redacted[key] = value
    return redacted


def redact_payload(value: Any) -> Any:
    if isinstance(value, Mapping):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            key_str = str(key)
            if is_sensitive_key(key_str):
                redacted[key_str] = "[REDACTED]"
            elif key_str.lower() == "headers" and isinstance(item, Mapping):
                redacted[key_str] = redact_headers(item)
            else:
                redacted[key_str] = redact_payload(item)
        return redacted

    if isinstance(value, list):
        return [redact_payload(item) for item in value]

    if isinstance(value, tuple):
        return tuple(redact_payload(item) for item in value)

    return value
