import json
import subprocess
import sys
from pathlib import Path

import pytest

from src.pricing_core import process_batch
from src.pricing_v1 import process_order_v1
from src.pricing_v2 import process_order_v2

ROOT = Path(__file__).resolve().parent.parent


@pytest.mark.parametrize(
    (
        "subtotal",
        "shipping",
        "eligible",
        "expected_discount",
        "expected_shipping",
        "expected_total",
    ),
    [
        (1_200_000, 30_000, 0, 0, 0, 1_200_000),
        (1_200_000, 30_000, 580_000, 0, 0, 1_200_000),
        (1_200_000, 30_000, 580_001, 69_600, 0, 1_130_400),
        (1_200_000, 30_000, 700_000, 84_000, 0, 1_116_000),
        (1_200_000, 30_000, 916_666, 109_999, 0, 1_090_001),
        (1_200_000, 30_000, 916_667, 110_000, 0, 1_090_000),
        (1_000_000, 30_000, 600_000, 72_000, 30_000, 958_000),
        (1_170_000, 30_000, 100_000, 0, 0, 1_170_000),
    ],
)
def test_v2_eligible_discount_and_subtotal_freeship(
    subtotal: int,
    shipping: int,
    eligible: int,
    expected_discount: int,
    expected_shipping: int,
    expected_total: int,
):
    result = process_order_v2(
        {"id": "V2", "subtotal": subtotal, "shipping": shipping, "eligible": eligible}
    )
    assert result == {
        "id": "V2",
        "automatic_discount": expected_discount,
        "voucher_discount": 0,
        "shipping": expected_shipping,
        "total": expected_total,
    }


@pytest.mark.parametrize(
    "bad_item",
    [
        {"id": "E1", "subtotal": 500_000, "shipping": 30_000},
        {"id": "E2", "subtotal": 500_000, "shipping": 30_000, "eligible": -1},
        {"id": "E3", "subtotal": 500_000, "shipping": 30_000, "eligible": 500_001},
        {"id": "E4", "subtotal": 0, "shipping": 30_000, "eligible": 1},
        {"id": "E5", "subtotal": 600_000, "shipping": 30_000, "eligible": True},
        {"id": "E6", "subtotal": 600_000, "shipping": 30_000, "eligible": False},
        {"id": "E7", "subtotal": 600_000, "shipping": 30_000, "eligible": "600000"},
        {"id": "E8", "subtotal": 600_000, "shipping": 30_000, "eligible": 600_000.0},
        {"id": "E9", "subtotal": 600_000, "shipping": 30_000, "eligible": None},
        {"id": "E10", "subtotal": -10, "shipping": 30_000, "eligible": 0},
    ],
)
def test_v2_invalid_inputs(bad_item: dict[str, object]):
    result = process_order_v2(bad_item)
    assert result == {"id": bad_item["id"], "error": "INVALID_INPUT"}


@pytest.mark.parametrize(
    ("subtotal", "shipping"),
    [
        (0, 30_000),
        (1, 30_000),
        (579_999, 30_000),
        (580_000, 30_000),
        (580_001, 30_000),
        (750_000, 25_000),
        (916_666, 30_000),
        (916_667, 30_000),
        (1_169_999, 30_000),
        (1_170_000, 30_000),
        (1_000_000_000, 1_000_000_000),
    ],
)
def test_v2_backward_compatibility_when_eligible_equals_subtotal(subtotal: int, shipping: int):
    v1_result = process_order_v1({"id": "REG", "subtotal": subtotal, "shipping": shipping})
    v2_result = process_order_v2(
        {"id": "REG", "subtotal": subtotal, "shipping": shipping, "eligible": subtotal}
    )
    assert v2_result == v1_result


def test_v2_batch_fault_isolation_and_extra_fields():
    batch: list[object] = [
        {
            "id": "OK1",
            "subtotal": 1_200_000,
            "shipping": 30_000,
            "eligible": 700_000,
            "tag": "promo",
        },
        {"id": "BAD1", "subtotal": 500_000, "shipping": 30_000, "eligible": 600_000},
        {"id": "OK2", "subtotal": 600_000, "shipping": 30_000, "eligible": 600_000},
    ]
    results = process_batch(batch, process_order_v2)
    assert results == [
        {
            "id": "OK1",
            "automatic_discount": 84_000,
            "voucher_discount": 0,
            "shipping": 0,
            "total": 1_116_000,
        },
        {"id": "BAD1", "error": "INVALID_INPUT"},
        {
            "id": "OK2",
            "automatic_discount": 72_000,
            "voucher_discount": 0,
            "shipping": 30_000,
            "total": 558_000,
        },
    ]


def test_v2_cli_file_and_stdin():
    sample_path = ROOT / "sample_v2.json"
    script_path = ROOT / "src" / "pricing_v2.py"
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
