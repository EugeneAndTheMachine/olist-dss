# Report Content Guide — CO4031 Final Report (Group 1 – CC01)

> **Mục đích file này:** liệt kê *chính xác nội dung cần có* ở từng phần của báo cáo cuối kỳ, kèm ngân sách số trang, hình/bảng/công thức cần dùng, tài liệu nguồn của từng con số, và quy tắc văn phong.
> Đây là bước 1 (chưa viết báo cáo). Sau khi bạn duyệt file này, mình sẽ viết từng section vào các file `.tex` đã có trong skeleton.
>
> **Ngôn ngữ:** phần giải thích bằng tiếng Việt; câu mẫu và thuật ngữ trong báo cáo là tiếng Anh.
> **Cập nhật:** 05/12/2026. **Hạn nộp (theo đề):** 23:00 ngày 20/12/2026 → còn khoảng 15 ngày.

---

## 0. Tóm tắt nhanh

| Mục | Quyết định đề xuất |
| --- | --- |
| Tổng độ dài | **≈ 47 trang** gồm cả front matter và phụ lục (trần cứng 50; chừa ~3 trang đệm) |
| Cấu trúc | Đúng 6 chương bắt buộc + References + Appendix 1 (Teamwork) bắt buộc + Appendix 2–5 tuỳ chọn |
| Câu chuyện xuyên suốt | **Delivery quality → regional demand → product demand** (P1 → P2 → P3), một dataset (Olist, 9 bảng) |
| Nguồn "sự thật" cho thiết kế hiện tại | `refactor_plan.md`, `business_rules.md`, `kpi_dictionary.md`, `PROJECT_PLAN.md`, `rebuild_guide.md` |
| Nguồn **chỉ dùng để tham khảo kỹ thuật, không chép số** | `dbt_transformation.md`, `NOTES_progress.md` (mô tả thiết kế cũ có funnel, 14 bảng raw, 334 test) |
| Số liệu | Mọi con số trong báo cáo phải truy được về một câu SQL / một bảng `ml.*` / một test dbt (xem mục 4) |
| Placeholder | Dùng `\TODO{...}` và `\NaviEdFigure{...}` đã có; `make check` đếm số còn lại |

---

## 1. Văn phong (English, academic CS, year-4 level)

### 1.1 Nguyên tắc

1. **Rõ trước, hay sau.** Một ý chính mỗi đoạn; câu đầu nêu ý, các câu sau giải thích hoặc dẫn chứng. Mỗi câu nên dưới ~30 từ.
2. **Ngôi và thì.**
   - Việc nhóm đã làm: *past tense, "we"* → "We removed the marketing-funnel tables because …".
   - Mô tả hệ thống / thiết kế: *present tense* → "The Gold layer stores one row per order item."
   - Kết quả đo: past tense + con số + nguồn → "The LightGBM model reached a ROC-AUC of 0.xx (Table 5.2)."
3. **Định nghĩa trước khi dùng.** Mỗi thuật ngữ/viết tắt giải thích một lần ở lần xuất hiện đầu (hoặc ở 3.1) bằng 1 câu. Sau đó dùng nhất quán đúng một tên (ví dụ luôn "late rate", không xen "delay ratio").
4. **Hedging đúng chỗ.** Kết quả ML và kịch bản hub/courier phải dùng từ trung tính: *indicative, suggests, under the stated assumptions, in our test window*. Không viết "proves", "guarantees", "optimal for the business".
5. **Không văn quảng cáo.** Tránh *powerful, cutting-edge, state-of-the-art, seamless, robust, revolutionary*. Thay bằng mô tả đo được.
6. **Mỗi lựa chọn thiết kế = lý do + đánh đổi.** Công thức: *"We chose X because Y; the trade-off is Z."* Ví dụ: hash surrogate key → ổn định giữa các lần build; đánh đổi: key không liên tục.
7. **Mỗi hình/bảng được dẫn trong text** trước khi xuất hiện và có một câu diễn giải ("Figure 3.2 shows that …"). Caption mô tả nội dung + nguồn dữ liệu + khoảng thời gian.
8. **Công thức** đánh số, định nghĩa mọi ký hiệu ngay dưới công thức.
9. **Trích dẫn**: trích tài liệu học thuật/ chuẩn khi nêu khái niệm (Kimball, Simon, LightGBM…); số liệu của dự án trích về bảng/hình/phụ lục của chính báo cáo.

### 1.2 Mức thuật ngữ "year-4" (được dùng / nên tránh)

| Được dùng (giải thích 1 câu khi gặp lần đầu) | Nên tránh hoặc thay bằng cách nói đơn giản |
| --- | --- |
| star schema, grain, fact / dimension, conformed dimension, bus matrix | "data vault", "anchor modelling", các mô hình ngoài giáo trình |
| SCD Type 1 / Type 2, surrogate key, junk dimension, role-playing dimension | "bitemporal" (nói "valid_from / valid_to" là đủ) |
| ETL vs ELT, medallion (Bronze/Silver/Gold), idempotent load | "lakehouse ACID semantics", "CDC internals" |
| data quality flag, reconciliation test | "data contracts", "observability platform" |
| LightGBM (gradient-boosted trees), logistic regression baseline, ROC-AUC, PR-AUC, recall@k | "Bayesian optimisation", "stacked ensembles" |
| time-based split, data leakage, baseline, MAPE / sMAPE | "conformal prediction" (nói "prediction interval") |
| k-means, silhouette score, standardisation | "spectral / density clustering" |
| facility location, p-median (giải thích: chọn *p* điểm để tổng khoảng cách có trọng số nhỏ nhất), MILP (nói "integer linear program") | "Lagrangian relaxation", "branch-and-cut" |
| SHAP / feature importance (1 câu: "how much each feature moves a prediction") | chứng minh lý thuyết SHAP |
| ETS / seasonal-naive / moving average | "state-space likelihood", "ARIMA order selection" |
| what-if parameter, scenario, decision support (Simon: Intelligence / Design / Choice) | "prescriptive analytics maturity model" |

### 1.3 Mẫu câu (dùng làm chuẩn giọng)

- *Opening of a section:* "This section describes how the warehouse stores delivery events and why we model them as an accumulating snapshot."
- *Design decision:* "We compare the estimated and actual delivery *dates* rather than timestamps, because the estimated date is always stored at 00:00. Comparing timestamps would label any order delivered later on the promised day as late (8.11% instead of 6.77%)."
- *Limitation:* "The dataset contains no courier or warehouse records. Hub and courier results are therefore scenarios under explicit assumptions, not predictions that can be validated."
- *Transition:* "Problem 1 explains service quality per area; Problem 2 uses this late rate as one risk factor when ranking areas for expansion."

