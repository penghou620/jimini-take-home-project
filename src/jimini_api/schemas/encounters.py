from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator, model_validator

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


class ListEncountersQueryParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    providerId: UUID | None = None
    patientId: UUID | None = None
    startDate: datetime | None = None
    endDate: datetime | None = None

    @field_validator("startDate", "endDate")
    @classmethod
    def ensure_tz_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            msg = "datetime must include timezone"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_date_range(self) -> ListEncountersQueryParams:
        if (
            self.startDate is not None
            and self.endDate is not None
            and self.startDate > self.endDate
        ):
            msg = "startDate must be less than or equal to endDate"
            raise ValueError(msg)
        return self


class ListEncountersResponse(BaseModel):
    items: list[EncounterResponse]
    count: int
