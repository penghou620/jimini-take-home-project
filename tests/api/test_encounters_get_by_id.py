from __future__ import annotations

from uuid import uuid4

from flask.testing import FlaskClient

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository


def _create_payload() -> dict[str, object]:
    return {
        "patientId": "550e8400-e29b-41d4-a716-446655440000",
        "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
        "encounterDate": "2026-02-14T14:00:00.000Z",
        "encounterType": "initial_assessment",
        "clinicalData": {"notes": "Patient reports improved sleep", "assessment": {"phq9": 7}},
    }


def test_get_encounter_by_id_success_and_audit_write(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    create_response = client.post("/encounters", json=_create_payload(), headers=auth_headers)
    assert create_response.status_code == 201
    encounter_id = create_response.get_json()["encounterId"]

    audit_repo = client.application.extensions["audit_repo"]
    assert isinstance(audit_repo, InMemoryAuditRepository)
    before_count = len(audit_repo.snapshot())

    response = client.get(f"/encounters/{encounter_id}", headers=auth_headers)

    assert response.status_code == 200
    body = response.get_json()
    assert body["encounterId"] == encounter_id

    after = audit_repo.snapshot()
    assert len(after) == before_count + 1
    last = after[-1]
    assert last.action == "encounter.read"
    assert last.resource_id == encounter_id


def test_get_encounter_by_id_not_found_returns_404(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    response = client.get(f"/encounters/{uuid4()}", headers=auth_headers)

    assert response.status_code == 404
    assert response.get_json()["error"]["code"] == "NOT_FOUND"


def test_get_encounter_by_id_invalid_uuid_returns_400(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    response = client.get("/encounters/not-a-uuid", headers=auth_headers)

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert body["error"]["details"] == [{"field": "encounterId", "issue": "Invalid UUID"}]
