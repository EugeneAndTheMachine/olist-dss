# Plan hoàn thiện dự án (trừ Power BI)

> Lập 2026-12-09. Một người (Hiếu) làm đến cuối. Power BI (C-B2, C-B3, trang 2–7, Ch.4 và A3 của báo cáo) làm sau.
> Quy ước: mỗi bước 1 nhánh `feat/...` → code → `dbt build` xanh → tự merge vào `main`.

## A. Quyết định đã chốt (2026-12-09)

| # | Quyết định | Chốt |
| --- | --- | --- |
| D1 | Số đơn chuẩn (98 207 hay 98 199) | Chạy SQL, giữ 1 số, ghi vào `business_rules.md` |
| D2 | Rule BR-P3-1…12 (đề xuất của Vinh, chưa chốt) | Nhận nguyên đề xuất, trạng thái "Hiếu chốt" |
| D3 | Trục growth P3 (BR-P3-4) | Growth tương đối so với sàn |
| D4 | ML-2a | Bang (27) + vùng (5); GMV và số đơn; 3 tháng tới |
| D5 | ML-2b | Đơn vị bang; K-means k ∈ 3..6 theo silhouette |
| D6 | ML-2c | Min–max; trọng số growth 0,30 · quy mô 0,30 · supply gap 0,25 · (1 − late rate) 0,15; growth từ forecast ML-2a; chỉ xếp hạng khu vực ≥ 20 đơn |
| D7 | Tier seller (SCD2) | Gold / Silver / Bronze theo GMV 3 tháng trượt (ngưỡng phân vị), hạ 1 bậc nếu late rate cao |
| D8 | Replay | `fact_order_item`, `fact_order_fulfillment` incremental, tag `incremental` |

## B. Các bước

### Bước 0 — Chuẩn bị
- [x] Docker + `make all` trên `main`, mốc xanh (09/12: PASS 297/297, sau khi dọn đĩa Docker)
- [x] D1: 98 199 (98 207 đơn bán, 8 đơn không có item)

### Bước 1 — Đưa P3 vào `main`
- [x] Nhánh `feat/P3-integrate`; merge `origin/feat/P3-category-mart-ml` (conflict `Makefile`, DAG: giữ cả `ml-p1` và `ml-p3`)
- [x] Merge `origin/docs/p3-rules` (conflict `business_rules.md`)
- [x] So các file dùng chung P3 sửa lại với `main`; ưu tiên bản `main`
- [x] Ghi D2, D3 vào `business_rules.md`; chỉnh `ml/p3_category/features.py` nếu cần
- [x] KPI P3 trong `kpi_dictionary.md`
- [x] `dbt build` xanh (PASS 319/319), `make ml` chạy P3 (49 category), `ml.recommendations` có `category`; đóng PR #14
- [x] Chốt luôn 28 rule dùng chung còn "chờ consumer" (09/12)

### Bước 2 — ML P2
- [ ] `docker/postgres/init/03_ml_p2.sql`: `area_forecast`, `area_segment`, `area_opportunity`
- [ ] `ml/p2_regional/features.py`: panel khu vực × tháng, điền 0
- [ ] `forecast.py` (ML-2a, D4): backtest `rolling_origin` 3 tháng cuối, chọn model theo sMAPE, khoảng từ sai số backtest
- [ ] `segment.py` (ML-2b, D5): 8 feature 12 tháng, nhãn cụm bằng rule
- [ ] `opportunity.py` (ML-2c, D6): điểm, rank, `recommended_action`, `top_drivers`
- [ ] `run_all.py`, target `ml-p2`, task `ml_p2`
- [ ] `_sources_ml_p2.yml`, `v_area_forecast`, `v_area_segment`, `v_area_opportunity` (+ YAML, test)
- [ ] `rule_area` (`decision_maker = 'expansion'`) trong `ml/recommendations.py`
- [ ] BR-P2-9+ trong `business_rules.md`; lưu số liệu đánh giá cho báo cáo

### Bước 3 — SCD2 `dim_seller` bước 2
- [ ] Profiling GMV seller → ngưỡng D7
- [ ] `int_seller_month_metrics`, seed `seller_tier_rules`
- [ ] `dim_seller` sinh phiên bản khi tier đổi (phiên bản đầu giữ `valid_from = 1900-01-01`)
- [ ] Test: không chồng khoảng, 1 phiên bản hiện hành / seller, fact tra đúng 1 phiên bản

### Bước 4 — Replay & incremental
- [ ] `scripts/replay_month.py` (`--month`, `--cutoff`)
- [ ] 2 fact D8 sang incremental + tag
- [ ] Demo: load đến 2018-06 → `make replay MONTH=2018-07` → test đối soát xanh

### Bước 5 — Báo cáo (phần không cần Power BI)
- [ ] TODO Ch.2–3 (73,8%, ngưỡng P3, ML-2c, trục growth P3, số đơn)
- [ ] Ch.5: data quality, model evaluation, decision value
- [ ] Ch.6: checklist yêu cầu, phát hiện chính, hạn chế, hướng phát triển
- [ ] Phụ lục A1, A2, A4, A5
- [ ] Cập nhật trạng thái trong `README.md`

### Bước 6 — Kiểm tra cuối & dọn repo
- [ ] `make reset-db` → `make all` xanh; `ml.recommendations` có `logistics`, `expansion`, `category`
- [ ] Chạy DAG Airflow 1 lần
- [ ] Đóng PR #1, #2, issue #15, #16; xoá nhánh cũ
- [ ] Build LaTeX, không còn `\TODO` ngoài phần Power BI

## C. Lịch gợi ý

| Ngày | Việc |
| --- | --- |
| 1 | Bước 0, Bước 1 |
| 2 | Bước 2 (DDL, feature, ML-2a) |
| 3 | Bước 2 (ML-2b, ML-2c, view, đề xuất) |
| 4 | Bước 3, Bước 4 |
| 5 | Bước 5 |
| 6 | Bước 6, dự phòng |
