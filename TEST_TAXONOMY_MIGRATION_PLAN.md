# Test Taxonomy & Migration Plan

## Scope
Concrete plan to migrate the current test suite into a layered structure that separates:
- Business logic tests (services)
- Data access tests (repositories)
- Transport/wiring tests (Flask API)

No code changes in this document; planning only.

---

## 1) Current State Inventory (as-is)

Current test files:
- `tests/core/test_health.py`
- `tests/core/test_security_logging.py`
- `tests/core/test_phi_redaction_enforcement.py`
- `tests/services/test_encounters_post.py`
- `tests/services/test_encounters_get_by_id.py`
- `tests/services/test_encounters_list.py`
- `tests/repositories/test_audit_encounters_get.py`

### Key observation
Most tests in `tests/services/` and `tests/repositories/` currently call Flask endpoints via `client`.
So naming implies service/repository tests, but behavior is API/integration-level.

### Consequence
- Slower test cycles than necessary
- Harder fault localization (service bug vs route/schema bug)
- Layer ownership unclear for maintainers/reviewers

---

## 2) Target Taxonomy (proposed)

```text
tests/
  unit/
    services/
      test_encounter_service_create.py
      test_encounter_service_get.py
      test_encounter_service_list.py
      test_audit_service_list.py
    repositories/
      in_memory/
        test_encounter_repository.py
        test_audit_repository.py
        test_user_repository.py
        test_uow.py
    schemas/
      test_encounter_schemas.py
      test_audit_schemas.py
    core/
      test_auth.py
      test_logging_redaction.py
      test_error_handlers.py

  integration/
    test_service_plus_inmemory_uow.py

  api/
    test_health.py
    test_encounters_post.py
    test_encounters_get_by_id.py
    test_encounters_list.py
    test_audit_encounters_get.py
    test_auth_guards.py

  conftest.py
  fixtures/
    builders.py
    fake_repos.py
```

Notes:
- Keep API tests small and contract-focused.
- Put pure business rules in unit/service tests with fake repos or mock UoW.
- Repository tests validate filtering/sorting/date handling and invariants directly.

---

## 3) Layer Rules (what belongs where)

### Unit: services
Test `EncounterService` and `AuditService` by directly calling service methods.
- No Flask client
- Control dependencies via fake/mocked repos/UoW
- Verify business outcomes + side effects (audit append, commit/rollback)

### Unit: repositories
Test in-memory repository classes directly.
- No Flask
- Focus on filtering, ordering, duplicate detection, null guards, date boundaries

### Unit: schemas/core
Test Pydantic validation and auth/logging/error utility behavior directly.
- Prevents overloading API tests with data-validation permutations

### API tests
Only route/transport contract concerns:
- Status codes
- Error envelope
- Auth guard at endpoint boundary
- JSON shape and field names

### Integration tests
Lightweight end-to-end internal wiring (service + in-memory repos + UoW), but not full HTTP path unless explicitly needed.

---

## 4) Migration Map (existing → target)

- `tests/services/test_encounters_post.py`
  - Move HTTP behavior to `tests/api/test_encounters_post.py`
  - Add new service unit tests:
    - duplicate detection logic
    - UTC normalization
    - begin/commit on success
    - rollback on exception

- `tests/services/test_encounters_get_by_id.py`
  - Move endpoint response checks to `tests/api/test_encounters_get_by_id.py`
  - Add service unit tests:
    - not-found raises `ResourceNotFoundError`
    - read audit appended on success

- `tests/services/test_encounters_list.py`
  - Move endpoint/query parsing checks to `tests/api/test_encounters_list.py`
  - Add service unit tests:
    - start/end validation behavior
    - filtering passthrough to repository
    - per-encounter audit append
    - zero-result behavior (no audit append)

- `tests/repositories/test_audit_encounters_get.py`
  - Move endpoint contract checks to `tests/api/test_audit_encounters_get.py`
  - Add repository unit tests for `InMemoryAuditRepository.list_filtered`:
    - date filtering (UTC normalization)
    - encounterId filtering
    - malformed/null `resource_id` exclusion
    - stable sorting

