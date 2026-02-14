from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from flask.testing import FlaskClient

from jimini_api.models.audit_event import AuditEvent
from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository


def _payload(patient_id: str, provider_id: str, encounter_date: str) -> dict[str, object]:
    return {
        "patientId": patient_id,
        "providerId": provider_id,
        "encounterDate": encounter_date,
        "encounterType": "follow_up",
        "clinicalData": {"notes": "ok"},
    }


def _seed_encounters(client: FlaskClient, auth_headers: dict[str, str]) -> list[str]:
    rows = [
        _payload(
            "11111111-1111-4111-8111-111111111111",
            "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1",
            "2026-02-14T10:00:00.000Z",
        ),
        _payload(
            "22222222-2222-4222-8222-222222222222",
            "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2",
            "2026-02-15T10:00:00.000Z",
        ),
    ]

    encounter_ids: list[str] = []
    for row in rows:
        response = client.post("/encounters", json=row, headers=auth_headers)
        assert response.status_code == 201
        encounter_ids.append(response.get_json()["encounterId"])
    return encounter_ids


def test_get_audit_encounters_returns_events_and_count(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    _seed_encounters(client, auth_headers)

    response = client.get("/audit/encounters", headers=auth_headers)
    assert response.status_code == 200

    body = response.get_json()
    assert body["count"] >= 2
    assert len(body["items"]) == body["count"]
    assert all(item["resourceId"] for item in body["items"])


def test_get_audit_encounters_filter_by_encounter_id(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    encounter_ids = _seed_encounters(client, auth_headers)

    response = client.get(
        "/audit/encounters",
        query_string={"encounterId": encounter_ids[0]},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] >= 1
    assert all(item["resourceId"] == encounter_ids[0] for item in body["items"])


def test_get_audit_encounters_invalid_date_range_returns_400(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    response = client.get(
        "/audit/encounters",
        query_string={
            "startDate": "2026-02-20T00:00:00.000Z",
            "endDate": "2026-02-14T00:00:00.000Z",
        },
        headers=auth_headers,
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"]["code"] == "VALIDATION_ERROR"


def test_get_audit_encounters_auth_required(client: FlaskClient) -> None:
    missing = client.get("/audit/encounters")
    assert missing.status_code == 401

    invalid = client.get("/audit/encounters", headers={"x-api-key": "wrong"})
    assert invalid.status_code == 401


def test_get_audit_encounters_skips_malformed_null_resource_id(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    _seed_encounters(client, auth_headers)

    audit_repo = client.application.extensions["audit_repo"]
    assert isinstance(audit_repo, InMemoryAuditRepository)

    bad_event = AuditEvent(
        audit_id=uuid4(),
        timestamp=datetime.now(UTC),
        actor_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        action="encounter.read",
        resource_type="encounter",
        resource_id=None,  # type: ignore[arg-type]
        outcome="success",
    )
    audit_repo.append(bad_event)

    response = client.get("/audit/encounters", headers=auth_headers)
    assert response.status_code == 200
    body = response.get_json()
    assert all(
        item["resourceId"] is not None and item["resourceId"] != ""
        for item in body["items"]
    )
