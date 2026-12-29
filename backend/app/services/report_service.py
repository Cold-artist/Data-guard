import csv
import io
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.anomaly import AnomalyResult
from app.models.monitoring import DriftAssessment
from app.models.profile import DatasetProfile
from app.models.quality import QualityAssessment
from app.models.validation import QualityIssue
from app.services.dataset_service import _get_dataset_version, _get_owned_dataset


def _build_recommendations(qa, issues, anomalies, drift) -> list[str]:
    recs = []
    if qa is not None:
        dims = qa.dimension_scores_json or {}
        comp = dims.get("completeness", {}).get("score")
        uniq = dims.get("uniqueness", {}).get("score")
        val = dims.get("validity", {}).get("score")
        if comp is not None and comp < 90:
            recs.append(f"Completeness is {comp}% — audit upstream sources for missing/null values.")
        if uniq is not None and uniq < 95:
            recs.append(f"Uniqueness is {uniq}% — inspect duplicate records and ingestion deduplication.")
        if val is not None and val < 90:
            recs.append(f"Validity is {val}% — review blank strings, invalid dates, or non-finite values.")
    open_crit = [i for i in issues if i["status"] in ("Open", "Investigating") and i["severity"] in ("Critical", "High")]
    if open_crit:
        recs.append(f"Resolve {len(open_crit)} open Critical/High quality issue(s) first.")
    if anomalies:
        recs.append(f"Review top {len(anomalies)} detected statistical/ML outlier(s) and label TP/FP feedback.")
    if drift and drift.get("overall_status") in ("Moderate Drift", "Significant Drift"):
        recs.append(f"Investigate {drift['overall_status']} across {drift['drifted_columns_count']} column(s).")
    if not recs:
        recs.append("No critical problems recorded in the current assessment. Continue scheduled checks.")
    return recs


def build_report_data(user_id: str, dataset_id: str, version_id: str | None = None) -> dict:
    dataset = _get_owned_dataset(user_id, dataset_id)
    version = _get_dataset_version(dataset, version_id)

    profile = DatasetProfile.query.filter_by(version_id=version.id).first()
    qa = (
        QualityAssessment.query.filter_by(dataset_id=dataset.id, version_id=version.id)
        .order_by(QualityAssessment.created_at.desc())
        .first()
    )
    issues = [
        i.to_dict()
        for i in QualityIssue.query.filter_by(dataset_id=dataset.id, version_id=version.id)
        .order_by(QualityIssue.detected_at.desc())
        .limit(50)
        .all()
    ]
    anomalies = [
        a.to_dict()
        for a in AnomalyResult.query.filter_by(dataset_id=dataset.id, version_id=version.id)
        .order_by(AnomalyResult.score.desc().nullslast())
        .limit(50)
        .all()
    ]
    drift_obj = (
        DriftAssessment.query.filter_by(dataset_id=dataset.id, current_version_id=version.id)
        .order_by(DriftAssessment.created_at.desc())
        .first()
    )
    drift = drift_obj.to_dict() if drift_obj else None

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset": {
            "id": dataset.id,
            "name": dataset.name,
            "description": dataset.description,
            "version_number": version.version_number,
            "original_filename": version.original_filename,
            "file_format": version.file_format,
            "row_count": version.row_count,
            "col_count": version.col_count,
            "file_size_bytes": version.file_size_bytes,
        },
        "profile": profile.to_dict() if profile else None,
        "quality_assessment": qa.to_dict() if qa else None,
        "issues": issues,
        "anomalies": anomalies,
        "drift": drift,
        "recommendations": _build_recommendations(qa, issues, anomalies, drift),
    }


def render_report_csv(report: dict) -> str:
    buf = io.StringIO()
    writer = csv.writer(buf)
    ds = report["dataset"]
    writer.writerow(["Section", "Metric / Field", "Value", "Details"])
    writer.writerow(["Dataset", "Name", ds["name"], f"v{ds['version_number']} ({ds['file_format']})"])
    writer.writerow(["Dataset", "Rows / Columns", f"{ds['row_count']} / {ds['col_count']}", ds["original_filename"]])

    qa = report["quality_assessment"]
    if qa:
        writer.writerow(["Quality", "Overall Score", qa["overall_score"], qa["classification"]])
        for dim, info in (qa.get("dimensions") or {}).items():
            val = info["score"] if info.get("available") else "Unavailable"
            writer.writerow(["Quality", dim.title(), val, info.get("reason", "")])

    for issue in report["issues"]:
        writer.writerow(
            ["Issue", issue["title"], f"{issue['severity']} ({issue['status']})", issue["description"]]
        )

    for anom in report["anomalies"][:25]:
        writer.writerow(
            [
                "Anomaly",
                f"{anom['column_name']} (row {anom['row_ref']})",
                f"{anom['method']} score={anom['score']}",
                anom["explanation"],
            ]
        )

    if report["drift"]:
        d = report["drift"]
        writer.writerow(["Drift", "Overall Status", d["overall_status"], d["schema_diff"].get("summary", "")])

    for rec in report["recommendations"]:
        writer.writerow(["Recommendation", "", "", rec])

    return buf.getvalue()


