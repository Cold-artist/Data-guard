from marshmallow import Schema, ValidationError, fields, pre_load, validate, validates


def _strip_email_in_data(data):
    if isinstance(data, dict) and isinstance(data.get("email"), str):
        return {**data, "email": data["email"].strip().lower()}
    return data


def _validate_password_strength(value: str) -> None:
    if len(value) < 8:
        raise ValidationError("Password must be at least 8 characters long.")
    has_letter = any(ch.isalpha() for ch in value)
    has_digit = any(ch.isdigit() for ch in value)
    if not (has_letter and has_digit):
        raise ValidationError("Password must contain at least one letter and one number.")


class RegisterSchema(Schema):
    email = fields.Email(required=True, validate=validate.Length(max=255))
    password = fields.Str(required=True, validate=validate.Length(max=128))
    full_name = fields.Str(
        required=True,
        validate=validate.Length(min=2, max=150),
    )

    @pre_load
    def normalize_input(self, data, **kwargs):
        return _strip_email_in_data(data)

    @validates("password")
    def validate_password(self, value: str, **kwargs):
        _validate_password_strength(value)

    @validates("full_name")
    def validate_full_name(self, value: str, **kwargs):
        if not value.strip():
            raise ValidationError("Full name cannot be blank.")


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.Str(required=True, validate=validate.Length(min=1, max=128))

    @pre_load
    def normalize_input(self, data, **kwargs):
        return _strip_email_in_data(data)


class UpdateProfileSchema(Schema):
    full_name = fields.Str(required=True, validate=validate.Length(min=2, max=150))

    @validates("full_name")
    def validate_full_name(self, value: str, **kwargs):
        if not value.strip():
            raise ValidationError("Full name cannot be blank.")


class ChangePasswordSchema(Schema):
    current_password = fields.Str(required=True, validate=validate.Length(min=1, max=128))
    new_password = fields.Str(required=True, validate=validate.Length(max=128))

    @validates("new_password")
    def validate_new_password(self, value: str, **kwargs):
        _validate_password_strength(value)


class PasswordResetRequestSchema(Schema):
    email = fields.Email(required=True)

    @pre_load
    def normalize_input(self, data, **kwargs):
        return _strip_email_in_data(data)


class PasswordResetConfirmSchema(Schema):
    token = fields.Str(required=True, validate=validate.Length(min=16, max=256))
    new_password = fields.Str(required=True, validate=validate.Length(max=128))

    @validates("new_password")
    def validate_new_password(self, value: str, **kwargs):
        _validate_password_strength(value)
