from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator, model_validator


class ListAuditQueryParams(BaseModel):
    model_config = ConfigDict(extra="forbid")

    startDate: datetime | None = None
    endDate: datetime | None = None
    encounterId: UUID | None = None

    @field_validator("startDate", "endDate")
    @classmethod
    def ensure_tz_aware(cls, value: datetime | None) -> datetime | None:
        if value is not None and value.tzinfo is None:
            msg = "datetime must include timezone"
            raise ValueError(msg)
        return value

    @model_validator(mode="after")
    def validate_date_range(self) -> ListAuditQueryParams:
        if (
            self.startDate is not None
            and self.endDate is not None
            and self.startDate > self.endDate
        ):
            msg = "startDate must be less than or equal to endDate"
            raise ValueError(msg)
        return self


class AuditEventResponse(BaseModel):
    auditId: UUID
    timestamp: datetime
    actorId: UUID
    action: str
    resourceType: str
    resourceId: str
    outcome: str


class ListAuditResponse(BaseModel):
    items: list[AuditEventResponse]
    count: int
