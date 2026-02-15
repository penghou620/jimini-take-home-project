from __future__ import annotations

from datetime import UTC, datetime
from uuid import UUID, uuid4

import pytest

from jimini_api.models.encounter import EncounterType
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from tests.fixtures.builders import build_encounter


@pytest.mark.unit
def test_create_and_get_by_id() -> None:
    repo = InMemoryEncounterRepository()
    encounter = build_encounter()

    repo.create(encounter)

    assert repo.get_by_id(encounter.encounter_id) == encounter
    assert repo.get_by_id(uuid4()) is None


@pytest.mark.unit
def test_list_filtered_provider_and_patient_and_dates() -> None:
    repo = InMemoryEncounterRepository()
    provider_a = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1")
    provider_b = UUID("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbb2")
    patient_a = UUID("11111111-1111-4111-8111-111111111111")
    patient_b = UUID("22222222-2222-4222-8222-222222222222")

    repo.create(
        build_encounter(
            provider_id=provider_a,
            patient_id=patient_a,
            encounter_date=datetime(2026, 2, 14, 10, 0, tzinfo=UTC),
        )
    )
    repo.create(
        build_encounter(
            provider_id=provider_a,
            patient_id=patient_b,
            encounter_date=datetime(2026, 2, 15, 10, 0, tzinfo=UTC),
        )
    )
    repo.create(
        build_encounter(
            provider_id=provider_b,
            patient_id=patient_a,
            encounter_date=datetime(2026, 2, 16, 10, 0, tzinfo=UTC),
        )
    )

    provider_filtered = repo.list_filtered(provider_id=provider_a)
    assert len(provider_filtered) == 2

    combined_filtered = repo.list_filtered(
        provider_id=provider_a,
        patient_id=patient_a,
        start_date=datetime(2026, 2, 14, 0, 0, tzinfo=UTC),
        end_date=datetime(2026, 2, 14, 23, 59, tzinfo=UTC),
    )
    assert len(combined_filtered) == 1


@pytest.mark.unit
def test_list_filtered_returns_stable_sorted_order() -> None:
    repo = InMemoryEncounterRepository()
    dt = datetime(2026, 2, 14, 10, 0, tzinfo=UTC)
    high_id = UUID("ffffffff-ffff-4fff-8fff-ffffffffffff")
    low_id = UUID("00000000-0000-4000-8000-000000000000")

    repo.create(build_encounter(encounter_id=high_id, encounter_date=dt))
    repo.create(build_encounter(encounter_id=low_id, encounter_date=dt))

    items = repo.list_filtered()

    assert [item.encounter_id for item in items] == [low_id, high_id]


@pytest.mark.unit
def test_find_duplicate_exact_match() -> None:
    repo = InMemoryEncounterRepository()
    patient_id = UUID("11111111-1111-4111-8111-111111111111")
    provider_id = UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaa1")
    encounter_date = datetime(2026, 2, 14, 10, 0, tzinfo=UTC)

    encounter = build_encounter(
        patient_id=patient_id,
        provider_id=provider_id,
        encounter_date=encounter_date,
        encounter_type=EncounterType.FOLLOW_UP,
    )
    repo.create(encounter)

    duplicate = repo.find_duplicate(
        patient_id=patient_id,
        provider_id=provider_id,
        encounter_date=encounter_date,
        encounter_type=EncounterType.FOLLOW_UP,
    )
    assert duplicate is not None

    non_duplicate = repo.find_duplicate(
        patient_id=patient_id,
        provider_id=provider_id,
        encounter_date=encounter_date,
        encounter_type=EncounterType.INITIAL_ASSESSMENT,
    )
    assert non_duplicate is None
