from __future__ import annotations

import logging
from unittest.mock import patch

from _pytest.logging import LogCaptureFixture
from flask.testing import FlaskClient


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


def test_sensitive_routes_do_not_log_request_body_or_auth_headers(
    client: FlaskClient,
    auth_headers: dict[str, str],
    caplog: LogCaptureFixture,
) -> None:
    caplog.set_level(logging.INFO)

    payload = {
        "patientId": "550e8400-e29b-41d4-a716-446655440000",
        "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
        "encounterDate": "2026-02-14T14:00:00.000Z",
        "encounterType": "initial_assessment",
        "clinicalData": {
            "notes": "Patient full name Jane Doe and phone 555-1212",
            "assessment": {"phq9": 7},
        },
    }

    response = client.post("/encounters", json=payload, headers=auth_headers)
    assert response.status_code == 201

    logs = "\n".join(caplog.messages)
    assert "550e8400-e29b-41d4-a716-446655440000" not in logs
    assert "Patient full name Jane Doe" not in logs
    assert "dev-token" not in logs
    assert "x-api-key" not in logs.lower()


def test_unhandled_error_logging_stays_sanitized(
    client: FlaskClient,
    auth_headers: dict[str, str],
    caplog: LogCaptureFixture,
) -> None:
    payload = {
        "patientId": "550e8400-e29b-41d4-a716-446655440000",
        "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
        "encounterDate": "2026-02-14T14:00:00.000Z",
        "encounterType": "initial_assessment",
        "clinicalData": {"notes": "private"},
    }

    def boom(**_kwargs: object) -> None:
        raise RuntimeError("boom")

    caplog.set_level(logging.ERROR)
    service = client.application.extensions["encounter_service"]
    with patch.object(service, "create_encounter", side_effect=boom):
        response = client.post("/encounters", json=payload, headers=auth_headers)

    assert response.status_code == 500
    logs = "\n".join(caplog.messages)
    assert "550e8400-e29b-41d4-a716-446655440000" not in logs
    assert "dev-token" not in logs
    assert "x-api-key" not in logs.lower()


def test_header_redaction_enforcement(caplog: LogCaptureFixture) -> None:
    logger = logging.getLogger("jimini_api.security")
    caplog.set_level(logging.INFO)

    logger.info(
        {
            "event": "auth_check",
            "headers": {
                "Authorization": "Bearer abc123",
                "x-api-key": "top-secret",
                "User-Agent": "pytest",
            },
        }
    )

    logs = "\n".join(caplog.messages)
    assert "Bearer abc123" not in logs
    assert "top-secret" not in logs
    assert "[REDACTED]" in logs
