import re

from marshmallow import Schema, ValidationError, fields, validate, validates_schema

from app.engine.validator import EXPECTED_DATA_TYPES, RULE_TYPES, SEVERITIES


def _validate_rule_config(rule_type: str, config: dict) -> None:
    if not isinstance(config, dict):
        raise ValidationError({"config": ["Config must be a JSON object."]})

    if rule_type == "min":
        if "min_value" not in config or not isinstance(config["min_value"], (int, float)):
            raise ValidationError({"config": ["'min_value' (number) is required for min rule."]})
    elif rule_type == "max":
        if "max_value" not in config or not isinstance(config["max_value"], (int, float)):
            raise ValidationError({"config": ["'max_value' (number) is required for max rule."]})
    elif rule_type == "range":
        if (
            "min_value" not in config
            or "max_value" not in config
            or not isinstance(config["min_value"], (int, float))
            or not isinstance(config["max_value"], (int, float))
        ):
            raise ValidationError({"config": ["Numeric 'min_value' and 'max_value' are required for range rule."]})
        if config["min_value"] > config["max_value"]:
            raise ValidationError({"config": ["'min_value' cannot be greater than 'max_value'."]})
    elif rule_type == "regex":
        pattern = config.get("pattern")
        if not isinstance(pattern, str) or not pattern:
            raise ValidationError({"config": ["Non-empty 'pattern' string is required for regex rule."]})
        try:
            re.compile(pattern)
        except re.error as exc:
            raise ValidationError({"config": [f"Invalid regex pattern: {exc}"]}) from exc
    elif rule_type == "allowed_values":
        values = config.get("values")
        if not isinstance(values, list) or len(values) == 0:
            raise ValidationError({"config": ["Non-empty 'values' list is required for allowed_values rule."]})
    elif rule_type == "data_type":
        expected = str(config.get("expected_type", "")).lower()
        if expected not in EXPECTED_DATA_TYPES:
            raise ValidationError(
                {"config": [f"'expected_type' must be one of: {', '.join(EXPECTED_DATA_TYPES)}."]}
            )
    elif rule_type == "date_format":
        fmt = config.get("format")
        if not isinstance(fmt, str) or not fmt.strip():
            raise ValidationError({"config": ["Non-empty 'format' string (e.g. %Y-%m-%d) is required."]})


class CreateRuleSchema(Schema):
    name = fields.Str(allow_none=True, validate=validate.Length(max=160))
    column_name = fields.Str(required=True, validate=validate.Length(min=1, max=255))
    rule_type = fields.Str(required=True, validate=validate.OneOf(RULE_TYPES))
    config = fields.Dict(load_default=dict)
    severity = fields.Str(load_default="Medium", validate=validate.OneOf(SEVERITIES))
    is_active = fields.Bool(load_default=True)

    @validates_schema
    def validate_config(self, data, **kwargs):
        _validate_rule_config(data["rule_type"], data.get("config", {}))


class UpdateRuleSchema(Schema):
    name = fields.Str(allow_none=True, validate=validate.Length(max=160))
    config = fields.Dict()
    severity = fields.Str(validate=validate.OneOf(SEVERITIES))
    is_active = fields.Bool()
