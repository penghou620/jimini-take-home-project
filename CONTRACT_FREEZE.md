# CONTRACT_FREEZE.md

# JiminiHealth Take-Home — Contract Freeze (Assignment 1)

Purpose: lock implementation decisions before coding so scope is clear, testable, and review-friendly within the time box.

> Note on scope: this document includes a few **intentional enhancements beyond the original take-home requirements** (pagination, repository abstraction, and DB indexing guidance). These are pragmatic improvements and will be explicitly called out in the final report as “beyond-spec improvements.”

---

## 1) Assignment Scope
- Chosen assignment: **Assignment 1 — HIPAA-Compliant Patient Encounter API**
- Storage: **in-memory** only (process lifetime)
- Out of scope for implementation (document in README as production deltas): persistent DB, real IAM/OAuth, distributed tracing, encryption at rest, SIEM integrations.

---

## 2) API Surface (Frozen)

### 2.1 `POST /encounters`
Create an encounter.

**Headers**
- `x-api-key: <key>` (required)

**Request body (JSON)**
```json
{
  "patientId": "pat_123",
  "providerId": "prov_456",
  "encounterDate": "2026-02-14T14:00:00.000Z",
  "encounterType": "initial_assessment",
  "clinicalData": {
    "notes": "Patient reports improved sleep",
    "assessment": { "phq9": 7 }
  }
}
```

**Validation rules**
- `patientId`: non-empty string
- `providerId`: non-empty string
- `encounterDate`: valid ISO-8601 timestamp
- `encounterType`: one of:
  - `initial_assessment`
  - `follow_up`
  - `treatment_session`
- `clinicalData`: required JSON object (flexible structure)

**Success response** — `201 Created`
```json
{
  "encounterId": "enc_...",
  "patientId": "pat_123",
  "providerId": "prov_456",
  "encounterDate": "2026-02-14T14:00:00.000Z",
  "encounterType": "initial_assessment",
  "clinicalData": { "notes": "...", "assessment": { "phq9": 7 } },
  "metadata": {
    "created_at": "2026-02-14T14:01:00.000Z",
    "updated_at": "2026-02-14T14:01:00.000Z",
    "created_by": "api_key:<redacted-key-id>"
  }
}
```

---

### 2.2 `GET /encounters/:encounterId`
Retrieve one encounter by ID.

**Headers**
- `x-api-key: <key>` (required)

**Path params**
- `encounterId` required

**Success response** — `200 OK`
- Returns full encounter object.

**Not found** — `404 Not Found`

---

### 2.3 `GET /encounters`
List/filter encounters.

**Headers**
- `x-api-key: <key>` (required)

**Query params (all optional unless noted)**
- `providerId: string`
- `patientId: string` (PHI, only appears in API response; never in logs)
- `startDate: ISO-8601`
- `endDate: ISO-8601`
- `page: number` (default `1`, min `1`) — **beyond-spec improvement**
- `pageSize: number` (default `20`, min `1`, max `100`) — **beyond-spec improvement**

**Filter semantics**
- Inclusive date range on `encounterDate`
- If only `startDate`: `encounterDate >= startDate`
- If only `endDate`: `encounterDate <= endDate`
- If both: must satisfy `startDate <= endDate`, otherwise `400`
- Combined filters use AND semantics

**Success response** — `200 OK`
```json
{
  "items": [/* encounter objects */],
  "count": 2,
  "page": 1,
  "pageSize": 20,
  "hasMore": false
}
```

---

### 2.4 `GET /audit/encounters`
Audit trail query endpoint.

**Headers**
- `x-api-key: <key>` (required)

**Query params (optional unless noted)**
- `startDate: ISO-8601`
- `endDate: ISO-8601`
- `actorId: string`
- `action: string` (e.g., `encounter.create`, `encounter.update`, `encounter.read`, `encounter.list`, `audit.read`)
- `encounterId: string` (filter to one encounter’s audit history)
- `page: number` (default `1`, min `1`) — **beyond-spec improvement**
- `pageSize: number` (default `20`, min `1`, max `100`) — **beyond-spec improvement**

**Success response** — `200 OK`
```json
{
  "items": [
    {
      "auditId": "aud_...",
      "timestamp": "2026-02-14T14:02:00.000Z",
      "actorId": "api_key:<redacted-key-id>",
      "action": "encounter.read",
      "resourceType": "encounter",
      "resourceId": "enc_...",
      "outcome": "success"
    }
  ],
  "count": 1,
  "page": 1,
  "pageSize": 20,
  "hasMore": false
}
```

---

## 3) Data Contracts (Frozen)

### 3.1 Encounter
```ts
Encounter {
  encounterId: string;
  patientId: string;      // PHI
  providerId: string;
  encounterDate: string;  // ISO-8601
  encounterType: "initial_assessment" | "follow_up" | "treatment_session";
  clinicalData: Record<string, unknown>;
  metadata: {
    created_at: string;   // ISO-8601
    updated_at: string;   // ISO-8601
    created_by: string;   // actor id
  };
}
```

