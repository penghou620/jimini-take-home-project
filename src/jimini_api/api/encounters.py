from __future__ import annotations

from typing import cast
from uuid import UUID

from flask import Blueprint, Response, current_app, g, jsonify, request
from pydantic import ValidationError

from jimini_api.core.auth import require_api_key
from jimini_api.core.errors import RequestValidationError
from jimini_api.models.encounter import Encounter
from jimini_api.schemas.encounters import (
    CreateEncounterRequest,
    EncounterResponse,
    ListEncountersQueryParams,
    ListEncountersResponse,
)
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
    response = _to_response(encounter)
    return jsonify(response.model_dump(mode="json")), 201


@encounters_bp.get("/encounters/<encounter_id>")
@require_api_key
def get_encounter(encounter_id: str) -> tuple[Response, int]:
    try:
        parsed_encounter_id = UUID(encounter_id)
    except ValueError as exc:
        raise RequestValidationError([{"field": "encounterId", "issue": "Invalid UUID"}]) from exc

    service = _get_service()
    encounter = service.get_encounter(actor_id=UUID(g.actor_id), encounter_id=parsed_encounter_id)
    response = _to_response(encounter)
    return jsonify(response.model_dump(mode="json")), 200


@encounters_bp.get("/encounters")
@require_api_key
def list_encounters() -> tuple[Response, int]:
    raw_params = {
        "providerId": request.args.get("providerId"),
        "patientId": request.args.get("patientId"),
        "startDate": request.args.get("startDate"),
        "endDate": request.args.get("endDate"),
    }

    try:
        params = ListEncountersQueryParams.model_validate(raw_params)
    except ValidationError as exc:
        details: list[dict[str, str]] = []
        for err in exc.errors():
            field = ".".join(str(x) for x in err["loc"]) or "query"
            details.append({"field": field, "issue": err["msg"]})
        raise RequestValidationError(details) from exc

    service = _get_service()
    encounters = service.list_encounters(
        actor_id=UUID(g.actor_id),
        provider_id=params.providerId,
        patient_id=params.patientId,
        start_date=params.startDate,
        end_date=params.endDate,
    )
    response = ListEncountersResponse(
        items=[_to_response(item) for item in encounters],
        count=len(encounters),
    )
    return jsonify(response.model_dump(mode="json")), 200


def _to_response(encounter: Encounter) -> EncounterResponse:
    return EncounterResponse(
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


def _get_service() -> EncounterService:
    service = current_app.extensions.get("encounter_service")
    if service is None:
        msg = "encounter_service not initialized"
        raise RuntimeError(msg)
    return cast(EncounterService, service)
