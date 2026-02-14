from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Literal
from uuid import UUID


@dataclass(slots=True, frozen=True)
class AuditEvent:
    audit_id: UUID
    timestamp: datetime
    actor_id: UUID
    action: Literal["encounter.create", "encounter.update", "encounter.read", "encounter.list"]
    resource_type: Literal["encounter"]
    resource_id: str
    outcome: Literal["success", "failure"]
