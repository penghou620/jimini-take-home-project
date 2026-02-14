# GET /audit/encounters — Deep Implementation Blueprint (Planning Only)

> Status: **Planning document only**. This file defines implementation details but does **not** include code changes.

---

## 1) Goal & Scope

Implement `GET /audit/encounters` as the compliance query endpoint for audit records produced by encounter operations.

### Primary objective
Expose a deterministic, validated, authenticated read API that answers:
- **Who** acted (`actorId`)
- **What** action occurred (`action`)
- **On what** resource (`resourceId`, `resourceType`)
- **When** (`timestamp`)
- **Result** (`outcome`)

### In-scope
- Authenticated route
- Query validation at API boundary
- Optional filtering by `startDate`, `endDate`, `encounterId`
- Stable ordering
- Consistent response envelope

### Out-of-scope (for this endpoint)
- Pagination (unless later re-frozen)
- Cross-resource audit querying beyond encounters
- Rich RBAC/claims-based authorization
- External SIEM integration

---

## 2) API Contract (Frozen Target)

### Route
- `GET /audit/encounters`

### Required headers
- `x-api-key: <token>`

### Query params (all optional)
- `startDate` — ISO-8601 datetime with timezone
- `endDate` — ISO-8601 datetime with timezone
- `encounterId` — UUID string

### Query semantics
- `startDate` only: include events where `timestamp >= startDate`
- `endDate` only: include events where `timestamp <= endDate`
- both: inclusive interval; reject if `startDate > endDate`
- `encounterId`: include events where `resourceId == encounterId`

### Success response: `200 OK`
```json
{
  "items": [
    {
      "auditId": "9c2220b0-b8e7-4f74-bb84-2c96fdb5fe04",
      "timestamp": "2026-02-14T14:02:00.000Z",
      "actorId": "f2c8b59d-b9ef-4206-8f80-6e8cdd50b4ea",
      "action": "encounter.read",
      "resourceType": "encounter",
      "resourceId": "3f7c2f4a-4d2e-4f93-b1f8-2a35f7fa2f11",
      "outcome": "success"
    }
  ],
  "count": 1
}
```

### Error responses
- `400 VALIDATION_ERROR` — malformed query values / invalid date range
- `401 UNAUTHORIZED` — missing/invalid API key
- `500 INTERNAL_ERROR` — unexpected server error (generic message)

