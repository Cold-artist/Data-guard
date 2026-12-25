import uuid
from datetime import datetime, timezone

from app.extensions import db

FEEDBACK_LABELS = ("true_positive", "false_positive", "needs_investigation")


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AnomalyFeedback(db.Model):
    __tablename__ = "anomaly_feedback"
    __table_args__ = (
        db.UniqueConstraint("anomaly_id", "user_id", name="uq_anomaly_user_feedback"),
    )

    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    anomaly_id = db.Column(
        db.String(36),
        db.ForeignKey("anomaly_results.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_id = db.Column(
        db.String(36),
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    label = db.Column(db.String(32), nullable=False, index=True)
    comment = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    updated_at = db.Column(
        db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow
    )

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "anomaly_id": self.anomaly_id,
            "user_id": self.user_id,
            "label": self.label,
            "comment": self.comment,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
