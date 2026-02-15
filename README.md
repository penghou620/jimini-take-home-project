# JiminiHealth Take-Home — HIPAA-Conscious Patient Encounter API

Flask-based implementation of **Assignment 1** from `proj-requirements.md`.

This project focuses on:
- secure API boundaries for PHI-adjacent workflows,
- predictable validation + error responses,
- clean separation between API, service, and repository layers,
- fast, deterministic tests.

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

The API will be available at `http://127.0.0.1:5000` by default.

### 3) Auth header
All assignment endpoints require:
```http
x-api-key: dev-token
```

You can override the token:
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
  - Enforces duplicate protection on:
    - `patientId`
    - `providerId`
    - `encounterDate`
    - `encounterType`
- `GET /encounters/<encounterId>`
  - Fetches a single encounter by ID
- `GET /encounters`
  - Supports filtering by `providerId`, `patientId`, `startDate`, `endDate`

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

## Design Decisions

### 1) Layered architecture
- **API layer**: Flask routes + schema parsing
- **Service layer**: business rules (duplicate prevention, audit intent)
- **Repository layer**: storage abstraction with in-memory implementation

Why: keeps endpoint logic small, and business rules testable without HTTP coupling.

### 2) Validation at boundaries
Pydantic schemas validate request bodies/query parameters before business logic.

Why: catches malformed input early and returns consistent `400 VALIDATION_ERROR` envelopes.

### 3) Uniform error envelope
All handled errors return a shared shape:
```json
{
  "error": {
    "code": "...",
    "message": "...",
    "details": []
  }
}
```

Why: predictable API behavior for clients and easier test assertions.

### 4) PHI-conscious logging
Request logging intentionally avoids sensitive payload logging on encounter/audit routes and includes redaction utilities.

Why: assignment requires prevention of PHI leakage in logs.

### 5) In-memory Unit-of-Work abstraction
The code uses repository interfaces and an in-memory unit-of-work implementation.

Why: keeps the assignment lightweight while making a DB-backed swap straightforward.

---

## Testing Philosophy

### What I tested (critical behaviors)
1. **Encounter create + validation + duplicate prevention**
   - ensures API contract correctness and duplicate business rule enforcement.
2. **Encounter retrieval/list filtering**
   - verifies deterministic filtering behavior and query validation.
3. **Security/logging behavior**
   - confirms unauthorized flows are handled and PHI-safe logging expectations are enforced.
4. **Audit endpoint behavior**
   - validates audit query behavior and response shape.

### Why this test mix
It prioritizes highest-risk areas for a healthcare-adjacent API: correctness at input boundaries, security controls, and compliance-oriented observability.

### With more time, I would add
1. DB-backed integration tests (transactionality + indexes)
2. Concurrency race tests around duplicate encounter creation
3. Contract tests against an OpenAPI spec
4. Performance checks for filtered list/audit queries

---

## Production Considerations / Trade-offs

This submission intentionally uses in-memory storage to fit take-home scope. For production, I would:
- move to Postgres with strict migration management,
- enforce DB-level unique constraints for duplicate prevention,
- add structured audit persistence + retention policy,
- add request tracing/metrics (latency, error rate, auth failures),
- add stronger secret handling + key rotation,
- harden deployment settings (no debug, stricter CORS/network policies).

---

## Repository Notes

Additional planning artifacts are included for traceability:
- `CONTRACT_FREEZE.md`
- `REQUIREMENTS_CHECKLIST.md`
- `GAP_REPORT.md`
- `IMPLEMENTATION_PLAN.md`

These document requirement interpretation and implementation decisions made during the exercise.