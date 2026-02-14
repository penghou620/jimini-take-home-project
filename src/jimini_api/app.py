from flask import Flask

from jimini_api.api.health import health_bp


def create_app() -> Flask:
    app = Flask(__name__)
    app.register_blueprint(health_bp)
    return app


app = create_app()
