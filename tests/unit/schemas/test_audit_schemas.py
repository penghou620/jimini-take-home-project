from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from jimini_api.schemas.audit import ListAuditQueryParams


@pytest.mark.unit
def test_list_audit_query_params_rejects_naive_datetime() -> None:
    with pytest.raises(ValidationError):
        ListAuditQueryParams(startDate=datetime(2026, 2, 14, 10, 0))


@pytest.mark.unit
def test_list_audit_query_params_rejects_invalid_range() -> None:
    with pytest.raises(ValidationError):
        ListAuditQueryParams(
            startDate=datetime(2026, 2, 20, 0, 0, tzinfo=UTC),
            endDate=datetime(2026, 2, 14, 0, 0, tzinfo=UTC),
        )


@pytest.mark.unit
def test_list_audit_query_params_parses_encounter_id() -> None:
    params = ListAuditQueryParams(encounterId="550e8400-e29b-41d4-a716-446655440000")
    assert str(params.encounterId) == "550e8400-e29b-41d4-a716-446655440000"
