# TESTING.md

## Testing Strategy

This project uses a **risk-based testing strategy** focused on behaviors that matter most in a HIPAA-conscious API:

1. **Contract correctness** at API boundaries (validation, status codes, error shapes)
2. **Data integrity** in encounter creation/retrieval flows
3. **Security posture** (authentication and PHI-safe logging)
4. **Auditability** for encounter read operations

The goal is not maximal test count; it is confidence in the highest-impact failure modes.

---

## What Is Covered Today

### 1) Encounter creation (`POST /encounters`)
**Why critical:** This is the write path where invalid data, duplicates, and metadata correctness matter.

Covered scenarios:
- Validation failure returns `400` + `VALIDATION_ERROR`
- Successful creation returns `201` + generated identifiers/metadata
- Duplicate business key conflict returns `409` + `DUPLICATE_ENCOUNTER`

Primary tests:
- `tests/services/test_encounters_post.py`

---

### 2) Encounter retrieval/filtering (`GET /encounters/:id`, `GET /encounters`)
**Why critical:** These are core read workflows and must remain deterministic and safe.

Covered scenarios:
- Get by ID success path
- Get by ID not found (`404`)
- Get by ID invalid UUID (`400`)
- List filtering by provider/patient/date range
- Invalid range and malformed filters return `400`
- Auth required behavior (`401`) on list endpoint
- Zero-result queries return empty list without side effects
- Per-encounter audit events are emitted for returned rows

Primary tests:
- `tests/services/test_encounters_get_by_id.py`
- `tests/services/test_encounters_list.py`

---

### 3) Audit query endpoint (`GET /audit/encounters`)
**Why critical:** Audit visibility is a required capability and must be robust to malformed data.

Covered scenarios:
- Returns list + count shape
- Filters by encounter ID
- Invalid date range returns `400`
- Auth required behavior (`401`)
- Malformed/null-resource audit rows are excluded from response items

Primary tests:
- `tests/repositories/test_audit_encounters_get.py`

---

### 4) Security and logging hygiene
**Why critical:** In healthcare-adjacent systems, preventing PHI/secrets leakage is as important as endpoint correctness.

Covered scenarios:
- Missing/invalid API key handling (`401`)
- Unhandled server errors return sanitized `500` envelope
- Sensitive routes do not log request body or auth headers
- Log filter redacts PHI-like identifiers and secrets
- Header redaction enforcement (`Authorization`, `x-api-key`)

Primary tests:
- `tests/core/test_security_logging.py`
- `tests/core/test_phi_redaction_enforcement.py`

---

### 5) Health endpoint
**Why included:** Minimal smoke check that app wiring is alive.

Primary tests:
- `tests/core/test_health.py`

---

## Test Suite Organization

The suite is organized by responsibility, not by HTTP verb:

- `tests/core/` → cross-cutting concerns (auth, error handling, logging, redaction)
- `tests/services/` → encounter business behavior and route-level service outcomes
- `tests/repositories/` → audit query behavior/data filtering assumptions

This keeps tests readable and makes intent clear during code review.

---

## How to Run

```bash
uv run pytest -q
```

Optional quality checks:

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

---

## Current Quality Snapshot

At time of writing:
- `pytest`: passing
- total tests: **23**
- coverage: **93%** (statement coverage)

Coverage is used as a **signal**, not a goal by itself.

---

## Why These Tests (Trade-offs)

Given the take-home timebox, this suite prioritizes:
- contract safety,
- security-sensitive behaviors,
- and audit/read correctness.

De-prioritized intentionally:
- broad combinatorial permutations of already-covered validation paths,
- exhaustive framework-level behavior (delegated to Flask/Pydantic),
- heavy infrastructure tests beyond current in-memory persistence scope.

---

## What I’d Add With More Time (Prioritized)

1. **Postgres integration tests**
   - migration-backed schema tests
   - uniqueness constraint behavior under real transactions

2. **Concurrency/race-condition tests**
   - duplicate create requests arriving simultaneously
   - idempotency/consistency guarantees under contention

3. **Contract tests from OpenAPI artifacts**
   - generated positive/negative contract checks
   - stricter drift detection between docs and implementation

4. **Performance and resilience tests**
   - response-time expectations under list/audit filtering
   - soak tests for logging/redaction overhead

5. **CI quality gates**
   - fail on lint/type/test regressions
   - optional minimum coverage threshold as a guardrail

---

## Guiding Principles

- Test **behavior**, not internal implementation details.
- Keep tests deterministic and isolated.
- Treat security/logging tests as first-class quality checks.
- Prefer a small set of high-value tests over large low-signal suites.
