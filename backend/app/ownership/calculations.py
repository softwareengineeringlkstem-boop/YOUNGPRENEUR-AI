"""Deterministic Decimal ownership calculations."""

from decimal import Decimal, InvalidOperation


def validate_percentage(value) -> Decimal:
    try:
        percentage = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        raise ValueError("Ownership percentage must be numeric")
    if percentage < 0 or percentage > 100:
        raise ValueError("Ownership percentage must be between 0 and 100")
    if percentage.as_tuple().exponent < -4:
        raise ValueError("Ownership percentage supports at most four decimal places")
    return percentage


def validate_total(values) -> Decimal:
    total = sum((validate_percentage(value) for value in values), Decimal("0"))
    if total > Decimal("100"):
        raise ValueError("Total ownership cannot exceed 100 percent")
    return total