### 1.4 Lỗi tiếng Anh thường gặp khi dịch từ tiếng Việt (tự rà trước khi nộp)

- Dịch từng chữ ("do the analysis", "make the dashboard") → dùng *analyse / build*.
- Thiếu mạo từ (*a/the*) và số ít/số nhiều ở danh từ kỹ thuật (*a fact table, the dimensions*).
- Câu quá dài nối bằng "and … and …"; tách thành 2 câu.
- Dùng "then" liên tiếp để kể từng bước; dùng số thứ tự hoặc bảng cho quy trình.
- Viết hoa tên riêng đồng nhất: *Power BI, PostgreSQL, Airflow, dbt, Docker Compose, Azure Blob Storage*; tên bảng/cột để `monospace`.

---

## 2. Ngân sách trang

| Phần | Trang | Ghi chú |
| --- | ---: | --- |
| Front matter (cover, member table, TOC, LOF, LOT) | 3 | số La Mã |
| **1 Introduction** | 2 | |
| **2 Business Problem Definition** | 4.5 | overview 1 + 3 bài toán × ~1.2 |
| **3 Proposed Solution** | 11 | theory 1.5 · dataset/EDA 2 · architecture 1.5 · DW design 2.5 · analytics/ML 2 · KPI 1 · stack 0.5 |
| **4 Application Development** | 8 | overview 0.5 · P1 1.8 · P2 1.8 · P3 1.8 · exec+DQ 1 · deployment 1.1 |
| **5 Evaluation** | 6.5 | data quality 1.5 · models 2.5 · decision value 1.5 · application 1 |
| **6 Conclusion** | 1.5 | |
| References | 1 | |
| **Appendix 1 – Teamwork Report (bắt buộc)** | 2 | |
| Appendix 2 – Setup & Execution | 1.5 | |
| Appendix 3 – Dashboard Details | 1.5 | |
| Appendix 4 – Business Rules & KPI Dictionary | 2 | |
| Appendix 5 – Data Dictionary & ERD | 2.5 | |
| **Tổng** | **≈ 47** | |

Thiết lập giữ trang: font 11 pt, lề theo template, bảng dùng `\small` hoặc `\footnotesize`, ảnh dashboard đặt **2 ảnh/hàng, mỗi ảnh ~0.48 text width**, không chèn trang trắng giữa chương (`\clearpage` chỉ trước Chapter và Appendix).

**Kho hình/bảng dự kiến (~18 hình, ~16 bảng):** nếu vượt ngân sách, cắt theo thứ tự: (1) hình EDA thứ 2, (2) hình ERD nguồn (đưa vào Appendix 5), (3) bớt 1 ảnh dashboard mỗi bài toán, (4) chuyển bảng bus matrix chi tiết sang Appendix 5.

---

## 3. Đặc tả nội dung từng phần

Quy ước mỗi mục: **Purpose** · **Must contain** · **Visuals** · **Evidence/Source** · **Owner (đề xuất)** · **Watch out**.

---

### Front matter (3 trang)

**Must contain**
- Cover: tên trường/khoa, môn CO4031 *Data Warehouses and Decision Support Systems*, tên đề tài, nhóm "Group 1 – CC01", GVHD Assoc. Prof. Võ Thị Ngọc Châu, ngày nộp.
- Member table (4 người): Nguyễn Trường An 2352012 · Trần Đức Minh Hiếu 2352621 · Vũ Xuân Vinh 2352479 · Nguyễn Đình Ngọc Cẩn 2353187. (Template đã có `style/member.tex`; bọc T5 encoding như đã sửa.)
- Title đề xuất: *"An End-to-End Data Warehouse and Decision Support System for Brazilian E-Commerce Delivery, Regional Expansion and Category Planning"* (có thể rút gọn).
- Abstract (≤ 150 từ, không đếm vào ngân sách nếu để trên TOC): bối cảnh → vấn đề → giải pháp → kết quả chính → đóng góp.
- TOC, List of Figures, List of Tables.

**Watch out:** tên có dấu tiếng Việt dễ lỗi font; luôn compile với `T5`. Số nhóm phải khớp tên file nộp (`make submit GROUP=01`).

---

### Chapter 1 — Introduction (2 trang)

**Purpose:** trả lời "Why this project, what exactly do we deliver, how is the report organised?"

| Mục | Trang | Nội dung bắt buộc |
| --- | ---: | --- |
| 1.1 Background and Motivation | 0.6 | Thương mại điện tử Brazil và dataset Olist (public, Kaggle); dữ liệu giao dịch nhiều nhưng ra quyết định thường dựa trên báo cáo rời rạc; vì sao cần kho dữ liệu + DSS thay vì chỉ làm dashboard. Nêu 3–4 con số mô tả dataset: 99,441 orders, 112,650 items, 3,095 sellers, 32,951 products, 96,096 unique customers, giai đoạn 2016-09 → 2018-10 (nguồn: `profiling.md`). |
| 1.2 Objectives and Scope | 0.5 | 3 mục tiêu: (O1) xây DW Kimball nhiều tầng có kiểm thử; (O2) xây DSS gồm dashboard + mô hình hỗ trợ quyết định cho 3 người ra quyết định; (O3) đánh giá chất lượng dữ liệu, mô hình và giá trị quyết định. **In scope:** 9 bảng e-commerce, cửa sổ phân tích 2017-01-01 → 2018-08-31 (99.6% đơn). **Out of scope:** dữ liệu marketing funnel (đã loại), dữ liệu kho/courier (không có trong dataset), real-time streaming, giá vốn/lợi nhuận. |
| 1.3 Stakeholders and DSS | 0.4 | Bảng 3 dòng: Logistics Manager / Expansion (Commerce) Manager / Category Manager → quyết định nào → phần dashboard (Intelligence) vs phần ML (Design/Choice). Giải thích ngắn khung Simon. |
| 1.4 Contributions and Report Structure | 0.5 | 4–5 đóng góp (single-source medallion pipeline có test; thiết kế Kimball với SCD2 + accumulating snapshot; 3 bài toán liên kết; lớp `bi` + ML-ready `ml`; cách xử lý chất lượng "flag, don't delete"). Một đoạn "Chapter 2 …, Chapter 3 …" (hoặc hình 1 dòng). |

**Visuals:** không cần; tối đa 1 bảng stakeholders (Table 1.1).
**Source:** `refactor_plan.md` §1–2, `profiling.md`, đề bài (PDF).
**Owner:** An (viết) – cả nhóm review.
**Watch out:** không kể lịch sử refactor (funnel bỏ, 4 → 3 bài toán) ở đây; chỉ nhắc ngắn ở 3.2 (scope) nếu cần.

---

### Chapter 2 — Business Problem Definition (4.5 trang)

