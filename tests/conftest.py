from __future__ import annotations

import pytest
from flask import Flask
from flask.testing import FlaskClient

from jimini_api.app import create_app
from jimini_api.config import settings


@pytest.fixture
def app() -> Flask:
    return create_app()


@pytest.fixture
def client(app: Flask) -> FlaskClient:
    return app.test_client()


@pytest.fixture
def auth_headers() -> dict[str, str]:
    return {"x-api-key": settings.api_auth_token}
