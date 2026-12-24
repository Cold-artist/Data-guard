import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON
from sqlalchemy.dialects.postgresql import JSONB

from app.extensions import db

JSONType = JSON().with_variant(JSONB(), "postgresql")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Dataset(db.Model):
    __tablename__ = "datasets"

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(200), nullable=False)
    description = db.Column(db.Text, nullable=True)
    current_version_id = db.Column(db.String(36), nullable=True)
    status = db.Column(db.String(32), nullable=False, default="active")
    deleted_at = db.Column(db.DateTime(timezone=True), nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    versions = db.relationship(
        "DatasetVersion",
        back_populates="dataset",
        cascade="all, delete-orphan",
        order_by="DatasetVersion.version_number.desc()",
        lazy="selectin",
    )

    def get_current_version(self) -> "DatasetVersion | None":
        if not self.versions:
            return None
        if self.current_version_id:
            for version in self.versions:
                if version.id == self.current_version_id:
                    return version
        return self.versions[0]

    def to_dict(self, include_versions: bool = False) -> dict:
        current = self.get_current_version()
        payload = {
            "id": self.id,
            "name": self.name,
            "description": self.description,
            "status": self.status,
            "current_version_id": current.id if current else None,
            "version_count": len(self.versions) if self.versions else 0,
            "latest_version": current.to_dict() if current else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
        if include_versions:
            payload["versions"] = [v.to_dict() for v in self.versions]
        return payload


class DatasetVersion(db.Model):
    __tablename__ = "dataset_versions"
    __table_args__ = (
        db.UniqueConstraint("dataset_id", "version_number", name="uq_dataset_version_num"),
    )

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    dataset_id = db.Column(
        db.String(36),
        db.ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    version_number = db.Column(db.Integer, nullable=False)
    original_filename = db.Column(db.String(255), nullable=False)
    storage_key = db.Column(db.String(512), nullable=False, unique=True)
    file_format = db.Column(db.String(16), nullable=False, index=True)
    file_size_bytes = db.Column(db.BigInteger, nullable=False)
    row_count = db.Column(db.Integer, nullable=False, default=0)
    col_count = db.Column(db.Integer, nullable=False, default=0)
    columns_json = db.Column(JSONType, nullable=False, default=list)
    checksum_sha256 = db.Column(db.String(64), nullable=False, index=True)
    status = db.Column(db.String(32), nullable=False, default="ready")
    error_message = db.Column(db.Text, nullable=True)
    uploaded_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    dataset = db.relationship("Dataset", back_populates="versions")

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "dataset_id": self.dataset_id,
            "version_number": self.version_number,
            "original_filename": self.original_filename,
            "file_format": self.file_format,
            "file_size_bytes": self.file_size_bytes,
            "row_count": self.row_count,
            "col_count": self.col_count,
            "columns": self.columns_json or [],
            "checksum_sha256": self.checksum_sha256,
            "status": self.status,
            "error_message": self.error_message,
            "uploaded_at": self.uploaded_at.isoformat() if self.uploaded_at else None,
        }
