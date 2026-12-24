from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from app.engine.scorer import DIMENSIONS


class DimensionWeightsSchema(Schema):
    completeness = fields.Float(validate=validate.Range(min=0, max=100))
    uniqueness = fields.Float(validate=validate.Range(min=0, max=100))
    validity = fields.Float(validate=validate.Range(min=0, max=100))
    consistency = fields.Float(validate=validate.Range(min=0, max=100))
    timeliness = fields.Float(validate=validate.Range(min=0, max=100))


class RunQualitySchema(Schema):
    version_id = fields.Str(allow_none=True)
    weights = fields.Nested(DimensionWeightsSchema, allow_none=True)
    max_age_days = fields.Int(validate=validate.Range(min=1, max=3650), load_default=90)
    timeliness_column = fields.Str(allow_none=True)
    column_weights = fields.Dict(
        keys=fields.Str(),
        values=fields.Float(validate=validate.Range(min=0, max=100)),
        allow_none=True,
    )

    @validates_schema
    def check_weights_positive(self, data, **kwargs):
        weights = data.get("weights")
        if weights is not None:
            total = sum(float(weights.get(d, 0.0)) for d in DIMENSIONS)
            if total <= 0:
                raise ValidationError(
                    {"weights": ["At least one dimension weight must be greater than zero."]}
                )


class UpdateColumnWeightsSchema(Schema):
    version_id = fields.Str(allow_none=True)
    column_weights = fields.Dict(
        keys=fields.Str(),
        values=fields.Float(validate=validate.Range(min=0, max=100)),
        required=True,
    )
