import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.pricing_core import process_batch
from src.pricing_v1 import process_order_v1

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    ("subtotal", "shipping", "expected_discount", "expected_shipping", "expected_total"),
    [
        (0, 30_000, 0, 30_000, 30_000),
        (1, 30_000, 0, 30_000, 30_001),
        (579_999, 30_000, 0, 30_000, 609_999),
        (580_000, 30_000, 0, 30_000, 610_000),
        (580_001, 30_000, 69_600, 30_000, 540_401),
        (916_666, 30_000, 109_999, 30_000, 836_667),
        (916_667, 30_000, 110_000, 30_000, 836_667),
        (1_000_000, 30_000, 110_000, 30_000, 920_000),
        (1_169_999, 30_000, 110_000, 30_000, 1_089_999),
        (1_170_000, 30_000, 110_000, 0, 1_060_000),
        (1_000_000_000, 1_000_000_000, 110_000, 0, 999_890_000),
    ],
)
def test_v1_boundary_and_discount_rules(
    subtotal: int,
    shipping: int,
    expected_discount: int,
    expected_shipping: int,
    expected_total: int,
):
    result = process_order_v1({"id": "T1", "subtotal": subtotal, "shipping": shipping})
    assert result == {
        "id": "T1",
        "automatic_discount": expected_discount,
        "voucher_discount": 0,
        "shipping": expected_shipping,
        "total": expected_total,
    }


@pytest.mark.parametrize(
    "bad_item",
    [
        {"id": "E1", "subtotal": -1, "shipping": 0},
        {"id": "E2", "subtotal": 0, "shipping": -1},
        {"id": "E3", "subtotal": 1_000_000_001, "shipping": 0},
        {"id": "E4", "subtotal": 0, "shipping": 1_000_000_001},
        {"id": "E5", "subtotal": True, "shipping": 0},
        {"id": "E6", "subtotal": 600_000, "shipping": False},
        {"id": "E7", "subtotal": "600000", "shipping": 30_000},
        {"id": "E8", "subtotal": 600_000.0, "shipping": 30_000},
        {"id": "E9", "subtotal": None, "shipping": 30_000},
        {"id": "E10", "subtotal": 600_000},
        {"id": "E11", "shipping": 30_000},
    ],
)
def test_v1_invalid_inputs(bad_item: dict[str, object]):
    result = process_order_v1(bad_item)
    assert result == {"id": bad_item["id"], "error": "INVALID_INPUT"}


def test_v1_ignores_extra_fields_and_isolates_errors_in_batch():
    batch: list[object] = [
        {"id": "OK1", "subtotal": 600_000, "shipping": 25_000, "voucher": "SALE50", "extra": 123},
        {"id": "BAD1", "subtotal": True, "shipping": 25_000},
        {"id": "OK2", "subtotal": 1_170_000, "shipping": 40_000},
    ]
    results = process_batch(batch, process_order_v1)
    assert results == [
        {
            "id": "OK1",
            "automatic_discount": 72_000,
            "voucher_discount": 0,
            "shipping": 25_000,
            "total": 553_000,
        },
        {"id": "BAD1", "error": "INVALID_INPUT"},
        {
            "id": "OK2",
            "automatic_discount": 110_000,
            "voucher_discount": 0,
            "shipping": 0,
            "total": 1_060_000,
        },
    ]


def test_v1_cli_file_and_stdin():
    sample_path = ROOT / "sample_v1.json"
    script_path = ROOT / "src" / "pricing_v1.py"
    expected = [
        {
            "id": "S1",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 30_000,
            "total": 30_000,
        },
        {
            "id": "S2",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 30_000,
            "total": 30_001,
        },
        {
            "id": "S3",
            "automatic_discount": 0,
            "voucher_discount": 0,
            "shipping": 30_000,
            "total": 609_999,
        },
    ]

    file_run = subprocess.run(
        [sys.executable, str(script_path), str(sample_path)],
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(file_run.stdout) == expected

    stdin_run = subprocess.run(
        [sys.executable, str(script_path)],
        input=sample_path.read_text(encoding="utf-8"),
        capture_output=True,
        text=True,
        check=True,
    )
    assert json.loads(stdin_run.stdout) == expected
