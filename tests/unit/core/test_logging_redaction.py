from __future__ import annotations

import logging

import pytest
from _pytest.logging import LogCaptureFixture

from jimini_api.core.logging import redact_payload


@pytest.mark.unit
def test_log_filter_redacts_sensitive_payload_fields(caplog: LogCaptureFixture) -> None:
    logger = logging.getLogger("jimini_api.security")
    caplog.set_level(logging.INFO)

    logger.info(
        {
            "event": "debug_payload",
            "patientId": "550e8400-e29b-41d4-a716-446655440000",
            "headers": {
                "Authorization": "Bearer super-secret-token",
                "x-api-key": "super-secret-api-key",
            },
            "clinicalData": {"notes": "non-sensitive-test-note"},
        }
    )

    logs = "\n".join(caplog.messages)
    assert "550e8400-e29b-41d4-a716-446655440000" not in logs
    assert "super-secret-token" not in logs
    assert "super-secret-api-key" not in logs
    assert "[REDACTED]" in logs


@pytest.mark.unit
def test_redact_payload_redacts_nested_headers_and_tokens() -> None:
    payload = {
        "patientId": "550e8400-e29b-41d4-a716-446655440000",
        "headers": {"Authorization": "Bearer abc123", "x-api-key": "top-secret"},
        "nested": {"api_key": "also-secret"},
    }

    redacted = redact_payload(payload)

    assert redacted["patientId"] == "[REDACTED]"
    assert redacted["headers"]["Authorization"] == "[REDACTED]"
    assert redacted["headers"]["x-api-key"] == "[REDACTED]"
    assert redacted["nested"]["api_key"] == "[REDACTED]"
