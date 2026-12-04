# Bài thực hành trực tuyến — A09

## 1. Cấu trúc dự án

```text
A09/
├── clean.csv                  # Output Bài 1: 20 đơn hàng hợp lệ
├── excluded.csv               # Output Bài 1: 30 dòng bị loại kèm số dòng và lý do
├── summary.json               # Output Bài 1: tổng hợp đơn hợp lệ và doanh thu theo khách hàng
├── src/
│   ├── clean_orders.py        # Bài 1: làm sạch dữ liệu và kiểm tra bảo toàn (reconciliation)
│   ├── pricing_core.py        # Lõi validate và tính thanh toán dùng chung cho v1 & v2
│   ├── pricing_v1.py          # Bài 2: Pricing Engine v1 (CLI file hoặc stdin)
│   └── pricing_v2.py          # Bài 3: Pricing Engine v2 (thêm trường eligible)
├── tests/
│   ├── test_clean_orders.py   # Kiểm thử thứ tự ưu tiên lý do & đối chiếu orders.csv
│   ├── test_pricing_v1.py     # Kiểm thử biên, dữ liệu lỗi, cô lập lỗi và CLI cho v1
│   └── test_pricing_v2.py     # Kiểm thử eligible và regression test tương thích ngược v1
├── pyproject.toml             # Cấu hình môi trường kiểm thử (uv + pytest)
└── uv.lock
```

> Toàn bộ mã nguồn trong `src/` chỉ sử dụng **Python 3 Standard Library** (`csv`, `json`, `sys`, `pathlib`, `dataclasses`, `typing`), có thể chạy trực tiếp bằng `python3` mà không cần cài thêm thư viện ngoài. `uv` và `pytest` chỉ dùng để chạy bộ kiểm thử tự động.

## 2. Hướng dẫn chạy

### Chạy bằng Python 3 thuần (không cần cài gói ngoài)

```bash
# Bài 1: Sinh clean.csv, excluded.csv, summary.json từ orders.csv
python3 src/clean_orders.py

# Bài 2 (v1): Đọc từ file hoặc stdin
python3 src/pricing_v1.py sample_v1.json
cat sample_v1.json | python3 src/pricing_v1.py

# Bài 3 (v2): Đọc từ file hoặc stdin
python3 src/pricing_v2.py sample_v2.json
cat sample_v2.json | python3 src/pricing_v2.py
```

### Chạy bằng `uv` và kiểm thử tự động (`pytest`)

```bash
uv sync
uv run python src/clean_orders.py
uv run python src/pricing_v1.py sample_v1.json
uv run python src/pricing_v2.py sample_v2.json
uv run pytest -v
```

## 3. Bài 1 — Kiểm toán dữ liệu & Phân tích báo cáo

### Kết quả làm sạch `orders.csv`

- **Tổng dòng dữ liệu thô:** `50` dòng (header là dòng 1, dữ liệu từ dòng 2 đến dòng 51).
- **Đơn hợp lệ (`clean.csv`):** `20` đơn (`valid_orders = 20`), gồm cả đơn `O030` có giá trị `0 VND` và đơn `O006` quy đổi `29 USD × 24,900 = 722,100 VND`.
- **Dòng bị loại (`excluded.csv`):** `30` dòng theo đúng thứ tự ưu tiên lý do (`DUPLICATE` > `STATUS` > `MISSING_AMOUNT` > `NEGATIVE_AMOUNT` > `CURRENCY`):
    - `STATUS`: 22 dòng (`PENDING`: 8, `CANCELLED`: 7, `REFUNDED`: 7)
    - `DUPLICATE`: 5 dòng (dòng 6 `O030`, dòng 31 `O012`, dòng 40 `O002`, dòng 41 `O006`, dòng 50 `O001` — lưu ý dòng 31 `O012` vừa trùng dòng 28 vừa thiếu số tiền nên gắn `DUPLICATE` theo thứ tự ưu tiên)
    - `MISSING_AMOUNT`: 1 dòng (dòng 28 `O012`)
    - `NEGATIVE_AMOUNT`: 1 dòng (dòng 7 `O018`, `-100 VND`)
    - `CURRENCY`: 1 dòng (dòng 9 `O024`, `200 EUR`)
- **Tổng doanh thu hợp lệ:** `9,822,100 VND`.
- **Khách hàng có doanh thu cao nhất:** **`C02`** với **`2,740,000 VND`** (chiếm `27.9%` tổng doanh thu hợp lệ), tiếp theo là `C05` (`1,590,000`), `C07` (`1,432,100`), `C01` (`1,230,000`), `C03` (`1,160,000`), `C06` (`1,110,000`), `C04` (`560,000`).