Error payload stays on existing envelope:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [
      { "field": "encounterId", "issue": "Invalid UUID" }
    ]
  }
}
```

---

## 3) Entity & Model Definitions

## 3.1 Domain entity (already exists)
`AuditEvent` model represents stored audit records.

Expected fields:
- `audit_id: UUID`
- `timestamp: datetime` (timezone-aware, UTC normalized)
- `actor_id: UUID`
- `action: Literal["encounter.create", "encounter.update", "encounter.read", "encounter.list"]`
- `resource_type: Literal["encounter"]`
- `resource_id: str` (required, non-null, non-empty; UUID string or `"*"` for list-level events)
- `outcome: Literal["success", "failure"]`
- `changes: Optional[dict]`

## 3.2 API query model (new)
`ListAuditQueryParams` (Pydantic)

Fields:
- `startDate: datetime | None`
- `endDate: datetime | None`
- `encounterId: UUID | None`

Validation:
1. `startDate` and `endDate` must include timezone
2. if both provided, `startDate <= endDate`
3. forbid unknown query keys (`extra="forbid"`)

## 3.3 API response models (new)
`AuditEventResponse`:
- `auditId: UUID`
- `timestamp: datetime`
- `actorId: UUID`
- `action: str`
- `resourceType: str`
- `resourceId: str`
- `outcome: str`

`ListAuditResponse`:
- `items: list[AuditEventResponse]`
- `count: int`

Design choice: omit `changes` in list response unless explicitly needed; keeps payload concise and stable for take-home.

Additional invariant:
- `resourceId` is mandatory in every response item and must never be `null`.

---

## 4) Layered Architecture & Responsibilities

## 4.1 API layer (`api/audit.py`)
Responsibilities:
- authenticate via existing decorator
- parse query args into schema model
- convert Pydantic `ValidationError` into `RequestValidationError`
- invoke service
- serialize domain events to response schema
- return `(jsonify(body), 200)`

No business logic here beyond shape conversion and orchestration.

## 4.2 Service layer (`services/audit_service.py` recommended)
Responsibilities:
- perform business-level invariants (if not fully covered by schema)
- call repository filter methods
- enforce deterministic ordering contract (if repository does not)
- no Flask globals/context usage

Method signature (proposed):
```py
list_audit_events(
    *,
    actor_id: UUID,
    start_date: datetime | None,
    end_date: datetime | None,
    encounter_id: UUID | None,
) -> list[AuditEvent]
```

`actor_id` is included for future policy checks/audit-on-audit decisions; can be unused initially.

## 4.3 Repository interface (`repositories/interfaces.py`)
Extend `AuditRepository` with:
```py
def list_filtered(
    *,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    encounter_id: UUID | None = None,
) -> list[AuditEvent]: ...
```

## 4.4 In-memory repository implementation
In `repositories/in_memory/audit_repository.py`:
- iterate in-memory list
- apply filters with AND semantics
- compare timestamps in UTC-aware form
- if `encounter_id` provided, match exact `resource_id == str(encounter_id)`
- return sorted by `(timestamp, audit_id)` for stable deterministic output

Tie-break by `audit_id` prevents flaky ordering when timestamps collide.

---

## 5) Detailed Request Flow (Step-by-Step)

1. Request enters `GET /audit/encounters`.
2. `require_api_key` validates token and sets `g.actor_id`.
3. Route extracts raw query args (`startDate`, `endDate`, `encounterId`).
4. Route validates via `ListAuditQueryParams`.
   - On error: raise `RequestValidationError(details)`.
5. Route calls `AuditService.list_audit_events(...)`.
6. Service calls `audit_repo.list_filtered(...)`.
7. Repository filters and sorts in-memory events.
8. Service returns list of `AuditEvent`.
9. Route maps each domain record to `AuditEventResponse`.
10. Return `{"items": [...], "count": len(items)}` with `200`.

---

## 6) Filtering Logic Specification

Let event set be `E`.

Predicate per event `e`:
```text
matches(e) =
  (startDate is None or e.timestamp >= startDate)
  AND
  (endDate is None or e.timestamp <= endDate)
  AND
  (encounterId is None or e.resource_id == str(encounterId))
