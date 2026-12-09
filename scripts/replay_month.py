"""Replay 1 tháng mua hàng để demo incremental load (implementation.md mục 11, BR-W13).

Cách làm:
1. Đọc bản trích xuất đầy đủ mới nhất trong landing (thư mục extract_date=YYYY-MM-DD, không phải replay).
2. Lấy các đơn có purchase month = --month và các dòng liên quan: order_items, order_payments, order_reviews
   (theo order_id) và customers (theo customer_id).
3. Ghi thành file cùng tên vào data/landing/kaggle/brazilian-ecommerce/extract_date=<hôm nay>-replay-<month>-<HHMMSS>/.
   Thư mục mới → upload_to_lake đẩy lên lake → load_raw nạp như một batch mới (append, _loaded_at mới).
4. Makefile `replay` chạy tiếp: upload_to_lake → load_raw → dbt build. Staging dedup theo _loaded_at mới nhất nên
   các dòng replay thay dòng cũ; fact_order_item và fact_order_fulfillment (incremental) chỉ xử lý lại các dòng
   có _loaded_at mới hơn watermark: đúng số item / đơn của tháng replay. Dữ liệu không đổi nên mọi tổng số (GMV,
   số đơn) và test đối soát phải giữ nguyên: đó là kiểm tra tính idempotent của incremental.

Giới hạn: raw đã có toàn bộ lịch sử, nên replay không thêm đơn mới mà nạp lại đơn đã có (mô phỏng bản cập nhật
của nguồn). Muốn demo dữ liệu thật sự mới phải nạp lần đầu trên lake trống từ một bản cắt theo tháng.
"""
from __future__ import annotations

import argparse
import logging
import re
from datetime import datetime
from pathlib import Path

import pandas as pd

from ingestion.config import ECOM, setup_logging, sources_for, today_extract_date

logger = logging.getLogger(__name__)

ORDER_FILES = ("olist_order_items_dataset.csv", "olist_order_payments_dataset.csv", "olist_order_reviews_dataset.csv")
FULL_EXTRACT = re.compile(r"extract_date=\d{4}-\d{2}-\d{2}$")


def latest_full_extract() -> Path:
    base = sources_for("kaggle", ECOM)[0].landing_dir("x").parent
    folders = sorted(p for p in base.iterdir() if p.is_dir() and FULL_EXTRACT.search(p.name))
    if not folders:
        raise FileNotFoundError(f"Không có bản trích xuất đầy đủ nào trong {base}: chạy make ingest")
    return folders[-1]


def read(folder: Path, name: str) -> pd.DataFrame:
    return pd.read_csv(folder / name, dtype=str, keep_default_na=False, encoding="utf-8-sig")


def run(month: str) -> Path:
    if not re.fullmatch(r"\d{4}-\d{2}", month):
        raise ValueError("--month phải có dạng YYYY-MM")
    source = latest_full_extract()
    orders = read(source, "olist_orders_dataset.csv")
    picked = orders[orders["order_purchase_timestamp"].str.startswith(month)]
    if picked.empty:
        raise ValueError(f"Không có đơn nào mua trong {month}")

    stamp = f"{today_extract_date()}-replay-{month}-{datetime.now():%H%M%S}"
    target = sources_for("kaggle", ECOM)[0].landing_dir(stamp)
    target.mkdir(parents=True, exist_ok=False)

    order_ids = set(picked["order_id"])
    picked.to_csv(target / "olist_orders_dataset.csv", index=False)
    counts = {"orders": len(picked)}
    for name in ORDER_FILES:
        df = read(source, name)
        part = df[df["order_id"].isin(order_ids)]
        part.to_csv(target / name, index=False)
        counts[name.removeprefix("olist_").removesuffix("_dataset.csv")] = len(part)
    customers = read(source, "olist_customers_dataset.csv")
    part = customers[customers["customer_id"].isin(set(picked["customer_id"]))]
    part.to_csv(target / "olist_customers_dataset.csv", index=False)
    counts["customers"] = len(part)

    logger.info("Replay %s từ %s → %s: %s", month, source.name, target, counts)
    return target


def main() -> None:
    setup_logging()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--month", required=True, help="Tháng mua hàng YYYY-MM")
    args = parser.parse_args()
    run(args.month)


if __name__ == "__main__":
    main()
