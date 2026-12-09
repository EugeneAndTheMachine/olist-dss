"""ML-2c — điểm cơ hội và hành động đề xuất theo bang (D6, BR-P2-11).

Thành phần (min–max về [0, 1] trên các bang được xếp hạng):
- c_growth     : forecast growth = Σ yhat GMV 2018-09..11 (ML-2a) / Σ GMV 2017-09..11 − 1 (so cùng mùa, như P3).
                 Null khi bang < 30 đơn ở cửa sổ gốc. Chặn ở phân vị 5–95% trước khi chuẩn hoá (bang nhỏ dễ cực trị).
- c_size       : log(GMV 12 tháng): log để SP (≈ 30% GMV) không ép mọi bang khác về 0.
- c_supply_gap : supply gap share = 1 − GMV local / GMV (KPI Supply gap tính theo tỷ lệ để không đếm quy mô hai lần).
- c_ontime     : 1 − late rate 12 tháng.
Điểm = Σ w·c; trọng số mặc định 0,30 / 0,30 / 0,25 / 0,15 (Power BI đổi được bằng what-if, view bi trả kèm từng
thành phần). Chỉ xếp hạng bang ≥ 20 đơn 12 tháng (BR-P2-6) và có forecast growth (≥ 30 đơn ở cửa sổ gốc); bang còn
lại low_volume_flag = 1, không có điểm / hạng, hành động Monitor. Không chia lại trọng số khi thiếu thành phần: bang
rất nhỏ thiếu growth sẽ được đẩy lên nhờ supply gap / on-time của vài chục đơn.

Hành động theo phân khúc ML-2b:
- Core market        → Defend share
- Established market → Recruit local sellers (cầu cao, phần lớn đơn do seller ngoài bang phục vụ)
- Underserved        → Add logistics capacity (nối P1: hub / courier)
- Emerging           → Marketing push
- Low priority       → Monitor
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from ml.common.db import append_df, read_sql
from ml.common.registry import ModelRun, new_run, register, tag_output
from ml.p2_regional.features import AS_OF, GROWTH_MIN_ORDERS

logger = logging.getLogger(__name__)

MODEL_NAME = "p2_area_opportunity"
MODEL_VERSION = "0.1.0"
WEIGHTS = {"c_growth": 0.30, "c_size": 0.30, "c_supply_gap": 0.25, "c_ontime": 0.15}
GROWTH_CLIP = (0.05, 0.95)
ACTIONS = {
    "Core market": "Defend share",
    "Established market": "Recruit local sellers",
    "Underserved": "Add logistics capacity",
    "Emerging": "Marketing push",
    "Low priority": "Monitor",
}
LABELS = {"c_growth": "forecast growth", "c_size": "market size", "c_supply_gap": "supply gap", "c_ontime": "on-time delivery"}


def forecast_growth(state_month: pd.DataFrame, forecast_run_id: str) -> pd.Series:
    fc = read_sql(
        """
        select geo_code, sum(yhat) as yhat
        from ml.area_forecast
        where model_run_id = cast(:run as uuid) and is_backtest = 0 and metric = 'gmv' and geo_level = 'state'
        group by 1
        """,
        {"run": forecast_run_id},
    ).set_index("geo_code")["yhat"].astype(float)
    base = state_month[(state_month["month_date"] >= "2017-09-01") & (state_month["month_date"] <= "2017-11-01")]
    base = base.groupby("state_code")[["gmv_placed", "orders_placed"]].sum()
    growth = fc / base["gmv_placed"].reindex(fc.index) - 1
    ok = base["orders_placed"].reindex(fc.index) >= GROWTH_MIN_ORDERS
    return growth.where(ok).replace([np.inf, -np.inf], np.nan)


def minmax(s: pd.Series) -> pd.Series:
    lo, hi = s.min(), s.max()
    return (s - lo) / (hi - lo) if hi > lo else s * 0 + 0.5


def score(df: pd.DataFrame) -> pd.DataFrame:
    """Thêm c_* và opportunity_score cho các dòng được xếp hạng (low_volume_flag = 0)."""
    df = df.assign(low_volume_flag=((df["low_volume_flag"] == 1) | df["forecast_growth"].isna()).astype(int))
    r = df[df["low_volume_flag"] == 0]
    g = r["forecast_growth"]
    lo, hi = g.quantile(GROWTH_CLIP[0]), g.quantile(GROWTH_CLIP[1])
    comp = pd.DataFrame({
        "c_growth": minmax(g.clip(lo, hi)),
        "c_size": minmax(np.log(r["gmv_12m"])),
        "c_supply_gap": minmax(r["supply_gap_share"]),
        "c_ontime": minmax(1 - r["late_rate"]),
    })
    weighted = comp.mul(pd.Series(WEIGHTS))
    comp["opportunity_score"] = weighted.sum(axis=1) / sum(WEIGHTS.values())
    comp["top_drivers"] = weighted.apply(
        lambda row: ", ".join(LABELS[c] for c in row.dropna().sort_values(ascending=False).index[:2]), axis=1
    )
    out = df.join(comp)
    out["rank"] = out["opportunity_score"].rank(ascending=False, method="min").astype("Int64")
    return out


def run(feat: pd.DataFrame, segments: pd.DataFrame, state_month: pd.DataFrame,
        forecast_run_id: str, segment_run_id: str) -> ModelRun:
    df = feat.set_index("state_code")
    df["forecast_growth"] = forecast_growth(state_month, forecast_run_id).reindex(df.index)
    df["segment"] = segments.set_index("geo_code")["segment"].reindex(df.index)
    df = score(df)
    df["recommended_action"] = df["segment"].map(ACTIONS).where(df["low_volume_flag"] == 0, "Monitor")

    out = pd.DataFrame({
        "geo_level": "state",
        "geo_code": df.index,
        "opportunity_score": df["opportunity_score"].values,
        "rank": df["rank"].values,
        "recommended_action": df["recommended_action"].values,
        "top_drivers": df["top_drivers"].values,
        "segment": df["segment"].values,
        "gmv_12m": df["gmv_12m"].values,
        "orders_12m": df["orders_12m"].values,
        "forecast_growth": df["forecast_growth"].values,
        "supply_gap_share": df["supply_gap_share"].values,
        "late_rate": df["late_rate"].values,
        "orders_per_1000": df["orders_per_1000"].values,
        "c_growth": df["c_growth"].values,
        "c_size": df["c_size"].values,
        "c_supply_gap": df["c_supply_gap"].values,
        "c_ontime": df["c_ontime"].values,
        "low_volume_flag": df["low_volume_flag"].values,
        "forecast_model_run_id": forecast_run_id,
        "segment_model_run_id": segment_run_id,
    })
    run_ = new_run(MODEL_NAME, MODEL_VERSION)
    append_df(tag_output(out, run_), "area_opportunity")
    top = out.sort_values("rank").head(5)
    register(
        run_,
        train_window=f"12 tháng đến {AS_OF}; forecast 2018-09..11",
        params={"weights": WEIGHTS, "growth_clip_quantiles": GROWTH_CLIP, "normalisation": "min-max over ranked states",
                "size": "log(gmv_12m)", "supply_gap": "share of GMV from out-of-state sellers", "actions": ACTIONS,
                "forecast_model_run_id": forecast_run_id, "segment_model_run_id": segment_run_id},
        metrics={"n_ranked": int(out["rank"].notna().sum()),
                 "top5": top[["geo_code", "opportunity_score", "segment", "recommended_action"]]
                 .round(4).to_dict(orient="records"),
                 "actions": out["recommended_action"].value_counts().to_dict()},
    )
    logger.info("%s: %d bang, top 5 %s, run %s", MODEL_NAME, len(out), top["geo_code"].tolist(), run_.model_run_id)
    return run_
