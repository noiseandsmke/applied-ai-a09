from __future__ import annotations

import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import TypedDict, TypeGuard

MIN_AMOUNT = 0
MAX_AMOUNT = 1_000_000_000
DISCOUNT_THRESHOLD = 580_000
DISCOUNT_RATE_PERCENT = 12
MAX_AUTOMATIC_DISCOUNT = 110_000
FREE_SHIPPING_THRESHOLD = 1_170_000
INVALID_INPUT_ERROR = "INVALID_INPUT"


class PricingSuccess(TypedDict):
    id: str
    automatic_discount: int
    voucher_discount: int
    shipping: int
    total: int


class PricingError(TypedDict):
    id: object
    error: str


PricingResult = PricingSuccess | PricingError


def is_valid_amount(
    value: object,
    min_value: int = MIN_AMOUNT,
    max_value: int = MAX_AMOUNT,
) -> TypeGuard[int]:
    return (
        isinstance(value, int) and not isinstance(value, bool) and min_value <= value <= max_value
    )


def build_error(order_id: object) -> PricingError:
    return {"id": order_id, "error": INVALID_INPUT_ERROR}


def calculate_payment(
    order_id: str,
    subtotal: int,
    shipping: int,
    discount_base: int,
) -> PricingSuccess:
    if discount_base > DISCOUNT_THRESHOLD:
        automatic_discount = min(
            (discount_base * DISCOUNT_RATE_PERCENT) // 100,
            MAX_AUTOMATIC_DISCOUNT,
        )
    else:
        automatic_discount = 0

    voucher_discount = 0
    final_shipping = 0 if subtotal >= FREE_SHIPPING_THRESHOLD else shipping
    total = subtotal - automatic_discount - voucher_discount + final_shipping

    return {
        "id": order_id,
        "automatic_discount": automatic_discount,
        "voucher_discount": voucher_discount,
        "shipping": final_shipping,
        "total": total,
    }


def process_batch(
    items: list[object],
    processor: Callable[[object], PricingResult],
) -> list[PricingResult]:
    return [processor(item) for item in items]


def run_cli(
    processor: Callable[[object], PricingResult],
    argv: list[str] | None = None,
) -> None:
    args = sys.argv[1:] if argv is None else argv
    if args:
        with Path(args[0]).open("r", encoding="utf-8") as f:
            payload = json.load(f)
    else:
        payload = json.load(sys.stdin)

    if not isinstance(payload, list):
        raise ValueError("Input JSON must be an array")

    results = process_batch(payload, processor)
    print(json.dumps(results, ensure_ascii=False))
