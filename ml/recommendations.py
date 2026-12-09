"""C-M2 — đề xuất hành động cho người ra quyết định (pha Choice), writer duy nhất của ml.recommendations.

Mỗi bài toán thêm một hàm rule vào RULES: đọc view bi của mình, trả DataFrame với các cột
decision_maker, subject_type, subject_id, action, rationale, score, source_version.
Bài toán chưa có output (view chưa tồn tại) thì rule trả rỗng, không làm hỏng lần chạy.

rec_id = <decision_maker>|<subject_id>|<action>|<source_version>: cùng đề xuất từ cùng phiên bản model
giữ nguyên rec_id qua các lần chạy, nên quyết định ghi vào meta.decision_log không mất liên kết.

Chạy: python -m ml.recommendations (make ml-recommendations), sau các ml_p*.
"""
from __future__ import annotations

import logging
import os
from collections.abc import Callable

import pandas as pd

from ingestion.config import setup_logging
from ml.common.db import append_df, read_sql
from ml.common.registry import new_run, register, tag_output

logger = logging.getLogger(__name__)

MODEL_NAME = "recommendations"
MODEL_VERSION = "0.1.0"
TABLE = "recommendations"
COLUMNS = ["decision_maker", "subject_type", "subject_id", "action", "rationale", "score", "source_version"]


def relation_exists(qualified_name: str) -> bool:
    return bool(read_sql("select to_regclass(:name) is not null as ok", {"name": qualified_name}).loc[0, "ok"])


def rule_category() -> pd.DataFrame:
    """P3: một đề xuất cho mỗi category đã xếp loại (BR-P3-10), từ run portfolio mới nhất."""
    view = "bi.v_category_opportunity"
    if not relation_exists(view):
        logger.info("%s chưa có, bỏ qua rule category", view)
        return pd.DataFrame(columns=COLUMNS)
    df = read_sql(
        f"""
        select category_code, portfolio_class, recommended_action, opportunity_score,
               quality_flag, recruit_sellers_flag, model_version
        from {view}
        where recommended_action is not null
        """
    )
    flags = (
        df["quality_flag"].eq(1).map({True: "; fix quality first", False: ""})
        + df["recruit_sellers_flag"].eq(1).map({True: "; recruit sellers", False: ""})
    )
    return pd.DataFrame(
        {
            "decision_maker": "category",
            "subject_type": "category",
            "subject_id": df["category_code"],
            "action": df["recommended_action"],
            "rationale": "class " + df["portfolio_class"].fillna("n/a") + flags,
            "score": df["opportunity_score"],
            "source_version": df["model_version"],
        }
    )


COURIER_TOP_STATES = 10  # P1: đề xuất tăng năng lực cho 10 bang ưu tiên cao nhất
HUB_TARGET_WITHIN_300KM = 0.70  # P1: số hub nhỏ nhất đạt ≥ 70% cầu trong 300 km


