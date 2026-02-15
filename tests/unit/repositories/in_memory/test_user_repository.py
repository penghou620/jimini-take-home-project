from __future__ import annotations

from uuid import UUID

import pytest

from jimini_api.models.user import User
from jimini_api.repositories.in_memory.user_repository import InMemoryUserRepository


@pytest.mark.unit
def test_get_by_api_key_returns_matching_user() -> None:
    user = User(id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"), api_key="secret")
    repo = InMemoryUserRepository(users=[user])

    assert repo.get_by_api_key("secret") == user
    assert repo.get_by_api_key("missing") is None
