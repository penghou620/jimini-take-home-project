from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

from jimini_api.core.errors import (
    DuplicateEncounterError,
    RequestValidationError,
    ResourceNotFoundError,
)
from jimini_api.models.audit_event import AuditEvent
from jimini_api.models.encounter import Encounter
from jimini_api.repositories.interfaces import UnitOfWork
from jimini_api.schemas.encounters import CreateEncounterRequest


class EncounterService:
    def __init__(self, uow: UnitOfWork) -> None:
        self._uow = uow

    def list_encounters(
        self,
        *,
        actor_id: UUID,
        provider_id: UUID | None = None,
        patient_id: UUID | None = None,
        start_date: datetime | None = None,
        end_date: datetime | None = None,
    ) -> list[Encounter]:
        if start_date is not None and end_date is not None and start_date > end_date:
            raise RequestValidationError(
                [{"field": "startDate", "issue": "startDate must be <= endDate"}]
            )

        items = self._uow.encounter_repo.list_filtered(
            provider_id=provider_id,
            patient_id=patient_id,
            start_date=start_date,
            end_date=end_date,
        )

        for encounter in items:
            audit = AuditEvent(
                audit_id=uuid4(),
                timestamp=datetime.now(UTC),
                actor_id=actor_id,
                action="encounter.read",
                resource_type="encounter",
                resource_id=str(encounter.encounter_id),
                outcome="success",
            )
            self._uow.audit_repo.append(audit)

        return items

    def get_encounter(self, *, actor_id: UUID, encounter_id: UUID) -> Encounter:
        encounter = self._uow.encounter_repo.get_by_id(encounter_id)
        if encounter is None:
            raise ResourceNotFoundError("Encounter not found")

        audit = AuditEvent(
            audit_id=uuid4(),
            timestamp=datetime.now(UTC),
            actor_id=actor_id,
            action="encounter.read",
            resource_type="encounter",
            resource_id=str(encounter_id),
            outcome="success",
        )
        self._uow.audit_repo.append(audit)
        return encounter

    def create_encounter(self, *, actor_id: UUID, payload: CreateEncounterRequest) -> Encounter:
        encounter_date = payload.encounterDate.astimezone(UTC)

        duplicate = self._uow.encounter_repo.find_duplicate(
            patient_id=payload.patientId,
            provider_id=payload.providerId,
            encounter_date=encounter_date,
            encounter_type=payload.encounterType,
        )
        if duplicate is not None:
            raise DuplicateEncounterError()

        now = datetime.now(UTC)
        encounter = Encounter(
            encounter_id=uuid4(),
            patient_id=payload.patientId,
            provider_id=payload.providerId,
            encounter_date=encounter_date,
            encounter_type=payload.encounterType,
            clinical_data=payload.clinicalData,
            created_at=now,
            updated_at=now,
            created_by=actor_id,
        )

        audit = AuditEvent(
            audit_id=uuid4(),
            timestamp=now,
            actor_id=actor_id,
            action="encounter.create",
            resource_type="encounter",
            resource_id=str(encounter.encounter_id),
            outcome="success",
        )

        self._uow.begin()
        try:
            self._uow.encounter_repo.create(encounter)
            self._uow.audit_repo.append(audit)
            self._uow.commit()
            return encounter
        except Exception:
            self._uow.rollback()
            raise
