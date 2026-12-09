"""ML-2a — dự báo GMV và số đơn 3 tháng theo bang (27) và vùng (5) (D4, BR-P2-9).

Cùng khung với ML-3a (P3) để hai bài toán so được với nhau:
- Chọn model theo (level, metric) bằng rolling-origin trong train (origin 2017-12, 2018-01, 2018-02, horizon 3,
  mọi tháng dự báo ≤ 2018-05), tiêu chí sMAPE trung bình.
- Test 2018-06..08 chấm model chọn và từng baseline một lần. Model chọn không thắng baseline tốt nhất theo validation
  trên test (median sMAPE) thì (level, metric) đó dự báo bằng baseline ấy.
- Chuỗi thưa (có tháng train < 10 đơn) không dùng model có trend, dùng baseline tốt nhất (BR-P2-9).
- Khoảng danh nghĩa 80% = quantile 10/90 của actual / yhat trong rolling-origin, theo (level, metric, bước).
Dự báo tương lai (2018-09..11) fit trên toàn bộ 2017-01..2018-08.
"""
from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from ml.common.db import append_df
from ml.common.forecasting import BASELINES, MODELS, fit_predict, rolling_origin, smape
from ml.common.registry import ModelRun, new_run, register, tag_output
from ml.p2_regional.features import FUTURE_START, TEST_END, TEST_START, TRAIN_END, TRAIN_START

logger = logging.getLogger(__name__)

MODEL_NAME = "p2_area_forecast"
MODEL_VERSION = "0.1.0"
ORIGINS = ["2017-12-01", "2018-01-01", "2018-02-01"]
HORIZON = 3
MIN_MONTHLY_ORDERS = 10  # BR-P2-9
METRICS = {"gmv": "gmv_placed", "orders": "orders_placed"}


def build_series(state_month: pd.DataFrame) -> list[dict]:
    months = pd.date_range(TRAIN_START, TEST_END, freq="MS")
    train_months = months[months <= pd.Timestamp(TRAIN_END)]
    region_month = state_month.groupby(["region_name", "month_date"], as_index=False)[list(METRICS.values())].sum()
    out = []
    for level, df, col in (("state", state_month, "state_code"), ("region", region_month, "region_name")):
        for code, g in df.groupby(col):
            g = g.set_index("month_date").reindex(months, fill_value=0)
            sparse = bool((g.loc[train_months, "orders_placed"] < MIN_MONTHLY_ORDERS).any())
            for metric, source in METRICS.items():
                out.append({"geo_level": level, "geo_code": code, "metric": metric, "sparse": sparse,
                            "y": g[source].astype(float)})
    return out


def _key(s: dict) -> tuple[str, str]:
    return s["geo_level"], s["metric"]


def mape(y, yhat) -> float:
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    ok = y > 0
    return float(np.mean(np.abs(y[ok] - yhat[ok]) / y[ok])) if ok.any() else float("nan")


