# JiminiHealth Take-Home — HIPAA-Conscious Patient Encounter API

Flask-based implementation of **Assignment 1** from `proj-requirements.md`.

This submission focuses on:
- secure API boundaries for PHI-adjacent workflows,
- predictable validation + error responses,
- clean separation between API, service, and repository layers,
- deterministic tests for critical behaviors.

---

## Setup & Running

### Prerequisites
- Python 3.12+
- [`uv`](https://docs.astral.sh/uv/)

### 1) Install dependencies
```bash
uv sync
```

### 2) Run the API
```bash
PYTHONPATH=src uv run flask --app jimini_api.app run --debug
```

API base URL: `http://127.0.0.1:5000`

### 3) Authentication
All assignment endpoints require:
```http
x-api-key: dev-token
```

Override default token:
```bash
export API_AUTH_TOKEN="your-token"
```

### 4) Run tests
```bash
uv run pytest -q
```

### 5) Run quality checks
```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

---

## Implemented Endpoints

### Health
- `GET /health`

### Encounter APIs
- `POST /encounters`
  - Validates request body
  - Creates encounter with generated ID + metadata
  - Enforces duplicate protection on `(patientId, providerId, encounterDate, encounterType)`
- `GET /encounters/<encounterId>`
  - Fetches a single encounter by ID
  - Writes successful-read audit event
- `GET /encounters`
  - Supports filtering by `providerId`, `patientId`, `startDate`, `endDate`
  - Writes read audit events for returned encounters

### Audit APIs
- `GET /audit/encounters`
  - Returns audit events
  - Supports filtering by `startDate`, `endDate`, `encounterId`

---

## Example Requests

### Create encounter
```bash
curl -X POST http://127.0.0.1:5000/encounters \
  -H 'Content-Type: application/json' \
  -H 'x-api-key: dev-token' \
  -d '{
    "patientId": "550e8400-e29b-41d4-a716-446655440000",
    "providerId": "8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4",
    "encounterDate": "2026-02-14T14:00:00Z",
    "encounterType": "initial_assessment",
    "clinicalData": {"notes": "Patient reports improved sleep"}
  }'
```

### Fetch encounter by ID
```bash
curl http://127.0.0.1:5000/encounters/<encounterId> \
  -H 'x-api-key: dev-token'
```

### Filter encounters
```bash
curl 'http://127.0.0.1:5000/encounters?providerId=8d9f9b7a-f0a6-4aa6-9c73-d9d0114fb3f4&startDate=2026-02-01T00:00:00Z&endDate=2026-02-28T23:59:59Z' \
  -H 'x-api-key: dev-token'
```

### Query audit trail
```bash
curl 'http://127.0.0.1:5000/audit/encounters?startDate=2026-02-01T00:00:00Z&endDate=2026-02-28T23:59:59Z' \
  -H 'x-api-key: dev-token'
```

---

## Design Decisions and Trade-offs

### 1) Layered architecture (API → service → repository)
- API layer: Flask routes + Pydantic parsing
- Service layer: duplicate prevention, read/create audit behavior
- Repository layer: persistence interfaces + in-memory implementations

**Trade-off:** slightly more code upfront, but testability and storage swap flexibility improve significantly.

### 2) In-memory persistence + repository abstraction
The assignment implementation is intentionally in-memory, but services depend on repository interfaces.

**Trade-off:** no persistent durability in demo mode, but lower complexity for time-boxed delivery and clean path to Postgres.

### 3) Uniform error envelope
All handled errors use a shared shape:
```json
{
  "error": {
    "code": "...",
    "message": "...",
    "details": []
  }
}
```

**Trade-off:** strict consistency for clients vs slightly more plumbing in handlers.

### 4) Validation at request boundaries
Pydantic validates bodies and query parameters before service logic.

**Trade-off:** explicit schema code, but safer and more predictable endpoint behavior.

---

## HIPAA-Oriented Safety Decisions

- API request logging avoids payload logging on `/encounters` and `/audit/encounters` routes.
- Redaction utility sanitizes sensitive fields where metadata/query logging can occur.
- Error responses intentionally avoid stack traces and internal implementation details.
- Authentication is required on assignment endpoints via `x-api-key`.

> Note: this is HIPAA-conscious engineering in a take-home scope, not a full HIPAA compliance certification package.

---

## Testing Philosophy

### What was tested (and why)
1. **Encounter create + validation + duplicate prevention**
   - highest-risk contract correctness path.
2. **Encounter retrieval/list filtering + edge validation**
   - verifies key query semantics and deterministic behavior.
3. **Audit endpoint filtering and response shape**
   - validates required audit-read capability.
4. **Security/logging behavior**
   - checks unauthorized access behavior and PHI-redaction expectations.

### Why this mix
It prioritizes reliability in healthcare-adjacent API risks: input boundaries, auth behavior, auditability, and leak prevention.

### If given more time (prioritized)
1. Postgres-backed integration tests (transactions + constraints)
2. Concurrency tests around duplicate creation races
3. Contract tests generated from OpenAPI
4. Load/performance tests for filtered list and audit paths

### Current quality snapshot
- `pytest`: passing
- `ruff`: passing
- `mypy`: passing
- coverage: `93%` total

---

## Assumptions and Contract Notes

- Endpoint interpretation: `GET /encounters/:encounterId` = single-record fetch; `GET /encounters` = filtering/list.
- In-memory storage is acceptable for take-home scope.
- Authentication uses a seeded API key identity for demonstration.
- Duplicate prevention is enforced at application layer in this implementation.
- Metadata fields are returned as `created_at`, `updated_at`, `created_by` top-level fields in response.

---

## Production Considerations (Not Implemented Here)

For production hardening, I would:
- move persistence to Postgres + migrations,
- enforce DB-level unique constraints for duplicate prevention,
- add key management/rotation and stronger authN/authZ,
- add structured metrics/tracing and alerting,
- implement retention/archival and stronger audit controls,
- tighten deployment defaults (debug off, stricter network and secret handling).

---

## Requirement Verification Artifacts

- `CONTRACT_FREEZE.md`
- `REQUIREMENTS_CHECKLIST.md`
- `MUST_HAVE_VERIFICATION.md`
- `GAP_REPORT.md`

These documents capture requirement interpretation, change control decisions, and final verification evidence for reviewer traceability.
