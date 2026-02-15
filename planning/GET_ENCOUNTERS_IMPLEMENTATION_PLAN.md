# GET_ENCOUNTERS_IMPLEMENTATION_PLAN.md

# JiminiHealth Take-Home — Deep Implementation Blueprint (Planning Only)

Scope: `GET /encounters` endpoint (list + filtering)
Status: **Planning/documentation only** (no runtime code changes in this document)
Reference baseline: `CONTRACT_FREEZE.md`, `IMPLEMENTATION_SPEC.md`, `IMPLEMENTATION_SKELETON.md`

---

## 1) API Contract (Exact, Executable Interpretation)

### 1.1 Endpoint
- `GET /encounters`

### 1.2 Auth
- Required header: `x-api-key`
- Missing/invalid key -> `401 UNAUTHORIZED`

### 1.3 Query Parameters
All optional:
- `providerId: UUID`
- `patientId: UUID` (PHI)
- `startDate: ISO-8601 datetime`
- `endDate: ISO-8601 datetime`

### 1.4 Filter Semantics (must be deterministic)
- Combine all present filters with **AND** logic.
- Date bounds are inclusive on `encounterDate`.
- Only `startDate`: `encounterDate >= startDate`
- Only `endDate`: `encounterDate <= endDate`
- Both: `startDate <= encounterDate <= endDate`
- If both provided and `startDate > endDate` -> `400 VALIDATION_ERROR`

### 1.5 Success Payload
`200 OK`
```json
{
  "items": [
    {
      "encounterId": "...",
      "patientId": "...",
      "providerId": "...",
      "encounterDate": "2026-02-14T10:00:00Z",
      "encounterType": "follow_up",
      "clinicalData": {},
      "created_at": "2026-02-14T10:00:00Z",
      "updated_at": "2026-02-14T10:00:00Z",
      "created_by": "..."
    }
  ],
  "count": 1
}
```

### 1.6 Error Payload (uniform)
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request",
    "details": [
      { "field": "providerId", "reason": "invalid_uuid" }
    ]
  }
}
```

### 1.7 Audit Requirement
On every successful `200`, append **one audit event per returned encounter**:
- `action = "encounter.read"`
- `resourceType = "encounter"`
- `resourceId = <returned encounterId>`
- `actorId = authenticated user ID`
- `outcome = "success"`

Behavioral rules:
- If 3 encounters are returned, append 3 audit events.
- If 0 encounters are returned, append 0 read audit events.

If audit append fails for an otherwise successful query, return `500` (do not emit `200` without required audit trail).

---

## 2) Entities, Models, and Schemas

## 2.1 Domain Entity (existing)
### `Encounter`
No schema changes required.

Required fields:
- `encounterId: UUID`
- `patientId: UUID`
- `providerId: UUID`
- `encounterDate: datetime`
- `encounterType: Enum[str]`
- `clinicalData: dict[str, Any]`
- `created_at: datetime`
- `updated_at: datetime`
- `created_by: UUID`

## 2.2 Audit Entity (existing)
### `AuditEvent`
No schema changes required.

Fields used here:
- `auditId: UUID`
- `timestamp: datetime`
- `actorId: UUID`
- `action: str` (`encounter.read`)
- `resourceType: str` (`encounter`)
- `resourceId: UUID` (specific returned `encounterId`)
- `outcome: str` (`success`)

## 2.3 New/Confirmed Request Model
### `ListEncountersQueryParams`
Purpose: strict parse + canonical validation.

Suggested shape:
```python
class ListEncountersQueryParams(BaseModel):
    providerId: UUID | None = None
    patientId: UUID | None = None
    startDate: datetime | None = None
    endDate: datetime | None = None

    @model_validator(mode="after")
    def validate_range(self):
        if self.startDate and self.endDate and self.startDate > self.endDate:
            raise ValueError("startDate must be <= endDate")
        return self
```

## 2.4 Response Model
### `ListEncountersResponse`
```python
class ListEncountersResponse(BaseModel):
    items: list[EncounterResponse]
    count: int
