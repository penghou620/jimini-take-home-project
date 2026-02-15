# PHI Redaction Hardening Plan

Date: 2026-02-14
Scope: Make PHI redaction explicit, enforceable, and regression-tested for JiminiHealth take-home Assignment 1.

## Objective
Move from "PHI usually not logged" to a robust, test-backed guarantee that sensitive data is redacted or omitted across all logging paths.

---

## 1) Make Redaction Unavoidable (Central Log Filter)

### Goal
Ensure any structured content that reaches logs is sanitized, even if developers forget to call redaction manually.

### Changes
- Add a `logging.Filter` in `src/jimini_api/core/logging.py` that:
  - Sanitizes `record.msg` when dict/list
  - Sanitizes `record.args`
  - Sanitizes common `extra` fields (`payload`, `request_json`, `headers`, etc.)
- Register filter in `configure_logging()` and attach to root handlers.

### Why
Eliminates reliance on individual developer discipline.

---

## 2) Expand PHI Key Coverage + Header Sanitization

### Goal
Cover realistic healthcare identifiers and auth/session secrets.

### Changes
- Expand sensitive keys to include:
  - `mrn`, `medicalrecordnumber`, `memberid`, `subscriberid`
  - `email`, `phone`, `address`
  - `patient_id` variants (underscore/camel/case-insensitive)
  - `token`, `access_token`, `refresh_token`, `cookie`, `set-cookie`
- Add `redact_headers(headers)` helper to reliably sanitize auth/session headers.

---

## 3) Add Safe Request Logging Middleware

### Goal
Enable useful operational logs without PHI leakage.

### Changes
- In app factory (`src/jimini_api/app.py`):
  - `before_request`: log method/path/query + sanitized headers/body metadata
  - `after_request`: log method/path/status/latency
- Do **not** log full response bodies.
- For encounter/audit endpoints, prefer metadata-only logging (no clinical payload logging).

---

## 4) Harden Global Error Logging

### Goal
Prevent exception paths from leaking request context or PHI.

### Changes
- In `src/jimini_api/core/error_handlers.py`, log only:
  - error type
  - endpoint/path
  - correlation/request id
  - sanitized minimal context
- Avoid raw exception messages if they may include user-provided values (or sanitize first).

---

## 5) Add Enforcement Tests (Regression-Proof)

Create `tests/test_phi_redaction_enforcement.py`.

### Required tests
1. **Filter sanitizes explicit payload log**
   - Emit log with `patientId`, `name`, `authorization`
   - Assert only `[REDACTED]` appears; raw secrets do not.

2. **Middleware request logging is sanitized**
   - POST `/encounters` with PHI + API key
   - Assert logs contain no patient UUID/API key.

3. **Unhandled exception path remains sanitized**
   - Force server error
   - Assert no PHI in logs or error response.

4. **Header redaction enforcement**
   - Send `Authorization` + `x-api-key`
   - Assert neither appears in logs.

5. **Unknown-key PHI policy test**
   - Put PHI in `clinicalData.notes`
   - Assert chosen policy (see Section 6) is enforced.

---

## 6) Policy Decision (Must Be Explicit)

Choose one and enforce/document consistently:

### Option A (Recommended)
**Never log request body for `/encounters` and `/audit/encounters` routes.**
- Log method/path/status/duration/request-id/user-id hash only.

### Option B
Log body with full recursive redaction.

Recommendation: **Option A** for strongest HIPAA posture and lower maintenance risk.

---

## 7) Documentation Updates (Explicit Requirement Coverage)

Update `README.md` with:
- **PHI Logging Policy**
- **Redaction Architecture** (filter + middleware + handler behavior)
- **Regression Test Coverage**
- **Known limitations + production enhancements**

This ensures the requirement is explicitly satisfied in reviewer-facing docs.

---

## 8) Execution Order (Fastest Safe Path)

1. Implement global log filter + header redaction
2. Add metadata-only request logging middleware
3. Tighten exception logging context
4. Add enforcement tests
5. Update README sections
6. Run verification:
   - `uv run pytest -q`
   - Confirm no PHI string leakage in caplog assertions

---

## Definition of Done
- Redaction enforced centrally (not optional)
- Encounter/audit request logs do not expose PHI payloads
- Error logs remain generic and sanitized
- Regression tests fail on PHI leakage
- README explicitly documents policy and controls
