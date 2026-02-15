from __future__ import annotations

from uuid import UUID

import pytest

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from jimini_api.services.encounter_service import EncounterService
from tests.fixtures.builders import build_create_encounter_request


@pytest.mark.integration
def test_create_then_get_with_real_inmemory_uow() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    uow = InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo)
    service = EncounterService(uow=uow)
    actor_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")

    created = service.create_encounter(actor_id=actor_id, payload=build_create_encounter_request())
    fetched = service.get_encounter(actor_id=actor_id, encounter_id=created.encounter_id)

    assert fetched.encounter_id == created.encounter_id
    assert len(audit_repo.snapshot()) == 2
