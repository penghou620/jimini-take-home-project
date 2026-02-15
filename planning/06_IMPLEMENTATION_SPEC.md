# IMPLEMENTATION_SPEC.md

# JiminiHealth Take-Home — Implementation Spec (Assignment 1)

Status: Planning complete (no implementation in this document)
Scope focus: `POST /encounters` with detailed implementation guidance for entities, models, logic, errors, and tests.
Reference baseline: `CONTRACT_FREEZE.md`

---

## 1) Objective
Implement `POST /encounters` in a way that is:
- Contract-accurate
- HIPAA-conscious (PHI-safe logs and errors)
- Testable and deterministic
- Storage-agnostic through repository abstractions

This spec is implementation-ready and intended to reduce ambiguity before coding.

---

## 2) Endpoint Contract (Frozen Behavior)

### Route
- `POST /encounters`

### Required Header
- `x-api-key: <key>`

### Request Body
```json
{
  "patientId": "550e8400-e29b-41d4-a716-446655440000",
  "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
  "encounterDate": "2026-02-14T14:00:00.000Z",
  "encounterType": "initial_assessment",
  "clinicalData": {
    "notes": "Patient reports improved sleep",
    "assessment": { "phq9": 7 }
  }
}
```

### Validation Rules
- `patientId`: valid UUID string
- `providerId`: valid UUID string
- `encounterDate`: valid ISO-8601 timestamp
- `encounterType`: one of:
  - `initial_assessment`
  - `follow_up`
  - `treatment_session`
- `clinicalData`: required JSON object

### Duplicate Rule
Reject with `409 Conflict` if a record already exists for:
`(patientId, providerId, encounterDate, encounterType)`

### Success Response
- Status: `201 Created`
- Body includes generated `encounterId`, `created_at`, `updated_at`, `created_by`

### Atomicity Requirement
`encounter` create and `encounter.create` audit append must succeed or fail together.

---

## 3) Data Model Specification

## 3.1 Domain Entities (Internal)

### EncounterType (Enum)
- `initial_assessment`
- `follow_up`
- `treatment_session`

### Encounter
- `encounter_id: UUID`
- `patient_id: UUID` (PHI)
- `provider_id: UUID`
- `encounter_date: datetime` (UTC normalized)
- `encounter_type: EncounterType`
- `clinical_data: dict[str, Any]`
- `created_at: datetime`
- `updated_at: datetime`
- `created_by: UUID`

### User (Demo Auth Identity)
- `id: UUID`
- `api_key: str`

### AuditEvent
- `audit_id: UUID`
- `timestamp: datetime`
- `actor_id: UUID`
- `action: Literal["encounter.create", "encounter.update", "encounter.read", "encounter.list"]`
- `resource_type: Literal["encounter"]`
- `resource_id: str`
- `outcome: Literal["success", "failure"]`
- `changes: dict[str, dict[str, Any]] | None`

---

## 3.2 API Schemas (Pydantic)

### CreateEncounterRequest
- camelCase input fields
- strict UUID/date parsing
- `clinicalData` must be object (reject null/list/scalar)

### EncounterResponse
- camelCase output fields
- ISO-8601 output timestamps

### ErrorEnvelope
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [{"field": "encounterDate", "issue": "Invalid ISO-8601 timestamp"}]
  }
}
```

---

## 4) Architecture and Module Boundaries

## 4.1 Layered Flow
`HTTP Route -> Auth Middleware -> Schema Validation -> Service -> Repository -> Response Mapper`

## 4.2 Responsibilities
- **Route**: parse request and delegate
- **Auth middleware**: resolve actor from `x-api-key`
- **Service**: business rules, duplicate checks, atomic orchestration
- **Repositories**: data access only
- **Error mapper**: domain errors -> HTTP envelope
- **Logging module**: structured/sanitized logging

---

## 5) Service Logic Specification (`create_encounter`)

Proposed signature:
```python
def create_encounter(actor_id: UUID, payload: CreateEncounterRequest) -> Encounter:
    ...
```

Execution order:
1. Normalize `encounterDate` to canonical UTC datetime
2. Check duplicate using composite key fields
3. If duplicate exists, raise `DuplicateEncounterError`
4. Build encounter entity (`encounter_id`, timestamps, `created_by`)
5. Build audit entity (`encounter.create`, `outcome=success`)
6. Execute atomic write boundary:
   - persist encounter
   - append audit event
7. Return encounter entity

Failure behavior:
- If any write fails, no partial commit

---

## 6) Repository Contracts (Storage-Agnostic)

## 6.1 EncounterRepository
```python
class EncounterRepository(Protocol):
    def find_duplicate(
        self,
        patient_id: UUID,
        provider_id: UUID,
        encounter_date: datetime,
        encounter_type: str,
    ) -> Encounter | None: ...

    def create(self, encounter: Encounter) -> Encounter: ...
```

## 6.2 AuditRepository
```python
class AuditRepository(Protocol):
    def append(self, event: AuditEvent) -> AuditEvent: ...
