# IMPLEMENTATION_SKELETON.md

# JiminiHealth Take-Home — Method Signatures & Class Skeleton Map

Purpose: ultra implementation-ready blueprint for Assignment 1, focused on `POST /encounters` first while preserving extension points for the remaining frozen endpoints.

Reference docs:
- `CONTRACT_FREEZE.md`
- `IMPLEMENTATION_SPEC.md`

---

## 1) Suggested Package/Module Layout

```text
src/jimini_api/
  app.py
  api/
    routes/
      encounters.py
      audit.py
    middleware/
      auth.py
      request_context.py
  core/
    config.py
    errors.py
    error_handlers.py
    logging.py
    clock.py
    ids.py
  schemas/
    common.py
    encounters.py
    audit.py
  models/
    encounter.py
    audit_event.py
    user.py
  repositories/
    interfaces.py
    in_memory/
      encounter_repository.py
      audit_repository.py
      user_repository.py
      uow.py
  services/
    encounter_service.py
    audit_service.py

tests/
  conftest.py
  test_health.py
  test_encounters_post.py
  test_encounters_filters.py
  test_security_logging.py
```

---

## 2) Core Constants & Type Aliases

Create in `core/errors.py` and/or `schemas/common.py`.

```python
ErrorCode = Literal[
    "VALIDATION_ERROR",
    "UNAUTHORIZED",
    "NOT_FOUND",
    "DUPLICATE_ENCOUNTER",
    "INTERNAL_ERROR",
]

EncounterAction = Literal[
    "encounter.create",
    "encounter.update",
    "encounter.read",
    "encounter.list",
]
```

---

## 3) Model Skeletons (Domain/Internal)

File: `models/encounter.py`

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum
from typing import Any
from uuid import UUID


class EncounterType(StrEnum):
    INITIAL_ASSESSMENT = "initial_assessment"
    FOLLOW_UP = "follow_up"
    TREATMENT_SESSION = "treatment_session"


@dataclass(slots=True)
class Encounter:
    encounter_id: UUID
    patient_id: UUID
    provider_id: UUID
    encounter_date: datetime
    encounter_type: EncounterType
    clinical_data: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: UUID
```

File: `models/audit_event.py`

```python
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Literal
from uuid import UUID


@dataclass(slots=True)
class AuditEvent:
    audit_id: UUID
    timestamp: datetime
    actor_id: UUID
    action: Literal["encounter.create", "encounter.update", "encounter.read", "encounter.list"]
    resource_type: Literal["encounter"]
    resource_id: str
    outcome: Literal["success", "failure"]
    changes: dict[str, dict[str, Any]] | None = None
```

File: `models/user.py`

```python
from dataclasses import dataclass
from uuid import UUID


@dataclass(slots=True)
class User:
    id: UUID
    api_key: str
```

---

## 4) API Schemas (Pydantic)

File: `schemas/common.py`

```python
from pydantic import BaseModel


class ErrorDetail(BaseModel):
    field: str
    issue: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[ErrorDetail] | None = None


class ErrorEnvelope(BaseModel):
    error: ErrorBody
```

File: `schemas/encounters.py`

```python
from __future__ import annotations

from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class CreateEncounterRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    patientId: UUID
    providerId: UUID
    encounterDate: datetime
    encounterType: str
    clinicalData: dict[str, Any]


class EncounterResponse(BaseModel):
    encounterId: UUID
    patientId: UUID
    providerId: UUID
    encounterDate: datetime
    encounterType: str
    clinicalData: dict[str, Any]
    created_at: datetime
    updated_at: datetime
    created_by: UUID


class EncounterListResponse(BaseModel):
    items: list[EncounterResponse]
    count: int = Field(ge=0)
```

File: `schemas/audit.py`

```python
from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, Field


class AuditEventResponse(BaseModel):
    auditId: UUID
    timestamp: datetime
    actorId: UUID
    action: str
    resourceType: str
    resourceId: str
    outcome: str


class AuditListResponse(BaseModel):
    items: list[AuditEventResponse]
    count: int = Field(ge=0)