### 3.2 Audit Data Model (separate from encounter data)
`GET /audit/encounters` reads from this dedicated audit data model/store.

```ts
AuditEvent {
  auditId: string;
  timestamp: string;      // ISO-8601
  actorId: string;
  action: "encounter.create" | "encounter.update" | "encounter.read" | "encounter.list" | "audit.read";
  resourceType: "encounter" | "audit";
  resourceId: string | "*";
  outcome: "success" | "failure";
  changes?: Record<string, { from: unknown; to: unknown }>; // optional for update events
}
```

Minimum tracked events:
- who created which encounter and when (`encounter.create`)
- who updated which encounter and when (`encounter.update`)
- who accessed which encounter(s) and when (`encounter.read` / `encounter.list`)

---

## 4) Error Contract (Frozen)
All non-2xx responses use:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Request validation failed",
    "details": [
      {
        "field": "encounterDate",
        "issue": "Invalid ISO-8601 timestamp"
      }
    ]
  }
}
```

### Status Code Mapping
- `400` → validation/query contract errors
- `401` → missing/invalid API key
- `404` → encounter not found
- `500` → unexpected server errors (generic message only)

Rule: error responses must be actionable but must not expose stack traces, secrets, or PHI.

---

## 5) Authentication Contract (Frozen)
- Mechanism: **API key middleware**
- Required header: `x-api-key`
- Valid key source: environment variable `API_KEY` (single key for take-home)
- Missing/invalid key → `401` with standard error envelope
- `actorId` for audit metadata derived as `api_key:<redacted-key-id>`

---

## 6) Logging & Redaction Contract (Frozen)

### 6.1 Never log
- Raw request bodies
- `patientId`
- Names or direct identifiers if present in payloads
- API keys/secrets

### 6.2 Allow logging
- Route, method, status code, latency, requestId
- Safe counts (e.g., number of records returned)
- Internal IDs that are not PHI (`encounterId`, `auditId`)

### 6.3 Redaction behavior
- Structured logger utility must sanitize known sensitive keys (`patientId`, `name`, `firstName`, `lastName`, etc.)
- Replace with `[REDACTED]`
- Global error handler logs only sanitized metadata

---

## 7) Validation Strategy (Frozen)
- Validation at API boundary using schema library
- Separate schemas for:
  - create encounter body
  - encounter list filters + pagination
  - audit filters + pagination
- Reject invalid date ranges (`startDate > endDate`)
- Return consistent error envelope with field-level details

---

## 8) Data Access Abstraction (Frozen; beyond-spec improvement)
- Introduce repository interfaces so service/business logic is storage-agnostic.
- Two implementations can exist under the hood:
  - in-memory repositories (default for take-home)
  - database repositories (e.g., Postgres)
- API/service clients should not need to know which backend is active.
- Minimum interfaces:
  - `EncounterRepository` (create/get/list/update)
  - `AuditRepository` (append/list with filters + pagination)
- This architectural choice must be explicitly documented in the final report/README as an extensibility and testability improvement.

### Postgres performance note (final report)
If switched to Postgres, add indexes based on query patterns for faster read paths (especially for filtered list and audit lookups), e.g.:
- encounters: `(provider_id, encounter_date)`
- encounters: `(patient_id, encounter_date)`
- audit_events: `(resource_id, timestamp)`
- audit_events: `(actor_id, timestamp)`

## 9) Testing Contract (Frozen: Exactly 3 Critical Tests)
1. **POST /encounters validates and creates correctly**
   - Invalid payload returns `400` with field details
   - Valid payload returns `201` + generated `encounterId` + metadata

2. **GET /encounters supports deterministic filtering**
   - Provider/date filters return expected subset
   - Invalid date range returns `400`

3. **Security behavior: auth + no PHI leakage in error/log path**
   - Missing/invalid API key returns `401`
   - Error path does not expose PHI/internal details

(If needed, audit endpoint assertions may be included in test #2 or #3; avoid expanding beyond 3 primary tests.)

---

## 10) Documentation Contract (Frozen)
README must include:
- Setup/install
- Run app
- Run tests
- Design decisions + trade-offs
- Production deltas
- Testing philosophy:
  - what tested and why
  - what to test next (prioritized)
  - how design enables testability

Optional: `TESTING.md`, time breakdown.

---

## 11) Non-Negotiable Acceptance Checks
- All frozen endpoints implemented and runnable locally
- Error envelope consistent across failures
- Audit events recorded for relevant reads/writes
- PHI absent from logs and error leakage controlled
- 3 critical tests pass reliably
- README sufficient for reviewer to run without hand-holding

---

## 12) Change Control During Implementation
If a frozen contract needs change:
1. Update this file first
2. Note reason in a short “Contract Change Note” section in README
3. Keep changes minimal and reviewer-friendly
