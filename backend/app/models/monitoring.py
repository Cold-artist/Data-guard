import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SchemaSnapshot(db.Model):
    __tablename__ = "schema_snapshots"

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
        unique=True,
        index=True,
    )
    schema_json = db.Column(JSONType, nullable=False, default=list)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "version_id": self.version_id,
            "columns": self.schema_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class DriftAssessment(db.Model):
    __tablename__ = "drift_assessments"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = db.Column(
        db.String(36),
        db.ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    reference_dataset_id = db.Column(
        db.String(36),
        db.ForeignKey("datasets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    reference_version_id = db.Column(
        db.String(36),
        db.ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    current_version_id = db.Column(
        db.String(36),
        db.ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    overall_status = db.Column(db.String(32), nullable=False, default="No Drift")
    evaluated_columns_count = db.Column(db.Integer, nullable=False, default=0)
    drifted_columns_count = db.Column(db.Integer, nullable=False, default=0)
    schema_diff_json = db.Column(JSONType, nullable=False, default=dict)
    results_json = db.Column(JSONType, nullable=False, default=list)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "reference_dataset_id": self.reference_dataset_id,
            "reference_version_id": self.reference_version_id,
            "current_version_id": self.current_version_id,
            "overall_status": self.overall_status,
            "evaluated_columns_count": self.evaluated_columns_count,
            "drifted_columns_count": self.drifted_columns_count,
            "schema_diff": self.schema_diff_json or {},
            "columns": self.results_json or [],
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
