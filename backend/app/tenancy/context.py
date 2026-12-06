"""Server-side organization/business context helpers."""

from flask import session


def set_active_context(*, organization_id=None, business_id=None):
    if organization_id is not None:
        session["organization_id"] = str(organization_id)
    if business_id is not None:
        session["business_id"] = str(business_id)


def clear_active_context():
    session.pop("organization_id", None)
    session.pop("business_id", None)
