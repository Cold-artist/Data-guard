from flask import Flask

from app.config import CONFIG_MAP
from app.extensions import cors, db, jwt, migrate
from app.models.user import TokenBlocklist
from app.routes.anomalies import anomalies_bp, feedback_bp
from app.routes.auth import auth_bp
from app.routes.dashboard import dashboard_bp
from app.routes.datasets import datasets_bp
from app.routes.drift import drift_bp
from app.routes.health import health_bp
from app.routes.issues import issues_bp
from app.routes.notifications import notifications_bp
from app.routes.profiling import profiling_bp
from app.routes.quality import quality_bp
from app.routes.reports import reports_bp
from app.routes.validation import validation_bp
from app.utils.errors import error_response, register_error_handlers


def _register_jwt_handlers():
    @jwt.token_in_blocklist_loader
    def is_token_revoked(_jwt_header, jwt_payload: dict) -> bool:
        jti = jwt_payload.get("jti")
        if not jti:
            return True
        return TokenBlocklist.query.filter_by(jti=jti).first() is not None

    @jwt.revoked_token_loader
    def revoked_token_response(_jwt_header, _jwt_payload):
        return error_response("token_revoked", "Token has been revoked.", 401)

    @jwt.expired_token_loader
    def expired_token_response(_jwt_header, _jwt_payload):
        return error_response("token_expired", "Token has expired.", 401)

    @jwt.invalid_token_loader
    def invalid_token_response(_reason: str):
        return error_response("invalid_token", "Invalid authentication token.", 401)

    @jwt.unauthorized_loader
    def missing_token_response(_reason: str):
        return error_response("unauthorized", "Missing authentication token.", 401)


def create_app(config_name: str = "development") -> Flask:
    app = Flask(__name__)
    config_cls = CONFIG_MAP.get(config_name)
    if config_cls is None:
        raise ValueError(f"Unknown configuration name: {config_name}")
    app.config.from_object(config_cls() if config_name == "production" else config_cls)

    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    cors.init_app(
        app,
        resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}},
        supports_credentials=False,
    )

    _register_jwt_handlers()
    register_error_handlers(app)

    # Ensure models are imported for Flask-Migrate discovery
    from app import models  # noqa: F401

    app.register_blueprint(health_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(datasets_bp)
    app.register_blueprint(profiling_bp)
    app.register_blueprint(quality_bp)
    app.register_blueprint(validation_bp)
    app.register_blueprint(anomalies_bp)
    app.register_blueprint(feedback_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(issues_bp)
    app.register_blueprint(drift_bp)
    app.register_blueprint(reports_bp)
    app.register_blueprint(notifications_bp)

    @app.after_request
    def apply_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    return app
