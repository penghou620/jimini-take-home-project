from dataclasses import dataclass
from uuid import UUID


@dataclass(slots=True, frozen=True)
class User:
    id: UUID
    api_key: str
