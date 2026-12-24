from marshmallow import Schema, fields, validate

ISSUE_STATUSES = ("Open", "Investigating", "Resolved", "Ignored")


class UpdateIssueSchema(Schema):
    status = fields.Str(validate=validate.OneOf(ISSUE_STATUSES))
    notes = fields.Str(allow_none=True, validate=validate.Length(max=4000))
