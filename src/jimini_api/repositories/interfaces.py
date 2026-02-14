from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from jimini_api.models.audit_event import AuditEvent
from jimini_api.models.encounter import Encounter, EncounterType
from jimini_api.models.user import User


class EncounterRepository(Protocol):
    def create(self, encounter: Encounter) -> Encounter: ...

    def get_by_id(self, encounter_id: UUID) -> Encounter | None: ...

    def list_filtered(
        self,
        *,
        provider_id: UUID | None = None,
        patient_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[Encounter]: ...

    def find_duplicate(
        self,
        *,
        patient_id: UUID,
        provider_id: UUID,
        encounter_date: datetime,
        encounter_type: EncounterType,
    ) -> Encounter | None: ...


class AuditRepository(Protocol):
    def append(self, event: AuditEvent) -> AuditEvent: ...

    def list_filtered(
        self,
        *,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
        encounter_id: UUID | None = None,
    ) -> list[AuditEvent]: ...


class UserRepository(Protocol):
    def get_by_api_key(self, api_key: str) -> User | None: ...


class UnitOfWork(Protocol):
    @property
    def encounter_repo(self) -> EncounterRepository: ...

    @property
    def audit_repo(self) -> AuditRepository: ...

    def begin(self) -> None: ...

    def commit(self) -> None: ...

    def rollback(self) -> None: ...
