from datetime import datetime, timedelta, timezone

from sqlalchemy import func

from app.extensions import db
from app.models.anomaly import AnomalyResult
from app.models.dataset import Dataset, DatasetVersion
from app.models.quality import QualityAssessment
from app.models.validation import QualityIssue


def get_dashboard_summary(
    user_id: str,
    dataset_id: str | None = None,
    days: int | None = None,
) -> dict:
    ds_query = Dataset.query.filter(
        Dataset.user_id == user_id,
        Dataset.deleted_at.is_(None),
    )
    if dataset_id:
        ds_query = ds_query.filter(Dataset.id == dataset_id)

    datasets = ds_query.all()
    ds_ids = [d.id for d in datasets]
    ds_name_map = {d.id: d.name for d in datasets}

    if not ds_ids:
        return {
            "kpis": {
                "total_datasets": 0,
                "total_records": 0,
                "average_quality_score": None,
                "open_issues_count": 0,
                "critical_high_issues_count": 0,
                "total_anomalies": 0,
            },
            "quality_trends": [],
            "issues_by_severity": {"Critical": 0, "High": 0, "Medium": 0, "Low": 0},
            "issues_by_status": {"Open": 0, "Investigating": 0, "Resolved": 0, "Ignored": 0},
            "anomalies_by_method": {},
            "recent_activity": [],
        }

    cutoff = None
    if days and days > 0:
        cutoff = datetime.now(timezone.utc) - timedelta(days=int(days))

    # Total records from latest version of each active dataset
    total_records = 0
    for ds in datasets:
        ver = ds.get_current_version()
        if ver:
            total_records += int(ver.row_count or 0)

    # Latest quality assessment per dataset for honest average quality score
    qa_query = QualityAssessment.query.filter(QualityAssessment.dataset_id.in_(ds_ids))
    if cutoff:
        qa_query = qa_query.filter(QualityAssessment.created_at >= cutoff)
    assessments = qa_query.order_by(QualityAssessment.created_at.asc()).all()

    latest_score_by_ds: dict[str, float] = {}
    for qa in assessments:
        latest_score_by_ds[qa.dataset_id] = float(qa.overall_score)
    avg_score = (
        round(sum(latest_score_by_ds.values()) / len(latest_score_by_ds), 1)
        if latest_score_by_ds
        else None
    )

    quality_trends = [
        {
            "id": qa.id,
            "dataset_id": qa.dataset_id,
            "dataset_name": ds_name_map.get(qa.dataset_id, "Dataset"),
            "overall_score": qa.overall_score,
            "classification": qa.classification,
            "created_at": qa.created_at.isoformat() if qa.created_at else None,
        }
        for qa in assessments[-30:]
    ]

    # Issue aggregations
    issue_filter = [QualityIssue.dataset_id.in_(ds_ids)]
    if cutoff:
        issue_filter.append(QualityIssue.detected_at >= cutoff)

    issues_by_severity = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
    for sev, count in (
        db.session.query(QualityIssue.severity, func.count(QualityIssue.id))
        .filter(*issue_filter)
        .group_by(QualityIssue.severity)
        .all()
    ):
        issues_by_severity[sev] = int(count)

    issues_by_status = {"Open": 0, "Investigating": 0, "Resolved": 0, "Ignored": 0}
    for st, count in (
        db.session.query(QualityIssue.status, func.count(QualityIssue.id))
        .filter(*issue_filter)
        .group_by(QualityIssue.status)
        .all()
    ):
        issues_by_status[st] = int(count)

    open_issues_count = (
        db.session.query(func.count(QualityIssue.id))
        .filter(*issue_filter, QualityIssue.status.in_(["Open", "Investigating"]))
        .scalar()
        or 0
    )
    critical_high_count = (
        db.session.query(func.count(QualityIssue.id))
        .filter(
            *issue_filter,
            QualityIssue.status.in_(["Open", "Investigating"]),
            QualityIssue.severity.in_(["Critical", "High"]),
        )
        .scalar()
        or 0
    )

    # Anomaly aggregations
    anom_filter = [AnomalyResult.dataset_id.in_(ds_ids)]
    if cutoff:
        anom_filter.append(AnomalyResult.detected_at >= cutoff)

    anomalies_by_method: dict[str, int] = {}
    total_anomalies = 0
    for method, count in (
        db.session.query(AnomalyResult.method, func.count(AnomalyResult.id))
        .filter(*anom_filter)
        .group_by(AnomalyResult.method)
        .all()
    ):
        c = int(count)
        anomalies_by_method[method] = c
        total_anomalies += c

    # Recent activity feed (uploads, assessments, issues)
    activity: list[dict] = []

    recent_versions = (
        DatasetVersion.query.filter(DatasetVersion.dataset_id.in_(ds_ids))
        .order_by(DatasetVersion.uploaded_at.desc())
        .limit(5)
        .all()
    )
    for ver in recent_versions:
        activity.append(
            {
                "type": "dataset_uploaded",
                "id": ver.id,
                "dataset_id": ver.dataset_id,
                "title": f"Uploaded {ds_name_map.get(ver.dataset_id, 'Dataset')} (v{ver.version_number})",
                "detail": f"{ver.row_count:,} rows · {ver.file_format.upper()}",
                "timestamp": ver.uploaded_at.isoformat() if ver.uploaded_at else None,
                "link": f"/datasets/{ver.dataset_id}",
            }
        )

    recent_qa = (
        QualityAssessment.query.filter(QualityAssessment.dataset_id.in_(ds_ids))
        .order_by(QualityAssessment.created_at.desc())
        .limit(5)
        .all()
    )
    for qa in recent_qa:
        activity.append(
            {
                "type": "quality_assessed",
                "id": qa.id,
                "dataset_id": qa.dataset_id,
                "title": f"Quality scored {ds_name_map.get(qa.dataset_id, 'Dataset')}: {qa.overall_score:.1f}",
                "detail": qa.classification,
                "timestamp": qa.created_at.isoformat() if qa.created_at else None,
                "link": f"/quality?datasetId={qa.dataset_id}",
            }
        )

    recent_issues = (
        QualityIssue.query.filter(QualityIssue.dataset_id.in_(ds_ids))
        .order_by(QualityIssue.detected_at.desc())
        .limit(5)
        .all()
    )
    for issue in recent_issues:
        activity.append(
            {
                "type": "issue_detected",
                "id": issue.id,
                "dataset_id": issue.dataset_id,
                "title": issue.title,
                "detail": f"{issue.severity} · {issue.status} · {ds_name_map.get(issue.dataset_id, 'Dataset')}",
                "timestamp": issue.detected_at.isoformat() if issue.detected_at else None,
                "link": f"/issues/{issue.id}",
            }
        )

    activity.sort(key=lambda x: x["timestamp"] or "", reverse=True)

    return {
        "kpis": {
            "total_datasets": len(datasets),
            "total_records": total_records,
            "average_quality_score": avg_score,
            "open_issues_count": int(open_issues_count),
            "critical_high_issues_count": int(critical_high_count),
            "total_anomalies": total_anomalies,
        },
        "quality_trends": quality_trends,
        "issues_by_severity": issues_by_severity,
        "issues_by_status": issues_by_status,
        "anomalies_by_method": anomalies_by_method,
        "recent_activity": activity[:12],
    }
