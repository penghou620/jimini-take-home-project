from __future__ import annotations

import logging
import time
from uuid import NAMESPACE_URL, uuid4, uuid5

from flask import Flask, Response, g, request

from jimini_api.api.audit import audit_bp
from jimini_api.api.encounters import encounters_bp
from jimini_api.api.health import health_bp
from jimini_api.config import settings
from jimini_api.core.error_handlers import register_error_handlers
from jimini_api.core.logging import configure_logging, redact_payload
from jimini_api.models.user import User
from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from jimini_api.repositories.in_memory.user_repository import InMemoryUserRepository
from jimini_api.services.audit_service import AuditService
from jimini_api.services.encounter_service import EncounterService

request_logger = logging.getLogger("jimini_api.request")
SENSITIVE_LOG_PATH_PREFIXES = ("/encounters", "/audit/encounters")


def _is_sensitive_path(path: str) -> bool:
    return any(path.startswith(prefix) for prefix in SENSITIVE_LOG_PATH_PREFIXES)


def create_app() -> Flask:
    configure_logging(settings.log_level)

    app = Flask(__name__)

    encounter_repo = InMemoryEncounterRepository()
    audit_repo = InMemoryAuditRepository()
    user = User(id=uuid5(NAMESPACE_URL, "jimini-default-user"), api_key=settings.api_auth_token)
    user_repo = InMemoryUserRepository(users=[user])
    uow = InMemoryUnitOfWork(encounter_repo=encounter_repo, audit_repo=audit_repo)
    encounter_service = EncounterService(uow=uow)
    audit_service = AuditService(audit_repo=audit_repo)

    app.extensions["user_repo"] = user_repo
    app.extensions["encounter_service"] = encounter_service
    app.extensions["audit_service"] = audit_service
    app.extensions["encounter_repo"] = encounter_repo
    app.extensions["audit_repo"] = audit_repo

    @app.before_request
    def log_request_start() -> None:
        g.request_started_at = time.perf_counter()
        g.request_id = str(uuid4())

        log_context: dict[str, object] = {
            "request_id": g.request_id,
            "method": request.method,
            "path": request.path,
        }

        if not _is_sensitive_path(request.path):
            log_context["query"] = redact_payload(request.args.to_dict(flat=True))

        request_logger.info("request.start", extra=log_context)

    @app.after_request
    def log_request_end(response: Response) -> Response:
        started_at = getattr(g, "request_started_at", None)
        duration_ms: float | None = None
        if isinstance(started_at, float):
            duration_ms = round((time.perf_counter() - started_at) * 1000.0, 2)

        request_logger.info(
            "request.end",
            extra={
                "request_id": getattr(g, "request_id", None),
                "method": request.method,
                "path": request.path,
                "status_code": response.status_code,
                "duration_ms": duration_ms,
            },
        )
        return response

    app.register_blueprint(health_bp)
    app.register_blueprint(encounters_bp)
    app.register_blueprint(audit_bp)
    register_error_handlers(app)
    return app


app = create_app()
