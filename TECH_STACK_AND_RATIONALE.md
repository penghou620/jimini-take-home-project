# Step 2 — Tech Stack & Rationale (Planning Only)

## Scope
This document defines the proposed technical stack for the Jimini Health take-home project before implementation. It is intentionally lightweight and focused on reviewer clarity: why each choice exists, what problem it solves, and what trade-offs are accepted.

---

## 1) Language & Runtime

## Python 3.12+
**Why**
- Strong ecosystem for API development, testing, and healthcare-adjacent tooling.
- Fast development velocity with clear readability.
- Broad reviewer familiarity.

**Trade-offs**
- Lower raw throughput vs. compiled runtimes; acceptable for take-home scope.

---

## 2) API Framework

## Flask (with Blueprints)
**Why**
- Minimal, explicit framework suitable for clean architecture in a small project.
- Easy to keep control over structure without framework magic.
- Works well with test client and extension ecosystem.

**Planned usage**
- Blueprints for route grouping (`/encounters`, `/health`).
- App factory pattern for testability and environment-based config.

**Trade-offs**
- More manual assembly vs. opinionated frameworks (e.g., FastAPI/Django).

---

## 3) Dependency & Environment Management

## uv (package/dependency management)
**Why**
- Fast, deterministic dependency operations.
- Lockfile support for reproducible installs.
- Cleaner onboarding for reviewers (`uv sync`, `uv run`).

## direnv + `.env`
**Why**
- Automatic loading of local environment variables/secrets on directory entry.
- Reduces accidental missing-env runtime failures.
- Keeps secrets out of code.

**Guardrails**
- Commit `.env.example` only; never commit real secrets.
- Add `.env` to `.gitignore`.

---

## 4) API Contracts & Validation

## Pydantic (or equivalent schema layer)
**Why**
- Strong request/response validation and typed contracts.
- Produces predictable error responses for invalid input.
- Improves confidence in edge-case handling.

**Planned usage**
- Validate query params for `GET /encounters` filters.
- Normalize and validate `encounterId` handling for `GET /encounters/:encounterId`.

---

## 5) Data Access Strategy

## Repository abstraction (in-memory first, DB-swappable)
**Why**
- Aligns with contract-freeze decision to support memory/DB swap.
- Keeps business logic independent from storage implementation.
- Enables clean transition to Postgres without route rewrites.

## Production note (future phase)
**Why not in this phase**
- Database support is explicitly out of scope for this project phase.
- Prioritizing in-memory repository keeps delivery focused and avoids premature complexity.

**Production path (future)**
- SQLAlchemy + Alembic will be the preferred production stack for persistence and schema migrations when DB support is required.

---

## 6) Testing Strategy

## pytest + Flask test client + coverage
**Why**
- Fast, readable tests with strong ecosystem support.
- Enables endpoint tests plus service/repository unit tests.
- Coverage report provides objective quality signal.

**Test focus areas**
- Contract behavior for both encounter endpoints.
- Filter edge cases and invalid input behavior.
- Repository behavior parity (in-memory vs. future DB).

---

## 7) Code Quality & Static Checks

## Ruff (lint + format)
**Why**
- Single fast tool for style + common bug patterns.
- Reduces style churn and review noise.

## mypy (optional but recommended)
**Why**
- Catches interface mismatches early (especially repository/service boundaries).

## pre-commit hooks
**Why**
- Enforces local quality gates before commits.

---

## 8) Runtime & Ops Baseline

## gunicorn (non-dev serving)
**Why**
- Production-style WSGI server for realistic run profile.
- Separation from Flask development server.

## Structured logging + request IDs
**Why**
- Improves debuggability and traceability during review.
- Supports future observability expansion.

## Health endpoint (`/health`)
**Why**
- Simple readiness signal for local/dev/prod checks.

---

## 9) CI & Developer Workflow

## GitHub Actions (or equivalent CI)
**Pipeline gates**
1. Install/sync deps via `uv`
2. Lint/format check (ruff)
3. Type check (mypy, if enabled)
4. Test + coverage (pytest)

**Why**
- Ensures repeatable quality checks and prevents regressions.

---

## 10) Optional Packaging/Delivery

## Docker (optional for submission polish)
**Why**
- Reproducible environment for reviewers.
- Reduces local setup variance.

**Trade-off**
- Extra maintenance overhead for a take-home; include only if time permits.

---

## Non-Goals for Step 2
- No implementation details or code in this step.
- No premature optimization or distributed architecture.
- No over-engineering beyond take-home evaluation needs.

---

## Final Stack Summary
- **Language:** Python 3.12+
- **Web/API:** Flask
- **Dependency mgmt:** uv
- **Env/secrets:** direnv + `.env` (`.env.example` tracked)
- **Validation/contracts:** Pydantic
- **Data layer:** Repository abstraction (in-memory only for this phase); SQLAlchemy + Alembic planned for production phase
- **Testing:** pytest + Flask test client + coverage
- **Quality:** Ruff, optional mypy, pre-commit
- **Runtime:** gunicorn, structured logs, request IDs, `/health`
- **CI:** GitHub Actions quality gates
- **Optional:** Docker for reproducible reviewer run

This stack is intentionally pragmatic: minimal complexity for fast delivery, with clear extension paths that demonstrate production-minded engineering decisions.