### Sai sót trong báo cáo nháp (`report.txt`)

Báo cáo nháp cộng trực tiếp cột `amount` của toàn bộ 50 dòng ra **`22,690,158 VND`** — cao hơn doanh thu thực tế **`12,868,058 VND` (+131%)** do mắc đồng thời 5 lỗi:

1. Tính cả 22 đơn chưa hoàn tất (`PENDING`, `CANCELLED`, `REFUNDED`).
2. Đếm trùng 5 bản sao `order_id`.
3. Cộng thẳng mệnh giá `29` (USD) và `200` (EUR) vào VND mà không quy đổi USD hay loại EUR (làm sai lệch lớn giá trị thật của đơn `O006`).
4. Cộng cả số âm `-100` của đơn `O018`.
5. Không tách và báo cáo đơn thiếu dữ liệu `O012`.

### Đánh giá khả năng xác định lợi nhuận & phân bổ ngân sách

- **Không thể xác định khách hàng có lợi nhuận cao nhất** chỉ từ doanh thu, vì doanh thu (_top-line_) chưa phản ánh giá vốn và chi phí (`Lợi nhuận = Doanh thu - Giá vốn (COGS) - Chi phí giao hàng, vận hành, chiết khấu, hoàn trả`). Khách hàng doanh thu cao vẫn có thể biên lợi nhuận thấp hoặc phát sinh nhiều chi phí xử lý hoàn/hủy đơn (trong `orders.csv`, `C02` cũng có đơn `CANCELLED`, `PENDING`, `REFUNDED`).
- **Không nên cấp toàn bộ ngân sách ưu đãi cho duy nhất `C02`:** Dồn 100% ngân sách vào một khách hàng gây rủi ro tập trung cao và bỏ qua tính **tăng trưởng biên (incrementality/uplift)** — nếu `C02` vốn đã tự mua đều đặn không cần khuyến mãi, việc trợ giá chỉ làm giảm biên lợi nhuận trong khi bỏ lỡ tiềm năng kích cầu từ các khách hàng khác.
- **Dữ liệu cần bổ sung:** Giá vốn hàng bán (`COGS`) hoặc biên lợi nhuận theo sản phẩm/đơn hàng; chi phí giao hàng, chi phí xử lý hoàn trả và ưu đãi đã cấp trước đó; thời gian giao dịch (`timestamp`) để theo dõi tần suất mua lặp lại và giá trị vòng đời khách hàng (`LTV`); cùng dữ liệu đo lường độ nhạy ưu đãi (A/B testing / uplift).

### Cách đối chiếu kết quả Bài 1

1. **Bảo toàn số dòng:** `20 (clean.csv) + 30 (excluded.csv) = 50` dòng dữ liệu gốc, không trùng `order_id` trong `clean.csv`.
2. **Đối chiếu tổng doanh thu 2 chiều:** Tổng cột `revenue_vnd` trong `clean.csv` bằng `revenue_vnd` và bằng tổng các giá trị trong `revenue_by_customer` của `summary.json` (`9,822,100 VND`).
3. **Tích hợp cổng kiểm tra tự động:** Hàm `reconcile()` trong `src/clean_orders.py` kiểm chứng 6 bất biến trước khi xuất file và được khóa cứng bằng `tests/test_clean_orders.py`.

## 4. Bài 2 & Bài 3 — Thiết kế v1, thay đổi sang v2 & Kết quả thực tế

### Kiến trúc và phần thay đổi từ v1 sang v2

- Phần lõi dùng chung được tách vào `src/pricing_core.py` với hàm `calculate_payment(order_id, subtotal, shipping, discount_base)` và `is_valid_amount(value, min_value, max_value)`.
    - Dùng phép tính số nguyên `(discount_base * 12) // 100` để làm tròn xuống chính xác tuyệt đối, tránh sai số `float`.
    - Chặn rõ `not isinstance(value, bool)` để tránh bẫy `bool` kế thừa `int` trong Python.
