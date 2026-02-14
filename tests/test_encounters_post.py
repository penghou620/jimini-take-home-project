from __future__ import annotations

from flask.testing import FlaskClient


def test_post_encounter_validation_error(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "patientId": "not-a-uuid",
        "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
        "encounterDate": "2026-02-14T14:00:00.000Z",
        "encounterType": "initial_assessment",
        "clinicalData": {"notes": "ok"},
    }

    response = client.post("/encounters", json=payload, headers=auth_headers)

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert any(d["field"] == "patientId" for d in body["error"]["details"])


def test_post_encounter_success_and_duplicate_conflict(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    payload = {
        "patientId": "550e8400-e29b-41d4-a716-446655440000",
        "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
        "encounterDate": "2026-02-14T14:00:00.000Z",
        "encounterType": "initial_assessment",
        "clinicalData": {"notes": "Patient reports improved sleep", "assessment": {"phq9": 7}},
    }

    first = client.post("/encounters", json=payload, headers=auth_headers)
    assert first.status_code == 201

    first_body = first.get_json()
    assert first_body["encounterId"]
    assert first_body["created_by"]
    assert first_body["created_at"] == first_body["updated_at"]

    second = client.post("/encounters", json=payload, headers=auth_headers)
    assert second.status_code == 409
    assert second.get_json()["error"]["code"] == "DUPLICATE_ENCOUNTER"
