from __future__ import annotations

import logging
from unittest.mock import patch

from _pytest.logging import LogCaptureFixture
from flask.testing import FlaskClient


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


def test_unhandled_error_response_and_logs_do_not_leak_phi(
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
    body = response.get_json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "550e8400" not in str(body)

    joined_logs = "\n".join(caplog.messages)
    assert "550e8400" not in joined_logs
    assert "x-api-key" not in joined_logs.lower()