```

Result:
```text
R = sort_asc([e in E where matches(e)], key=(timestamp, audit_id))
```

### Wildcard behavior
For list events with `resource_id == "*"`:
- included when `encounterId` filter is absent
- excluded when `encounterId` is provided (exact match rule)

---

## 7) Error Taxonomy & Mapping

## 7.1 Validation failures (`400`)
Scenarios:
- malformed `encounterId`
- malformed date
- naive datetime (missing tz)
- `startDate > endDate`
- unsupported extra query keys
- defensive data-integrity guard: reject/skip malformed audit records with null/empty `resource_id` (should not happen if write-path invariants are enforced)

Standard code:
- `VALIDATION_ERROR`

Details format:
- list of `{ field, issue }`

## 7.2 Authentication failures (`401`)
Scenarios:
- missing `x-api-key`
- invalid key

Standard code:
- `UNAUTHORIZED`

## 7.3 Unexpected runtime errors (`500`)
Examples:
- programming error, serialization error, repository exception

Standard code:
- `INTERNAL_ERROR`
- generic message only; no stack traces in response

---

## 8) Security & Compliance Notes

1. **No PHI in logs**
   - This endpoint should not log raw payloads (query contains no PHI except potential encounterId context).
   - Use existing sanitized logging discipline.

2. **No secret leakage**
   - Never include API keys in logs/errors.

3. **Least disclosure**
   - Response includes only audit metadata, not encounter clinical payloads.

4. **Audit recursion policy**
   - Do not emit new audit entries for reading audit endpoint itself (prevents noisy self-referential chain).

---

## 9) Concrete File-Level Plan

## 9.1 New files
- `src/jimini_api/api/audit.py`
- `src/jimini_api/schemas/audit.py`
- `src/jimini_api/services/audit_service.py` (preferred)
- `tests/test_audit_encounters_get.py`

## 9.2 Modified files
- `src/jimini_api/app.py` (register `audit_bp` + service wiring)
- `src/jimini_api/repositories/interfaces.py` (add `list_filtered`)
- `src/jimini_api/repositories/in_memory/audit_repository.py` (implement `list_filtered`)
- optionally `src/jimini_api/services/__init__.py`, `schemas/__init__.py`, `api/__init__.py`
- `README.md` (endpoint doc + sample requests)

---

## 10) Test Cases (Deep Matrix)

## 10.1 Happy path
1. **Returns seeded events with count**
   - Seed 3 audit events
   - Call endpoint without filters
   - Assert `200`, `count == 3`, `len(items) == 3`

2. **Deterministic ordering**
   - Seed out-of-order timestamps
   - Assert response sorted ascending by timestamp (and stable tie-break)

## 10.2 Date filtering
3. `startDate` only includes lower-bounded events
4. `endDate` only includes upper-bounded events
5. `startDate + endDate` inclusive interval returns exact expected subset
6. `startDate > endDate` returns `400 VALIDATION_ERROR`

## 10.3 encounterId filtering
7. valid `encounterId` returns only matching `resourceId`
8. with no matches returns `200` empty list
9. ensures wildcard `resourceId="*"` excluded when `encounterId` present

## 10.4 Validation
10. invalid `encounterId` format -> `400`
11. invalid datetime string -> `400`
12. datetime without timezone -> `400`
13. unknown query key (`foo=bar`) -> `400` if `extra="forbid"` applied

## 10.5 Auth
14. missing API key -> `401`
15. invalid API key -> `401`

## 10.6 Failure hygiene
16. injected exception path -> `500` generic envelope
17. assert no secrets/PHI leak in response body/log capture
18. enforce `resourceId` non-null invariant in returned items (and add a guard test for malformed seeded data if repository can be corrupted in tests)

---

## 11) Example Test Data Fixtures

Use explicit fixed UUIDs and timestamps:
- encounter A: `11111111-1111-4111-8111-111111111111`
- encounter B: `22222222-2222-4222-8222-222222222222`
- actor: `aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa`

Timestamps:
- `2026-02-14T10:00:00Z`
- `2026-02-15T10:00:00Z`
- `2026-02-16T10:00:00Z`

This makes expected-subset assertions straightforward and deterministic.

---

## 12) Performance Considerations (Current & Future)

### In-memory (current)
- Complexity: O(n) filter + O(n log n) sort
- Acceptable for take-home scale

### Postgres (future)
- push filters/sort to DB query
- indexes to consider:
  - `(resource_id, timestamp)`
  - `(actor_id, timestamp)`
  - `(timestamp)`

---

## 13) Common Pitfalls to Avoid

1. Parsing query args manually without schema => inconsistent 400 details.
2. Returning unsorted data => flaky tests.
3. Mixing timezone-aware and naive datetime => runtime comparison errors.
4. Logging raw headers/query unredacted.
5. Coupling service to Flask request context.
6. Returning internal snake_case keys instead of contract camelCase response fields.

---

## 14) Acceptance Criteria (Implementation-Ready)

This endpoint is considered complete when:
1. Route exists and is auth-protected.
2. Query validation fully enforced with clear 400 details.
3. All filters work correctly with deterministic ordering.
4. Response contract exactly matches documented shape.
5. Auth failures and unexpected failures map to standard error envelope.
6. Test suite includes the critical cases above and passes reliably.
7. README includes usage examples and notes on production deltas.

---

## 15) Suggested cURL Examples (for README later)

```bash
curl -s -H "x-api-key: $API_KEY" \
  "http://localhost:5000/audit/encounters"
```

```bash
curl -s -H "x-api-key: $API_KEY" \
  "http://localhost:5000/audit/encounters?startDate=2026-02-14T00:00:00Z&endDate=2026-02-16T23:59:59Z"
```

```bash
curl -s -H "x-api-key: $API_KEY" \
  "http://localhost:5000/audit/encounters?encounterId=11111111-1111-4111-8111-111111111111"
```
