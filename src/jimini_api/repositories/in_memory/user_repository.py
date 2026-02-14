from __future__ import annotations

from jimini_api.models.user import User


class InMemoryUserRepository:
    def __init__(self, users: list[User]) -> None:
        self._by_key = {u.api_key: u for u in users}

    def get_by_api_key(self, api_key: str) -> User | None:
        return self._by_key.get(api_key)