**Purpose:** đáp ứng đúng yêu cầu đề: *context trong một tổ chức, decision makers, expected goals*.

**Cấu trúc cố định cho mỗi bài toán (2.2–2.4):**

1. **Organisational context** (3–4 câu): tổ chức giả định = một e-commerce marketplace kiểu Olist (nhiều seller nhỏ, giao hàng qua carrier đối tác). Nêu rõ đây là *giả định cho mục đích học*, dữ liệu là dữ liệu công khai.
2. **Decision maker** (vai trò, họ ra quyết định gì, tần suất; 2–3 câu).
3. **Problem statement** (2–3 câu, có con số dẫn chứng từ EDA).
4. **Decision questions**: *Intelligence* (dashboard trả lời) và *Design/Choice* (ML trả lời) — mỗi loại 2–3 câu hỏi.
5. **Expected goals** (bullet, **đo được**): gắn với KPI và deliverable. Ghi rõ "target" là mục tiêu thiết kế, không phải kết quả (kết quả ở Chapter 5).

| Mục | Trang | Nội dung |
| --- | ---: | --- |
| 2.1 Business Domain and Problem Overview | 1.0 | Mô tả chung chuỗi giá trị đơn hàng (customer → order → seller → carrier → delivery → review); **Table 2.1** (3 bài toán × người ra quyết định × câu hỏi dashboard × quyết định ML); **Figure 2.1** sơ đồ liên kết P1 → P2 → P3 (P2 dùng late rate của P1 như yếu tố rủi ro; P3 dùng ma trận category × area của P2). |
| 2.2 Problem 1 — Late delivery by area (Logistics Manager) | 1.2 | Số liệu mở đầu: late rate 6.77% (so ngày); promise ~23.7 ngày vs thực tế ~12.6 ngày; tập trung trễ theo vùng. Dashboard: late rate / late volume / late density (ô lưới 0.5°), phân rã lag (approval/dispatch/transit), khoảng cách seller–customer, review gap late vs on-time. Quyết định: **đặt kho/hub ở đâu** và **cần thêm bao nhiêu courier cho từng khu vực**. Goals: xác định các khu vực chiếm phần lớn late volume; so sánh k = 1…8 hub bằng khoảng cách trung bình/p90 và demand trong 300 km; xếp hạng ưu tiên courier. |
| 2.3 Problem 2 — Regional market size (Expansion / Commerce Manager) | 1.2 | Mỗi khu vực (region → state → zip_prefix_2 → zip_prefix_3 → zip) có phía cầu (customers, orders, GMV) và phía cung (sellers). Dashboard: market size, active customers/sellers, customers per seller, local fulfilment share, supply gap, area growth, orders/1,000 dân (chỉ cấp bang). Quyết định: **phát triển khu vực nào trước** và bằng hành động nào (tuyển seller / thêm năng lực logistics / marketing). Goals: dự báo cầu 3 tháng, phân cụm khu vực, bảng xếp hạng cơ hội có trọng số điều chỉnh được. |
| 2.4 Problem 3 — Category demand (Category Manager) | 1.2 | 73 category + `unknown` → ~11 nhóm ngành. Dashboard: top category theo GMV/orders/tăng trưởng, mùa vụ, ma trận category × vùng, satisfaction, late rate, freight share. Quyết định: **category nào nên Grow / Invest selectively / Maintain / Review**, cờ *Fix quality first* và *Recruit sellers* (HHI). Goals: dự báo category/nhóm, phân loại danh mục (Pareto 80% + dead band ±5%), backtest phân loại. |

**Visuals:** Table 2.1, Figure 2.1.
**Source:** `refactor_plan.md` §2, §5, §6; `business_rules.md` (BR-K2, BR-K4, BR-K6, BR-P1-*, BR-P2-*, BR-P3-*); `kpi_dictionary.md`; số liệu EDA từ `profiling.md`.
**Owner:** mỗi người viết bài toán của mình (Cẩn P1, Hiếu P2, Vinh P3); An viết 2.1 và hợp nhất.
**Watch out:**
- Không lẫn "dashboard answers what is happening" với "ML recommends what to do".
- Mỗi expected goal phải có KPI hoặc deliverable tương ứng, để Chapter 5.4 làm bảng truy vết.
- Không viết target như "giảm late rate 20%" nếu dữ liệu không thể kiểm chứng. Dùng "identify", "compare", "rank", "quantify".

---

### Chapter 3 — Proposed Solution (11 trang)

#### 3.1 Theoretical Background (1.5 trang)

**Must contain** (mỗi khái niệm 2–4 câu + 1 trích dẫn):
- Data warehouse vs OLTP; OLAP; vì sao dùng dimensional model (Kimball).
- Star schema, grain, fact types (transaction, periodic snapshot, accumulating snapshot, factless), conformed dimension, bus matrix; SCD Type 1/2; junk dimension; role-playing dimension; unknown member.
- ELT và kiến trúc medallion (Bronze/Silver/Gold).
- Decision Support System và 3 pha của Simon (Intelligence, Design, Choice).
- Ý tưởng ngắn của các kỹ thuật phân tích: gradient-boosted trees (LightGBM), k-means, facility location (p-median), exponential smoothing (ETS), growth–share matrix.

**Visuals:** không; 1 bảng "concept → where used in this project" (Table 3.1) rất hiệu quả (nối lý thuyết với dự án).
**Source (candidate references, kiểm tra lại thông tin thư mục trước khi nộp):** Kimball & Ross, *The Data Warehouse Toolkit* (3rd ed., 2013); Inmon, *Building the Data Warehouse*; Simon, *The New Science of Management Decision* (1960); Ke et al., LightGBM (NeurIPS 2017); Hyndman & Athanasopoulos, *Forecasting: Principles and Practice* (3rd ed.); Hakimi (1964) về p-median; Rousseeuw (1987) silhouette; Armbrust et al. (CIDR 2021) lakehouse/medallion; tài liệu dbt; slide môn học.
**Watch out:** không viết thành giáo trình. Chỉ giữ khái niệm được dùng ở 3.4–3.5.

#### 3.2 Dataset and Exploratory Analysis (2 trang)

