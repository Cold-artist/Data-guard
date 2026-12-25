from marshmallow import Schema, fields, validate

from app.engine.anomalies import ALL_METHODS, STATISTICAL_METHODS
from app.models.feedback import FEEDBACK_LABELS


class AnomalyFeedbackSchema(Schema):
    label = fields.Str(required=True, validate=validate.OneOf(FEEDBACK_LABELS))
    comment = fields.Str(allow_none=True, validate=validate.Length(max=2000))


class RunAnomaliesSchema(Schema):
    version_id = fields.Str(allow_none=True)
    methods = fields.List(
        fields.Str(validate=validate.OneOf(ALL_METHODS)),
        load_default=lambda: list(STATISTICAL_METHODS),
        validate=validate.Length(min=1),
    )
    iqr_multiplier = fields.Float(
        load_default=1.5, validate=validate.Range(min=1.0, max=5.0)
    )
    z_threshold = fields.Float(
        load_default=3.0, validate=validate.Range(min=1.5, max=6.0)
    )
    contamination = fields.Float(
        load_default=0.05, validate=validate.Range(min=0.005, max=0.25)
    )
    include_categorical_features = fields.Bool(load_default=False)
    rare_threshold = fields.Float(
        load_default=0.02, validate=validate.Range(min=0.005, max=0.1)
    )
    columns = fields.List(fields.Str(), allow_none=True)
