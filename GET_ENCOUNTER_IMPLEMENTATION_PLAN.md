# GET_ENCOUNTER_IMPLEMENTATION_PLAN.md

# JiminiHealth Take-Home — Deep Implementation Plan (Planning Only)

Scope: `GET /encounters/:encounterId` endpoint
Status: Planning only (no implementation in this document)
Reference baseline: `CONTRACT_FREEZE.md`, `IMPLEMENTATION_SPEC.md`, `IMPLEMENTATION_SKELETON.md`

---

## 1) API Contract (Exact)

### Endpoint
- `GET /encounters/<encounterId>`

### Headers
- `x-api-key` required

### Path Param
- `encounterId`: UUID string

### Responses
- `200 OK`: full encounter object
- `400 Bad Request`: invalid UUID format
- `401 Unauthorized`: missing/invalid API key
- `404 Not Found`: no encounter for that ID
- `500 Internal Server Error`: generic only

### Audit behavior
- On successful `200` only, append audit event:
  - `action = "encounter.read"`
  - `resourceType = "encounter"`
  - `resourceId = <encounterId>`
  - `actorId = authenticated user id`
  - `outcome = "success"`

---

## 2) Entity / Model Details

## Encounter (existing, reused)
No schema changes needed. Returned as full resource:
- `encounterId`
- `patientId`
- `providerId`
- `encounterDate`
- `encounterType`
- `clinicalData`
- `created_at`
- `updated_at`
- `created_by`

## AuditEvent (existing, reused)
Ensure read events are represented with:
- unique `auditId`
- current UTC `timestamp`
- `actorId` from auth middleware
- `action = encounter.read`
- `resourceId = encounterId`
- `outcome = success`

## Optional helper models (recommended)
- `GetEncounterPathParams` (Pydantic or utility parser)
  - field: `encounterId: UUID`
  - purpose: centralized path validation and consistent `400` details

---

## 3) Repository Contract Changes

## EncounterRepository
Add/confirm:
```python
def get_by_id(self, encounter_id: UUID) -> Encounter | None
```

Behavior:
- exact match by UUID
- no side effects
- deterministic O(n) in-memory (acceptable here)

## AuditRepository
Already has append; ensure service can append read events in same path.

---

## 4) Service-Layer Logic (Source of Truth)

### Signature
```python
def get_encounter(self, *, actor_id: UUID, encounter_id: UUID) -> Encounter
```

### Flow
1. Query encounter by id
2. If not found:
   - raise `ResourceNotFoundError` (`404`)
3. Build `AuditEvent` for read success
4. Append audit event
5. Return encounter

### Atomicity decision for read + audit
For this endpoint, encounter read must succeed to return `200`; audit append is required by contract for successful read.

Recommended policy:
- if audit append fails unexpectedly, return `500` (do not return `200` without required audit)
- rationale: preserves audit integrity for HIPAA-style access tracking

---

## 5) Route-Layer Implementation Details

### Handler responsibilities only
- auth decorator
- parse/validate path UUID
- call service
- map entity -> response schema
- return JSON + status

### Path validation options
1. Flask converter `<uuid:encounter_id>` (clean, early validation)
2. Manual parse with `UUID(encounter_id)` and explicit envelope

Recommendation: use manual parse if precise custom `400 VALIDATION_ERROR` details are needed with `field = "encounterId"`.

---

## 6) Error Taxonomy & Mapping

### New domain exception
- `ResourceNotFoundError`:
  - `code = "NOT_FOUND"`
  - `message = "Encounter not found"`
  - `status_code = 404`

### Mapping table
- invalid UUID parse -> `RequestValidationError` -> `400`
- auth failures -> `AuthenticationError` -> `401`
- missing encounter -> `ResourceNotFoundError` -> `404`
- unexpected exceptions -> `InternalServerError` -> `500`

### Error response shape (always)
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

### Log safe fields
- request id
- method/path template
- actor id
- encounter id
- status code
- latency

### Never log
- API key value
- raw payload/headers
- clinicalData
- patientId in error context

### Important nuance
Even though response includes PHI fields by design, logs still must not include them.

---

## 8) Detailed Test Cases

## Suite A — Happy path read + audit
1. Seed one encounter
2. GET by valid ID with valid auth
3. Assert:
   - `200`
   - returned `encounterId` matches
   - expected fields present
4. Assert audit repository gained one record:
   - `action == "encounter.read"`
   - `resourceId == encounterId`
   - `actorId == authenticated user`

## Suite B — Not found
1. Use random valid UUID not seeded
2. GET with valid auth
3. Assert:
   - `404`
   - code `NOT_FOUND`
4. Assert no success read audit was appended

## Suite C — Invalid ID format
1. GET `/encounters/not-a-uuid`
2. Assert:
   - `400`
   - code `VALIDATION_ERROR`
   - details include field `encounterId`

## Suite D — Auth failures
1. Missing key -> `401`
2. Invalid key -> `401`
3. Envelope code `UNAUTHORIZED`

## Suite E — Audit append failure safety
1. Mock audit append to raise
2. GET seeded encounter
3. Assert:
   - `500 INTERNAL_ERROR`
   - no PHI leakage in response/log

---

## 9) File-Level Change Plan (When Coding Starts)

- `src/jimini_api/repositories/interfaces.py`
  - add/confirm `get_by_id`
- `src/jimini_api/repositories/in_memory/encounter_repository.py`
  - implement `get_by_id`
- `src/jimini_api/core/errors.py`
  - add `ResourceNotFoundError`
- `src/jimini_api/services/encounter_service.py`
  - add `get_encounter(...)`
- `src/jimini_api/api/encounters.py`
  - add `GET /encounters/<encounterId>` handler
- `tests/test_encounters_get_by_id.py` (or extend existing test file)
  - add suites A–E

---

## 10) Done Criteria for This Endpoint

- Route returns contract-correct responses
- `404` and `400` clearly differentiated
- Read audit events written correctly on success
- No security/PHI leakage in logs/errors
- All tests + `ruff` + `mypy` pass
