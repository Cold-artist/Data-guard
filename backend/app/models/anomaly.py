import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AnomalyResult(db.Model):
    __tablename__ = "anomaly_results"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = db.Column(
        db.String(36),
        db.ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_id = db.Column(
        db.String(36),
        db.ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    method = db.Column(db.String(32), nullable=False, index=True)
    params_json = db.Column(JSONType, nullable=False, default=dict)
    row_ref = db.Column(db.Integer, nullable=True)
    column_name = db.Column(db.String(255), nullable=False, index=True)
    detected_value = db.Column(db.Text, nullable=True)
    score = db.Column(db.Float, nullable=True)
    severity = db.Column(db.String(16), nullable=False, default="Low", index=True)
    is_rule_violation = db.Column(db.Boolean, nullable=False, default=False)
    explanation = db.Column(db.Text, nullable=False)
    evidence_json = db.Column(JSONType, nullable=False, default=dict)
    detected_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "version_id": self.version_id,
            "method": self.method,
            "params": self.params_json or {},
            "row_ref": self.row_ref,
            "column_name": self.column_name,
            "detected_value": self.detected_value,
            "score": self.score,
            "severity": self.severity,
            "is_rule_violation": self.is_rule_violation,
            "explanation": self.explanation,
            "evidence": self.evidence_json or {},
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
        }
