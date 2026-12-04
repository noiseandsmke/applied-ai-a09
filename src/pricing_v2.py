from __future__ import annotations

import sys
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.pricing_core import (
    PricingResult,
    build_error,
    calculate_payment,
    is_valid_amount,
    run_cli,
)


def process_order_v2(item: object) -> PricingResult:
    if not isinstance(item, dict):
        return build_error(None)

    order_id = item.get("id")
    if not isinstance(order_id, str) or order_id == "":
        return build_error(order_id)

    subtotal = item.get("subtotal")
    shipping = item.get("shipping")
    eligible = item.get("eligible")

    if not is_valid_amount(subtotal) or not is_valid_amount(shipping):
        return build_error(order_id)

    if not is_valid_amount(eligible, max_value=subtotal):
        return build_error(order_id)

    return calculate_payment(
        order_id=order_id,
        subtotal=subtotal,
        shipping=shipping,
        discount_base=eligible,
    )


if __name__ == "__main__":
    run_cli(process_order_v2)