- **Phần thay đổi ở v2 (`src/pricing_v2.py`):**
    - Không sửa `src/pricing_core.py` hay `src/pricing_v1.py` (đảm bảo không ảnh hưởng v1).
    - Đọc và kiểm tra thêm trường `eligible` bằng `is_valid_amount(eligible, max_value=subtotal)` để đảm bảo `eligible` là số nguyên trong `[0, subtotal]`.
    - Truyền `discount_base=eligible` vào `calculate_payment(...)` để điều kiện (`> 580,000`) và mức giảm (`12%`, tối đa `110,000`) tính trên `eligible`, trong khi miễn phí giao hàng (`subtotal >= 1,170,000`) và tổng thanh toán (`total`) vẫn dựa trên `subtotal` đầy đủ.

### Kết quả chạy thực tế

**`sample_v1.json` (v1 — cả file và `stdin`):**

```json
[
    {
        "id": "S1",
        "automatic_discount": 0,
        "voucher_discount": 0,
        "shipping": 30000,
        "total": 30000
    },
    {
        "id": "S2",
        "automatic_discount": 0,
        "voucher_discount": 0,
        "shipping": 30000,
        "total": 30001
    },
    {
        "id": "S3",
        "automatic_discount": 0,
        "voucher_discount": 0,
        "shipping": 30000,
        "total": 609999
    }
]
```

**`sample_v2.json` (v2 — cả file và `stdin`):**

```json
[
    {
        "id": "S1",
        "automatic_discount": 0,
        "voucher_discount": 0,
        "shipping": 30000,
        "total": 30000
    },
    {
        "id": "S2",
        "automatic_discount": 0,
        "voucher_discount": 0,
        "shipping": 30000,
        "total": 30001
    },
    {
        "id": "S3",
        "automatic_discount": 0,
        "voucher_discount": 0,
        "shipping": 30000,
        "total": 609999
    }
]
```

**Kết quả kiểm thử tự động (`uv run pytest -v`):**

- Tổng cộng **`57 passed in 0.13s`** (`test_clean_orders.py`: 2, `test_pricing_v1.py`: 24, `test_pricing_v2.py`: 31).
- Bao gồm bộ **regression test** (`test_v2_backward_compatibility_when_eligible_equals_subtotal`) đối chiếu trực tiếp `process_order_v2(..., eligible=subtotal) == process_order_v1(...)` trên toàn bộ 11 mốc biên để xác nhận không phá vỡ hành vi cũ.

## 5. Giả định & Giới hạn

- **Bài 1:** Giả định các bản sao trùng `order_id` có nội dung giống hệt nhau (đã kiểm chứng trên toàn bộ 5 cặp trùng của `orders.csv`); nếu gặp chuỗi `amount` không phải số nguyên (ví dụ số thập phân hoặc chữ), script sẽ ném `ValueError` thay vì âm thầm làm tròn. Quy mô hiện tại xử lý trong bộ nhớ (in-memory); nếu dữ liệu lớn tới hàng triệu dòng cần chuyển sang streaming hoặc SQL/DuckDB.
- **Bài 2 & 3:** Giả định file đầu vào là JSON hợp lệ dạng mảng (`list`), và `id` là chuỗi không rỗng. Nếu một phần tử trong mảng không phải JSON object hoặc thiếu/sai trường bắt buộc, phần tử đó trả `{"id": ..., "error": "INVALID_INPUT"}` và các phần tử khác vẫn được xử lý bình thường.

## 6. Cách sử dụng AI & Kiểm tra kết quả

- **Cách sử dụng AI:** Sử dụng AI như trợ lý kỹ thuật theo hướng **Spec-Driven Development** — phân rã yêu cầu thành hợp đồng dữ liệu (`TypedDict`, `TypeGuard`, thứ tự ưu tiên lỗi), gợi ý kiến trúc tách `pricing_core.py`, mở rộng danh sách test biên và rà soát lập luận nghiệp vụ cho `report.txt`.
- **Cách kiểm tra kết quả (không tin mặc định vào output của AI):**
    - Trực tiếp đối chiếu dữ liệu gốc `orders.csv` (kiểm tra thủ công 5 cặp trùng lặp và 3 ca đặc biệt `O012`, `O018`, `O024`) và tích hợp kiểm tra bất biến `reconcile()`.
    - Chủ động thiết kế test cho các lỗi AI dễ bỏ sót: ranh giới `>` vs `>=` (`580,000` vs `580,001`, `1,169,999` vs `1,170,000`), mốc chạm trần (`916,666` vs `916,667`), phép chia nguyên tránh sai số `float`, bẫy `isinstance(True, int)`, kiểm tra kiểu tĩnh (`TypedDict`/`TypeGuard`), chạy CLI thật qua `subprocess` cho cả file và `stdin`, và chạy regression test v1 vs v2.
