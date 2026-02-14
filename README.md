# JiminiHealth Take-Home — HIPAA-Compliant Patient Encounter API

## Setup & Running

### Prerequisites
- Python 3.12+
- `uv` installed

### Install dependencies
```bash
uv sync
```

### Run API (dev)
```bash
PYTHONPATH=src uv run flask --app jimini_api.app run --debug
```

### Run tests
```bash
uv run pytest
```

### Run quality checks
```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy src
```

## Current Foundation
- Flask app factory scaffold (`src/jimini_api/app.py`)
- Health endpoint (`GET /health`)
- Basic test setup with pytest + coverage
- Lint/format/type-check setup via Ruff + mypy
- Pre-commit configuration

## Next Implementation Steps
1. Build encounter domain models + schemas
2. Add auth middleware (mock token-based)
3. Implement `POST /encounters`
4. Implement `GET /encounters/:encounterId`
5. Implement `GET /audit/encounters`
6. Add critical tests for validation, auth, and PHI-safe behavior
