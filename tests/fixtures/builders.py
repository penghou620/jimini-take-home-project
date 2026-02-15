from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from jimini_api.models.audit_event import AuditEvent
from jimini_api.models.encounter import Encounter, EncounterType
from jimini_api.schemas.encounters import CreateEncounterRequest


def build_create_encounter_request(
    *,
    patient_id: UUID | None = None,
    provider_id: UUID | None = None,
    encounter_date: datetime | None = None,
    encounter_type: EncounterType = EncounterType.FOLLOW_UP,
) -> CreateEncounterRequest:
    return CreateEncounterRequest(
        patientId=patient_id or UUID("550e8400-e29b-41d4-a716-446655440000"),
        providerId=provider_id or UUID("8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4"),
        encounterDate=encounter_date or datetime(2026, 2, 14, 14, 0, tzinfo=UTC),
        encounterType=encounter_type,
        clinicalData={"notes": "ok"},
    )


def build_encounter(
    *,
    encounter_id: UUID | None = None,
    patient_id: UUID | None = None,
    provider_id: UUID | None = None,
    encounter_date: datetime | None = None,
    encounter_type: EncounterType = EncounterType.FOLLOW_UP,
    created_by: UUID | None = None,
) -> Encounter:
    now = datetime(2026, 2, 14, 14, 0, tzinfo=UTC)
    return Encounter(
        encounter_id=encounter_id or uuid4(),
        patient_id=patient_id or UUID("550e8400-e29b-41d4-a716-446655440000"),
        provider_id=provider_id or UUID("8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4"),
        encounter_date=encounter_date or now,
        encounter_type=encounter_type,
        clinical_data={"notes": "ok"},
        created_at=now,
        updated_at=now,
        created_by=created_by or UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
    )


def build_audit_event(
    *,
    audit_id: UUID | None = None,
    actor_id: UUID | None = None,
    timestamp: datetime | None = None,
    resource_id: str = "11111111-1111-4111-8111-111111111111",
) -> AuditEvent:
    return AuditEvent(
        audit_id=audit_id or uuid4(),
        timestamp=timestamp or datetime(2026, 2, 14, 14, 0, tzinfo=UTC),
        actor_id=actor_id or UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        action="encounter.read",
        resource_type="encounter",
        resource_id=resource_id,
        outcome="success",
    )