**Must contain**
- **Table 3.2 — Source tables:** 9 bảng, số dòng, khoá, ghi chú (orders 99,441; order_items 112,650; order_payments 103,886; order_reviews 99,224 / 98,410 review_id; customers 99,441 / 96,096 unique; sellers 3,095; products 32,951; geolocation 1,000,163 / 19,015 zip; category_translation 71).
- **Data-quality findings** (Table 3.3, chọn 8–10 dòng quan trọng nhất): `customer_id` không phải người mua thật; review_id lặp; geolocation nhiều điểm/zip và điểm ngoài Brazil; zip khách/seller không có trong geolocation; mốc thời gian không đơn điệu (1,359 carrier < approved; 166 carrier < purchase; 23 delivered < carrier); 775 đơn không có item; Σ payment ≠ Σ item_total (~249 đơn lệch quá ngưỡng); `shipping_limit_date` năm 2020 (4 item); 610 product thiếu category.
- **Key EDA findings (3–4 ý, mỗi ý 1 con số + 1 hình):** đơn theo tháng và lý do chọn cửa sổ 2017-01-01 → 2018-08-31; late rate 6.77% (so ngày) so với 8.11% (so timestamp); promise 23.7 vs actual 12.6 ngày; tập trung địa lý đơn hàng (SP chiếm phần lớn); trung bình 1.14 item/đơn (hệ quả: không làm market-basket); repeat customers 3.12%.
- Quyết định về phạm vi dữ liệu: vì sao chỉ dùng 1 dataset (bỏ funnel: chỉ khớp 380/842 deal; profile chỉ có ở lead đã chốt) — **1 đoạn ngắn**.

**Visuals:** Figure 3.1 (đơn theo tháng + vùng cửa sổ phân tích), Figure 3.2 (late rate theo bang hoặc promised vs actual). ERD nguồn đưa sang Appendix 5.
**Source:** `profiling.md`, `profiling.sql` (chạy lại để lấy số cho hình), `refactor_plan.md` §1, §3.
**Owner:** An (chạy lại profiling, vẽ hình).
**Watch out:** số trong `profiling.md` là ngày 01/11; chạy lại `profiling.sql` trên DB hiện tại và ghi **ngày chạy** ở chú thích bảng.

#### 3.3 System Architecture (1.5 trang)

**Must contain**
- **Figure 3.3 — Architecture diagram:** CSV (Kaggle) → Azure Blob/Azurite → `raw` (Bronze) → `stg`/`int` (Silver) → `dw` (Gold) → `bi` views → Power BI; nhánh `ml` (Python) và `meta` (log, DQ).
- **Table 3.4 — Layers:** schema, nội dung, materialization, quy tắc chính (raw: toàn bộ cột text, append-only, thêm `_batch_id/_loaded_at/_source_file`; stg: dedup + ép kiểu + flag; int: logic dùng lại; dw: star schema; bi: view mỏng đổi tên cột, không group by; ml: bảng kết quả append-only có `model_run_id`; meta: `dq_results`, `etl_run_log`, `dq_issue_summary`, `model_registry`).
- Nguyên tắc thiết kế (4–5 bullet, mỗi cái 1–2 câu): *flag, don't delete*; idempotent / replay-safe; surrogate key băm từ natural key; ratio = Σ numerator / Σ denominator; không tính KPI trong SQL của lớp `bi`.
- Orchestration: Airflow DAG `olist_pipeline` (download → upload → load_raw → dbt deps/seed/build → ML p1/p2/p3 song song → recommendations → meta_publish → docs); tương đương `make all`.
- Vì sao ELT (biến đổi trong PostgreSQL bằng dbt) thay vì ETL.

**Source:** `refactor_plan.md` §6–8, `rebuild_guide.md`, `SETUP.md`, `AZURE_SETUP.md`.
**Watch out:** không đưa số model/test cũ (60 model, 269 test, 334/334) — dữ liệu đã lỗi thời sau refactor. Dùng số mới từ lần `dbt build` cuối (Chapter 5.1).

#### 3.4 Data Warehouse Design (2.5 trang)

**Must contain**
- **Table 3.5 — Bus matrix (8 facts × 7 dimensions)** (từ `refactor_plan.md` §4.1): `fact_order_item`, `fact_order_fulfillment`, `fact_review`, `fact_payment` (tuỳ chọn), `fact_seller_month`, `fact_seller_product_activity`, `fact_geo_month`, `fact_category_month` × `dim_date`, `dim_customer`, `dim_product` (+ `dim_category`), `dim_seller`, `dim_geography`, `dim_payment_type`, `dim_order_status`. *Xác nhận lại bản cuối với code hiện tại.*
- **Table 3.6 — Fact tables:** loại Kimball, grain, bài toán dùng, measure chính, additivity (additive / semi-additive / non-additive). Ví dụ: `fact_order_fulfillment` = accumulating snapshot, 1 dòng/đơn, 5 vai trò ngày, 4–6 lag; `fact_geo_month` = periodic snapshot zip × tháng; `fact_category_month` = category × bang khách × tháng; `fact_seller_product_activity` = factless.
- **Figure 3.4 — Star schema diagram** (fact chính + dimension, thể hiện role-playing date và geography).
- **Dimension highlights** (mỗi dimension 2–3 câu, không liệt kê cột — để Appendix 5):
  - `dim_date`: spine 2016-01-01 → 2019-12-31, `is_weekend`, `is_black_friday_week`.
  - `dim_geography`: hợp tập zip của geolocation ∪ customers ∪ sellers; hierarchy `zip → zip_prefix_3 → zip_prefix_2 → state → region`; `geo_cell_id` lưới 0.5°; role-playing customer/seller.
  - `dim_customer`: theo `customer_unique_id` (96,096), zip của đơn đầu.
  - `dim_product` + `dim_category`: ví dụ snowflake một cấp, `is_rankable`.
  - `dim_seller`: **SCD Type 2** trên `seller_tier`; khoảng đóng `[valid_from, valid_to]`, bản đầu `1900-01-01`, bản hiện hành `9999-12-31`; fact tra `purchase::date BETWEEN valid_from AND valid_to` (point-in-time).
  - `dim_payment_type`: junk dimension (loại × dải trả góp).
  - Unknown member `-1` ở mọi dimension; ý nghĩa ngày `-1` = sự kiện chưa xảy ra.
- **Table 3.7 — Worked SCD2 example** (một seller, 3 version; đã có ví dụ ở `dbt_transformation.md` §5.2, chỉnh theo rule tier hiện hành).
- **Figure 3.5 — Fulfilment timeline:** purchase → approved → carrier → delivered vs estimated, với các lag (approval, dispatch, transit, delivery, promised) và `delay_days`.
- Quy ước chung (1 đoạn hoặc bullet): hash surrogate key `int_sk`, unknown member, cờ 0/1 để cộng được, lag âm → null, `primary_seller` (item giá cao nhất), `is_latest_for_order`.

