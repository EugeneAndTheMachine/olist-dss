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
| D6 | ML-2c | Min–max; trọng số growth 0,30 · quy mô 0,30 · supply gap 0,25 · (1 − late rate) 0,15; growth từ forecast ML-2a; chỉ xếp hạng khu vực ≥ 20 đơn. Không chặn phân vị growth (bỏ ngày 11/12 cho đơn giản) |
| D7 | Tier seller (SCD2) | Gold / Silver / Bronze theo GMV 3 tháng trượt (ngưỡng phân vị). Luật hạ bậc khi late rate cao đã bỏ ngày 11/12 cho đơn giản |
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
- [x] `docker/postgres/init/03_ml_p2.sql`: `area_forecast`, `area_segment`, `area_opportunity`
- [x] `ml/p2_regional/features.py`: panel khu vực × tháng, điền 0
- [x] `forecast.py` (ML-2a, D4): backtest `rolling_origin` 3 tháng cuối, chọn model theo sMAPE, khoảng từ sai số backtest
- [x] `segment.py` (ML-2b, D5): 8 feature 12 tháng, nhãn cụm bằng rule
- [x] `opportunity.py` (ML-2c, D6): điểm, rank, `recommended_action`, `top_drivers`
- [x] `run_all.py`, target `ml-p2`, task `ml_p2`
- [x] `_sources_ml_p2.yml`, `v_area_forecast`, `v_area_segment`, `v_area_opportunity` (+ YAML, test)
- [x] `rule_area` (`decision_maker = 'expansion'`) trong `ml/recommendations.py`
- [x] BR-P2-9…11, BR-P1-2 trong `business_rules.md`; số liệu đánh giá nằm ở `meta.model_registry`
- [x] Thêm `rule_logistics` (P1) vào `ml/recommendations.py`; `make build` PASS 342/342, 83 đề xuất (logistics 11, expansion 23, category 49)

### Bước 3 — SCD2 `dim_seller` bước 2
- [x] Profiling GMV seller → ngưỡng D7
- [x] `int_seller_month_metrics`, seed `seller_tier_rules`
- [x] `dim_seller` sinh phiên bản khi tier đổi (phiên bản đầu giữ `valid_from = 1900-01-01`)
- [x] Test: không chồng khoảng, 1 phiên bản hiện hành / seller, fact tra đúng 1 phiên bản (`make build` PASS 356/356; 12 341 phiên bản)

### Bước 4 — Replay & incremental
- [x] `scripts/replay_month.py` (`--month`; bỏ `--cutoff`: lake đã có bản đầy đủ, `load_raw` nạp mọi thư mục → replay nạp lại tháng thành batch mới, kiểm tra idempotent)
- [x] 2 fact D8 sang incremental + tag; `make replay` đổi sang `dbt build` đầy đủ (selector cũ không build lại staging / dim)
- [x] Demo `make replay MONTH=2018-07`: INSERT 7 092 item / 6 292 đơn, tổng không đổi, PASS 356/356

### Bước 5 — Báo cáo (phần không cần Power BI)
- [x] TODO Ch.2–3 (73,8%, ngưỡng P3, ML-2c, trục growth P3, số đơn); sửa Ch.1/Ch.3 cho khớp hệ thống (7 fact, bỏ payment / junk dimension)
- [x] Xây thêm `fact_seller_month`, `fact_seller_product_activity` (BR-W14) để khớp thiết kế trong báo cáo
- [x] Ch.4.6 Deployment; Ch.5.1–5.3; Ch.6
- [x] Phụ lục A2, A4, A5; A1 phần kiểm chứng được (bật lại A1, A4, A5 trong `appendices.tex`)
- [x] Viết lại theo hướng đơn giản, dễ đọc (09/12)
- [ ] A1: vai trò của An, nhật ký họp, ma trận + tỷ lệ đóng góp — **cả nhóm chốt**
- [ ] Chờ Power BI: Ch.4.1–4.5, Ch.5.4, A3
- [x] Spec Power BI (11/12): `powerbi/dashboard_spec.md`, `powerbi/measures.dax`; view `bi.v_dq_results`, `v_etl_run_log`, `v_model_registry` cho trang Data Quality
- [x] Sinh `powerbi/olist_dw.pbip` bằng `make pbip` (TMDL + PBIR, validate theo JSON schema của Microsoft)
- [ ] Mở thử trong Power BI Desktop (VM Windows 11 ARM, VMware Fusion), Refresh, sửa lỗi nếu có, chụp ảnh
- [x] Cập nhật trạng thái trong `README.md`

### Bước 6 — Kiểm tra cuối & dọn repo
- [x] `make reset-db` → `make all` xanh trên DB trống (3 phút 4 giây; PASS 379/379); `ml.recommendations` có `logistics` 11, `expansion` 23, `category` 49
- [x] Chạy DAG Airflow: thành công 13/13 task (≈ 3 phút 21 giây), 13 dòng success trong `meta.etl_run_log`. Đã sửa 2 lỗi lộ ra khi chạy: DAG thiếu `max_active_runs=1` (run lịch + run tay giẫm nhau ở `dbt build`), và `groupby.apply(include_groups=...)` không chạy trên pandas 2.1 của image Airflow (thay bằng `smape_by`)
- [x] Đóng PR #1, #2, issue #15, #16; xoá 13 nhánh đã merge (giữ 9 nhánh chưa merge để nhóm xem)
- [x] Build LaTeX: 45 trang, không còn tham chiếu hỏng; `\TODO` chỉ còn ở phần Power BI và 3 mục A1 cần nhóm chốt

## C. Lịch gợi ý

| Ngày | Việc |
| --- | --- |
| 1 | Bước 0, Bước 1 |
| 2 | Bước 2 (DDL, feature, ML-2a) |
| 3 | Bước 2 (ML-2b, ML-2c, view, đề xuất) |
| 4 | Bước 3, Bước 4 |
| 5 | Bước 5 |
| 6 | Bước 6, dự phòng |
