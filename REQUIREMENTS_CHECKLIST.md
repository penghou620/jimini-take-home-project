# Requirements Checklist — JiminiHealth Take-Home

## Status
- Source reviewed end-to-end: `proj-requirements.md`
- Assignment selected: **Assignment 1 — HIPAA-Compliant Patient Encounter API** (recommended option)

## Must-Have (Blocking)

### Core Product Scope
- [ ] Build **one** assignment end-to-end (Assignment 1 selected)
- [ ] Working implementation is runnable locally
- [ ] Clear, maintainable project structure

### Assignment 1 API Endpoints
- [ ] `POST /encounters`
  - [ ] Creates encounter with generated `encounterId`
  - [ ] Validates request body
  - [ ] Returns detailed, actionable validation errors
- [ ] `GET /encounters/:encounterId`
  - [ ] Returns specific encounter by ID
- [ ] `GET /encounters`
  - [ ] Supports filtering capabilities (date range, provider, patient)
- [ ] `GET /audit/encounters`
  - [ ] Returns access audit trail
  - [ ] Tracks actor + resource + timestamp
  - [ ] Supports date range queries

### Assignment 1 Data Model
- [ ] Encounter includes:
  - [ ] `encounterId`
  - [ ] `patientId` (PHI)
  - [ ] `providerId`
  - [ ] `encounterDate`
  - [ ] `encounterType`
  - [ ] `clinicalData` (flexible JSON)
  - [ ] `metadata` with `created_at`, `updated_at`, `created_by`

### Security (Critical)
- [ ] PHI redaction layer for logs
- [ ] PHI never appears in app logs (including patient IDs, names, and other identifiers)
- [ ] Error responses avoid sensitive/internal leakage
- [ ] Schema validation at API boundaries
- [ ] Authentication implemented (API key/JWT/mock) and documented

### Design Quality Expectations
- [ ] Separation of concerns (API, service/business, data)
- [ ] Consistent error handling strategy
- [ ] Extensible model for future encounter types/fields
- [ ] Testable architecture with isolated components

### Testing Deliverables
- [ ] 2–3 critical runnable tests
- [ ] Tests validate behavior (not just implementation details)
- [ ] Test file structure shows clear organization
- [ ] Include testing strategy write-up (README or `TESTING.md`) covering:
  - [ ] What was tested and why
  - [ ] What would be tested next (prioritized)
  - [ ] How architecture enables testability

### Documentation Deliverables
- [ ] `README.md` includes:
  - [ ] Setup/install
  - [ ] Run app
  - [ ] Run tests
  - [ ] Design decisions + trade-offs
  - [ ] Production considerations
  - [ ] Testing philosophy + what to add with more time
- [ ] Add comments where complexity needs explanation
- [ ] Optional time breakdown

### Submission Readiness
- [ ] GitHub repo link prepared to share
- [ ] Repo ready to share
- [ ] Reviewer can run code locally from docs
- [ ] Good commit hygiene

## Nice-to-Have (If Time Permits)
- [ ] Additional edge-case tests
- [ ] Integration-test examples
- [ ] Mocking strategy demonstration depth
- [ ] Coverage report
- [ ] `TESTING.md` with scenario matrix + roadmap

## Ambiguities / Assumptions
- Filtering interpretation: `GET /encounters` will support query filters (e.g., provider/date range/patient), and `GET /encounters/:encounterId` will strictly return a single record by ID.
- Audit scope: since storage is in-memory, audit trail will track reads to encounter endpoints during process lifetime.
- Authentication: API key middleware is sufficient for take-home unless interviewer requests stronger auth.
- PHI redaction: `patientId` and any obvious patient-identifying fields in structured payloads/log metadata will be sanitized by logger helper.
- Date range filters: implemented via query params (e.g., `startDate`, `endDate`) with ISO-8601 validation.
