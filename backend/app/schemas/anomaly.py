from marshmallow import Schema, fields, validate

from app.engine.anomalies import STATISTICAL_METHODS


class RunAnomaliesSchema(Schema):
    version_id = fields.Str(allow_none=True)
    methods = fields.List(
        fields.Str(validate=validate.OneOf(STATISTICAL_METHODS)),
        load_default=lambda: list(STATISTICAL_METHODS),
        validate=validate.Length(min=1),
    )
    iqr_multiplier = fields.Float(
        load_default=1.5, validate=validate.Range(min=1.0, max=5.0)
    )
    z_threshold = fields.Float(
        load_default=3.0, validate=validate.Range(min=1.5, max=6.0)
    )
    columns = fields.List(fields.Str(), allow_none=True)
