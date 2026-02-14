from __future__ import annotations

import logging
from unittest.mock import patch

from _pytest.logging import LogCaptureFixture
from flask.testing import FlaskClient


def test_missing_api_key_returns_401(client: FlaskClient) -> None:
    response = client.post("/encounters", json={})

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_invalid_api_key_returns_401(client: FlaskClient) -> None:
    response = client.post("/encounters", json={}, headers={"x-api-key": "nope"})

    assert response.status_code == 401
    assert response.get_json()["error"]["code"] == "UNAUTHORIZED"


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