**Source:** `refactor_plan.md` §4; `business_rules.md` mục "Warehouse dùng chung" (BR-W*, BR-CW*); `rebuild_guide.md`; `dbt_transformation.md` §5–7 (chỉ lấy *kỹ thuật*, không chép số).
**Owner:** Hiếu (dimensions, SCD2, geography), Cẩn (fulfilment), Vinh (category) — An hợp nhất.
**Watch out:** nhiều BR-CW* đang ghi "đề xuất, chờ consumer" → xác nhận trạng thái "đã chốt" trước khi viết thành sự thật. Nhãn tier hiện hành (`Not scored` ở bước 1, ngưỡng ở BR-CW4-1) có thể khác `Unscored/New/Bronze…` trong tài liệu dbt cũ — lấy từ code.

#### 3.5 Analytics and Decision-Support Models (2 trang)

**Must contain**
- **Table 3.8 — Model overview:** ID · problem · method · baseline · input (feature source) · output table (`ml.*`) · metric.

| ID | Bài toán | Phương pháp | Baseline | Metric |
| --- | --- | --- | --- | --- |
| ML-1a | Late-delivery risk | LightGBM, nhãn `is_late` tại thời điểm mua | Logistic regression | ROC-AUC, PR-AUC, recall@top 10% |
| ML-1b | Hub placement | Weighted k-means + p-median ILP (PuLP), k = 1…8 | k-means | avg/p90 distance, demand ≤ 300 km, predicted late rate (chỉ báo) |
| ML-1c | Courier plan | Forecast đơn theo bang × năng suất courier (what-if) | — | xếp hạng ưu tiên theo expected late orders |
| ML-2a | Area forecast | ETS | seasonal-naive, moving average | MAPE / sMAPE trên 3 tháng test |
| ML-2b | Area segmentation | K-means (k theo silhouette) + nhãn theo luật | — | silhouette |
| ML-2c | Opportunity score | Tổng có trọng số của các chỉ số chuẩn hoá (weights = what-if) | — | độ nhạy xếp hạng khi đổi weights |
| ML-3a | Category forecast | như ML-2a | như ML-2a | MAPE / sMAPE |
| ML-3b | Portfolio classification | Growth–share: Pareto 80% + dead band ±5%; cờ quality, HHI | — | backtest theo BR-P3-12; độ nhạy ngưỡng |

- **Protocol chung (1 đoạn):** train 2017-01 → 2018-05, test 2018-06 → 2018-08; split theo thời gian; chống leakage (đặc trưng chỉ dùng dữ liệu trước ngày mua); luôn có baseline; ghi `model_run_id` + `model_version`.
- **Công thức cần có (đánh số):**
  1. p-median: min Σᵢ wᵢ · dᵢⱼ · xᵢⱼ, ràng buộc Σⱼ yⱼ = p, Σⱼ xᵢⱼ = 1, xᵢⱼ ≤ yⱼ.
  2. MAPE (và sMAPE nếu dùng).
  3. Opportunity score = Σ wₖ · normalise(featureₖ).
  4. HHI = Σ sₛ² (sₛ = tỷ trọng GMV của seller trong category).
- **Figure 3.6 — Hub-placement workflow:** demand points → candidate cells → k-means baseline → p-median → rescore with ML-1a → scenario table.
- **Assumptions (bắt buộc nêu rõ):** thay khoảng cách seller–customer bằng hub–customer khi re-score (giả định hàng đã đặt sẵn ở hub); năng suất courier/ngày là tham số what-if (không có dữ liệu courier).

**Source:** `refactor_plan.md` §6; `business_rules.md` (BR-K4, BR-K6, BR-P3-4…12).
**Owner:** mỗi người một bài toán; An hợp nhất bảng.
**Watch out:** dữ liệu chuỗi ngắn (~20 tháng) → nói rõ "simple models are the honest choice"; không nói "optimal" cho hub, dùng "minimises the weighted distance under the stated assumptions".

#### 3.6 KPI Framework (1 trang)

**Must contain**
- Nguyên tắc: tỷ lệ = Σ tử / Σ mẫu (không trung bình các tỷ lệ); fact lưu tử/mẫu, không lưu %; đơn "tính là bán" theo `counts_as_sale`; GMV không gồm ship; review chỉ lấy `is_latest_for_order`; ngày mặc định = ngày mua; ngưỡng volume tối thiểu (≥ 20 đơn đã giao cho P1/P2; ≥ 100 cho P3).
- **Table 3.9 — Shared KPIs (11):** GMV, Orders, Items, AOV, Avg review score, Low-score rate, Delivered orders, Late rate, Avg delivery days, Dispatch late rate, Cancel rate (định nghĩa + công thức + fact nguồn).
- Một ví dụ "quyết định định nghĩa": late theo ngày (6.77%) vs theo timestamp (8.11%).
- Trỏ sang Appendix 4 cho KPI riêng của P1/P2/P3.

**Source:** `kpi_dictionary.md`, `business_rules.md`.
**Watch out:** bảng KPI P3 trong `kpi_dictionary.md` đang **trống** → cần Vinh hoàn thành trước khi chốt Appendix 4.

#### 3.7 Technology Stack (0.5 trang)

**Must contain:** **Table 3.10** (Component · Technology · Role · Reason): Docker Compose; PostgreSQL 16; Azurite / Azure Blob (ADLS Gen2 tuỳ chọn); Python 3.11 (+ uv); dbt (+ dbt_utils); Apache Airflow; Makefile; LightGBM, statsmodels, scikit-learn, PuLP; Power BI (Import mode, user `powerbi_reader` chỉ đọc schema `bi`). Điền **version thật** từ lock file / compose.
**Source:** `SETUP.md`, `AZURE_SETUP.md`, `pyproject`/compose.

---

### Chapter 4 — Application Development (8 trang) — *chiếm 50% điểm Application, trình bày cho thấy "what was built"*

#### 4.1 Application Overview (0.5 trang)
- Một sơ đồ/đoạn: 8 trang Power BI (Executive Overview · Late Delivery by Area · Hub & Courier Planning · Regional Market · Expansion Opportunities · Category Performance · Category Opportunities · Data Quality & Pipeline Health), user flow, model semantic: 1 bảng Date + relationship inactive cho các ngày khác (dùng `USERELATIONSHIP`), 2 view geography (customer/seller) để có ma trận bang seller × bang khách.
- **Table 4.1:** page · problem · Simon phase · main visuals.
**Source:** `refactor_plan.md` §7.

#### 4.2 Problem 1 Dashboards — Late Delivery, Hub & Courier Planning (1.8 trang)
- **Page 2 (Intelligence):** filled map theo bang (late rate), heat/bubble theo `geo_cell` (late density), route matrix seller state × customer state, lag decomposition, score on-time vs late. Mỗi visual: 1 câu "what it answers".
- **Page 3 (Design/Choice):** slicer k hub → bản đồ hub đề xuất và vùng phục vụ; bảng kịch bản; courier table với tham số what-if *deliveries per courier per day*; drivers chart (ML-1a).
- **Figures:** 2 ảnh dashboard (0.48 width mỗi ảnh); 1 câu insight có số (từ dữ liệu thật).
- **Một "walk-through" 3–4 câu:** Logistics Manager mở page 2 → thấy khu vực trễ → mở page 3 → chọn k → đọc kịch bản.

