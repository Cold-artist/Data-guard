from marshmallow import Schema, fields, validate


class CompareDriftSchema(Schema):
    reference_dataset_id = fields.Str(required=True)
    reference_version_id = fields.Str(allow_none=True)
    current_dataset_id = fields.Str(required=True)
    current_version_id = fields.Str(allow_none=True)
    nullability_shift_threshold = fields.Float(
        load_default=10.0, validate=validate.Range(min=1.0, max=100.0)
    )