```

Invariant: `count == len(items)` always.

---

## 3) Repository Design and Data Access Logic

## 3.1 Interface Contract
In `repositories/interfaces.py`:
```python
def list_filtered(
    self,
    *,
    provider_id: UUID | None = None,
    patient_id: UUID | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> list[Encounter]:
    ...
```

## 3.2 In-Memory Implementation Rules
`InMemoryEncounterRepository.list_filtered(...)`:
1. Start from all encounter records.
2. Apply provider filter if present.
3. Apply patient filter if present.
4. Apply start/end date constraints if present.
5. Sort deterministically:
   - primary: `encounterDate ASC`
   - secondary: `encounterId ASC`
6. Return copied list (avoid caller mutating internal state).

### Why deterministic sort matters
- predictable tests
- stable reviewer behavior
- less flaky future pagination

## 3.3 Complexity
- In-memory expected O(n) filtering + O(n log n) sort.
- Acceptable for take-home constraints.

---

## 4) Service-Layer Business Logic (Authoritative Behavior)

## 4.1 Service Signature
```python
def list_encounters(
    self,
    *,
    actor_id: UUID,
    provider_id: UUID | None = None,
    patient_id: UUID | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
) -> list[Encounter]:
    ...
```

## 4.2 Service Flow (step-by-step)
1. Validate date-order invariant (`start <= end`) as defensive check.
2. Call repository `list_filtered(...)`.
3. For each returned encounter, build an audit event for read access.
4. Append all per-encounter audit events through audit repository.
5. Return filtered encounters.

## 4.3 Pseudocode
```python
def list_encounters(...):
    if start_date and end_date and start_date > end_date:
        raise RequestValidationError(field="startDate", reason="start_after_end")

    items = encounter_repo.list_filtered(
        provider_id=provider_id,
        patient_id=patient_id,
        start_date=start_date,
        end_date=end_date,
    )

    for encounter in items:
        event = AuditEvent(
            auditId=uuid4(),
            timestamp=utcnow(),
            actorId=actor_id,
            action="encounter.read",
            resourceType="encounter",
            resourceId=encounter.encounterId,
            outcome="success",
        )
        audit_repo.append(event)  # required for successful operation

    return items
```

## 4.4 Transaction/Atomicity policy
- For this scope, logical atomicity is required at API contract level:
  - If query succeeds but audit write fails -> endpoint returns `500`.
- Rationale: audit correctness is a compliance requirement, not optional telemetry.

---

## 5) Route-Layer Implementation Details

## 5.1 Handler Responsibilities Only
- enforce auth
- parse query params
- map parsing failures -> structured `400`
- call service
- serialize entities to response schema
- return JSON + status code

## 5.2 Flask-level extraction pattern
```python
raw = {
    "providerId": request.args.get("providerId"),
    "patientId": request.args.get("patientId"),
    "startDate": request.args.get("startDate"),
    "endDate": request.args.get("endDate"),
}
params = ListEncountersQueryParams.model_validate(raw)
```

## 5.3 Service invocation mapping
```python
items = encounter_service.list_encounters(
    actor_id=current_user.id,
    provider_id=params.providerId,
    patient_id=params.patientId,
    start_date=params.startDate,
    end_date=params.endDate,
)
```

## 5.4 Response construction
```python
payload = {
    "items": [EncounterResponse.model_validate(x).model_dump(mode="json") for x in items],
    "count": len(items),
}
return jsonify(payload), 200
```

---

## 6) Error Taxonomy, Codes, and Mapping

## 6.1 Error Classes Involved
- `AuthenticationError` -> `401`
- `RequestValidationError` -> `400`
- `InternalServerError` (or global fallback) -> `500`

## 6.2 Error Code Matrix
| Condition | HTTP | code | message |
|---|---:|---|---|
| Missing API key | 401 | `UNAUTHORIZED` | `Invalid or missing API key` |
| Invalid API key | 401 | `UNAUTHORIZED` | `Invalid or missing API key` |
| Bad UUID query param | 400 | `VALIDATION_ERROR` | `Invalid request` |
| Bad datetime query param | 400 | `VALIDATION_ERROR` | `Invalid request` |
| `startDate > endDate` | 400 | `VALIDATION_ERROR` | `Invalid request` |
| Unexpected failure | 500 | `INTERNAL_ERROR` | `An unexpected error occurred` |

## 6.3 Validation details schema
Per detail item:
- `field: str`
- `reason: str`

Example:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid request",
    "details": [
      { "field": "startDate", "reason": "start_after_end" }
    ]
  }
}
```

---

## 7) Logging and PHI Redaction Rules

## 7.1 Safe structured log fields
- `event="encounters.list"`
- `request_id`
- `actor_id`
- `status_code`
- `latency_ms`
- `count`
- `has_provider_filter` (bool)
- `has_patient_filter` (bool)
- `has_start_date` (bool)
- `has_end_date` (bool)

## 7.2 Forbidden fields in logs
- raw `patientId`
- API key values
- full headers
- `clinicalData`
- full exception traces returned to client

## 7.3 Error logging
- Keep internal logs diagnostic but redacted.
- Client-facing error always generic for `500`.

---

## 8) Test Strategy and Detailed Test Cases

Goal: cover behavior, contract, and security—not internal implementation details.

## 8.1 Suite A — Filter correctness and determinism
### Setup
Seed at least 5 encounters across:
- 2 providers
- 2 patients
- 4 distinct dates

### Cases
1. No filters -> all items returned in deterministic order.
2. `providerId` only -> correct subset.
3. `patientId` only -> correct subset.
4. `startDate` only -> lower-bound inclusive.
5. `endDate` only -> upper-bound inclusive.
6. Both date bounds -> inclusive range subset.
7. Combined provider + date -> AND semantics.
8. Combined patient + provider + date -> AND semantics.

### Assertions
- `count == len(items)`
- each returned item satisfies all active predicates
- output order matches sort rule

## 8.2 Suite B — Validation and input errors
1. `providerId=not-a-uuid` -> `400 VALIDATION_ERROR`, detail field `providerId`.
2. `patientId=not-a-uuid` -> `400`, detail field `patientId`.
3. malformed `startDate` -> `400`, detail field `startDate`.
4. malformed `endDate` -> `400`, detail field `endDate`.
5. `startDate > endDate` -> `400`, reason `start_after_end`.

## 8.3 Suite C — Auth enforcement
1. Missing `x-api-key` -> `401 UNAUTHORIZED`.
2. Invalid `x-api-key` -> `401 UNAUTHORIZED`.
3. Valid key + valid request -> not `401`.

## 8.4 Suite D — Audit behavior
1. Successful list request appends one audit event **per returned encounter**.
2. Each appended event has:
   - `action="encounter.read"`
   - `resourceType="encounter"`
   - `resourceId` equal to one returned `encounterId`
   - `actorId` equals authenticated user
3. Validation/auth failures should not append success audit events.

## 8.5 Suite E — Failure-path safety
1. Mock audit append to throw exception.
2. Valid filter request should return `500 INTERNAL_ERROR`.
3. Response must not include PHI or stack internals.

## 8.6 Example pytest table-driven shape
```python
@pytest.mark.parametrize(
    "query, expected_ids",
    [
        ({"providerId": P1}, [E1, E3]),
        ({"patientId": PT2}, [E2, E4]),
    ],
)
def test_list_filters(client, seed_data, query, expected_ids):
    ...
```

---

## 9) Implementation Tasks by File (Execution Checklist)

## 9.1 `src/jimini_api/schemas/encounters.py`
- Add `ListEncountersQueryParams`
- Add/confirm `ListEncountersResponse`

## 9.2 `src/jimini_api/repositories/interfaces.py`
- Add/confirm `list_filtered(...)`

## 9.3 `src/jimini_api/repositories/in_memory/encounter_repository.py`
- Implement deterministic filtering and ordering

## 9.4 `src/jimini_api/services/encounter_service.py`
- Add `list_encounters(...)`
- Add defensive range validation
- Add audit append integration

## 9.5 `src/jimini_api/api/encounters.py`
- Add `GET /encounters` route
- Parse/validate query params
- Call service and shape response

## 9.6 `tests/`
- Add/expand `test_encounters_list.py`
- Add auth + validation + audit + failure tests

---

## 10) Non-Goals / Guardrails

- No pagination implementation in this phase (unless explicitly promoted from beyond-spec to scope).
- No DB layer required now; preserve repository abstraction for future swap.
- No change to encounter response shape beyond frozen contract.

---

## 11) Definition of Done (for `GET /encounters`)

- Route exists and returns contract-correct payloads.
- All query filters behave per frozen semantics.
- Date validation and UUID validation produce structured `400` errors.
- Auth failures return standardized `401` envelope.
- Successful list operations generate required per-encounter `encounter.read` audit events.
- Failure paths do not leak PHI.
- Endpoint test suite passes deterministically.

---

## 12) Reviewer-Facing Notes (to include later in README)

- Chosen deterministic sort enables stable tests and future pagination.
- Audit-on-success policy is strict to preserve compliance semantics, with per-encounter read events for list responses.
- Patient filter is supported at API level while logs remain PHI-safe via redaction/presence logging.
