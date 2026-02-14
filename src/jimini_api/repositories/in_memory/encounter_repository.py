from __future__ import annotations

from datetime import datetime
from uuid import UUID

from jimini_api.models.encounter import Encounter, EncounterType


class InMemoryEncounterRepository:
    def __init__(self) -> None:
        self._items: list[Encounter] = []

    def create(self, encounter: Encounter) -> Encounter:
        self._items.append(encounter)
        return encounter

    def get_by_id(self, encounter_id: UUID) -> Encounter | None:
        for item in self._items:
            if item.encounter_id == encounter_id:
                return item
        return None

    def find_duplicate(
        self,
        *,
        patient_id: UUID,
        provider_id: UUID,
        encounter_date: datetime,
        encounter_type: EncounterType,
    ) -> Encounter | None:
        for item in self._items:
            if (
                item.patient_id == patient_id
                and item.provider_id == provider_id
                and item.encounter_date == encounter_date
                and item.encounter_type == encounter_type
            ):
                return item
        return None

    def snapshot(self) -> list[Encounter]:
        return list(self._items)

    def restore(self, snapshot: list[Encounter]) -> None:
        self._items = snapshot
