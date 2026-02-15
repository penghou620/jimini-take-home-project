from __future__ import annotations

from uuid import UUID

from flask import Blueprint, Flask

import pytest

from jimini_api.core.auth import require_api_key
from jimini_api.core.error_handlers import register_error_handlers
from jimini_api.models.user import User
from jimini_api.repositories.in_memory.user_repository import InMemoryUserRepository


def _app() -> Flask:
    app = Flask(__name__)
    user = User(id=UUID("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa"), api_key="good")
    app.extensions["user_repo"] = InMemoryUserRepository(users=[user])

    bp = Blueprint("t", __name__)

    @bp.get("/protected")
    @require_api_key
    def protected() -> tuple[dict[str, str], int]:
        return {"ok": "true"}, 200

    app.register_blueprint(bp)
    register_error_handlers(app)
    return app


@pytest.mark.unit
def test_require_api_key_missing_header_returns_401() -> None:
    app = _app()
    client = app.test_client()

    response = client.get("/protected")
    assert response.status_code == 401


@pytest.mark.unit
def test_require_api_key_invalid_header_returns_401() -> None:
    app = _app()
    client = app.test_client()

    response = client.get("/protected", headers={"x-api-key": "bad"})
    assert response.status_code == 401


@pytest.mark.unit
def test_require_api_key_valid_header_allows_access() -> None:
    app = _app()
    client = app.test_client()

    response = client.get("/protected", headers={"x-api-key": "good"})
    assert response.status_code == 200