def validate(series: list[dict]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Rolling-origin trong train. Trả lỗi theo từng điểm và sMAPE trung bình theo (level, metric) × model."""
    rows = []
    for s in series:
        train = s["y"][s["y"].index <= pd.Timestamp(TRAIN_END)]
        bt = rolling_origin(train, ORIGINS, HORIZON, MODELS)
        rows.append(bt.assign(geo_level=s["geo_level"], geo_code=s["geo_code"], metric=s["metric"]))
    val = pd.concat(rows, ignore_index=True)
    per_series = (
        val.groupby(["geo_level", "metric", "geo_code", "model"])
        .apply(lambda d: smape(d["y"], d["yhat"]), include_groups=False)
        .rename("smape")
        .reset_index()
    )
    by_key = per_series.groupby(["geo_level", "metric", "model"])["smape"].mean().unstack()
    return val, by_key


def interval_ratios(val: pd.DataFrame, model: str) -> pd.DataFrame:
    v = val[(val["model"] == model) & (val["yhat"] > 0)].assign(ratio=lambda d: d["y"] / d["yhat"])
    return v.groupby(["geo_level", "metric", "step"])["ratio"].quantile([0.1, 0.9]).unstack()


def model_for(s: dict, models: dict, best_baseline: dict) -> str:
    model = models[_key(s)]
    if s["sparse"] and model not in BASELINES:
        return best_baseline[_key(s)]
    return model


def safe_predict(history: pd.Series, horizon: int, model: str, fallback: str, code: str) -> tuple[np.ndarray, str]:
    try:
        return fit_predict(history, horizon, model), model
    except Exception:
        logger.warning("%s: %s lỗi, dùng %s", code, model, fallback, exc_info=True)
        return fit_predict(history, horizon, fallback), fallback


def _band(ratios: pd.DataFrame, s: dict, step: int):
    idx = (s["geo_level"], s["metric"], step)
    return ratios.loc[idx] if idx in ratios.index else None


def test_scores(series, chosen, best_baseline, ratios_by_model) -> pd.DataFrame:
    rows = []
    for s in series:
        train = s["y"][s["y"].index <= pd.Timestamp(TRAIN_END)]
        test = s["y"][s["y"].index >= pd.Timestamp(TEST_START)]
        picked = model_for(s, chosen, best_baseline)
        for model in sorted(set(BASELINES) | {picked}):
            yhat, used = safe_predict(train, len(test), model, best_baseline[_key(s)], s["geo_code"])
            bands = [_band(ratios_by_model[used], s, h) for h in range(1, len(test) + 1)]
            inside = [b is not None and b[0.1] * v <= y <= b[0.9] * v for b, v, y in zip(bands, yhat, test)]
            rows.append({"geo_level": s["geo_level"], "metric": s["metric"], "geo_code": s["geo_code"],
                         "model": model, "is_chosen": model == picked, "smape": smape(test, yhat),
                         "mape": mape(test, yhat), "coverage": float(np.mean(inside))})
    return pd.DataFrame(rows)


def production_models(chosen: dict, best_baseline: dict, scores: pd.DataFrame) -> tuple[dict, dict]:
    med = scores.groupby(["geo_level", "metric", "model"])["smape"].median()
    beats = {k: (bool(med[(*k, m)] < med[(*k, best_baseline[k])]) if m not in BASELINES else True)
             for k, m in chosen.items()}
    used = {k: (m if beats[k] else best_baseline[k]) for k, m in chosen.items()}
    return used, {"chosen_beats_validation_best_baseline_on_test": {"/".join(k): v for k, v in beats.items()}}


def forecast_rows(s, history, months, model, fallback, ratios_by_model, is_backtest) -> list[dict]:
    yhat, used = safe_predict(history, len(months), model, fallback, s["geo_code"])
    out = []
    for step, (month, value) in enumerate(zip(months, yhat), start=1):
        b = _band(ratios_by_model[used], s, step)
        out.append({
            "month": month.date(), "geo_level": s["geo_level"], "geo_code": s["geo_code"], "metric": s["metric"],
            "yhat": float(value),
            "yhat_lower": float(value * b[0.1]) if b is not None else None,
            "yhat_upper": float(value * b[0.9]) if b is not None else None,
            "model_name": used, "is_backtest": is_backtest, "is_sparse": int(s["sparse"]),
            "actual": float(s["y"].loc[month]) if is_backtest else None,
        })
    return out


def _flat(d: dict) -> dict:
    return {"/".join(k) if isinstance(k, tuple) else k: v for k, v in d.items()}


def run(state_month: pd.DataFrame) -> ModelRun:
    series = build_series(state_month)
    val, by_key = validate(series)
    chosen = by_key.idxmin(axis=1).to_dict()
    best_baseline = by_key[list(BASELINES)].idxmin(axis=1).to_dict()
    ratios_by_model = {m: interval_ratios(val, m) for m in MODELS}
    scores = test_scores(series, chosen, best_baseline, ratios_by_model)
    used, decision = production_models(chosen, best_baseline, scores)

    test_months = pd.date_range(TEST_START, TEST_END, freq="MS")
    future = pd.date_range(FUTURE_START, periods=HORIZON, freq="MS")
    rows = []
    for s in series:
        model, fallback = model_for(s, used, best_baseline), best_baseline[_key(s)]
        rows += forecast_rows(s, s["y"][s["y"].index <= pd.Timestamp(TRAIN_END)], test_months, model, fallback,
                              ratios_by_model, 1)
        rows += forecast_rows(s, s["y"], future, model, fallback, ratios_by_model, 0)
    out = pd.DataFrame(rows)

    chosen_scores = scores[scores["is_chosen"]]
    test_median = scores.groupby(["geo_level", "metric", "model"])[["smape", "mape", "coverage"]].median()
    metrics = {
        "n_series": int(len(series)),
        "n_sparse_series": int(sum(s["sparse"] for s in series)),
        "validation_smape_mean": {"/".join(k): v for k, v in by_key.round(4).to_dict(orient="index").items()},
        "test_smape_median": {"/".join(k): v for k, v in
                              test_median["smape"].unstack().round(4).to_dict(orient="index").items()},
        "test_interval_coverage_median": {"/".join(k): v for k, v in
                                          test_median["coverage"].unstack().round(4).to_dict(orient="index").items()},
        "test_smape_median_used_model": {"/".join(k): round(float(v), 4) for k, v in
                                         chosen_scores.groupby(["geo_level", "metric"])["smape"].median().items()},
        **decision,
    }
    run_ = new_run(MODEL_NAME, MODEL_VERSION)
    append_df(tag_output(out, run_), "area_forecast")
    register(
        run_,
        train_window=f"{TRAIN_START}..{TRAIN_END} (test {TEST_START}..{TEST_END})",
        params={"origins": ORIGINS, "horizon": HORIZON, "models": list(MODELS), "min_monthly_orders": MIN_MONTHLY_ORDERS,
                "selected_by_validation": _flat(chosen), "model_used": _flat(used),
                "interval": "nominal 80%: quantile 10/90 of actual/yhat in rolling-origin"},
        metrics=metrics,
    )
    logger.info("%s: %d series, chọn %s, dùng %s, run %s", MODEL_NAME, len(series), _flat(chosen), _flat(used),
                run_.model_run_id)
    return run_