#### 4.3 Problem 2 Dashboards — Regional Market and Expansion (1.8 trang)
- **Page 4:** drill region → state → zip_prefix_2 → zip_prefix_3; KPI size/orders/customers/sellers/customers per seller/orders per 1,000 dân/local share/YoY.
- **Page 5:** map phân cụm khu vực, bảng xếp hạng cơ hội với slider weights, forecast + interval, hành động đề xuất.
- **Figures:** 2 ảnh; nêu minimum-volume filter (≥ 20 đơn) và cấp zip chỉ hiển thị số đếm.

#### 4.4 Problem 3 Dashboards — Category Performance and Opportunities (1.8 trang)
- **Page 6:** top category, mùa vụ, ma trận category × vùng, satisfaction/late rate, price & freight share.
- **Page 7:** growth–share scatter, forecast, cờ quality, HHI, hành động đề xuất.
- **Figures:** 2 ảnh; nêu `unknown` category hiển thị riêng, không xếp loại.

#### 4.5 Executive Overview and Data Quality & Pipeline Health (1 trang)
- Page 1: KPI tiles (GMV, orders, late rate, avg score) + trend + điều hướng sang 3 bài toán.
- Page 8: kết quả test mới nhất (`v_dq_latest`), lịch sử chạy (`v_etl_runs`), tóm tắt lỗi đã gắn cờ (`v_dq_issue_summary`).
- 1–2 ảnh (một ảnh gộp 2 trang nếu cần tiết kiệm).

#### 4.6 Deployment and Reproducibility (1.1 trang)
- Mô tả ngắn: `docker compose up` + `make all` (hoặc Airflow DAG); bảng bước + thời gian chạy từng bước (đo thật); cách Power BI kết nối (Import mode, `powerbi_reader`); cấu hình môi trường (`.env`); đoạn "Reproducibility" (seed cố định, `model_run_id`, `model_version`, dữ liệu raw bất biến).
- **Figure 4.x — Airflow DAG screenshot** (nếu chưa dùng ở 3.3).
- Chi tiết lệnh → Appendix 2.

**Source:** `SETUP.md`, `AZURE_SETUP.md`, `refactor_plan.md` §7–8, Power BI file (`.pbix`) — **cần chụp screenshot thật**.
**Owner:** Cẩn (4.2), Hiếu (4.3), Vinh (4.4), An (4.1, 4.5, 4.6).
**Watch out:**
- Mỗi hình dashboard phải có caption "Page X – <tên>; data window …".
- Không mô tả từng nút; chỉ mô tả *quyết định mà visual hỗ trợ*.
- Chỉ đưa ảnh sau khi số liệu của trang đã khớp với KPI dictionary.

---

### Chapter 5 — Evaluation (6.5 trang)

**Quy tắc:** mọi kết quả dưới đây hiện chưa có số. Dùng `\TODO{fill from <table/query>}` đến khi chạy xong; **không điền số ước lượng**.

#### 5.1 Data Quality and Pipeline Verification (1.5 trang)
- **Table 5.1 — dbt build summary (lần chạy cuối):** số model, seed, test, pass/warn/fail, ngày chạy. *(Số cũ 60/269/334 thuộc thiết kế trước refactor → chạy lại `dbt build`.)*
- **Table 5.2 — Reconciliation tests:** GMV stg vs fact; `fact_seller_month` vs items theo tháng; `fact_geo_month` vs nguồn (GMV, đơn, delivered, late, khách mới); payment vs item_total (warn, ~249 đơn lệch); unknown-key share < 1%.
- **Table 5.3 — Flagged issues (`meta.dq_issue_summary`):** loại lỗi · số dòng · % · hành động xử lý (chọn ≤ 10 dòng chính).
- 2–3 câu về hiệu năng pipeline (thời gian chạy end-to-end; tác dụng của `analyze` post-hook nếu còn).
**Source:** `dbt build` log, `meta.dq_results`, `meta.dq_issue_summary`, `business_rules.md` (cột Test).

#### 5.2 Model Evaluation (2.5 trang)
- **ML-1a:** bảng LightGBM vs logistic (ROC-AUC, PR-AUC, recall@10%) trên tập test; top drivers (feature importance/SHAP) → kết luận về vai trò của khoảng cách.
- **ML-1b:** **Table** k = 1…8: avg/p90 distance, % demand trong 300 km, predicted late rate (gắn nhãn *indicative*). Nêu rõ giả định.
- **ML-1c:** kiểm tra hợp lý (forecast đơn theo bang so với thực tế 3 tháng test; thứ hạng ưu tiên).
- **ML-2a/3a:** bảng MAPE/sMAPE của seasonal-naive, moving average, ETS trên 3 tháng test; nói rõ mức nào chọn được mô hình tốt hơn baseline và mức nào không.
- **ML-2b:** silhouette theo k; mô tả cụm và nhãn.
- **ML-2c:** độ nhạy xếp hạng khi đổi weights (ví dụ số khu vực đổi hạng trong top 10).
- **ML-3b:** backtest as-of 2018-05-31 (BR-P3-12) + độ nhạy ngưỡng Pareto 75/85% và dead band ±3/±7% (BR-P3-10).
- **Figures (chọn 3–4):** ROC/PR (ML-1a), đường cong k (ML-1b), forecast vs actual (một series), growth–share scatter.
**Source:** các bảng `ml.*`, `meta.model_registry`, notebook/script đánh giá.
**Watch out:** nêu thẳng nếu mô hình không hơn baseline; đó là kết quả hợp lệ ở mức year-4.

#### 5.3 Decision Value (1.5 trang)
- Với mỗi bài toán, **một kịch bản đọc từ đầu đến cuối** (≈ 0.5 trang): câu hỏi → bằng chứng dashboard → khuyến nghị từ ML (`ml.recommendations`: action, rationale, score) → hành động quản lý có thể làm → rủi ro/giả định.
- Một bảng ngắn (Table 5.x): *Decision maker · Decision · Evidence · Recommendation · Key assumption*.
- Giữ giọng *decision support, not decision automation*.

#### 5.4 Application Evaluation (1 trang)
- **Table 5.y — Goal traceability:** mỗi expected goal ở Chapter 2 → deliverable (trang/ML) → trạng thái (Met / Partially / Not met) → bằng chứng (hình/bảng).
- Đánh giá phi chức năng: reproducibility (clone → `make all` trên máy sạch, thời gian), refresh Power BI, kích thước dữ liệu, khả năng mở rộng (nói thận trọng).
- Phản hồi từ người dùng thử (nếu có 2–3 bạn dùng thử demo: nhiệm vụ + thời gian + nhận xét) — **tuỳ chọn**, ghi rõ cỡ mẫu nhỏ.

