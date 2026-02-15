from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID

import pytest

from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from tests.fixtures.builders import build_audit_event


@pytest.mark.unit
def test_append_and_list_filtered_basic() -> None:
    repo = InMemoryAuditRepository()
    event = build_audit_event()

    repo.append(event)

    items = repo.list_filtered()
    assert len(items) == 1
    assert items[0] == event


@pytest.mark.unit
def test_list_filtered_by_date_and_encounter_id() -> None:
    repo = InMemoryAuditRepository()
    first = build_audit_event(
        timestamp=datetime(2026, 2, 14, 10, 0, tzinfo=UTC),
        resource_id="11111111-1111-4111-8111-111111111111",
    )
    second = build_audit_event(
        timestamp=datetime(2026, 2, 15, 10, 0, tzinfo=UTC),
        resource_id="22222222-2222-4222-8222-222222222222",
    )
    repo.append(first)
    repo.append(second)

    items = repo.list_filtered(
        start_date=datetime(2026, 2, 14, 12, 0, tzinfo=UTC),
        end_date=datetime(2026, 2, 16, 0, 0, tzinfo=UTC),
        encounter_id=UUID("22222222-2222-4222-8222-222222222222"),
    )
    assert len(items) == 1
    assert items[0].resource_id == "22222222-2222-4222-8222-222222222222"


@pytest.mark.unit
def test_list_filtered_skips_empty_resource_id() -> None:
    repo = InMemoryAuditRepository()
    repo.append(build_audit_event(resource_id=""))
    repo.append(build_audit_event(resource_id="11111111-1111-4111-8111-111111111111"))

    items = repo.list_filtered()
    assert len(items) == 1
    assert items[0].resource_id == "11111111-1111-4111-8111-111111111111"


@pytest.mark.unit
def test_list_filtered_sorts_by_timestamp_then_id() -> None:
    repo = InMemoryAuditRepository()
    ts = datetime(2026, 2, 14, 10, 0, tzinfo=UTC)
    high = build_audit_event(
        timestamp=ts,
        audit_id=UUID("ffffffff-ffff-4fff-8fff-ffffffffffff"),
    )
    low = build_audit_event(
        timestamp=ts,
        audit_id=UUID("00000000-0000-4000-8000-000000000000"),
    )
    repo.append(high)
    repo.append(low)

    items = repo.list_filtered()
    assert [item.audit_id for item in items] == [low.audit_id, high.audit_id]