def render_report_pdf(report: dict) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=letter, title=f"DataGuard Report - {report['dataset']['name']}")
    styles = getSampleStyleSheet()
    elements = []

    ds = report["dataset"]
    elements.append(Paragraph("DataGuard — Data Quality Report", styles["Title"]))
    elements.append(Paragraph(f"Dataset: <b>{ds['name']}</b> (v{ds['version_number']}, {ds['file_format'].upper()})", styles["Normal"]))
    elements.append(Paragraph(f"Generated: {report['generated_at'][:19]} UTC", styles["Normal"]))
    elements.append(Spacer(1, 12))

    # Overview Table
    ov_rows = [
        ["Metric", "Value"],
        ["Original File", ds["original_filename"]],
        ["Rows / Columns", f"{ds['row_count']:,} / {ds['col_count']}"],
        ["File Size (bytes)", f"{ds['file_size_bytes']:,}"],
    ]
    if report["profile"]:
        p = report["profile"]
        ov_rows.append(["Duplicate Rows", f"{p['duplicate_row_count']} ({p['duplicate_row_pct']}%)"])
        ov_rows.append(["Missing Cells", f"{p['missing_cell_count']} ({p['missing_cell_pct']}%)"])

    ov_tbl = Table(ov_rows, colWidths=[180, 320])
    ov_tbl.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4f46e5")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(Paragraph("Dataset Overview", styles["Heading2"]))
    elements.append(ov_tbl)
    elements.append(Spacer(1, 12))

    # Quality Assessment
    elements.append(Paragraph("Quality Assessment", styles["Heading2"]))
    qa = report["quality_assessment"]
    if not qa:
        elements.append(Paragraph("No quality assessment computed yet for this version.", styles["Normal"]))
    else:
        elements.append(
            Paragraph(
                f"Overall Score: <b>{qa['overall_score']} / 100</b> ({qa['classification']}) — "
                f"{qa['available_dimensions_count']} of 5 dimensions evaluated.",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 6))
        q_rows = [["Dimension", "Score", "Status"]]
        for dim, info in (qa.get("dimensions") or {}).items():
            q_rows.append(
                [
                    dim.title(),
                    f"{info['score']}%" if info.get("available") else "N/A",
                    "Evaluated" if info.get("available") else "Unavailable",
                ]
            )
        q_tbl = Table(q_rows, colWidths=[180, 140, 180])
        q_tbl.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
                    ("FONTSIZE", (0, 0), (-1, -1), 9),
                    ("PADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        elements.append(q_tbl)
    elements.append(Spacer(1, 12))

    # Issues
    elements.append(Paragraph(f"Quality Issues ({len(report['issues'])})", styles["Heading2"]))
    if not report["issues"]:
        elements.append(Paragraph("No quality issues recorded.", styles["Normal"]))
    else:
        for issue in report["issues"][:15]:
            elements.append(
                Paragraph(
                    f"• [{issue['severity']} / {issue['status']}] <b>{issue['title']}</b> — {issue['description']}",
                    styles["Normal"],
                )
            )
    elements.append(Spacer(1, 12))

    # Anomalies
    elements.append(Paragraph(f"Detected Anomalies (showing top {min(10, len(report['anomalies']))} of {len(report['anomalies'])})", styles["Heading2"]))
    if not report["anomalies"]:
        elements.append(Paragraph("No statistical or ML anomalies recorded.", styles["Normal"]))
    else:
        for anom in report["anomalies"][:10]:
            elements.append(
                Paragraph(
                    f"• [{anom['method'].upper()} / {anom['severity']}] Row {anom['row_ref']} ({anom['column_name']}): {anom['explanation']}",
                    styles["Normal"],
                )
            )
    elements.append(Spacer(1, 12))

    # Drift
    if report["drift"]:
        d = report["drift"]
        elements.append(Paragraph("Latest Drift & Schema Summary", styles["Heading2"]))
        elements.append(
            Paragraph(
                f"Status: <b>{d['overall_status']}</b> · Drifted columns: {d['drifted_columns_count']} · Schema: {d['schema_diff'].get('summary', 'No changes')}",
                styles["Normal"],
            )
        )
        elements.append(Spacer(1, 12))

    # Recommendations
    elements.append(Paragraph("Recommendations", styles["Heading2"]))
    for rec in report["recommendations"]:
        elements.append(Paragraph(f"• {rec}", styles["Normal"]))

    doc.build(elements)
    return buf.getvalue()
