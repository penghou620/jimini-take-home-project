from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import pytest

from jimini_api.core.errors import RequestValidationError
from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from jimini_api.services.encounter_service import EncounterService
from tests.fixtures.builders import build_encounter


@pytest.mark.unit
def test_list_encounters_invalid_date_range_raises() -> None:
    service = EncounterService(
        InMemoryUnitOfWork(
            encounter_repo=InMemoryEncounterRepository(),
            audit_repo=InMemoryAuditRepository(),
        )
    )

    with pytest.raises(RequestValidationError):
        service.list_encounters(
            actor_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
            start_date=datetime(2026, 2, 20, 0, 0, tzinfo=UTC),
            end_date=datetime(2026, 2, 14, 0, 0, tzinfo=UTC),
        )


@pytest.mark.unit
def test_list_encounters_writes_per_item_read_audit() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    actor_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
    provider_id = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2")

    encounter_repo.create(build_encounter(provider_id=provider_id))
    encounter_repo.create(build_encounter(provider_id=provider_id))

    items = service.list_encounters(actor_id=actor_id, provider_id=provider_id)

    assert len(items) == 2
    events = audit_repo.snapshot()
    assert len(events) == 2
    assert all(event.action == "encounter.read" for event in events)


@pytest.mark.unit
def test_list_encounters_zero_results_write_no_audit() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    items = service.list_encounters(
        actor_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        provider_id=UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2"),
    )

    assert items == []
    assert audit_repo.snapshot() == []
