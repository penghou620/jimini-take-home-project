# Gap Report — JiminiHealth Take-Home (Assignment 1)

## Scope of Review
Compared:
- `proj-requirements.md` (source requirements)
- `REQUIREMENTS_CHECKLIST.md` (current checklist + traceability matrix)

---

## Executive Summary
- **Requirements coverage in checklist:** High (all major assignment, testing, documentation, and submission requirements are represented)
- **Current fulfillment status:** Low (planning/docs done, implementation not started)
- **Primary risk:** Time-boxed delivery (~2 hours expected) vs breadth of security + audit + testing expectations

---

## Covered Well (No Major Gap in Planning)

1. **Assignment selection clarity**
   - Assignment 1 explicitly selected.

2. **Endpoint coverage**
   - `POST /encounters`
   - `GET /encounters/:encounterId`
   - `GET /encounters` for filtering interpretation
   - `GET /audit/encounters`

3. **Data model coverage**
   - All specified fields listed including metadata fields.

4. **Security requirements coverage**
   - PHI redaction called out.
   - Boundary validation called out.
   - Auth required + documented.
   - Error leakage concerns included.

5. **Testing/documentation deliverables**
   - 2–3 critical tests included.
   - Testing strategy write-up requirements captured.
   - README expectations captured.

6. **Traceability**
   - Matrix maps source requirements to checklist sections.

---

## Gaps / Under-Specified Areas (Need Implementation Decisions)

1. **Audit trail event model not yet defined**
   - Requirement: "track who accessed what data and when"
   - Gap: no concrete schema yet for audit events (e.g., actorId, action, resourceType, resourceId, timestamp, requestId).
   - Recommendation: define audit event interface before coding.

2. **Authentication contract not yet fixed**
   - Requirement allows API key/JWT/mock auth.
   - Gap: request/response semantics for auth failures not yet specified.
   - Recommendation: lock API key approach (e.g., `x-api-key`) + 401 error format.

3. **Redaction policy boundaries not fully explicit**
   - Gap: fields beyond `patientId` and names (free-text PHI in `clinicalData`) are not fully addressed.
   - Recommendation: define redaction strategy scope for logs:
     - Always redact known structured identifiers.
     - Never log raw request bodies.
     - Log only safe metadata.

4. **Filter API contract details not finalized**
   - Gap: exact query param names, semantics, and validation behavior not specified.
   - Recommendation: standardize params (`providerId`, `patientId`, `startDate`, `endDate`) and invalid-range behavior.

5. **Error envelope format not defined**
   - Gap: "detailed actionable errors" exists, but response schema isn’t fixed.
   - Recommendation: define consistent error shape (code/message/details).

6. **Encounter type validation source not defined**
   - Gap: enum handling for encounter types not finalized (strict enum vs extensible string + allowlist config).
   - Recommendation: start with strict enum from prompt, keep extension point in schema.

7. **Test target list not fixed to exactly 2–3 critical tests**
   - Gap: test candidates exist conceptually, but final 3 tests not locked.
   - Recommendation: pre-select 3 critical tests now to avoid scope creep.

8. **Production considerations section not yet drafted**
   - Gap: README requirement captured, but no concrete bullet list prepared.
   - Recommendation: draft short production-delta list early (DB, secrets manager, structured logging, monitoring, RBAC, at-rest encryption, HIPAA controls).

---

## Fulfillment Status Snapshot (Today)
- Requirements decomposition/checklist: ✅ complete
- Traceability matrix: ✅ complete
- API implementation: ❌ not started
- Validation/auth/redaction code: ❌ not started
- Tests: ❌ not started
- README/testing philosophy: ❌ not started

---

## Highest-Risk Items for Reviewer Evaluation
1. **PHI safety in logs and errors** (security red flag if mishandled)
2. **Audit endpoint usefulness/completeness**
3. **Clarity/consistency of validation and error responses**
4. **Whether tests prove critical behavior vs superficial checks**

---

## Recommended Next Steps (Order)
1. Freeze API contracts (routes, query params, error envelope, auth header).
2. Implement redaction-safe logger + global error handling first.
3. Implement encounter create/get/list with validation.
4. Add audit event recording + audit query endpoint.
5. Implement exactly 3 critical tests.
6. Write README + testing strategy + production deltas.

---

## Overall Assessment
- **Planning quality:** Strong
- **Checklist completeness:** Strong
- **Execution completeness:** Not started (expected at this stage)
- **Readiness to begin coding:** High