```

## 6.3 Unit-of-Work / Transaction Boundary
```python
class UnitOfWork(Protocol):
    def begin(self) -> None: ...
    def commit(self) -> None: ...
    def rollback(self) -> None: ...
```

In-memory implementation strategy:
- Stage pending writes in temporary buffers
- Apply to main stores on commit
- Drop staged writes on rollback

---

## 7) Error Taxonomy and HTTP Mapping

## 7.1 Domain Exceptions
- `AuthenticationError`
- `RequestValidationError`
- `DuplicateEncounterError`
- `NotFoundError` (for other endpoints)
- `RepositoryError`
- `UnexpectedServiceError`

## 7.2 Mapping
- `400` -> `VALIDATION_ERROR`
- `401` -> `UNAUTHORIZED`
- `404` -> `NOT_FOUND`
- `409` -> `DUPLICATE_ENCOUNTER`
- `500` -> `INTERNAL_ERROR`

## 7.3 Response Safety Rules
- No stack traces in client responses
- No PHI/secrets in error details
- `details[]` only for actionable contract violations

---

## 8) Authentication Specification

Middleware behavior:
1. Extract `x-api-key`
2. If missing -> raise `AuthenticationError`
3. Lookup user by API key in seeded user store
4. If not found -> raise `AuthenticationError`
5. Attach authenticated actor ID to request context

Output of successful auth:
- `actor_id: UUID`

---

## 9) Logging & Redaction Specification

## 9.1 Allowed Request Log Fields
- `request_id`
- `method`
- `path`
- `status_code`
- `latency_ms`
- `actor_id` (optional)
- `encounter_id` (post-create)

## 9.2 Never Log
- Request/response raw body
- `patientId`
- `clinicalData`
- API keys or auth header values

## 9.3 Redaction Utility
- Recursive sanitizer for dict/list payloads
- Sensitive keys (case-insensitive partial/key-match policy):
  - `patientId`, `name`, `firstName`, `lastName`, `dob`, `ssn`, `api_key`, `authorization`
- Replacement value: `[REDACTED]`

## 9.4 Error Logging
- Log exception class + request metadata only
- Attach sanitized context
- Preserve internal stack trace only in internal logs (never in API response)

---

## 10) Determinism Rules

- Datetimes normalized to UTC before dedupe comparison
- UUID generation strategy deterministic in tests (fixture/mocking allowed)
- Sorting behavior for list endpoints deterministic (e.g., `encounterDate DESC`, then `encounterId ASC`) once implemented

---

## 11) Test Specification (Critical Suites)

Constraint: keep to the frozen “3 critical tests,” with sub-cases inside each suite.

## Test Suite 1 — POST validation + create + duplicate

### Cases
1. Invalid `patientId` UUID -> `400` with field detail
2. Invalid `encounterType` -> `400`
3. Missing `clinicalData` -> `400`
4. Valid payload -> `201` and response contains:
   - non-empty `encounterId`
   - `created_by` from auth actor
   - `created_at == updated_at`
5. Same composite key posted twice -> second returns `409`

### Assertions
- Error envelope shape is consistent
- No PHI in error messages

## Test Suite 2 — filtering determinism (`GET /encounters`)

### Cases
1. Seed multiple encounters with different providers/dates
2. Filter by `providerId` -> exact expected subset
3. Filter by date range -> exact expected subset (inclusive boundaries)
4. Invalid range (`startDate > endDate`) -> `400`

### Assertions
- AND semantics across filters
- Stable result order and count

## Test Suite 3 — security and PHI leakage controls

### Cases
1. Missing `x-api-key` -> `401`
2. Invalid `x-api-key` -> `401`
3. Forced handled error path -> verify:
   - API response excludes PHI and internals
   - logs exclude `patientId` and API key

### Assertions
- `401` uses standard envelope
- logs contain safe metadata only

---

## 12) Suggested File Map for Implementation

- `src/jimini_api/api/routes/encounters.py`
- `src/jimini_api/schemas/encounters.py`
- `src/jimini_api/services/encounter_service.py`
- `src/jimini_api/repositories/interfaces.py`
- `src/jimini_api/repositories/in_memory/encounters.py`
- `src/jimini_api/repositories/in_memory/audit.py`
- `src/jimini_api/core/auth.py`
- `src/jimini_api/core/errors.py`
- `src/jimini_api/core/logging.py`
- `tests/test_encounters_post.py`
- `tests/test_security_logging.py`
- `tests/test_encounters_list_filters.py`

---

## 13) Definition of Done (for POST phase)

- Endpoint behavior matches contract freeze
- Auth middleware enforced
- Duplicate rule enforced
- Atomic encounter + audit write behavior in place
- Error envelope consistent
- PHI-safe logging in request/error paths
- Test suites pass via `pytest`
- Lint/type checks pass via `ruff` and `mypy`

---

## 14) Open Decisions (must be finalized before coding)

1. Exact seeded user strategy (single key in env vs fixture list)
2. Date normalization canonical form (retain original string or serialize normalized UTC)
3. Duplicate check precision (datetime equality post-normalization)
4. Final list ordering rules for future `GET /encounters`
5. Common base exception structure and error code constants
