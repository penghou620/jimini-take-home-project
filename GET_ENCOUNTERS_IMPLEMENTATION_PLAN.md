# GET_ENCOUNTERS_IMPLEMENTATION_PLAN.md

# JiminiHealth Take-Home — Deep Implementation Plan (Planning Only)

Scope: `GET /encounters` endpoint (list + filtering)
Status: Planning only (no implementation in this document)
Reference baseline: `CONTRACT_FREEZE.md`, `IMPLEMENTATION_SPEC.md`, `IMPLEMENTATION_SKELETON.md`

---

## 1) API Contract (Exact)

### Endpoint
- `GET /encounters`

### Headers
- `x-api-key` required

### Query Params (all optional)
- `providerId`: UUID
- `patientId`: UUID (PHI — allowed in response data, never in logs)
- `startDate`: ISO-8601 datetime
- `endDate`: ISO-8601 datetime

### Filter Semantics (frozen)
- All supplied filters combine with **AND** semantics.
- Date filtering is inclusive against `encounterDate`:
  - only `startDate` -> `encounterDate >= startDate`
  - only `endDate` -> `encounterDate <= endDate`
  - both -> `startDate <= encounterDate <= endDate`
- If both dates provided and `startDate > endDate` -> `400 VALIDATION_ERROR`.

### Success Response
- `200 OK`
```json
{
  "items": [/* encounter objects */],
  "count": 2
}
```

### Error Responses
- `400 Bad Request`: invalid UUID/date, invalid date range
- `401 Unauthorized`: missing/invalid API key
- `500 Internal Server Error`: generic only

### Audit behavior
- On successful `200`, append one audit event:
  - `action = "encounter.list"`
  - `resourceType = "encounter"`
  - `resourceId = null` (list-level action)
  - `actorId = authenticated user id`
  - `outcome = "success"`

---

## 2) Input Parsing & Validation Strategy

### Suggested request model
`ListEncountersQueryParams` (Pydantic or equivalent parser)
- `providerId: UUID | None`
- `patientId: UUID | None`
- `startDate: datetime | None`
- `endDate: datetime | None`

### Validation rules
1. UUID params must parse as RFC-4122 UUIDs.
2. Date params must parse as ISO-8601 datetimes.
3. If both dates exist, enforce `startDate <= endDate`.
4. Emit field-level error details in standard envelope.

### Error detail guidance
- `field`: one of `providerId`, `patientId`, `startDate`, `endDate`
- `reason`: stable concise message (`invalid_uuid`, `invalid_datetime`, `start_after_end`)

---

## 3) Repository Contract Changes

## EncounterRepository
Add/confirm list-filter capability:
```python
def list_filtered(
    self,
    *,
    provider_id: UUID | None = None,
    patient_id: UUID | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> list[Encounter]
```

Behavior:
- deterministic filtering with AND semantics
- inclusive date boundaries
- stable deterministic ordering (recommended: `encounterDate ASC`, tie-breaker `encounterId ASC`)
- no side effects

## AuditRepository
No interface expansion required if generic `append()` already exists.

---

## 4) Service-Layer Logic (Source of Truth)

### Signature
```python
def list_encounters(
    self,
    *,
    actor_id: UUID,
    provider_id: UUID | None = None,
    patient_id: UUID | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> list[Encounter]
```

### Flow
1. Validate date-order invariant (`start <= end` when both present).
2. Query repository with normalized filters.
3. Append `encounter.list` audit event for successful request.
4. Return encounter list.

### Failure policy
- Validation failures -> domain validation error (`400`).
- Unexpected repository/audit failure -> `500` generic response.
- If list succeeds but audit append fails, return `500` (audit integrity requirement).

---

## 5) Route-Layer Responsibilities

Handler should only:
1. enforce auth
2. parse query params into validated model
3. call service
4. serialize response
5. return `{items, count}`

Avoid placing filtering business logic directly in route.

---

## 6) Error Taxonomy & Mapping

### Required mappings
- invalid UUID/date parse -> `RequestValidationError` -> `400`
- `startDate > endDate` -> `RequestValidationError` -> `400`
- auth failures -> `AuthenticationError` -> `401`
- unhandled exceptions -> `InternalServerError` -> `500`

### Envelope shape (always)
```json
{
  "error": {
    "code": "...",
    "message": "...",
    "details": [ ... ]
  }
}
```

---

## 7) Logging & PHI Controls (Endpoint-Specific)

### Safe to log
- request id
- route template
- actor id
- filter presence flags (e.g., `has_patient_filter=true`)
- status code
- latency
- result count

### Must not log
- `patientId` raw value
- any patient-identifying fields from `clinicalData`
- API key value
- raw headers

### Practical rule
For patient filter, log boolean presence rather than actual UUID.

---

## 8) Detailed Test Plan (Planning)

## Suite A — provider/date/patient filter correctness
1. Seed encounters across multiple providers, patients, dates.
2. Filter by `providerId` only -> exact expected subset.
3. Filter by `patientId` only -> exact expected subset.
4. Filter by date window only -> inclusive boundaries verified.
5. Combine filters -> AND semantics verified.

## Suite B — validation failures
1. `providerId=not-a-uuid` -> `400` field detail.
2. `patientId=not-a-uuid` -> `400` field detail.
3. `startDate=bad` or `endDate=bad` -> `400`.
4. `startDate > endDate` -> `400` with deterministic error reason.

## Suite C — auth + audit + response shape
1. Missing API key -> `401`.
2. Invalid API key -> `401`.
3. Valid request -> `200` with `{items, count}` consistency (`count == len(items)`).
4. Successful request appends exactly one `encounter.list` audit record.

## Suite D — audit failure safety
1. Mock audit append failure on otherwise valid query.
2. Assert `500` generic envelope.
3. Assert response/logs contain no PHI.

---

## 9) File-Level Change Plan (When Coding Starts)

- `src/jimini_api/api/encounters.py`
  - add `GET /encounters` handler
- `src/jimini_api/schemas/encounters.py`
  - add query-param and response schemas for list
- `src/jimini_api/services/encounter_service.py`
  - add `list_encounters(...)`
- `src/jimini_api/repositories/interfaces.py`
  - add/confirm `list_filtered(...)`
- `src/jimini_api/repositories/in_memory/encounter_repository.py`
  - implement deterministic filter method
- `tests/test_encounters_list.py` (or extend existing test module)
  - add suites A–D

---

## 10) Definition of Done for This Endpoint

- Contract-correct responses for valid/invalid filter combinations
- Deterministic, test-verified filtering semantics
- `401` enforcement for auth failures
- Successful list requests produce `encounter.list` audit records
- No PHI leakage in logs/errors
- Tests, lint, and type checks pass once implementation is executed
