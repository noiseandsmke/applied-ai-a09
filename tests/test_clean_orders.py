import csv
from pathlib import Path

from src.clean_orders import clean_order_rows


def test_reason_priority_order():
    rows = [
        {
            "order_id": "O1",
            "customer_id": "C1",
            "status": "COMPLETED",
            "amount": "",
            "currency": "EUR",
        },
        {
            "order_id": "O1",
            "customer_id": "C1",
            "status": "CANCELLED",
            "amount": "",
            "currency": "EUR",
        },
        {
            "order_id": "O2",
            "customer_id": "C1",
            "status": "PENDING",
            "amount": "-50",
            "currency": "EUR",
        },
        {
            "order_id": "O3",
            "customer_id": "C1",
            "status": "COMPLETED",
            "amount": "-10",
            "currency": "EUR",
        },
        {
            "order_id": "O4",
            "customer_id": "C2",
            "status": "COMPLETED",
            "amount": "0",
            "currency": "VND",
        },
        {
            "order_id": "O5",
            "customer_id": "C2",
            "status": "COMPLETED",
            "amount": "2",
            "currency": "USD",
        },
    ]

    clean, excluded, summary = clean_order_rows(rows)

    assert [(c.order_id, c.revenue_vnd) for c in clean] == [("O4", 0), ("O5", 49_800)]
    assert [(e.row, e.order_id, e.reason) for e in excluded] == [
        (2, "O1", "MISSING_AMOUNT"),
        (3, "O1", "DUPLICATE"),
        (4, "O2", "STATUS"),
        (5, "O3", "NEGATIVE_AMOUNT"),
    ]
    assert summary == {
        "valid_orders": 2,
        "revenue_vnd": 49_800,
        "revenue_by_customer": {"C2": 49_800},
    }


def test_real_orders_csv_reconciliation():
    csv_path = Path(__file__).resolve().parent.parent / "orders.csv"
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        clean, excluded, summary = clean_order_rows(csv.DictReader(f))

    assert len(clean) == 20
    assert len(excluded) == 30
    assert summary["valid_orders"] == 20
    assert summary["revenue_vnd"] == 9_822_100
    assert summary["revenue_by_customer"]["C02"] == 2_740_000

    excluded_map = {(e.row, e.order_id): e.reason for e in excluded}
    assert excluded_map[(28, "O012")] == "MISSING_AMOUNT"
    assert excluded_map[(31, "O012")] == "DUPLICATE"
    assert excluded_map[(7, "O018")] == "NEGATIVE_AMOUNT"
    assert excluded_map[(9, "O024")] == "CURRENCY"
