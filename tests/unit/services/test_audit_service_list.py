from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import pytest

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.services.audit_service import AuditService
from tests.fixtures.builders import build_audit_event


@pytest.mark.unit
def test_audit_service_list_forwards_filters() -> None:
    repo = InMemoryAuditRepository()
    event = build_audit_event(resource_id="550e8400-e29b-41d4-a716-446655440000")
    repo.append(event)

    service = AuditService(audit_repo=repo)
    items = service.list_audit_events(
        actor_id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"),
        start_date=datetime(2026, 2, 14, 0, 0, tzinfo=UTC),
        end_date=datetime(2026, 2, 15, 0, 0, tzinfo=UTC),
        encounter_id=UUID("550e8400-e29b-41d4-a716-446655440000"),
    )

    assert len(items) == 1
    assert items[0].resource_id == "550e8400-e29b-41d4-a716-446655440000"
