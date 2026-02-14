from __future__ import annotations

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.interfaces import AuditRepository, EncounterRepository


class InMemoryUnitOfWork:
    def __init__(
        self,
        encounter_repo: InMemoryEncounterRepository,
        audit_repo: InMemoryAuditRepository,
    ) -> None:
        self._encounter_repo = encounter_repo
        self._audit_repo = audit_repo
        self._encounter_snapshot: list | None = None
        self._audit_snapshot: list | None = None

    @property
    def encounter_repo(self) -> EncounterRepository:
        return self._encounter_repo

    @property
    def audit_repo(self) -> AuditRepository:
        return self._audit_repo

    def begin(self) -> None:
        self._encounter_snapshot = self._encounter_repo.snapshot()
        self._audit_snapshot = self._audit_repo.snapshot()

    def commit(self) -> None:
        self._encounter_snapshot = None
        self._audit_snapshot = None

    def rollback(self) -> None:
        if self._encounter_snapshot is not None:
            self._encounter_repo.restore(self._encounter_snapshot)
        if self._audit_snapshot is not None:
            self._audit_repo.restore(self._audit_snapshot)
        self._encounter_snapshot = None
        self._audit_snapshot = None
