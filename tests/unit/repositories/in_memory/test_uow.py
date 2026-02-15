from __future__ import annotations

from uuid import UUID

import pytest

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from tests.fixtures.builders import build_audit_event, build_encounter


@pytest.mark.unit
def test_uow_rollback_restores_snapshots() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    uow = InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo)

    original = build_encounter(encounter_id=UUID("11111111-1111-4111-8111-111111111111"))
    encounter_repo.create(original)

    uow.begin()
    encounter_repo.create(build_encounter(encounter_id=UUID("22222222-2222-4222-8222-222222222222")))
    audit_repo.append(build_audit_event(resource_id="22222222-2222-4222-8222-222222222222"))

    uow.rollback()

    snapshot = encounter_repo.snapshot()
    assert len(snapshot) == 1
    assert snapshot[0].encounter_id == original.encounter_id
    assert audit_repo.snapshot() == []


@pytest.mark.unit
def test_uow_commit_keeps_changes() -> None:
    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    uow = InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo)

    uow.begin()
    encounter_repo.create(build_encounter())
    audit_repo.append(build_audit_event())
    uow.commit()

    assert len(encounter_repo.snapshot()) == 1
    assert len(audit_repo.snapshot()) == 1
