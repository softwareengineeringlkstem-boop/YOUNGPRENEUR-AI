"""AI usage and estimate tracking helpers."""

from decimal import Decimal


def estimate_usage_cost(input_tokens: int, output_tokens: int, currency: str = "USD") -> Decimal:
    """Return a clearly estimated cost, not provider billing or an invoice."""
    estimated = (Decimal(max(input_tokens, 0)) * Decimal("0.0000005")) + (Decimal(max(output_tokens, 0)) * Decimal("0.0000015"))
    return estimated.quantize(Decimal("0.000001"))