---

### Chapter 6 — Conclusion (1.5 trang)

| Mục | Nội dung |
| --- | --- |
| 6.1 Fulfilment of project requirements | Bảng/ danh sách đối chiếu với đề: business problem (context, decision makers, goals) · DW design · pipeline · dashboard · ML/DSS · evaluation · báo cáo/video. |
| 6.2 Summary of findings | 3–5 phát hiện cụ thể có số (ví dụ: mức tập trung của late volume; hub nào giảm khoảng cách nhiều nhất; khu vực có supply gap lớn; category thuộc nhóm *Grow* / *Fix quality first*). Chỉ lấy số đã có ở Chapter 5. |
| 6.3 Limitations | Không có dữ liệu kho/courier (hub/courier là scenario); distance substitution chỉ báo; chuỗi ngắn ~20 tháng và giai đoạn tăng trưởng của Olist; zip thưa → tỷ lệ chỉ ở cấp tổng hợp có min-volume; không có dân số trong dataset (chỉ seed cấp bang nếu nhóm thêm); taxonomy category của Olist (610 sản phẩm `unknown`). |
| 6.4 Future work | Incremental load cho staging/fact; `dbt snapshot` khi chạy live; dữ liệu courier/kho thật; what-if hạn giao (promise date); bổ sung dữ liệu dân số/vùng; tự động hoá cảnh báo; đánh giá với người dùng thật. |

**Watch out:** không đưa thông tin mới chưa nói ở chương trước.

---

### References (1 trang)

- 12–20 tài liệu: sách DW (Kimball, Inmon), Simon/Power (DSS), LightGBM, forecasting (Hyndman), p-median (Hakimi), silhouette (Rousseeuw), lakehouse/medallion (Armbrust), tài liệu dbt/PostgreSQL/Airflow/Power BI, dataset Olist (Kaggle), slide môn học.
- Dùng một kiểu trích dẫn thống nhất (template dùng BibTeX `style/references.bib`; thêm entry thật, kiểm tra từng entry).
- **Không bịa DOI/trang.** Nếu không kiểm chứng được thì bỏ field đó hoặc bỏ tài liệu.

---

### Appendix 1 — Teamwork Report (2 trang, **bắt buộc**)

**Must contain**
1. **Team table:** tên, MSSV, vai trò.
2. **Work breakdown / contribution matrix** (Table A1.1): hàng = công việc (platform & ingestion, staging, shared dims/facts, P1 end-to-end, P2 end-to-end, P3 end-to-end, Power BI pages, ML, báo cáo từng chương, slide, video demo, video thuyết trình), cột = 4 thành viên, ký hiệu R (responsible) / C (contributor) / R (reviewer).
3. **Contribution percentage** đã thống nhất (tổng 100%) + dòng xác nhận cả nhóm.
4. **Process:** quy trình làm việc (mỗi bài toán một người, phần dùng chung làm một lần bởi ai nhận trước, PR + review, `business_rules.md` là sổ quyết định), công cụ (GitHub, PR, issue), lịch họp.
5. **Timeline:** các mốc chính (refactor 06–07/11, claim phần dùng chung 07–13/11, ML, dashboard, báo cáo, video).
6. **Evidence:** số PR/commit từng người (`git shortlog -sne`, danh sách PR) — chỉ dẫn số thật.
7. **Lessons learned** (3–4 dòng) và chữ ký/xác nhận (nếu đề yêu cầu).

**Watch out:** `PROJECT_PLAN.md` chỉ giao việc cho 3 người (Cẩn P1, Hiếu P2, Vinh P3); **vai trò của An chưa được ghi** → cần nhóm thống nhất (đề xuất: platform/shared layer/report integration/QA) trước khi viết. Bảng đóng góp phải trung thực, giống số liệu git.

---

### Appendix 2 — Setup and Execution Guide (1.5 trang)
- Yêu cầu hệ thống; clone; `.env`; `docker compose up`; `make all`; cổng/dịch vụ (Postgres, Airflow, Azurite); kiểm tra thành công (số dòng `raw`, `dbt build` xanh, `ml.*` có dữ liệu); cách mở Power BI và đổi connection; 3 lỗi thường gặp + cách xử lý.
- Format: danh sách đánh số + khối code ngắn (không dán log dài).
**Source:** `SETUP.md`, `AZURE_SETUP.md`, `Makefile`.

### Appendix 3 — Dashboard Details (1.5 trang)
- Bảng theo từng trang: visual · field/measure · filter/slicer · what-if parameter.
- Danh sách DAX chính (10–12 measure, mỗi measure 1 dòng) và parameter (k hubs, deliveries per courier per day, weights của opportunity score).
- Screenshot bổ sung chỉ khi không đưa được vào Chapter 4.
**Source:** file `.pbix`, `kpi_dictionary.md`.

### Appendix 4 — Business Rules and KPI Dictionary (2 trang)
- **Table A4.1 — Selected business rules** (~15 dòng: BR-O*, BR-K1/K2/K4/K6, BR-W5, BR-W10, BR-CW4-0, BR-P1-1, BR-P2-1…3, BR-P3-4, BR-P3-10): ID · rule · rationale.
- **Table A4.2 — KPI dictionary** cho P1 (7 KPI), P2 (10 KPI), P3 (6–7 KPI): định nghĩa · công thức · fact nguồn.
**Source:** `business_rules.md`, `kpi_dictionary.md` (P3 hiện trống).

### Appendix 5 — Data Dictionary and ERD (2.5 trang)
- ERD nguồn 9 bảng (hình nhỏ) và ERD `dw` nếu chưa đủ chỗ ở 3.4.
- **Table A5.1 — Dimensions:** tên · grain · số dòng · cột chính.
- **Table A5.2 — Facts:** tên · grain · số dòng · keys · measures.
- **Table A5.3 — ML output tables:** `order_late_risk`, `late_risk_drivers`, `hub_scenario`, `hub_location`, `courier_plan`, `area_forecast`, `area_segment`, `area_opportunity`, `category_forecast`, `category_opportunity`, `recommendations`.
- Số dòng lấy bằng một câu `SELECT count(*)` chạy lại.

---

## 4. Sổ số liệu (single source of truth cho các con số)

Quy tắc: số xuất hiện ≥ 2 nơi trong báo cáo phải lấy từ **một dòng** ở bảng này; cập nhật ở đây trước.

