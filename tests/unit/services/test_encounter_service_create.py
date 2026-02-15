from __future__ import annotations

from datetime import UTC, datetime, timedelta
from uuid import UUID

import pytest

from jimini_api.core.errors import DuplicateEncounterError
from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from jimini_api.services.encounter_service import EncounterService
from tests.fixtures.builders import build_create_encounter_request


@pytest.mark.unit
def test_create_encounter_success_writes_encounter_and_audit() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    actor_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
    payload = build_create_encounter_request()

    created = service.create_encounter(actor_id=actor_id, payload=payload)

    assert encounter_repo.get_by_id(created.encounter_id) is not None
    events = audit_repo.snapshot()
    assert len(events) == 1
    assert events[0].action == "encounter.create"
    assert events[0].resource_id == str(created.encounter_id)


@pytest.mark.unit
def test_create_encounter_duplicate_raises_conflict() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    actor_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
    payload = build_create_encounter_request()

    service.create_encounter(actor_id=actor_id, payload=payload)

    with pytest.raises(DuplicateEncounterError):
        service.create_encounter(actor_id=actor_id, payload=payload)


@pytest.mark.unit
def test_create_encounter_normalizes_date_to_utc() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    actor_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
    payload = build_create_encounter_request(
        encounter_date=datetime(2026, 2, 14, 9, 0, tzinfo=UTC) + timedelta(hours=5)
    )

    created = service.create_encounter(actor_id=actor_id, payload=payload)

    assert created.encounter_date.tzinfo is not None
    assert created.encounter_date.utcoffset() == timedelta(0)
