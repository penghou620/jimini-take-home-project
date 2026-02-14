from flask import Blueprint, Response, jsonify

health_bp = Blueprint("health", __name__)


@health_bp.get("/health")
def healthcheck() -> tuple[Response, int]:
    return jsonify({"status": "ok"}), 200
