from __future__ import annotations

from typing import cast
from uuid import UUID

from flask import Blueprint, Response, current_app, g, jsonify, request
from pydantic import ValidationError

from jimini_api.core.auth import require_api_key
from jimini_api.core.errors import RequestValidationError
from jimini_api.models.audit_event import AuditEvent
from jimini_api.schemas.audit import (
    AuditEventResponse,
    ListAuditQueryParams,
    ListAuditResponse,
)
from jimini_api.services.audit_service import AuditService

audit_bp = Blueprint("audit", __name__)


@audit_bp.get("/audit/encounters")
@require_api_key
def get_audit_encounters() -> tuple[Response, int]:
    raw_params = {
        "startDate": request.args.get("startDate"),
        "endDate": request.args.get("endDate"),
        "encounterId": request.args.get("encounterId"),
    }

    try:
        params = ListAuditQueryParams.model_validate(raw_params)
    except ValidationError as exc:
        details: list[dict[str, str]] = []
        for err in exc.errors():
            field = ".".join(str(x) for x in err["loc"]) or "query"
            details.append({"field": field, "issue": err["msg"]})
        raise RequestValidationError(details) from exc

    service = _get_service()
    events = service.list_audit_events(
        actor_id=UUID(g.actor_id),
        start_date=params.startDate,
        end_date=params.endDate,
        encounter_id=params.encounterId,
    )

    response = ListAuditResponse(
        items=[_to_response(event) for event in events if event.resource_id],
        count=len([event for event in events if event.resource_id]),
    )
    return jsonify(response.model_dump(mode="json")), 200


def _to_response(event: AuditEvent) -> AuditEventResponse:
    return AuditEventResponse(
        auditId=event.audit_id,
        timestamp=event.timestamp,
        actorId=event.actor_id,
        action=event.action,
        resourceType=event.resource_type,
        resourceId=event.resource_id,
        outcome=event.outcome,
    )


def _get_service() -> AuditService:
    service = current_app.extensions.get("audit_service")
    if service is None:
        msg = "audit_service not initialized"
        raise RuntimeError(msg)
    return cast(AuditService, service)
