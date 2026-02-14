from __future__ import annotations

import logging

from flask import Flask, Response, jsonify

from jimini_api.core.errors import AppError, InternalServerError

logger = logging.getLogger(__name__)


def register_error_handlers(app: Flask) -> None:
    @app.errorhandler(AppError)
    def handle_app_error(err: AppError) -> tuple[Response, int]:
        body = {
            "error": {
                "code": err.code,
                "message": err.message,
                "details": err.details,
            }
        }
        return jsonify(body), err.status_code

    @app.errorhandler(Exception)
    def handle_unexpected_error(err: Exception) -> tuple[Response, int]:
        logger.exception("Unhandled server error", extra={"error_type": type(err).__name__})
        generic = InternalServerError()
        body = {
            "error": {
                "code": generic.code,
                "message": generic.message,
                "details": None,
            }
        }
        return jsonify(body), generic.status_code