- `tests/core/test_health.py`
  - Keep as API test (`tests/api/test_health.py`)

- `tests/core/test_security_logging.py`
- `tests/core/test_phi_redaction_enforcement.py`
  - Split by concern:
    - pure logging filter tests → `tests/unit/core/test_logging_redaction.py`
    - route-level "no PHI in logs during request lifecycle" checks → `tests/api/test_logging_safety.py`

---

## 5) Concrete Test Case Backlog

### A) Service unit backlog (highest priority)
`EncounterService.create_encounter`
- creates encounter and audit event on valid input
- rejects duplicate encounter
- writes encounter date in UTC
- rolls back UoW when repo create fails

`EncounterService.get_encounter`
- returns encounter by id
- raises not found when missing
- appends read audit on success

`EncounterService.list_encounters`
- rejects invalid date range
- forwards filters to repository
- appends one read audit per returned encounter
- zero results produce zero read audits

`AuditService.list_audit_events`
- forwards filters to repository unchanged

### B) Repository unit backlog (high priority)
`InMemoryEncounterRepository`
- create/get_by_id works
- list_filtered by provider, patient, date range, and combinations
- sort order deterministic (`encounter_date`, then `encounter_id`)
- find_duplicate exact-match behavior

`InMemoryAuditRepository`
- append/list works
- date and encounter filters
- skip null/empty `resource_id`
- deterministic sort (`timestamp`, then `audit_id`)

`InMemoryUserRepository` + `InMemoryUnitOfWork`
- user lookup by api key
- begin/commit/rollback snapshot semantics

### C) API backlog (medium priority)
Keep only:
- auth-required behavior
- request parsing + validation envelope
- response status + output schema for happy path
- one representative failure per endpoint (400/404/409/500)

Reduce deep business permutations in API tests once covered in unit layers.

### D) Schema/core unit backlog (medium priority)
- `CreateEncounterRequest`: tz-aware datetime, forbidden extra fields
- `ListEncountersQueryParams`: date range validator
- `ListAuditQueryParams`: date range/uuid parsing
- `require_api_key` decorator behavior (missing/invalid/valid)

---

## 6) Execution Phases

### Phase 0 — Guardrails
- Add pytest markers: `unit`, `integration`, `api`, `slow`
- Add CI commands:
  - PR fast lane: `-m "unit or api"` (or unit + minimal api smoke)
  - Full lane/nightly: all markers

### Phase 1 — Create unit tests before moving API tests
- Implement service + repository unit suites first
- Ensure each existing API assertion has an equivalent unit owner where relevant

### Phase 2 — Re-scope API tests
- Rename/move files to `tests/api/`
- Remove business-logic-heavy assertions now owned by unit tests
- Keep transport contracts only

### Phase 3 — Add integration smoke
- Add 1–2 integration tests for full service/repository/UoW flow
- Avoid replicating all API scenarios

### Phase 4 — Cleanup and policy
- Remove obsolete duplicated tests
- Document taxonomy rules in `tests/README.md`
- Enforce marker usage in contribution guidelines

---

## 7) Definition of Done

- Each test file maps clearly to one layer (unit/integration/api)
- No service/repository tests depend on Flask client
- API tests focus on HTTP contract, not business permutations
- Critical business rules covered at service/repository unit level
- CI has at least one fast lane and one full lane

---

## 8) Risks & Mitigations

Risk: temporary duplication while migrating.
- Mitigation: migrate endpoint-by-endpoint and delete duplicates in the same PR.

Risk: test count drops in API layer and appears like reduced coverage.
- Mitigation: track layer-specific coverage and report unit layer increases.

Risk: fixture sprawl.
- Mitigation: centralize builders/fakes in `tests/fixtures/` and keep fixtures minimal.

---

## Recommended First Slice (smallest high-impact PR)
1. Add `tests/unit/services/test_encounter_service_create.py`
2. Add `tests/unit/repositories/in_memory/test_encounter_repository.py`
3. Move `tests/services/test_encounters_post.py` → `tests/api/test_encounters_post.py`
4. Trim API test to transport contract checks only

This first slice immediately establishes the pattern for all remaining migrations.
