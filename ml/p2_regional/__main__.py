"""Chạy P2: python -m ml.p2_regional (make ml-p2). ML-2a → ML-2b → ML-2c; ML-2c dùng đúng hai run vừa ghi."""
from __future__ import annotations

from ingestion.config import setup_logging
from ml.common.db import read_sql
from ml.p2_regional import area_forecast, area_opportunity, area_segment
from ml.p2_regional.features import load_state_month, load_states, state_features


def main() -> None:
    setup_logging()
    for table in ("area_forecast", "area_segment", "area_opportunity"):
        if not read_sql("select to_regclass(:t) is not null as ok", {"t": f"ml.{table}"}).loc[0, "ok"]:
            raise RuntimeError(f"ml.{table} chưa có: chạy make db-init (docker/postgres/init/03_ml_p2.sql)")
    state_month = load_state_month()
    feat = state_features(state_month, load_states())
    forecast_run = area_forecast.run(state_month)
    segment_run, segments = area_segment.run(feat)
    area_opportunity.run(feat, segments, state_month, forecast_run.model_run_id, segment_run.model_run_id)


if __name__ == "__main__":
    main()
