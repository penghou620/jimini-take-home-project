from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class EncounterType(StrEnum):
    INITIAL_ASSESSMENT = "initial_assessment"
    FOLLOW_UP = "follow_up"
    TREATMENT_SESSION = "treatment_session"


@dataclass(slots=True, frozen=True)
class Encounter:
    encounter_id: UUID
    patient_id: UUID
    provider_id: UUID
    encounter_date: datetime
    encounter_type: EncounterType
    clinical_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: UUID