```

---

## 5) Repository Interfaces (Protocols)

File: `repositories/interfaces.py`

```python
from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from jimini_api.models.audit_event import AuditEvent
from jimini_api.models.encounter import Encounter, EncounterType
from jimini_api.models.user import User


class EncounterRepository(Protocol):
    def create(self, encounter: Encounter) -> Encounter: ...

    def get_by_id(self, encounter_id: UUID) -> Encounter | None: ...

    def list_filtered(
        self,
        *,
        provider_id: UUID | None,
        patient_id: UUID | None,
        start_date: datetime | None,
        end_date: datetime | None,
    ) -> list[Encounter]: ...

    def find_duplicate(
        self,
        *,
        patient_id: UUID,
        provider_id: UUID,
        encounter_date: datetime,
        encounter_type: EncounterType,
    ) -> Encounter | None: ...


class AuditRepository(Protocol):
    def append(self, event: AuditEvent) -> AuditEvent: ...

    def list_filtered(
        self,
        *,
        start_date: datetime | None,
        end_date: datetime | None,
        encounter_id: UUID | None,
    ) -> list[AuditEvent]: ...


class UserRepository(Protocol):
    def get_by_api_key(self, api_key: str) -> User | None: ...


class UnitOfWork(Protocol):
    encounter_repo: EncounterRepository
    audit_repo: AuditRepository

    def begin(self) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
```

---

## 6) In-Memory Skeletons

File: `repositories/in_memory/uow.py`

```python
class InMemoryUnitOfWork:
    def __init__(self, encounter_repo, audit_repo) -> None: ...

    def begin(self) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
```

File: `repositories/in_memory/encounter_repository.py`

```python
class InMemoryEncounterRepository:
    def __init__(self) -> None: ...

    def create(self, encounter): ...

    def get_by_id(self, encounter_id): ...

    def list_filtered(self, *, provider_id, patient_id, start_date, end_date): ...

    def find_duplicate(self, *, patient_id, provider_id, encounter_date, encounter_type): ...
```

File: `repositories/in_memory/audit_repository.py`

```python
class InMemoryAuditRepository:
    def __init__(self) -> None: ...

    def append(self, event): ...

    def list_filtered(self, *, start_date, end_date, encounter_id): ...
```

File: `repositories/in_memory/user_repository.py`

```python
class InMemoryUserRepository:
    def __init__(self, users): ...

    def get_by_api_key(self, api_key): ...
```

---

## 7) Service Signatures

File: `services/encounter_service.py`

```python
from uuid import UUID

from jimini_api.schemas.encounters import CreateEncounterRequest
from jimini_api.models.encounter import Encounter


class EncounterService:
    def __init__(self, uow, clock, id_gen) -> None: ...

    def create_encounter(self, *, actor_id: UUID, payload: CreateEncounterRequest) -> Encounter:
        """Atomic: create encounter + audit event."""

    def get_encounter(self, *, actor_id: UUID, encounter_id: UUID) -> Encounter:
        """Read encounter + append encounter.read audit event."""

    def list_encounters(
        self,
        *,
        actor_id: UUID,
        provider_id,
        patient_id,
        start_date,
        end_date,
    ) -> list[Encounter]:
        """List/filter + append encounter.list audit event."""
```

File: `services/audit_service.py`

```python
class AuditService:
    def __init__(self, audit_repo) -> None: ...

    def list_audit_events(self, *, start_date, end_date, encounter_id): ...
```

---

## 8) Error Classes + Mapper Skeleton

File: `core/errors.py`

```python
class AppError(Exception):
    code: str
    message: str
    details: list[dict] | None
    status_code: int


class AuthenticationError(AppError): ...
class RequestValidationError(AppError): ...
class DuplicateEncounterError(AppError): ...
class ResourceNotFoundError(AppError): ...
class RepositoryError(AppError): ...
class InternalServerError(AppError): ...
```

File: `core/error_handlers.py`

```python
def register_error_handlers(app) -> None:
    ...


def to_error_envelope(err: AppError) -> dict:
    ...
```

---

## 9) Auth Middleware Skeleton

File: `api/middleware/auth.py`

```python
from functools import wraps


