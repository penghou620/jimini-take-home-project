# Test Taxonomy

This project uses a layered test strategy:

- `tests/unit/` — fast logic tests (services, repositories, schemas, core utilities)
- `tests/integration/` — internal component integration (service + repo + uow)
- `tests/api/` — Flask transport/contract tests (status codes, auth, envelopes)

## Marker usage

- `unit`
- `integration`
- `api`
- `slow`

Markers are auto-assigned from directory in `tests/conftest.py`.

## CI lanes (recommended)

- Fast PR lane: `pytest -m "unit or api"`
- Full lane/nightly: `pytest`
