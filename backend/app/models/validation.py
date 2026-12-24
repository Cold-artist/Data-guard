import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class ValidationRule(db.Model):
    __tablename__ = "validation_rules"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = db.Column(
        db.String(36),
        db.ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(160), nullable=True)
    column_name = db.Column(db.String(255), nullable=False)
    rule_type = db.Column(db.String(32), nullable=False, index=True)
    config_json = db.Column(JSONType, nullable=False, default=dict)
    severity = db.Column(db.String(16), nullable=False, default="Medium")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "name": self.name,
            "column_name": self.column_name,
            "rule_type": self.rule_type,
            "config": self.config_json or {},
            "severity": self.severity,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }


class QualityIssue(db.Model):
    __tablename__ = "quality_issues"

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
    rule_id = db.Column(
        db.String(36),
        db.ForeignKey("validation_rules.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    column_name = db.Column(db.String(255), nullable=True)
    category = db.Column(db.String(32), nullable=False, default="rule_violation", index=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text, nullable=False)
    severity = db.Column(db.String(16), nullable=False, default="Medium", index=True)
    status = db.Column(db.String(24), nullable=False, default="Open", index=True)
    affected_count = db.Column(db.Integer, nullable=False, default=0)
    sample_values_json = db.Column(JSONType, nullable=False, default=list)
    evidence_json = db.Column(JSONType, nullable=False, default=dict)
    notes = db.Column(db.Text, nullable=True)
    detected_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "version_id": self.version_id,
            "rule_id": self.rule_id,
            "column_name": self.column_name,
            "category": self.category,
            "title": self.title,
            "description": self.description,
            "severity": self.severity,
            "status": self.status,
            "affected_count": self.affected_count,
            "sample_values": self.sample_values_json or [],
            "evidence": self.evidence_json or {},
            "notes": self.notes,
            "detected_at": self.detected_at.isoformat() if self.detected_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