def require_api_key(user_repo):
    def decorator(view_fn):
        @wraps(view_fn)
        def wrapper(*args, **kwargs):
            """
            1) read x-api-key
            2) validate user
            3) attach actor_id to request context
            4) call view
            """
            ...

        return wrapper

    return decorator
```

---

## 10) Logging Skeleton

File: `core/logging.py`

```python
def configure_logging() -> None:
    ...


def redact_payload(value):
    """Recursive redaction utility."""
    ...


def log_request_start(request_id: str, method: str, path: str) -> None:
    ...


def log_request_end(request_id: str, status_code: int, latency_ms: int, **safe_meta) -> None:
    ...


def log_exception(request_id: str, err: Exception, **safe_meta) -> None:
    ...
```

---

## 11) Route Skeletons

File: `api/routes/encounters.py`

```python
from flask import Blueprint

bp = Blueprint("encounters", __name__)


@bp.post("/encounters")
def create_encounter_route():
    """
    - Auth decorator applied
    - Parse body to CreateEncounterRequest
    - Call EncounterService.create_encounter
    - Map to EncounterResponse
    - Return 201
    """
    ...


@bp.get("/encounters/<uuid:encounter_id>")
def get_encounter_route(encounter_id):
    ...


@bp.get("/encounters")
def list_encounters_route():
    ...
```

File: `api/routes/audit.py`

```python
from flask import Blueprint

bp = Blueprint("audit", __name__)


@bp.get("/audit/encounters")
def list_audit_route():
    ...
```

---

## 12) App Factory Skeleton

File: `app.py`

```python
def create_app(config_overrides: dict | None = None):
    """
    - load config
    - configure logging
    - initialize repositories/services
    - register blueprints
    - register error handlers
    - register /health
    """
    ...
```

---

## 13) Test Skeleton Map

File: `tests/conftest.py`

```python
import pytest


@pytest.fixture
def app():
    ...


@pytest.fixture
def client(app):
    ...


@pytest.fixture
def api_key() -> str:
    ...


@pytest.fixture
def auth_headers(api_key):
    return {"x-api-key": api_key}
```

File: `tests/test_encounters_post.py`

```python
def test_post_encounter_validation_errors(client, auth_headers): ...


def test_post_encounter_success_returns_201_and_metadata(client, auth_headers): ...


def test_post_encounter_duplicate_returns_409(client, auth_headers): ...
```

File: `tests/test_encounters_filters.py`

```python
def test_get_encounters_filter_by_provider_and_date(client, auth_headers): ...


def test_get_encounters_invalid_date_range_returns_400(client, auth_headers): ...
```

File: `tests/test_security_logging.py`

```python
def test_missing_api_key_returns_401(client): ...


def test_invalid_api_key_returns_401(client): ...


def test_error_and_logs_do_not_leak_phi_or_secrets(client, auth_headers, caplog): ...
```

---

## 14) DTO/Mapper Function Signatures

Create in `services/encounter_service.py` or dedicated mapper module.

```python
def to_encounter_entity(actor_id, payload, *, encounter_id, now_utc): ...


def to_audit_create_event(actor_id, encounter_id, *, audit_id, now_utc): ...


def to_encounter_response(encounter): ...
```

---

## 15) Utility Signatures

File: `core/clock.py`

```python
from datetime import datetime, timezone


def utcnow() -> datetime:
    return datetime.now(timezone.utc)
```

File: `core/ids.py`

```python
from uuid import uuid4


def new_uuid():
    return uuid4()
```

---

## 16) Acceptance Checklist (Implementation-Ready)

- [ ] All classes/modules above created with exact signatures
- [ ] `POST /encounters` happy/invalid/duplicate paths wired
- [ ] Atomic write behavior implemented in service + UoW
- [ ] Standard error envelope returned from all failures
- [ ] Logging redaction utility integrated into request/error paths
- [ ] Critical test suites scaffolded and passing

---

## 17) Notes for Fast Execution

1. Implement only POST path first end-to-end (route/service/repo/test)
2. Reuse skeleton methods for GET/list/audit next
3. Keep mappers pure and side-effect free for easy unit tests
4. Keep Flask handlers thin; all rules belong in service layer
5. Use dependency injection for repos/clock/id generator to simplify tests
