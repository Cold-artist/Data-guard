from flask import Blueprint
from sqlalchemy import text

from app.extensions import db
from app.utils.responses import success_response

health_bp = Blueprint("health", __name__, url_prefix="/api")


@health_bp.get("/health")
def health_check():
    db_status = "ok"
    status_code = 200
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        db_status = "error"
        status_code = 503

    overall = "ok" if db_status == "ok" else "degraded"
    return success_response(
        {"status": overall, "database": db_status},
        status_code=status_code,
    )
