"""Dữ liệu đầu vào cho P2, đọc một lần cho cả ML-2a, ML-2b, ML-2c.

Nguồn: bi.v_fact_geo_month (zip khách × tháng mua) nối bi.v_dim_customer_geo lên bang / vùng, và bi.v_dim_state
(dân số, BR-W12). Mọi số đếm và tổng đều cộng được từ zip lên bang (BR-P2-1, BR-P2-2), trừ khách / seller active
(BR-P2-7): một seller chỉ có một zip nên Σ seller active theo zip = seller active của bang; khách hiếm khi có
hai zip trong cùng tháng nên Σ khách active theo zip ≈ khách active của bang.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from ml.common.db import read_sql

# Cửa sổ chung của P2 (cùng mốc với P3 để hai bài toán so được với nhau)
TRAIN_START, TRAIN_END = "2017-01-01", "2018-05-01"
TEST_START, TEST_END = "2018-06-01", "2018-08-01"
FUTURE_START = "2018-09-01"
AS_OF = TEST_END  # feature 12 tháng 2017-09..2018-08 (BR-P2-8)

GROWTH_MIN_ORDERS = 30  # BR-P2-5: dưới ngưỡng ở một trong hai cửa sổ thì growth = null
MIN_ORDERS_12M = 20  # BR-P2-6: ngưỡng xếp hạng

MEASURES = [
    "orders_placed", "gmv_placed", "orders_local", "gmv_local", "customers_active", "customers_new",
    "delivered_orders", "late_orders", "delivery_lag_sum", "orders_shipped", "gmv_sold", "sellers_active",
]


def load_state_month() -> pd.DataFrame:
    """Bang × tháng, đủ mọi tháng của cửa sổ (tháng trống = 0). Bỏ dòng không xác định được bang (geo_key -1)."""
    sums = ", ".join(f"sum(f.{m}) as {m}" for m in MEASURES)
    df = read_sql(
        f"""
        select g.state_code, g.region_name, f.month_date, {sums}
        from bi.v_fact_geo_month as f
        join bi.v_dim_customer_geo as g using (geo_key)
        where g.state_code is not null and f.geo_key <> -1
        group by 1, 2, 3
        """
    )
    df["month_date"] = pd.to_datetime(df["month_date"])
    months = pd.date_range(TRAIN_START, TEST_END, freq="MS")
    states = df[["state_code", "region_name"]].drop_duplicates()
    grid = states.merge(pd.DataFrame({"month_date": months}), how="cross")
    out = grid.merge(df, on=["state_code", "region_name", "month_date"], how="left")
    out[MEASURES] = out[MEASURES].fillna(0).astype(float)
    return out


def load_states() -> pd.DataFrame:
    return read_sql("select state_code, state_name, region_name, state_population from bi.v_dim_state")


def _window(df: pd.DataFrame, start: str | pd.Timestamp, end: str | pd.Timestamp) -> pd.DataFrame:
    return df[(df["month_date"] >= pd.Timestamp(start)) & (df["month_date"] <= pd.Timestamp(end))]


def state_features(state_month: pd.DataFrame, states: pd.DataFrame, as_of: str = AS_OF) -> pd.DataFrame:
    """Feature 12 tháng kết thúc ở `as_of`, 1 dòng / bang (định nghĩa khớp KPI P2 trong kpi_dictionary.md)."""
    end = pd.Timestamp(as_of)
    w12 = _window(state_month, end - pd.DateOffset(months=11), end)
    w3 = _window(state_month, end - pd.DateOffset(months=2), end)
    w3_ly = _window(state_month, end - pd.DateOffset(months=14), end - pd.DateOffset(months=12))

    agg = w12.groupby("state_code")[MEASURES].sum()
    monthly_mean = w12.groupby("state_code")[["customers_active", "sellers_active"]].mean()
    g3 = w3.groupby("state_code")[["gmv_placed", "orders_placed"]].sum()
    g3_ly = w3_ly.groupby("state_code")[["gmv_placed", "orders_placed"]].sum()

    f = pd.DataFrame(index=agg.index)
    f["orders_12m"] = agg["orders_placed"]
    f["gmv_12m"] = agg["gmv_placed"]
    f["aov"] = agg["gmv_placed"] / agg["orders_placed"].replace(0, np.nan)
    f["local_share"] = agg["orders_local"] / agg["orders_placed"].replace(0, np.nan)
    f["supply_gap"] = agg["gmv_placed"] - agg["gmv_local"]
    f["supply_gap_share"] = f["supply_gap"] / agg["gmv_placed"].replace(0, np.nan)
    f["late_rate"] = agg["late_orders"] / agg["delivered_orders"].replace(0, np.nan)
    f["avg_delivery_days"] = agg["delivery_lag_sum"] / agg["delivered_orders"].replace(0, np.nan)
    f["active_customers"] = monthly_mean["customers_active"]
    f["active_sellers"] = monthly_mean["sellers_active"]
    # Bang không có seller: customers_per_seller không xác định; dùng mật độ seller để phân cụm
    f["customers_per_seller"] = f["active_customers"] / f["active_sellers"].replace(0, np.nan)
    f["sellers_per_1000_customers"] = f["active_sellers"] / f["active_customers"].replace(0, np.nan) * 1000

    ok = (g3["orders_placed"] >= GROWTH_MIN_ORDERS) & (g3_ly["orders_placed"].reindex(g3.index) >= GROWTH_MIN_ORDERS)
    growth = g3["gmv_placed"] / g3_ly["gmv_placed"].reindex(g3.index) - 1
    f["yoy_growth"] = growth.where(ok)

    f = f.join(states.set_index("state_code")[["state_name", "region_name", "state_population"]])
    f["orders_per_1000"] = f["orders_12m"] / f["state_population"] * 1000
    f["low_volume_flag"] = (f["orders_12m"] < MIN_ORDERS_12M).astype(int)
    return f.reset_index()