def rule_logistics() -> pd.DataFrame:
    """P1: (a) top bang theo courier plan (ML-1c), hành động = recommended focus; (b) kịch bản hub p-median nhỏ nhất
    phủ ≥ 70% cầu trong 300 km (ML-1b)."""
    frames = []
    if relation_exists("bi.v_courier_plan"):
        cp = read_sql(
            """
            select "State Code" as state_code, min("Priority Rank") as priority_rank,
                   avg("Courier Priority Score") as score, min("Recommended Focus") as focus,
                   sum("Forecast Delivered Orders") as fc_orders, avg("Current Late Rate") as late_rate,
                   min("Model Version") as model_version
            from bi.v_courier_plan
            group by 1
            """
        )
        cp = cp[cp["priority_rank"] <= COURIER_TOP_STATES]
        frames.append(pd.DataFrame({
            "decision_maker": "logistics",
            "subject_type": "state",
            "subject_id": cp["state_code"],
            "action": cp["focus"],
            "rationale": "courier priority rank " + cp["priority_rank"].astype(int).astype(str)
            + "; forecast " + cp["fc_orders"].round().astype(int).astype(str) + " delivered orders in 3 months"
            + "; late rate " + (cp["late_rate"] * 100).round(1).astype(str) + "%",
            "score": cp["score"],
            "source_version": cp["model_version"],
        }))
    if relation_exists("bi.v_hub_scenario"):
        hub = read_sql(
            """
            select "Scenario ID" as scenario_id, "Hub Count (k)" as k, "Avg Distance (km)" as avg_km,
                   "Demand Within 300km Share" as within_300, "Predicted Late Rate" as late_rate,
                   "Model Version" as model_version
            from bi.v_hub_scenario
            where "Method" = 'p_median_milp' and "Weight Basis" = 'delivered_orders'
              and "Demand Within 300km Share" >= :target
            order by "Hub Count (k)"
            limit 1
            """,
            {"target": HUB_TARGET_WITHIN_300KM},
        )
        frames.append(pd.DataFrame({
            "decision_maker": "logistics",
            "subject_type": "hub_scenario",
            "subject_id": hub["scenario_id"],
            "action": "Open " + hub["k"].astype(str) + " fulfilment hubs",
            "rationale": "smallest p-median scenario with ≥ 70% demand within 300 km ("
            + (hub["within_300"] * 100).round(1).astype(str) + "%); avg distance "
            + hub["avg_km"].round().astype(int).astype(str) + " km; predicted late rate "
            + (hub["late_rate"] * 100).round(2).astype(str) + "%",
            "score": hub["within_300"],
            "source_version": hub["model_version"],
        }))
    frames = [f for f in frames if not f.empty]
    if not frames:
        logger.info("Chưa có output P1, bỏ qua rule logistics")
        return pd.DataFrame(columns=COLUMNS)
    return pd.concat(frames, ignore_index=True)


def rule_area() -> pd.DataFrame:
    """P2: một đề xuất cho mỗi bang được xếp hạng (BR-P2-11), từ run p2_area_opportunity mới nhất."""
    view = "bi.v_area_opportunity"
    if not relation_exists(view):
        logger.info("%s chưa có, bỏ qua rule area", view)
        return pd.DataFrame(columns=COLUMNS)
    df = read_sql(
        f"""
        select state_code, segment, recommended_action, opportunity_score, rank, top_drivers, model_version
        from {view}
        where low_volume_flag = 0
        """
    )
    return pd.DataFrame(
        {
            "decision_maker": "expansion",
            "subject_type": "state",
            "subject_id": df["state_code"],
            "action": df["recommended_action"],
            "rationale": "rank " + df["rank"].astype(int).astype(str) + "; segment " + df["segment"]
            + "; drivers: " + df["top_drivers"],
            "score": df["opportunity_score"],
            "source_version": df["model_version"],
        }
    )


RULES: dict[str, Callable[[], pd.DataFrame]] = {
    "logistics": rule_logistics,
    "expansion": rule_area,
    "category": rule_category,
}


def build_recommendations(rules: dict[str, Callable[[], pd.DataFrame]] = RULES) -> pd.DataFrame:
    frames = [frame for frame in (rule() for rule in rules.values()) if not frame.empty]
    if not frames:
        return pd.DataFrame(columns=["rec_id", *COLUMNS])
    out = pd.concat(frames, ignore_index=True)
    out["rec_id"] = out[["decision_maker", "subject_id", "action", "source_version"]].astype(str).agg("|".join, axis=1)
    return out.drop_duplicates("rec_id")


def main() -> None:
    setup_logging()
    if not relation_exists(f"ml.{TABLE}"):
        raise RuntimeError(f"ml.{TABLE} chưa có: chạy make db-init (docker/postgres/init/03_ml_shared.sql)")
    run = new_run(MODEL_NAME, MODEL_VERSION)
    recs = build_recommendations()
    written = append_df(tag_output(recs.drop(columns="source_version"), run), TABLE)
    counts = recs.groupby("decision_maker").size().to_dict() if written else {}
    register(
        run,
        train_window=f"{os.environ.get('ANALYSIS_START', '2017-01-01')}..{os.environ.get('ANALYSIS_END', '2018-08-31')}",
        params={"rules": list(RULES)},
        metrics={"rows": written, "rows_by_decision_maker": counts},
    )
    logger.info("%s: %d đề xuất, run %s", MODEL_NAME, written, run.model_run_id)


if __name__ == "__main__":
    main()
