from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5

from flask import Flask

from jimini_api.api.audit import audit_bp
from jimini_api.api.encounters import encounters_bp
from jimini_api.api.health import health_bp
from jimini_api.config import settings
from jimini_api.core.error_handlers import register_error_handlers
from jimini_api.core.logging import configure_logging
from jimini_api.models.user import User
from jimini_api.repositories.in_memory.audit_repository import InMemoryAuditRepository
from jimini_api.repositories.in_memory.encounter_repository import InMemoryEncounterRepository
from jimini_api.repositories.in_memory.uow import InMemoryUnitOfWork
from jimini_api.repositories.in_memory.user_repository import InMemoryUserRepository
from jimini_api.services.audit_service import AuditService
from jimini_api.services.encounter_service import EncounterService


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

    app.register_blueprint(health_bp)
    app.register_blueprint(encounters_bp)
    app.register_blueprint(audit_bp)
    register_error_handlers(app)
    return app


app = create_app()
