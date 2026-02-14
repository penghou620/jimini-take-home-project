from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from jimini_api.models.encounter import EncounterType


class CreateEncounterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patientId: UUID
    providerId: UUID
    encounterDate: datetime
    encounterType: EncounterType
    clinicalData: dict[str, Any]

    @field_validator("encounterDate")
    @classmethod
    def ensure_tz_aware(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            msg = "encounterDate must include timezone"
            raise ValueError(msg)
        return value


class EncounterResponse(BaseModel):
    encounterId: UUID
    patientId: UUID
    providerId: UUID
    encounterDate: datetime
    encounterType: EncounterType
    clinicalData: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: UUID
