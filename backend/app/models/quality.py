import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class QualityAssessment(db.Model):
    __tablename__ = "quality_assessments"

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
    overall_score = db.Column(db.Float, nullable=False)
    classification = db.Column(db.String(32), nullable=False)
    available_dimensions_count = db.Column(db.Integer, nullable=False, default=0)
    dimension_scores_json = db.Column(JSONType, nullable=False, default=dict)
    weights_json = db.Column(JSONType, nullable=False, default=dict)
    config_json = db.Column(JSONType, nullable=False, default=dict)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, index=True)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "version_id": self.version_id,
            "overall_score": self.overall_score,
            "classification": self.classification,
            "available_dimensions_count": self.available_dimensions_count,
            "dimensions": self.dimension_scores_json or {},
            "weights": self.weights_json or {},
            "config": self.config_json or {},
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
