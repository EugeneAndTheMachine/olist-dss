"""ML-2b — phân khúc 27 bang theo 8 feature 12 tháng (D5, BR-P2-10).

Feature (features.state_features): orders / 1 000 dân, log GMV, YoY growth 3 tháng, AOV, mật độ seller
(seller / 1 000 khách active), local share, late rate, số ngày giao TB. Growth null (bang < 30 đơn ở một cửa sổ)
điền trung vị để không loại bang khỏi phân cụm.

Chuẩn hoá z-score → K-means, k ∈ 3..6 chọn theo silhouette (n_init 50, random_state 42). Nhãn gán theo tâm cụm
(z-score), xét theo thứ tự, cụm nhận nhãn đầu tiên khớp:
1. Core market        : log GMV ≥ +1,5 (thị trường chính, tự cung cấp được)
2. Established market : orders / 1 000 dân ≥ +0,5 (phủ cao, đã phát triển)
3. Emerging           : YoY growth ≥ +0,5 (nhỏ nhưng tăng nhanh)
4. Underserved        : late rate ≥ +0,5 và local share ≤ 0 (có cầu nhưng phục vụ kém, phụ thuộc seller ngoài bang)
5. Low priority       : còn lại
Nhiều cụm có thể cùng nhãn; cluster_id giữ để truy vết.
"""
from __future__ import annotations

import json
import logging

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

from ml.common.db import append_df
from ml.common.registry import ModelRun, new_run, register, tag_output
from ml.p2_regional.features import AS_OF

logger = logging.getLogger(__name__)

MODEL_NAME = "p2_area_segment"
MODEL_VERSION = "0.1.0"
K_RANGE = range(3, 7)
RANDOM_STATE = 42

FEATURES = {
    "orders_per_1000": "orders_per_1000",
    "log_gmv_12m": "log_gmv_12m",
    "yoy_growth": "yoy_growth",
    "aov": "aov",
    "sellers_per_1000_customers": "sellers_per_1000_customers",
    "local_share": "local_share",
    "late_rate": "late_rate",
    "avg_delivery_days": "avg_delivery_days",
}
LABEL_RULES = [
    ("Core market", lambda c: c["log_gmv_12m"] >= 1.5),
    ("Established market", lambda c: c["orders_per_1000"] >= 0.5),
    ("Emerging", lambda c: c["yoy_growth"] >= 0.5),
    ("Underserved", lambda c: c["late_rate"] >= 0.5 and c["local_share"] <= 0),
]
DEFAULT_LABEL = "Low priority"


def feature_matrix(feat: pd.DataFrame) -> pd.DataFrame:
    x = feat.set_index("state_code").assign(log_gmv_12m=lambda d: np.log1p(d["gmv_12m"]))[list(FEATURES)]
    return x.fillna(x.median())


def label_cluster(center: pd.Series) -> str:
    for label, rule in LABEL_RULES:
        if rule(center):
            return label
    return DEFAULT_LABEL


def fit(x: pd.DataFrame) -> tuple[np.ndarray, int, dict[int, float], np.ndarray]:
    z = StandardScaler().fit_transform(x)
    scores, labels = {}, {}
    for k in K_RANGE:
        km = KMeans(n_clusters=k, n_init=50, random_state=RANDOM_STATE).fit(z)
        scores[k], labels[k] = float(silhouette_score(z, km.labels_)), km.labels_
    best = max(scores, key=scores.get)
    return labels[best], best, scores, z


def run(feat: pd.DataFrame) -> tuple[ModelRun, pd.DataFrame]:
    x = feature_matrix(feat)
    cluster, k, sil, z = fit(x)
    zdf = pd.DataFrame(z, index=x.index, columns=x.columns)
    centers = zdf.groupby(cluster).mean()
    names = {cid: label_cluster(centers.loc[cid]) for cid in centers.index}

    raw = feat.set_index("state_code")
    out = pd.DataFrame({
        "geo_level": "state",
        "geo_code": x.index,
        "segment": [names[c] for c in cluster],
        "cluster_id": cluster.astype(int),
        "features_json": [
            json.dumps({**{c: (None if pd.isna(raw.at[s, c]) else round(float(raw.at[s, c]), 6))
                           for c in ("orders_12m", "gmv_12m", "aov", "local_share", "supply_gap_share", "late_rate",
                                     "avg_delivery_days", "customers_per_seller", "sellers_per_1000_customers",
                                     "yoy_growth", "orders_per_1000")}})
            for s in x.index
        ],
    })
    run_ = new_run(MODEL_NAME, MODEL_VERSION)
    append_df(tag_output(out, run_), "area_segment")
    register(
        run_,
        train_window=f"12 tháng đến {AS_OF}",
        params={"features": list(FEATURES), "k_range": list(K_RANGE), "random_state": RANDOM_STATE,
                "label_rules": [name for name, _ in LABEL_RULES] + [DEFAULT_LABEL], "growth_null": "median fill"},
        metrics={"k": k, "silhouette_by_k": {str(kk): round(v, 4) for kk, v in sil.items()},
                 "cluster_centers_z": {str(c): centers.loc[c].round(3).to_dict() for c in centers.index},
                 "cluster_label": {str(c): n for c, n in names.items()},
                 "states_by_segment": out.groupby("segment")["geo_code"].apply(list).to_dict()},
    )
    logger.info("%s: k=%d (silhouette %.3f), %s, run %s", MODEL_NAME, k, sil[k],
                out.groupby("segment")["geo_code"].apply(list).to_dict(), run_.model_run_id)
    return run_, out
