from __future__ import annotations

from uuid import UUID, uuid4

import pytest

from jimini_api.core.errors import ResourceNotFoundError
from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from jimini_api.services.encounter_service import EncounterService
from tests.fixtures.builders import build_encounter


@pytest.mark.unit
def test_get_encounter_success_appends_read_audit() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    actor_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
    encounter = build_encounter()
    encounter_repo.create(encounter)

    found = service.get_encounter(actor_id=actor_id, encounter_id=encounter.encounter_id)

    assert found.encounter_id == encounter.encounter_id
    events = audit_repo.snapshot()
    assert len(events) == 1
    assert events[0].action == "encounter.read"
    assert events[0].resource_id == str(encounter.encounter_id)


@pytest.mark.unit
def test_get_encounter_not_found_raises() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    service = EncounterService(InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo))

    with pytest.raises(ResourceNotFoundError):
        service.get_encounter(
            actor_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
            encounter_id=uuid4(),
        )
