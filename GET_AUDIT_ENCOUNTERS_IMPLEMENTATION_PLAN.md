# GET /audit/encounters — Implementation Plan (Planning Only)

> Status: **Planning document only**. No code changes are included in this plan.

## 1) Goal
Implement `GET /audit/encounters` for compliance visibility over encounter access events, with optional date-range filtering and optional encounter scoping.

This endpoint should let reviewers verify:
- who accessed what (`actorId`, `resourceId`)
- when (`timestamp`)
- what action (`encounter.create|encounter.update|encounter.read|encounter.list`)

---

## 2) Contract (Target)

### Route
- `GET /audit/encounters`

### Auth
- Required header: `x-api-key`
- Uses existing `require_api_key` middleware

### Query params (optional)
- `startDate` (ISO-8601)
- `endDate` (ISO-8601)
- `encounterId` (UUID)

### Validation rules
- `startDate` / `endDate` must be valid ISO timestamps with timezone
- if both provided: `startDate <= endDate`
- `encounterId` must be valid UUID

### Success response (`200`)
```json
{
  "items": [
    {
      "auditId": "uuid",
      "timestamp": "ISO-8601",
      "actorId": "uuid",
      "action": "encounter.read",
      "resourceType": "encounter",
      "resourceId": "uuid-or-*",
      "outcome": "success"
    }
  ],
  "count": 1
}
```

### Error responses
- `400` for invalid query shape/date range/uuid
- `401` for missing or invalid API key
- `500` generic internal error envelope

Error envelope remains the existing unified structure.

---

## 3) Architecture Placement

### API layer
- New route handler in `src/jimini_api/api/audit.py`
- Register blueprint in `src/jimini_api/app.py`

### Schema layer
- Add audit query/response schemas in `src/jimini_api/schemas/audit.py`
  - `ListAuditQueryParams`
  - `AuditEventResponse`
  - `ListAuditResponse`

### Service layer
- Extend `EncounterService` *or* add focused `AuditService`.
- Recommended for clarity: **add `AuditService`** with read-only audit query behavior.

### Repository layer
- Extend `AuditRepository` interface with:
  - `list_filtered(start_date, end_date, encounter_id)`
- Implement in in-memory repository:
  - `src/jimini_api/repositories/in_memory/audit_repository.py`

---

## 4) Data & Filtering Semantics

### Base source
- Query existing in-memory audit event store.

### Filter semantics
- If `encounterId` provided: include only events where `resource_id == encounterId`
- Date range filters apply to event `timestamp` inclusively:
  - start only: `timestamp >= startDate`
  - end only: `timestamp <= endDate`
  - both: inclusive closed interval

### Ordering
- Return by `timestamp` ascending for deterministic tests.

### No extra audit-on-audit
- Do **not** record additional audit events for querying the audit endpoint itself (avoid recursion/noise unless explicitly required later).

---

## 5) Detailed Work Plan (When Implementing)

1. **Create schema file** (`schemas/audit.py`)
   - Pydantic models for query parsing and response serialization.
2. **Extend repository interface**
   - Add `list_filtered(...)` to `AuditRepository` protocol.
3. **Add in-memory implementation support**
   - Implement filtering + stable sort in `InMemoryAuditRepository`.
4. **Add service method**
   - Query validation (or rely on schema), invoke repository, return events.
5. **Add API route**
   - Parse query via schema; map validation errors to existing `RequestValidationError`.
   - Return `{"items": ..., "count": ...}`.
6. **Register new blueprint in app factory**.
7. **Add tests** (see section 6).
8. **Update README** with endpoint usage examples.

---

## 6) Test Plan (Critical)

### A) Happy path
- Given seeded events, `GET /audit/encounters` returns all items + correct `count`.

### B) Date range filtering
- `startDate/endDate` narrow subset correctly.
- invalid range (`startDate > endDate`) returns `400` with validation details.

### C) encounterId filtering
- only events for that encounter returned.

### D) Auth enforcement
- missing key => `401`
- invalid key => `401`

### E) Validation
- invalid `encounterId` format => `400`
- invalid datetime => `400`

### F) PHI safety
- ensure response carries audit metadata only (no raw encounter payload)
- ensure failure path does not leak secrets/PHI (existing global handler behavior)

---

## 7) Edge Cases to Handle
- Empty audit store => `{ "items": [], "count": 0 }`
- Filters matching nothing => empty list with `200`
- `encounterId` present with wildcard list events (`resourceId == "*"`) => exclude wildcard unless future requirement changes
- Timezone normalization: convert internally to UTC-aware datetime for comparisons

---

## 8) Compatibility Notes
- Keep response envelope/style consistent with existing endpoints.
- Keep error handling path aligned with `core/error_handlers.py`.
- Keep architecture testable via repository abstraction (no Flask globals inside repository/service logic).

---

## 9) Risks and Mitigations
- **Risk:** ambiguous whether list-level (`resourceId='*'`) events should appear when filtering by encounter.
  - **Mitigation:** freeze behavior now: `encounterId` filter returns only exact `resourceId` matches.
- **Risk:** datetime parsing inconsistencies.
  - **Mitigation:** centralize in Pydantic query model with timezone-required validators.
- **Risk:** contract drift between docs/tests/code.
  - **Mitigation:** update checklist + contract freeze and add explicit tests for each query param.

---

## 10) Acceptance Criteria (for eventual implementation)
- Endpoint exists and is authenticated.
- Query validation enforced with consistent 400 envelope.
- Optional filters (`startDate`, `endDate`, `encounterId`) all work and are test-covered.
- Deterministic response shape and ordering.
- No PHI leakage via error handling/logs.
- Reviewer can run tests and verify behavior quickly.
