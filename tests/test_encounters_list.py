from __future__ import annotations

from flask.testing import FlaskClient

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository


def _payload(
    *,
    patient_id: str,
    provider_id: str,
    encounter_date: str,
    encounter_type: str = "follow_up",
) -> dict[str, object]:
    return {
        "patientId": patient_id,
        "providerId": provider_id,
        "encounterDate": encounter_date,
        "encounterType": encounter_type,
        "clinicalData": {"notes": "ok"},
    }


def _seed_encounters(client: FlaskClient, auth_headers: dict[str, str]) -> list[dict[str, str]]:
    p1 = "11111111-1111-4111-8111-111111111111"
    p2 = "22222222-2222-4222-8222-222222222222"
    pr1 = "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1"
    pr2 = "bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2"

    seed_data = [
        _payload(patient_id=p1, provider_id=pr1, encounter_date="2026-02-14T10:00:00.000Z"),
        _payload(patient_id=p2, provider_id=pr1, encounter_date="2026-02-15T10:00:00.000Z"),
        _payload(patient_id=p1, provider_id=pr2, encounter_date="2026-02-16T10:00:00.000Z"),
        _payload(patient_id=p2, provider_id=pr2, encounter_date="2026-02-17T10:00:00.000Z"),
    ]

    created: list[dict[str, str]] = []
    for payload in seed_data:
        response = client.post("/encounters", json=payload, headers=auth_headers)
        assert response.status_code == 201
        body = response.get_json()
        created.append(
            {
                "encounterId": body["encounterId"],
                "patientId": body["patientId"],
                "providerId": body["providerId"],
                "encounterDate": body["encounterDate"],
            }
        )
    return created


def test_get_encounters_filters_and_per_encounter_audit(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    _seed_encounters(client, auth_headers)

    audit_repo = client.application.extensions["audit_repo"]
    assert isinstance(audit_repo, InMemoryAuditRepository)
    before_count = len(audit_repo.snapshot())

    response = client.get(
        "/encounters",
        query_string={"providerId": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1"},
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 2
    assert len(body["items"]) == 2
    assert all(
        item["providerId"] == "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1"
        for item in body["items"]
    )

    dates = [item["encounterDate"] for item in body["items"]]
    assert dates == sorted(dates)

    after = audit_repo.snapshot()
    appended = after[before_count:]
    assert len(appended) == 2
    returned_ids = {item["encounterId"] for item in body["items"]}
    assert {event.resource_id for event in appended} == returned_ids
    assert all(event.action == "encounter.read" for event in appended)


def test_get_encounters_date_range_invalid_returns_400(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    response = client.get(
        "/encounters",
        query_string={
            "startDate": "2026-02-20T00:00:00.000Z",
            "endDate": "2026-02-14T00:00:00.000Z",
        },
        headers=auth_headers,
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert any(
        detail["field"] in {"", "query"} or "startDate" in detail["issue"]
        for detail in body["error"]["details"]
    )


def test_get_encounters_invalid_provider_id_returns_400(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    response = client.get(
        "/encounters",
        query_string={"providerId": "not-a-uuid"},
        headers=auth_headers,
    )

    assert response.status_code == 400
    body = response.get_json()
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert any(detail["field"] == "providerId" for detail in body["error"]["details"])


def test_get_encounters_auth_required(client: FlaskClient) -> None:
    missing = client.get("/encounters")
    assert missing.status_code == 401
    assert missing.get_json()["error"]["code"] == "UNAUTHORIZED"

    invalid = client.get("/encounters", headers={"x-api-key": "wrong"})
    assert invalid.status_code == 401
    assert invalid.get_json()["error"]["code"] == "UNAUTHORIZED"


def test_get_encounters_combined_filters_and_zero_results_no_audit(
    client: FlaskClient, auth_headers: dict[str, str]
) -> None:
    _seed_encounters(client, auth_headers)

    audit_repo = client.application.extensions["audit_repo"]
    assert isinstance(audit_repo, InMemoryAuditRepository)
    before_count = len(audit_repo.snapshot())

    response = client.get(
        "/encounters",
        query_string={
            "providerId": "aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1",
            "patientId": "11111111-1111-4111-8111-111111111111",
            "startDate": "2026-02-18T00:00:00.000Z",
            "endDate": "2026-02-20T00:00:00.000Z",
        },
        headers=auth_headers,
    )

    assert response.status_code == 200
    body = response.get_json()
    assert body["count"] == 0
    assert body["items"] == []

    after_count = len(audit_repo.snapshot())
    assert after_count == before_count
