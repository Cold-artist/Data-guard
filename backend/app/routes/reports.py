import io
import json

from flask import Blueprint, Response, request, send_file
from flask_jwt_extended import jwt_required

from app.services.report_service import (
    build_report_data,
    render_report_csv,
    render_report_pdf,
)
from app.utils.auth import get_current_user
from app.utils.errors import ApiError
from app.utils.responses import success_response

reports_bp = Blueprint("reports", __name__, url_prefix="/api/reports")


@reports_bp.get("/<dataset_id>")
@jwt_required()
def get_report(dataset_id: str):
    user = get_current_user()
    fmt = (request.args.get("format") or "json").lower()
    version_id = request.args.get("version_id") or None
    download = request.args.get("download", "false").lower() == "true"

    if fmt not in ("json", "csv", "pdf"):
        raise ApiError("Unsupported report format. Use json, csv, or pdf.", 400, "unsupported_format")

    report = build_report_data(user.id, dataset_id, version_id=version_id)
    safe_name = "".join(c if c.isalnum() or c in "-_" else "_" for c in report["dataset"]["name"])

    if fmt == "json":
        if download:
            return Response(
                json.dumps(report, indent=2),
                mimetype="application/json",
                headers={"Content-Disposition": f'attachment; filename="dataguard_{safe_name}.json"'},
            )
        return success_response({"report": report})

    if fmt == "csv":
        csv_text = render_report_csv(report)
        return Response(
            csv_text,
            mimetype="text/csv; charset=utf-8",
            headers={"Content-Disposition": f'attachment; filename="dataguard_{safe_name}.csv"'},
        )

    pdf_bytes = render_report_pdf(report)
    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=f"dataguard_{safe_name}.pdf",
    )
