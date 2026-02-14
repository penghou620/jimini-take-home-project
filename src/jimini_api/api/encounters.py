from __future__ import annotations

from typing import cast
from uuid import UUID

from flask import Blueprint, Response, current_app, g, jsonify, request
from pydantic import ValidationError

from jimini_api.core.auth import require_api_key
from jimini_api.core.errors import RequestValidationError
from jimini_api.schemas.encounters import CreateEncounterRequest, EncounterResponse
from jimini_api.services.encounter_service import EncounterService

encounters_bp = Blueprint("encounters", __name__)


@encounters_bp.post("/encounters")
@require_api_key
def create_encounter() -> tuple[Response, int]:
    json_data = request.get_json(silent=True)
    if not isinstance(json_data, dict):
        raise RequestValidationError([{"field": "body", "issue": "JSON object is required"}])

    try:
        payload = CreateEncounterRequest.model_validate(json_data)
    except ValidationError as exc:
        details: list[dict[str, str]] = []
        for err in exc.errors():
            field = ".".join(str(x) for x in err["loc"]) or "body"
            details.append({"field": field, "issue": err["msg"]})
        raise RequestValidationError(details) from exc

    service = _get_service()
    encounter = service.create_encounter(actor_id=UUID(g.actor_id), payload=payload)
    response = EncounterResponse(
        encounterId=encounter.encounter_id,
        patientId=encounter.patient_id,
        providerId=encounter.provider_id,
        encounterDate=encounter.encounter_date,
        encounterType=encounter.encounter_type,
        clinicalData=encounter.clinical_data,
        created_at=encounter.created_at,
        updated_at=encounter.updated_at,
        created_by=encounter.created_by,
    )
    return jsonify(response.model_dump(mode="json")), 201


def _get_service() -> EncounterService:
    service = current_app.extensions.get("encounter_service")
    if service is None:
        msg = "encounter_service not initialized"
        raise RuntimeError(msg)
    return cast(EncounterService, service)
