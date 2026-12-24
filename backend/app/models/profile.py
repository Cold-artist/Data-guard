import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class DatasetProfile(db.Model):
    __tablename__ = "dataset_profiles"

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
    row_count = db.Column(db.Integer, nullable=False, default=0)
    col_count = db.Column(db.Integer, nullable=False, default=0)
    memory_bytes = db.Column(db.BigInteger, nullable=False, default=0)
    duplicate_row_count = db.Column(db.Integer, nullable=False, default=0)
    duplicate_row_pct = db.Column(db.Float, nullable=False, default=0.0)
    total_cells = db.Column(db.BigInteger, nullable=False, default=0)
    missing_cell_count = db.Column(db.BigInteger, nullable=False, default=0)
    missing_cell_pct = db.Column(db.Float, nullable=False, default=0.0)
    type_breakdown_json = db.Column(JSONType, nullable=False, default=dict)
    computed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "version_id": self.version_id,
            "row_count": self.row_count,
            "col_count": self.col_count,
            "memory_bytes": self.memory_bytes,
            "duplicate_row_count": self.duplicate_row_count,
            "duplicate_row_pct": self.duplicate_row_pct,
            "total_cells": self.total_cells,
            "missing_cell_count": self.missing_cell_count,
            "missing_cell_pct": self.missing_cell_pct,
            "type_breakdown": self.type_breakdown_json or {},
            "computed_at": self.computed_at.isoformat() if self.computed_at else None,
        }


class DatasetColumn(db.Model):
    __tablename__ = "dataset_columns"
    __table_args__ = (
        db.UniqueConstraint("version_id", "name", name="uq_version_column_name"),
    )

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    version_id = db.Column(
        db.String(36),
        db.ForeignKey("dataset_versions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(255), nullable=False)
    position = db.Column(db.Integer, nullable=False, default=0)
    inferred_type = db.Column(db.String(32), nullable=False)
    non_null_count = db.Column(db.Integer, nullable=False, default=0)
    missing_count = db.Column(db.Integer, nullable=False, default=0)
    missing_pct = db.Column(db.Float, nullable=False, default=0.0)
    unique_count = db.Column(db.Integer, nullable=False, default=0)
    cardinality_ratio = db.Column(db.Float, nullable=False, default=0.0)
    completeness_pct = db.Column(db.Float, nullable=False, default=0.0)
    uniqueness_pct = db.Column(db.Float, nullable=False, default=0.0)
    stats_json = db.Column(JSONType, nullable=False, default=dict)
    importance_weight = db.Column(db.Float, nullable=False, default=1.0)

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "version_id": self.version_id,
            "name": self.name,
            "position": self.position,
            "inferred_type": self.inferred_type,
            "non_null_count": self.non_null_count,
            "missing_count": self.missing_count,
            "missing_pct": self.missing_pct,
            "unique_count": self.unique_count,
            "cardinality_ratio": self.cardinality_ratio,
            "completeness_pct": self.completeness_pct,
            "uniqueness_pct": self.uniqueness_pct,
            "stats": self.stats_json or {},
            "importance_weight": self.importance_weight,
        }
