from marshmallow import Schema, ValidationError, fields, validate, validates


class UpdateDatasetSchema(Schema):
    name = fields.Str(validate=validate.Length(min=2, max=200))
    description = fields.Str(allow_none=True, validate=validate.Length(max=2000))

    @validates("name")
    def validate_name(self, value: str, **kwargs):
        if not value.strip():
            raise ValidationError("Dataset name cannot be blank.")
