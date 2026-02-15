from __future__ import annotations

from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from jimini_api.schemas.encounters import CreateEncounterRequest, ListEncountersQueryParams


@pytest.mark.unit
def test_create_encounter_request_rejects_naive_datetime() -> None:
    with pytest.raises(ValidationError):
        CreateEncounterRequest(
            patientId="550e8400-e29b-41d4-a716-446655440000",
            providerId="8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
            encounterDate=datetime(2026, 2, 14, 14, 0),
            encounterType="initial_assessment",
            clinicalData={"notes": "ok"},
        )


@pytest.mark.unit
def test_create_encounter_request_forbids_extra_fields() -> None:
    with pytest.raises(ValidationError):
        CreateEncounterRequest(
            patientId="550e8400-e29b-41d4-a716-446655440000",
            providerId="8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
            encounterDate=datetime(2026, 2, 14, 14, 0, tzinfo=UTC),
            encounterType="initial_assessment",
            clinicalData={"notes": "ok"},
            unexpected="value",
        )


@pytest.mark.unit
def test_list_encounters_query_params_rejects_invalid_range() -> None:
    with pytest.raises(ValidationError):
        ListEncountersQueryParams(
            startDate=datetime(2026, 2, 20, 0, 0, tzinfo=UTC),
            endDate=datetime(2026, 2, 14, 0, 0, tzinfo=UTC),
        )