| Con số | Giá trị trong tài liệu | Nguồn | Trạng thái |
| --- | --- | --- | --- |
| Orders / items / sellers / products | 99,441 / 112,650 / 3,095 / 32,951 | `profiling.md` (01/11) | Chạy lại `profiling.sql` để xác nhận |
| Unique customers | 96,096 | `profiling.md` | Xác nhận |
| Repeat customers | 3.12% | `profiling.md` | Xác nhận |
| GMV (toàn bộ, chưa lọc) | 13,494,400.74 BRL | `dbt_transformation.md` §8 (02/11), `business_rules.md` | **Xác nhận trên `fact_order_item` hiện tại** |
| Late rate (so ngày) vs (so timestamp) | 6.77% vs 8.11% | `dbt_transformation.md`, `kpi_dictionary.md` | Xác nhận |
| Promise vs actual delivery | ~23.7 vs ~12.6 ngày | `refactor_plan.md`, `dbt_transformation.md` | Xác nhận |
| Window coverage | 99.6% đơn trong 2017-01-01 → 2018-08-31 | notes | Xác nhận |
| Orders KPI | 98,199 (98,207 đơn bán, 8 đơn không có item nên không vào KPI Orders) | SQL 09/12 trên `fact_order_item`, `fact_order_fulfillment` | **Đã chốt (D1)** |
| Dòng `fact_geo_month` | 78,245 | BR-P2-1 | Xác nhận khi build |
| `dim_geography` | 19,177 zip + dòng `-1` | BR-W9 | Xác nhận |
| Số model/test dbt | 60 / 269 / 334 (**thiết kế cũ**) | `dbt_transformation.md` | **Không dùng.** Lấy từ lần `dbt build` mới |
| Số fact/dim | 8 facts / 7 dims | `refactor_plan.md` §4.1 | Xác nhận với code |

---

## 5. Điểm không nhất quán và câu hỏi cần nhóm chốt trước khi viết

1. **Hạn nộp:** `PROJECT_PLAN.md` ghi 13/11; đề bài ghi 23:00 20/12/2026. Báo cáo bám theo đề (20/12).
2. **Số video:** rubric tách *final presentation video* (15%) và *demo video* (10%) nhưng mô tả có thể gộp. Cần xác nhận với đề/GV; ảnh hưởng Chapter 4.6 và phần "Plan to complete".
3. **Phân công 4 người vs kế hoạch 3 người:** vai trò của An chưa có → Appendix 1.
4. **Thiết kế cũ vs mới:** `dbt_transformation.md` và `NOTES_progress.md` mô tả bản trước refactor (funnel, 14 bảng raw, 6 fact/10 dim, 334 test). Tài liệu hiện hành là `refactor_plan.md`, `business_rules.md`, `kpi_dictionary.md`, `PROJECT_PLAN.md`. Nếu `dbt_transformation.md` chưa được cập nhật, cần ghi chú trong báo cáo hoặc chỉ dùng phần kỹ thuật chung.
5. **Nhiều rule còn "đề xuất, chờ consumer"** (BR-CW2-*, BR-CW3-*, BR-CW4-0, BR-CW5-*, BR-CW8-*, BR-CW10-*, BR-P3-*): xác nhận đã chốt chưa; báo cáo chỉ mô tả cái đã chốt.
6. **P3 growth axis:** BR-P3-4 đề xuất *relative growth* thay vì forecast growth trong refactor §6.3 → nhóm chọn một.
7. **Dân số:** refactor loại seed `br_state_population`, nhưng BR-W12/BR-P2-8 và KPI *Orders per 1,000 inhabitants* vẫn cần dân số cấp bang. Cần xác nhận seed đã thêm lại chưa; nếu chưa, bỏ KPI này khỏi báo cáo.
8. **`sellers_registered`:** refactor §4.3 có, BR-P2-7 bỏ → dùng bản BR (đã quyết).
9. **KPI P3:** bảng trong `kpi_dictionary.md` đang trống.
10. **Kết quả ML và Power BI:** chưa có số/ảnh → đây là đường găng của Chapter 4–5. Cần chạy `make ml`, chụp dashboard trước khi viết hai chương này.

---

## 6. Truy vết với đề bài và rubric

| Yêu cầu của đề | Nằm ở đâu trong báo cáo |
| --- | --- |
| 1 Introduction | Chapter 1 |
| 2 Business problem definition (context trong tổ chức, decision makers, expected goals) | Chapter 2 (mỗi bài toán có đủ 3 thành phần) |
| 3 Proposed solution | Chapter 3 |
| 4 Application development | Chapter 4 (+ Appendix 2–3) |
| 5 Evaluation | Chapter 5 |
| 6 Conclusion | Chapter 6 |
| References | References |
| Appendix 1 Teamwork report | Appendix 1 |
| File đặt tên theo số nhóm | `make submit GROUP=01` |

Trọng số rubric: Application 50% · báo cáo 15% · video thuyết trình 15% · file thuyết trình 10% · demo video 10% · lớp (file 5%, trình bày 5%, thời gian 5%) → báo cáo nên **nhấn vào Chapter 3–5 và các hình/ảnh chứng minh Application**.

---

## 7. Quy trình viết đề xuất (sau khi duyệt file này)

1. Chốt mục 5 (các câu hỏi mở).
2. Chạy lại: `profiling.sql`, `dbt build`, `make ml`; điền sổ số liệu (mục 4); chụp 8 trang Power BI.
3. Viết theo thứ tự **3 → 2 → 4 → 5 → 1 → 6 → Appendix → Abstract** (chương nền tảng trước, giới thiệu/kết luận sau).
4. Mỗi chương xong: `make report` + `make check` (đếm `\TODO`, kiểm tra ảnh thiếu), kiểm tra số trang.
5. Vòng rà cuối: nhất quán thuật ngữ, số liệu so với sổ mục 4, caption/tham chiếu, đếm trang < 50.

## 8. Checklist chất lượng cuối cùng

- [ ] Tổng ≤ 50 trang kể cả phụ lục (mục tiêu ≈ 47).
- [ ] Mỗi bài toán có đủ context · decision maker · expected goals · decision questions.
- [ ] Mỗi con số có nguồn truy được; không còn `\TODO{`; không còn `\drafttrue`.
- [ ] Mỗi hình/bảng được dẫn trong text và có caption đầy đủ.
- [ ] Kết quả ML có baseline, tập test theo thời gian, giả định nêu rõ.
- [ ] Giới hạn nêu thẳng (không có dữ liệu courier/kho, chuỗi ngắn, v.v.).
- [ ] Thuật ngữ thống nhất, viết tắt được định nghĩa, văn phong trung tính.
- [ ] Appendix 1 khớp lịch sử git và được cả nhóm xác nhận.
- [ ] Tên file nộp có số nhóm; PDF compile sạch, có TOC/LOF/LOT.
