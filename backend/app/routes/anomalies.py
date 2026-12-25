from flask import Blueprint, request
from flask_jwt_extended import jwt_required

from app.schemas.anomaly import AnomalyFeedbackSchema, RunAnomaliesSchema
from app.services.anomaly_service import (
    list_anomalies,
    run_anomalies,
    submit_anomaly_feedback,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

anomalies_bp = Blueprint("anomalies", __name__, url_prefix="/api/datasets")
feedback_bp = Blueprint("anomaly_feedback", __name__, url_prefix="/api/anomalies")
run_anomalies_schema = RunAnomaliesSchema()
feedback_schema = AnomalyFeedbackSchema()


@feedback_bp.post("/<anomaly_id>/feedback")
@jwt_required()
def post_anomaly_feedback(anomaly_id: str):
    user = get_current_user()
    payload = request.get_json(silent=True)
    if not isinstance(payload, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")
    data = feedback_schema.load(payload)
    fb = submit_anomaly_feedback(
        user_id=user.id,
        anomaly_id=anomaly_id,
        label=data["label"],
        comment=data.get("comment"),
    )
    return success_response({"feedback": fb})


def _parse_int(name: str, default: int, min_v: int, max_v: int) -> int:
    raw = request.args.get(name)
    if raw is None or raw == "":
        return default
    try:
        v = int(raw)
    except ValueError as exc:
        raise ApiError(f"Query parameter '{name}' must be an integer.", 400, "validation_error") from exc
    return max(min_v, min(v, max_v))


@anomalies_bp.post("/<dataset_id>/anomalies")
@jwt_required()
def trigger_anomalies(dataset_id: str):
    user = get_current_user()
    raw_body = request.get_json(silent=True) if request.is_json else {}
    if raw_body is None:
        raw_body = {}
    if not isinstance(raw_body, dict):
        raise ApiError("Request body must be valid JSON.", 400, "invalid_json")

    data = run_anomalies_schema.load(raw_body)
    version_id = request.args.get("version_id") or data.get("version_id")
    result = run_anomalies(
        user_id=user.id,
        dataset_id=dataset_id,
        version_id=version_id,
        methods=data["methods"],
        iqr_multiplier=data["iqr_multiplier"],
        z_threshold=data["z_threshold"],
        contamination=data["contamination"],
        include_categorical_features=data["include_categorical_features"],
        rare_threshold=data["rare_threshold"],
        columns=data.get("columns"),
    )
    return success_response(result)


@anomalies_bp.get("/<dataset_id>/anomalies")
@jwt_required()
def fetch_anomalies(dataset_id: str):
    user = get_current_user()
    version_id = request.args.get("version_id")
    method = request.args.get("method") or None
    severity = request.args.get("severity") or None
    column_name = request.args.get("column_name") or None
    page = _parse_int("page", 1, 1, 10000)
    per_page = _parse_int("per_page", 25, 1, 100)

    items, total, summary = list_anomalies(
        user_id=user.id,
        dataset_id=dataset_id,
        version_id=version_id,
        method=method,
        severity=severity,
        column_name=column_name,
        page=page,
        per_page=per_page,
    )
    total_pages = (total + per_page - 1) // per_page if per_page > 0 else 0
    return success_response(
        {"items": items, "summary": summary},
        meta={"page": page, "per_page": per_page, "total": total, "total_pages": total_pages},
    )
