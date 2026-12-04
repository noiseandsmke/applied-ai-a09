from __future__ import annotations

import csv
import json
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, TypedDict

EXCHANGE_RATES: dict[str, int] = {
    "VND": 1,
    "USD": 24_900,
}
VALID_STATUS = "COMPLETED"


@dataclass(frozen=True)
class CleanOrder:
    order_id: str
    customer_id: str
    revenue_vnd: int


@dataclass(frozen=True)
class ExcludedOrder:
    row: int
    order_id: str
    reason: str


class OrderSummary(TypedDict):
    valid_orders: int
    revenue_vnd: int
    revenue_by_customer: dict[str, int]


def clean_order_rows(
    rows: Iterable[dict[str, str]],
) -> tuple[list[CleanOrder], list[ExcludedOrder], OrderSummary]:
    seen_order_ids: set[str] = set()
    clean_orders: list[CleanOrder] = []
    excluded_orders: list[ExcludedOrder] = []
    revenue_by_customer: dict[str, int] = defaultdict(int)
    total_rows = 0

    for row_num, raw in enumerate(rows, start=2):
        total_rows += 1
        order_id = raw["order_id"].strip()
        customer_id = raw["customer_id"].strip()
        status = raw["status"].strip()
        amount_str = raw["amount"].strip()
        currency = raw["currency"].strip()

        if order_id in seen_order_ids:
            excluded_orders.append(ExcludedOrder(row_num, order_id, "DUPLICATE"))
            continue
        seen_order_ids.add(order_id)

        if status != VALID_STATUS:
            excluded_orders.append(ExcludedOrder(row_num, order_id, "STATUS"))
            continue

        if amount_str == "":
            excluded_orders.append(ExcludedOrder(row_num, order_id, "MISSING_AMOUNT"))
            continue

        try:
            amount = int(amount_str)
        except ValueError as exc:
            raise ValueError(
                f"Row {row_num} ({order_id}) has non-integer amount: {amount_str!r}"
            ) from exc

        if amount < 0:
            excluded_orders.append(ExcludedOrder(row_num, order_id, "NEGATIVE_AMOUNT"))
            continue

        if currency not in EXCHANGE_RATES:
            excluded_orders.append(ExcludedOrder(row_num, order_id, "CURRENCY"))
            continue

        revenue_vnd = amount * EXCHANGE_RATES[currency]
        clean_orders.append(CleanOrder(order_id, customer_id, revenue_vnd))
        revenue_by_customer[customer_id] += revenue_vnd

    summary: OrderSummary = {
        "valid_orders": len(clean_orders),
        "revenue_vnd": sum(o.revenue_vnd for o in clean_orders),
        "revenue_by_customer": dict(sorted(revenue_by_customer.items())),
    }

    reconcile(total_rows, clean_orders, excluded_orders, summary)
    return clean_orders, excluded_orders, summary


def reconcile(
    total_raw_rows: int,
    clean_orders: list[CleanOrder],
    excluded_orders: list[ExcludedOrder],
    summary: OrderSummary,
) -> None:
    if len(clean_orders) + len(excluded_orders) != total_raw_rows:
        raise ValueError("Row conservation check failed")
    if len({o.order_id for o in clean_orders}) != len(clean_orders):
        raise ValueError("Duplicate order_id detected in clean_orders")
    if summary["valid_orders"] != len(clean_orders):
        raise ValueError("valid_orders count mismatch")
    if summary["revenue_vnd"] != sum(o.revenue_vnd for o in clean_orders):
        raise ValueError("Total revenue_vnd mismatch")
    if summary["revenue_vnd"] != sum(summary["revenue_by_customer"].values()):
        raise ValueError("Customer revenue sum mismatch")
    if any(o.revenue_vnd < 0 for o in clean_orders):
        raise ValueError("Negative revenue detected in clean_orders")


def process_orders_file(
    input_csv: Path,
    clean_csv: Path,
    excluded_csv: Path,
    summary_json: Path,
) -> OrderSummary:
    with input_csv.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        clean_orders, excluded_orders, summary = clean_order_rows(reader)

    with clean_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["order_id", "customer_id", "revenue_vnd"])
        for o in clean_orders:
            writer.writerow([o.order_id, o.customer_id, o.revenue_vnd])

    with excluded_csv.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["row", "order_id", "reason"])
        for e in excluded_orders:
            writer.writerow([e.row, e.order_id, e.reason])

    with summary_json.open("w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2, ensure_ascii=False)
        f.write("\n")

    return summary


if __name__ == "__main__":
    root = Path(__file__).resolve().parent.parent
    result = process_orders_file(
        input_csv=root / "orders.csv",
        clean_csv=root / "clean.csv",
        excluded_csv=root / "excluded.csv",
        summary_json=root / "summary.json",
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
