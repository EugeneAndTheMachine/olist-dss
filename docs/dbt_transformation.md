# dbt: Dữ liệu biến đổi thế nào từ `raw` tới Gold (`dw`) và `bi`

> Tài liệu đọc code (`dbt/olist_dw/`), viết ngày 03/11/2026. Trả lời 5 câu hỏi:
> **(1)** dữ liệu nguồn đang ở tình trạng nào, **(2)** staging làm gì, **(3)** những gì được gắn cờ và gắn ra sao,
> **(4)** intermediate làm gì, **(5)** lớp Gold (`dw`) và lớp phục vụ (`bi`) trông thế nào.
>
> Số liệu lấy từ `docs/profiling.md` (S1, 01/11/2026), `docs/bi_layer.md` và `docs/kpi_dictionary.md` (02/11/2026).
> Hạ tầng, ingestion, Docker, Airflow có trong `docs/implementation_walkthrough.md`. File này chỉ nói về **dbt**.

---

## Mục lục

0. [Bản đồ tổng thể](#0-bản-đồ-tổng-thể)
1. [Tình trạng dữ liệu nguồn (raw)](#1-tình-trạng-dữ-liệu-nguồn-raw)
2. [Bộ công cụ dùng chung: config, macro, seed](#2-bộ-công-cụ-dùng-chung-config-macro-seed)
3. [Staging (Silver): làm sạch từng bảng](#3-staging-silver-làm-sạch-từng-bảng)
4. [Cơ chế gắn cờ (flag) chất lượng dữ liệu](#4-cơ-chế-gắn-cờ-flag-chất-lượng-dữ-liệu)
5. [Intermediate: logic dùng lại và SCD2 cho seller tier](#5-intermediate-logic-dùng-lại-và-scd2-cho-seller-tier)
6. [Gold: Dimensions](#6-gold-dimensions)
7. [Gold: Facts](#7-gold-facts)
8. [Lớp BI: dữ liệu Gold được trình bày ra sao](#8-lớp-bi-dữ-liệu-gold-được-trình-bày-ra-sao)
9. [Kiểm thử và đối soát](#9-kiểm-thử-và-đối-soát)
10. [Theo chân 1 đơn hàng qua mọi lớp](#10-theo-chân-1-đơn-hàng-qua-mọi-lớp)
11. [Điểm cần lưu ý khi đọc và dùng dữ liệu](#11-điểm-cần-lưu-ý-khi-đọc-và-dùng-dữ-liệu)

---

## 0. Bản đồ tổng thể

```
CSV (data/raw) ─▶ Azure Blob / Azurite ─▶ raw.*           (Bronze: mọi cột text, append theo batch)
                                            │
                                  dbt ──────┤
                                            ▼
                                  stg.stg_*  (Silver: dedup, ép kiểu, làm sạch, gắn cờ)        materialized: table
                                  stg.<seed> (bảng tham chiếu do nhóm quản lý)
                                            ▼
                                  stg.int_*  (Intermediate: logic dùng lại, SCD2 tier seller)  materialized: table
                                            ▼
                                  dw.dim_* / dw.fact_*  (Gold: Kimball star schema)              materialized: table
                                            ▼
                                  bi.v_*     (view mỏng cho Power BI, đổi tên cột)               materialized: view
                                  meta.dq_issue_summary (tổng hợp lỗi đã gắn cờ)                 materialized: table
```

Schema đích lấy đúng tên `stg`, `dw`, `bi`, `meta` nhờ macro `generate_schema_name` (dbt mặc định sẽ đặt `<target>_stg`).

### Lineage (model nào đọc model nào)

```mermaid
flowchart LR
    subgraph RAW[raw]
        r_orders[orders]; r_items[order_items]; r_pay[order_payments]; r_rev[order_reviews]
        r_cus[customers]; r_sel[sellers]; r_prod[products]; r_geo[geolocation]; r_tr[category_translation]
        r_mql[mql]; r_deal[closed_deals]; r_st[br_states]; r_hol[br_holidays]; r_cal[calendar_events]
    end
    subgraph SEED[seeds]
        s_status[order_status_map]; s_band[instalment_band]; s_pop[br_state_population]
        s_cg[category_group]; s_rule[seller_tier_rules]
    end
    subgraph STG[stg]
        stg_orders; stg_order_items; stg_order_payments; stg_order_reviews; stg_customers; stg_sellers
        stg_products; stg_geolocation; stg_translation[stg_product_category_name_translation]
        stg_mql; stg_closed_deals; stg_br_states; stg_br_holidays; stg_calendar_events
    end
    subgraph INT[intermediate]
        int_customer_map; int_order_agg; int_order_primary_seller
        int_seller_month_metrics --> int_seller_tier_monthly --> int_seller_tier_versions
    end
    subgraph DW[dw]
        dim_date; dim_geography; dim_customer; dim_product; dim_order_status; dim_payment_type; dim_seller
        dim_lead_origin; dim_lead_profile; dim_sales_rep
        fact_order_item; fact_payment; fact_order_fulfillment; fact_review
        fact_seller_month; fact_seller_product_activity; fact_lead_funnel
    end

    r_orders-->stg_orders; r_items-->stg_order_items; r_pay-->stg_order_payments; r_rev-->stg_order_reviews
    r_cus-->stg_customers; r_sel-->stg_sellers; r_prod-->stg_products; r_geo-->stg_geolocation
    r_tr-->stg_translation; r_mql-->stg_mql; r_deal-->stg_closed_deals; r_st-->stg_br_states
    r_hol-->stg_br_holidays; r_cal-->stg_calendar_events

    stg_customers-->int_customer_map
    stg_order_items-->int_order_agg; stg_order_items-->int_order_primary_seller
    stg_order_items-->int_seller_month_metrics; stg_orders-->int_seller_month_metrics
    stg_order_reviews-->int_seller_month_metrics; s_status-->int_seller_month_metrics
    s_rule-->int_seller_tier_monthly

    stg_br_holidays-->dim_date
    stg_geolocation-->dim_geography; stg_customers-->dim_geography; stg_sellers-->dim_geography
    stg_br_states-->dim_geography; s_pop-->dim_geography
    stg_orders-->dim_customer; int_customer_map-->dim_customer; dim_geography-->dim_customer
    stg_products-->dim_product; stg_translation-->dim_product; s_cg-->dim_product
    s_status-->dim_order_status
    stg_order_payments-->dim_payment_type; s_band-->dim_payment_type
    int_seller_tier_versions-->dim_seller; stg_sellers-->dim_seller; stg_closed_deals-->dim_seller
    stg_order_items-->dim_seller; dim_geography-->dim_seller
    stg_mql-->dim_lead_origin; stg_closed_deals-->dim_lead_profile; stg_closed_deals-->dim_sales_rep

    dim_seller-->fact_order_item; dim_customer-->fact_order_item; dim_product-->fact_order_item
    fact_order_item-->fact_seller_month; int_seller_month_metrics-->fact_seller_month
    fact_order_item-->fact_seller_product_activity
    int_order_agg-->fact_order_fulfillment; int_order_primary_seller-->fact_order_fulfillment
    int_order_primary_seller-->fact_review
    stg_mql-->fact_lead_funnel; stg_closed_deals-->fact_lead_funnel; dim_seller-->fact_lead_funnel
```

(Sơ đồ lược bớt các mũi tên `stg_*` → fact và `dim_*` → fact hiển nhiên; chi tiết join của từng fact ở mục 7.)

**Vì sao SCD2 của seller đọc từ `stg` chứ không từ fact?** Mọi fact cần `dim_seller` để lấy `seller_key`. Nếu `dim_seller`
lại tính tier từ fact thì sinh vòng `dim_seller → fact → dim_seller`, dbt báo lỗi chu trình. Vì vậy chuỗi
`int_seller_*` tính chỉ số từ `stg_order_items` + `stg_orders` + `stg_order_reviews`.

---

## 1. Tình trạng dữ liệu nguồn (raw)

### 1.1 Raw được nạp như thế nào

`ingestion/load_raw.py` nạp mỗi file nguồn thành 1 bảng `raw.<table>`:

- **Mọi cột kiểu `text`**, không làm sạch, không ép kiểu (đọc CSV bằng `dtype=str`). Vì thế zip `01310` không mất số 0 đầu.
- Thêm 3 cột kỹ thuật: `_batch_id`, `_loaded_at`, `_source_file`.
- **Append-only**: replay (lần trích xuất mới) chỉ thêm dòng, không ghi đè. Hệ quả: **một natural key có thể xuất hiện nhiều
  lần trong raw** → staging bắt buộc phải dedup (mục 3.1).
- Nguồn thêm cột → `alter table add column`, không bao giờ xoá cột.

Khai báo nguồn ở `models/staging/_sources.yml` (source `raw`, `ml`, `meta`).

### 1.2 Khối lượng và phạm vi

| Bảng raw | Dòng | Khoá phân biệt | Thời gian |
| --- | ---: | --- | --- |
| orders | 99 441 | 99 441 order_id | mua 2016-09-04 → 2018-10-17 |
| order_items | 112 650 | (order_id, order_item_id) | TB 1,14 item / đơn, tối đa 21 |
| order_payments | 103 886 | (order_id, payment_sequential) | trả góp 0–24 kỳ |
| order_reviews | 99 224 | **chỉ 98 410 review_id** | review_id lặp trên nhiều đơn |
| customers | 99 441 | 99 441 customer_id / **96 096 customer_unique_id** | 1 customer_id mới cho mỗi đơn |
| sellers | 3 095 | 3 095 seller_id | 23 bang |
| products | 32 951 | 32 951 product_id | |
| geolocation | 1 000 163 | 19 015 zip prefix | ~52,6 điểm / zip |
| product_category_name_translation | 71 | 71 | thiếu 2 category |
| mql | 8 000 | 8 000 mql_id | contact 2017-06-14 → 2018-05-31 |
| closed_deals | 842 | 842 mql_id | won 2017-12-05 → **2018-11-14** |
| br_states | 27 | | file nhóm tự chuẩn bị |
| calendar_events | 52 | | 36 lễ quốc gia + 16 sự kiện bán lẻ |
| br_holidays | 36 | | 2016–2019, sinh từ package `holidays` |

### 1.3 Các "vấn đề" của dữ liệu nguồn mà dbt phải xử lý

| # | Vấn đề | Quy mô | Xử lý ở đâu |
| --- | --- | --- | --- |
| 1 | `customer_id` không phải người mua thật: mỗi đơn 1 id mới | 99 441 id ↔ 96 096 người | `int_customer_map`, `dim_customer` theo `customer_unique_id` |
| 2 | `review_id` gắn với nhiều đơn; đơn có nhiều review | 789 review_id; 547 đơn (202 đơn điểm khác nhau) | Khoá `(review_id, order_id)` + cờ `is_latest_for_order` |
| 3 | Geolocation nhiều điểm / zip, có điểm ngoài Brazil, city lúc có dấu lúc không | 42 điểm (21 zip) ngoài Brazil; 5 zip toàn điểm ngoài; `são paulo` vs `sao paulo` | `stg_geolocation` gộp 1 dòng / zip, `clean_city` |
| 4 | Zip của khách / seller không có trong geolocation | 157 zip (278 khách), 7 seller | `dim_geography` lấy hợp tập zip |
| 5 | Product thiếu category, thiếu bản dịch, cân nặng 0 | 610 thiếu category; 13 product ở 2 category không dịch; 4 nặng 0 g | `stg_products`, `dim_product` |
| 6 | Mốc thời gian đơn không đơn điệu | 1 359 carrier < approved; 166 carrier < purchase; 23 delivered < carrier | `stg_orders._dq_issue`, lag âm → null ở fact |
| 7 | Trạng thái và ngày giao lệch nhau | 8 đơn delivered thiếu ngày giao; 6 đơn canceled có ngày giao | Định nghĩa `is_delivered` = status delivered **và** có ngày giao |
| 8 | `shipping_limit_date` năm 2020 | 4 item / 3 đơn | `stg_order_items`: null + cờ |
| 9 | `payment_installments = 0`; `payment_type = not_defined` | 2 dòng; 3 dòng (đơn canceled, value 0) | Sửa thành 1 kỳ; giữ `not_defined` |
| 10 | Đơn không có item | 775 đơn (unavailable 603, canceled 164, …) | Vẫn có dòng ở `fact_order_fulfillment`, `item_count = 0` |
| 11 | Σ payment ≠ Σ item_total theo đơn | Σ payment cao hơn 1,0% (lãi trả góp, voucher); ~249 đơn lệch quá tolerance | Test đối soát `warn`, đếm ở `dq_issue_summary` |
| 12 | Seller chốt deal nhưng không có trong `sellers` | 462 / 842 deal | `dim_seller` = sellers ∪ closed_deals, tier `Unscored` |
| 13 | `won_date` kéo dài sau khi dữ liệu đơn kết thúc | deal tới 11/2018, đơn hết 08/2018 | Cờ `has_full_90d_window` |
| 14 | 2016 và 09–10/2018 rất thưa đơn | 2016: 329 đơn; 09/2018: 16; 10/2018: 4 | Cửa sổ phân tích `2017-01-01 → 2018-08-31` (var); dữ liệu ngoài cửa sổ **vẫn nạp**, chỉ lọc ở KPI chuỗi thời gian / ML |
| 15 | `origin` lead null | 60 null (thêm 1 099 đã là `unknown`) | → `unknown` |
| 16 | 1 deal chốt trước ngày liên hệ đầu | 1 | `days_to_close = null`, cờ `won_before_contact` |
| 17 | Cột sai chính tả gốc `*_lenght` | products | Đổi thành `*_length` |

**Nguyên tắc xuyên suốt:** dbt **không xoá dòng lỗi**. Dòng được giữ, giá trị sai được sửa về null / giá trị mặc định
khi cần, và lý do được ghi vào cột `_dq_issue`. Lỗi được tổng hợp lại ở `meta.dq_issue_summary` (mục 4).

---

## 2. Bộ công cụ dùng chung: config, macro, seed

### 2.1 `dbt_project.yml`

| Cấu hình | Giá trị | Ý nghĩa |
| --- | --- | --- |
| `vars.analysis_start` / `analysis_end` | `2017-01-01` / `2018-08-31` (đọc từ env `ANALYSIS_START/END`) | Cửa sổ phân tích; dùng ở seller month, funnel 90 ngày, factless fact, `v_dim_date` |
| `vars.date_spine_start` / `date_spine_end` | `2016-01-01` / `2020-01-01` (end exclusive) | Phạm vi `dim_date` |
| `vars.scd_first_valid_from` / `scd_open_end_date` | `1900-01-01` / `9999-12-31` | Biên của version SCD2 |
| `vars.seller_tier_rule_version` | `v1` | Bộ ngưỡng tier đang dùng trong seed |
| Materialization | staging, intermediate, warehouse, quality: `table`; bi: `view` | |
| `+post-hook` | `analyze {{ this }}` cho mọi bảng | Cập nhật statistics → planner chọn join đúng (fulfillment từ > 10 phút xuống < 1 giây) |
| `+persist_docs` | relation + columns | Mô tả trong YAML thành `COMMENT` trong Postgres |
| `on-run-end` | `grant_bi_reader()` | Tạo / cập nhật user `powerbi_reader` chỉ đọc schema `bi` |

### 2.2 Macro

| Macro | Sinh ra SQL gì | Dùng ở |
| --- | --- | --- |
| `clean_text(col)` | `nullif(trim(col), '')` | Mọi cột text ở staging |
| `zip5(col)` | `lpad(nullif(trim(col), ''), 5, '0')` | Zip của customers, sellers, geolocation |
| `clean_city(col)` | `lower(unaccent(trim(col)))` + gộp khoảng trắng | City |
| `state_code(col)` | `upper(nullif(trim(col), ''))` | Mã bang |
| `to_bool(col)` | `'true'/'false'` → boolean, còn lại null | `has_company`, `has_gtin` |
| `int_sk(cols)` | `('x' \|\| left(md5(concat_ws('\|', coalesce(col::text,'')...)), 15))::bit(60)::bigint` | **Surrogate key** của mọi dim: băm natural key → bigint, ổn định giữa các lần build |
| `unknown_key()` | `-1` | Khoá của dòng "Unknown" trong mọi dim |
| `coalesce_key(expr)` | `coalesce(expr, -1)` | Lookup dim trượt trong fact → -1 |
| `date_key(expr)` | `coalesce(to_char(expr::date, 'YYYYMMDD')::int, -1)` | Mọi date key; mốc chưa xảy ra → -1 |
| `lag_days(from, to)` | Số ngày (4 chữ số lẻ) giữa 2 timestamp; **âm → null** | Các lag ở `fact_order_fulfillment` |
| `haversine_km(...)` | Khoảng cách đường chim bay (km) | Khoảng cách seller ↔ khách |
| `tier_sort(col)` | Gold 1 → Silver 2 → Bronze 3 → New 4 → At-risk 5 → Unscored 6 → unknown 9; null → 0 | Cột sort tier cho Power BI |
| `generate_schema_name` | Dùng đúng tên schema cấu hình | |
| `grant_bi_reader` | `create/alter role`, `grant select on all tables in schema bi`, `alter default privileges` | on-run-end |

**Vì sao surrogate key băm thay vì `row_number()`?** Key băm từ natural key luôn ra cùng một giá trị dù build lại bao nhiêu
lần hay load incremental. Fact và dim build độc lập vẫn khớp nhau. Đánh đổi: không còn là dãy số liên tục (không quan trọng).

### 2.3 Seed: tham chiếu nghiệp vụ do nhóm quản lý (schema `stg`)

| Seed | Nội dung | Vai trò |
| --- | --- | --- |
| `order_status_map` (8 dòng) | `order_status` → `status_group` (Completed / Open / Cancelled) + `counts_as_sale` | **Định nghĩa "đơn tính là bán"**: delivered, shipped, invoiced, processing, approved, created = true; canceled, unavailable = false |
| `instalment_band` (5 dòng) | Dải kỳ trả góp `1`, `2-3`, `4-6`, `7-10`, `11+` (11–999) | Junk dim `dim_payment_type` |
| `br_state_population` (27) | Mã IBGE + dân số 2018 theo bang | Thuộc tính của `dim_geography` |
| `category_group` (74) | ~73 category PT + `unknown` → ~11 nhóm ngành | Cấp trên cùng của hierarchy sản phẩm |
| `seller_tier_rules` (5 dòng, `v1`) | Ngưỡng New / At-risk / Gold / Silver / Bronze | Seed chỉ chứa **ngưỡng**; cấu trúc logic HOẶC / VÀ nằm trong `int_seller_tier_monthly` |

Ưu điểm: người nghiệp vụ đổi định nghĩa (vd. coi `shipped` không phải bán, hay hạ ngưỡng Gold) bằng cách sửa CSV, không
phải sửa SQL.

---

## 3. Staging (Silver): làm sạch từng bảng

### 3.1 Khuôn mẫu chung của mọi `stg_*`

Mỗi model staging đi qua các CTE theo thứ tự (`stg_orders.sql` là model mẫu):

```
source  ─▶  deduped  ─▶  typed  ─▶  (checked / cleaned)  ─▶  final
 raw        row_number()   nullif(trim()) + cast        _dq_issue        cờ dẫn xuất
            over natural   lower(), unaccent            sửa giá trị      is_late, has_comment…
            key, _loaded_at desc
```

1. **Dedup**: `row_number() over (partition by <natural key> order by _loaded_at desc)` rồi giữ `_rn = 1` → bản nạp mới nhất
   thắng. Đây là cách xử lý raw append-only.
2. **Ép kiểu**: mọi cột raw là text → `::timestamp`, `::numeric(12,2)`, `::int`, `::date`, boolean qua `to_bool`.
   Rỗng / khoảng trắng → null trước khi ép (`clean_text`), nên không lỗi khi cast chuỗi rỗng.
3. **Chuẩn hoá**: `lower()` cho giá trị phân loại, `clean_city`, `zip5`, `state_code`.
4. **Rule DQ**: sửa giá trị sai (về null / giá trị mặc định) và ghi lý do vào `_dq_issue`.
5. **Cờ dẫn xuất**: cột boolean / số tính sẵn để fact và KPI dùng chung một định nghĩa.
6. Giữ `_batch_id`, `_loaded_at` để truy vết lineage.

Staging **giữ nguyên grain** của nguồn (trừ `stg_geolocation` gộp về zip và `stg_br_holidays` gộp về ngày).

### 3.2 Chi tiết từng model

#### `stg_orders`: 1 dòng / `order_id` (99 441)

| Bước | Biến đổi |
| --- | --- |
| Ép kiểu | 5 cột thời gian → `timestamp`; `order_status` → lower |
| Kiểm tra mốc (`checked`) | Ghép bằng `concat_ws(',')` các lỗi: `delivered_before_purchase`, `carrier_before_purchase`, `carrier_before_approved`, `delivered_before_carrier` → `_dq_issue` |
| Sửa (`cleaned`) | **Chỉ** `delivered < purchase` mới null `order_delivered_customer_date` (thực tế 0 dòng; rule giữ làm hàng rào). Các lỗi còn lại **giữ timestamp**, lag âm sẽ được null ở fact |
| Cờ dẫn xuất | `is_delivered` = status `delivered` **và** có ngày giao |
| | `is_late` = `is_delivered` **và** `delivered::date > estimated::date` |
| | `delay_days` = `delivered::date − estimated::date` (âm = giao sớm), chỉ khi `is_delivered` |

> **Vì sao so theo ngày (`::date`)?** `order_estimated_delivery_date` luôn là 00:00. So timestamp sẽ coi đơn giao lúc 15:00
> đúng ngày hứa là trễ → late rate 8,11% thay vì **6,77%**. Định nghĩa KPI chốt so theo ngày.

#### `stg_order_items`: 1 dòng / `(order_id, order_item_id)` (112 650)

- `price`, `freight_value` → `numeric(12,2)`; thêm `item_total = price + freight_value`.
- `shipping_limit_date` nằm ngoài `[2016-01-01, 2020-01-01)` → **null**, `_dq_issue = 'shipping_limit_out_of_range'` (4 item).
  Nếu không null, ngày 2020 sẽ không có trong `dim_date` và làm `is_dispatch_late` của các đơn đó luôn = 0.
- Test: `price > 0`, `freight_value ≥ 0` (383 item free ship), FK tới `stg_orders`, `stg_products`, `stg_sellers`.

#### `stg_order_payments`: 1 dòng / `(order_id, payment_sequential)` (103 886)

- `payment_type` lower, null → `not_defined` (giữ như một loại thanh toán; 3 dòng ở đơn canceled, value 0).
- `payment_installments` null hoặc < 1 → **1**, `_dq_issue = 'installments_fixed_to_1'` (2 dòng credit_card).
- Test: `accepted_values` 5 loại thanh toán, `installments ≥ 1`, `payment_value ≥ 0`.

#### `stg_order_reviews`: 1 dòng / `(review_id, order_id)` (99 224)

Không dùng `review_id` làm khoá (789 review_id gắn > 1 đơn). Các cột dẫn xuất:

| Cột | Công thức |
| --- | --- |
| `has_comment` | có title **hoặc** message |
| `comment_length` | `coalesce(length(message), 0)` |
| `is_low_score` | `review_score ≤ 2` |
| `response_hours` | `(answer − creation)` tính bằng giờ |
| **`is_latest_for_order`** | `row_number() over (partition by order_id order by answer desc nulls last, creation desc nulls last, review_id) = 1` |

`is_latest_for_order` là cờ **bắt buộc** cho mọi KPI điểm review: 547 đơn có > 1 review, không lọc thì đơn đó bị tính nhiều lần.

#### `stg_customers` (99 441) và `stg_sellers` (3 095)

- `zip5` (giữ số 0 đầu; 23 995 khách có zip bắt đầu bằng 0), `clean_city` (bỏ dấu, lower), `state_code` (upper).
- Test FK `customer_state` / `seller_state` → `stg_br_states`.

#### `stg_products`: 1 dòng / `product_id` (32 951)

- Đổi tên `product_name_lenght` → `product_name_length`, `product_description_lenght` → `product_description_length`.
- `product_category_name` null → `'unknown'` (cờ `missing_category`, 610 dòng).
- `product_weight_g = 0` → null (cờ `zero_weight`, 4 dòng) để không rơi vào band "< 0,5 kg".
- Thêm `product_volume_cm3 = dài × cao × rộng`.
- `_dq_issue` có thể chứa 2 lỗi cùng lúc: `missing_category,zero_weight`.
- Test FK `product_category_name` → seed `category_group` (đảm bảo mọi category đều có nhóm).

#### `stg_geolocation`: gộp ~1M điểm → 1 dòng / zip (19 015)

Model phức tạp nhất ở staging:

1. **Chỉ đọc batch mới nhất** (`where _loaded_at = max(_loaded_at)`), khác các model khác dùng `row_number`: bảng này không có
   natural key theo dòng, nạp lại sẽ nhân đôi điểm.
2. Gắn `in_brazil` = lat ∈ [−34; 5,5] **và** lng ∈ [−74; −34].
3. `latitude`, `longitude` = **trung bình các điểm trong Brazil** (`avg(...) filter (where in_brazil)`); zip không còn điểm hợp lệ
   → null.
4. `city`, `state_code` = **mode** (giá trị xuất hiện nhiều nhất) qua `distinct on (zip_prefix) ... order by count(*) desc`.
   Hoà → theo thứ tự chữ.
5. Giữ `n_points`, `n_points_outside_brazil` để đo chất lượng.

#### Các model nhỏ

| Model | Biến đổi |
| --- | --- |
| `stg_product_category_name_translation` (71) | lower 2 cột, dedup |
| `stg_mql` (8 000) | `first_contact_date::date`; `origin` lower, null → `unknown` |
| `stg_closed_deals` (842) | `won_date::timestamp`; lower các cột phân loại; `to_bool(has_company/has_gtin)`; `declared_*::numeric`. Test FK `mql_id` → `stg_mql` |
| `stg_br_states` (27) | upper mã bang, dedup theo `upper(trim(state_code))` |
| `stg_br_holidays` | Gộp nhiều lễ trùng ngày bằng `string_agg(distinct holiday_name, '; ')` → 1 dòng / ngày |
| `stg_calendar_events` (52) | `event_date::date`, `event_type` lower; test `accepted_values` national_holiday / retail_event. **Hiện chưa có model dbt nào đọc bảng này** (`dim_date` dùng `stg_br_holidays`) |

---

## 4. Cơ chế gắn cờ (flag) chất lượng dữ liệu

Dự án dùng **4 loại cờ**, mỗi loại một mục đích:

### 4.1 Cờ lỗi `_dq_issue` (text): "dòng này có vấn đề gì"

Chuỗi phân cách bằng dấu phẩy, null nếu sạch. Dòng **không bị xoá**.

| Model | Giá trị `_dq_issue` | Số dòng | Hành động đi kèm |
| --- | --- | ---: | --- |
| `stg_orders` | `delivered_before_purchase` | 0 | Null ngày giao |
| | `carrier_before_purchase` | 166 | Giữ; lag âm → null ở fact |
| | `carrier_before_approved` | 1 359 | Giữ; `dispatch_lag` âm → null |
| | `delivered_before_carrier` | 23 | Giữ; `transit_lag` âm → null |
| `stg_order_items` | `shipping_limit_out_of_range` | 4 | Null `shipping_limit_date` |
| `stg_order_payments` | `installments_fixed_to_1` | 2 | Đặt installments = 1 |
| `stg_products` | `missing_category` | 610 | Category = `unknown` |
| | `zero_weight` | 4 | Cân nặng = null |
| `fact_lead_funnel` | `won_before_contact` | 1 | `days_to_close` = null |

`_dq_issue` của `stg_orders` được mang lên `dw.fact_order_fulfillment` và `bi.v_fact_fulfillment` (cột `"DQ Issue"`), nên
người dùng Power BI có thể lọc bỏ đơn lỗi khi phân tích lag.

### 4.2 Cờ nghiệp vụ (boolean ở `stg`, 0/1 ở fact): "dòng này thuộc nhóm nào"

| Cờ | Định nghĩa | Tạo ở | Dùng làm |
| --- | --- | --- | --- |
| `counts_as_sale` | Theo seed `order_status_map` | seed → `dim_order_status` | Bộ lọc GMV / Orders / AOV |
| `is_delivered` | status delivered **và** có ngày giao | `stg_orders` | Mẫu số late rate |
| `is_late` | đã giao **và** giao::date > hứa::date | `stg_orders` | Tử số late rate |
| `is_dispatch_late` | `carrier_date > max(shipping_limit_date)` của đơn | `fact_order_fulfillment` | Tử số dispatch late rate |
| `has_carrier_date` | có ngày giao cho hãng vận chuyển | `fact_order_fulfillment` | Mẫu số dispatch late rate |
| `is_low_score` | score ≤ 2 | `stg_order_reviews` | Low-score rate |
| `has_comment` | có title hoặc message | `stg_order_reviews` | |
| `is_latest_for_order` | review mới nhất của đơn | `stg_order_reviews` | **Bộ lọc bắt buộc** cho KPI review |
| `is_won`, `has_first_sale` | lead đã chốt / seller đã bán đơn đầu | `fact_lead_funnel` | Funnel |
| `has_full_90d_window` | `won_date + 90 ≤ 2018-08-31` | `fact_lead_funnel` | Chỉ so GMV 90 ngày trên lead có cờ = 1 (667 lead) |
| `is_active` | seller có ≥ 1 đơn bán trong tháng | `fact_seller_month` | Active sellers (semi-additive) |
| `has_sales`, `is_from_funnel` | seller từng bán / đến từ closed_deals | `dim_seller` | |
| `in_geolocation` | zip có trong bảng geolocation | `dim_geography` | Biết zip nào có toạ độ thật |
| `is_br_holiday`, `is_black_friday_week`, `is_weekend` | | `dim_date` | Phân tích mùa vụ |

**Vì sao cờ ở fact là 0/1 integer thay vì boolean?** Để **cộng được**: late rate = Σ `is_late` / Σ `is_delivered` ở mọi mức
gộp (ngày, tháng, bang, seller…). Đây là quy tắc "tỷ lệ = Σ tử / Σ mẫu, không lấy trung bình của tỷ lệ".

### 4.3 Dòng Unknown (key = −1): "lookup không tìm thấy"

Mọi dim có 1 dòng `-1` thêm bằng `union all`. Fact `left join` tới dim, trượt thì `coalesce_key(...)` → `-1`. Fact không bao
giờ mất dòng vì lookup trượt, và test `relationships` vẫn pass. Date key `-1` = **sự kiện chưa xảy ra** (đơn chưa giao,
lead chưa chốt).

Ý nghĩa `-1` khác nhau theo dim:

| Dim | Dòng -1 hiển thị | Ý nghĩa thực tế |
| --- | --- | --- |
| `dim_date` | `Unknown` | Mốc chưa xảy ra |
| `dim_seller` | `unknown`, tier `Unscored` | Đơn không có item → không có primary seller (775 đơn) |
| `dim_lead_profile` | `not_won` | Lead chưa chốt (profile chỉ có cho lead đã chốt) |
| `dim_sales_rep` | `unknown` | Lead chưa chốt |
| Các dim khác | `unknown` / `Unknown` | Lookup trượt thật sự (test cảnh báo nếu > 1%) |

### 4.4 Bất thường đã biết nhưng không gắn trên dòng

Một số vấn đề không thuộc về 1 dòng cụ thể, chỉ đếm ở `meta.dq_issue_summary`:
`points_outside_brazil` (42 điểm), `zip_without_coordinates`, `order_without_items` (775), `funnel_seller_not_in_sellers` (462),
`order_with_multiple_reviews` (547), `payment_mismatch_over_tolerance` (~249 đơn).

### 4.5 `meta.dq_issue_summary`: nơi tổng hợp mọi cờ

`models/quality/dq_issue_summary.sql` (materialized table ở schema `meta`):

1. Với cột `_dq_issue` nhiều giá trị, tách bằng `cross join lateral unnest(string_to_array(_dq_issue, ','))` rồi đếm theo lỗi.
2. `union all` với các bất thường đã biết (4.4).
3. Join với tổng số dòng của model → `issue_rows`, `total_rows`, `issue_pct`, `checked_at`.

Kết quả: **14 loại lỗi** (lỗi có 0 dòng như `delivered_before_purchase` không hiện ra vì `group by` chỉ sinh nhóm có dữ liệu).
Xem ở Power BI qua `bi.v_dq_issue_summary`.

> **Vì sao phải đếm lại `payment_mismatch` ở đây?** Test `assert_reconcile_item_vs_payment` có `warn_if: '>1000'`. Khi số đơn
> lệch < 1000, dbt ghi `failures = 0` vào kết quả, làm mất con số thật. Model này đếm lại để trang Data Quality luôn thấy ~249.

---

## 5. Intermediate: logic dùng lại và SCD2 cho seller tier

Model `int_*` nằm ở schema `stg`, materialized table. Chúng tồn tại để (a) dùng lại một logic ở nhiều fact và giữ một định
nghĩa duy nhất, (b) chia logic phức tạp thành bước nhỏ test được.

### 5.1 Ba model cho đơn hàng

| Model | Grain | Logic | Dùng ở |
| --- | --- | --- | --- |
| `int_customer_map` | 1 `customer_id` (99 441) | `customer_id` → `customer_unique_id` + zip / city / state **của đơn đó** | `dim_customer`, mọi fact có `customer_key` / `customer_geo_key` |
| `int_order_primary_seller` | 1 đơn có item (98 666) | `distinct on (order_id) order by order_id, price desc, seller_id` → seller của item đắt nhất, hoà thì seller_id nhỏ nhất | `fact_order_fulfillment`, `fact_review` (fact cấp đơn cần đúng 1 seller) |
| `int_order_agg` | 1 đơn có item (98 666) | `item_count`, `order_value` = Σ price (**không gồm ship**), `freight_total`, `order_total`, `seller_count`, `max_shipping_limit_date` | `fact_order_fulfillment` |

98 666 = 99 441 − 775 đơn không có item. Đơn nhiều seller chỉ có 1 278 (1,3%) nên rule primary seller ảnh hưởng nhỏ.

### 5.2 SCD Type 2 cho seller tier: 3 bước

Seller Quality Manager cần biết "**lúc đó** seller này là Gold hay At-risk", và "bao nhiêu seller chuyển Bronze → Silver".
Tier đổi theo thời gian nên phải giữ lịch sử.

```
stg_order_items + stg_orders + stg_order_reviews (latest) + seed order_status_map
   │
   ▼ Bước 1  int_seller_month_metrics   seller × tháng, dày đặc, cửa sổ trượt 3 tháng     (33 488 dòng)
   ▼ Bước 2  int_seller_tier_monthly    chấm tier từng tháng theo seed seller_tier_rules
   ▼ Bước 3  int_seller_tier_versions   chỉ giữ tháng tier đổi → valid_from / valid_to
   ▼
 dim_seller
```

#### Bước 1: `int_seller_month_metrics`

1. `order_sellers`: các cặp (đơn, seller) phân biệt. **Đơn 2 seller được tính cho cả hai.**
2. Join trạng thái (`order_status_map`) và review mới nhất (`is_latest_for_order`).
3. `monthly`: gom theo seller × tháng mua:
   - `orders` = đơn `counts_as_sale`
   - `delivered_orders`, `late_orders` (trong đơn counts_as_sale)
   - `cancelled_orders` = status_group `Cancelled`
   - `review_count`, `score_sum` (đơn counts_as_sale)
4. `spine`: **dày đặc hoá** bằng `generate_series(first_month, analysis_end, '1 month')`: sinh đủ mọi tháng từ tháng bán đầu
   đến 2018-08, tháng không bán có số liệu 0. Bắt buộc, vì cửa sổ trượt đếm theo **dòng**; thiếu tháng thì "3 dòng" không còn
   là "3 tháng".
5. `rolling`: cửa sổ `rows between 2 preceding and current row` → `orders_3m`, `delivered_3m`, `late_3m`, `review_count_3m`,
   `score_sum_3m`, rồi
   - `late_rate_3m = late_3m / nullif(delivered_3m, 0)`
   - `avg_score_3m = score_sum_3m / nullif(review_count_3m, 0)`
   - `months_since_first` = số tháng kể từ tháng bán đầu (tháng đầu = 0)

Cửa sổ 3 tháng giúp tier không nhảy liên tục: seller ít đơn chỉ cần 1 đơn trễ là late rate tháng đó lên 100%.

`fact_seller_month` dùng lại chính bảng này → số trên dashboard seller và tier **luôn cùng định nghĩa**.

#### Bước 2: `int_seller_tier_monthly`

Seed `seller_tier_rules` được **pivot** thành 1 dòng bằng `max(...) filter (where tier = '...')`, rồi `cross join` với metrics.
Chấm theo thứ tự, điều kiện đúng đầu tiên thắng:

| # | Tier | Điều kiện (`v1`) |
| :-: | --- | --- |
| – | *null* | `orders = 0` (tháng không bán) → chưa chấm, sẽ kế thừa |
| 1 | **New** | `months_since_first < 3` |
| 2 | **Bronze** | `orders_3m < 5` (đủ thâm niên nhưng quá ít đơn để chấm) |
| 3 | **At-risk** | `late_rate_3m ≥ 0.15` **HOẶC** `avg_score_3m < 3.5` |
| 4 | **Gold** | `orders_3m ≥ 50` **VÀ** `late_rate_3m < 0.05` **VÀ** `avg_score_3m ≥ 4.5` |
| 5 | **Silver** | `orders_3m ≥ 15` **VÀ** `late_rate_3m < 0.08` **VÀ** `avg_score_3m ≥ 4.2` |
| 6 | **Bronze** | còn lại |

- Điều kiện "orders_3m ≥ 5" của At-risk không viết lại trong `case` vì bước 2 (Bronze khi < 5) đã chặn trước.
- Thiếu dữ liệu (chưa có đơn giao / chưa có review trong 3 tháng) → so sánh ra null → `coalesce(..., false)` = không đạt.
  Hệ quả: seller chưa có review **không thể** lên Gold / Silver, nhưng cũng không bị At-risk vì điểm.
- **Kế thừa tier cho tháng không bán** (gaps and islands):
  `count(tier_scored) over (partition by seller_id order by month_start) as tier_grp` chỉ tăng ở tháng có chấm, nên tháng
  null đi chung nhóm với tháng có chấm gần nhất; `first_value(tier_scored)` trong nhóm = tier kế thừa.
- Ngoại lệ: tier kế thừa là `New` mà thâm niên ≥ 3 tháng → `Bronze` (seller ngừng bán khi còn New không giữ nhãn New mãi).

> Rule đã chỉnh ngày 01/11: bản gốc "New = < 3 tháng **HOẶC** orders_3m < 5" gắn nhãn New cho 288 seller bán 22 tháng nhưng ít
> đơn (08/2018). Bây giờ New chỉ theo thâm niên, ít đơn → Bronze.

#### Bước 3: `int_seller_tier_versions`

- Tier chấm cho tháng M **chỉ biết khi tháng M kết thúc** → hiệu lực từ **ngày 1 của tháng M+1** (không nhìn trước tương lai).
- Thêm 1 sự kiện giả cho mỗi seller: `valid_from = 1900-01-01`, tier `New` → mọi sự kiện trước lần chấm đầu đều tra được.
- `lag(seller_tier)` → chỉ giữ dòng tier **đổi** so với trước.
- `valid_to = valid_from của version kế − 1 ngày`; version cuối `9999-12-31`, `is_current = true`.
- Giữ `prev_tier`, `rule_version`, `scored_month` (tháng dữ liệu dẫn đến version) để truy vết.

**Ví dụ** (seller X, bán từ 03/2017):

| Tháng | orders | orders_3m | late_rate_3m | avg_score_3m | thâm niên | Tier chấm | Tier cuối |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 2017-03 | 2 | 2 | 0,00 | 5,0 | 0 | New | New |
| 2017-04 | 4 | 6 | 0,00 | 4,7 | 1 | New | New |
| 2017-05 | 6 | 12 | 0,00 | 4,6 | 2 | New | New |
| 2017-06 | 8 | 18 | 0,06 | 4,4 | 3 | Silver | Silver |
| 2017-07 | 0 | 14 | … | … | 4 | *null* | Silver (kế thừa) |
| 2017-08 | 5 | 13 | 0,20 | 3,9 | 5 | At-risk | At-risk |

| version | valid_from | valid_to | tier | is_current |
| :-: | --- | --- | --- | :-: |
| 1 | 1900-01-01 | 2017-06-30 | New | false |
| 2 | 2017-07-01 | 2017-08-31 | Silver | false |
| 3 | 2017-09-01 | 9999-12-31 | At-risk | true |

Đơn của X mua ngày 2017-08-15 → khớp version 2 (Silver): lúc khách mua, seller đang Silver dựa trên dữ liệu đến hết tháng 7.

---

## 6. Gold: Dimensions

Mọi dim có chung: surrogate key `int_sk(natural key)`, **1 dòng `-1`**, test `unique` + `not_null` trên key. Star schema
(không snowflake): tên bang, vùng, dân số nằm luôn trong `dim_geography`.

| Dim | Grain | Dòng | Nguồn | Điểm chính |
| --- | --- | ---: | --- | --- |
| `dim_date` | 1 ngày 2016-01-01 → 2019-12-31, key `YYYYMMDD` | 1 462 | `dbt_utils.date_spine` + `stg_br_holidays` | day/week/month/quarter/year, `is_weekend`, `is_br_holiday`, `holiday_name`, `is_black_friday_week` |
| `dim_order_status` | 1 trạng thái | 9 | seed `order_status_map` | `status_group`, `counts_as_sale` |
| `dim_geography` | 1 zip prefix 5 số | 19 178 | `stg_geolocation` ∪ zip của customers / sellers + `stg_br_states` + seed dân số | Role-playing: customer geo **và** seller geo |
| `dim_product` | 1 `product_id` | 32 952 | `stg_products` + translation + seed `category_group` | hierarchy product → category → group; `weight_band`, `size_band` |
| `dim_customer` | 1 `customer_unique_id` | 96 097 | `stg_orders` + `int_customer_map` | Type 1; `first_order_date_key`, `first_order_state`, `customer_geo_key` (zip **đơn đầu**), `order_count_lifetime` |
| `dim_payment_type` | Junk: payment_type × instalment_band | 26 | `stg_order_payments` × seed | `cross join` sinh **đủ mọi tổ hợp** (5 × 5) để fact luôn tra được |
| `dim_seller` | 1 **version** seller (SCD2) | 8 190 | `int_seller_tier_versions` + sellers ∪ closed_deals | Type 2 trên `seller_tier`, Type 1 trên phần còn lại |
| `dim_lead_origin` | origin × landing_page_id | 1 183 | `stg_mql` | |
| `dim_lead_profile` | Junk: 7 thuộc tính hồ sơ lead | 503 | `stg_closed_deals` | **Chỉ lead đã chốt có profile**; −1 = `not_won` |
| `dim_sales_rep` | sdr_id × sr_id | 225 | `stg_closed_deals` | |

### 6.1 Chi tiết những dim có logic đáng chú ý

**`dim_date`**
- Black Friday = thứ Sáu thứ 4 của tháng 11: `make_date(y,11,1) + ((5 − isodow(1/11) + 7) % 7) + 21`.
- `is_black_friday_week` = cùng tuần (`date_trunc('week')`) với Black Friday.
- Dòng −1 có `full_date = null`, `month_name = 'Unknown'`.

**`dim_geography`**
- Tập zip = `stg_geolocation` **∪** zip của `stg_customers` **∪** zip của `stg_sellers`. Nếu chỉ lấy geolocation, 278 khách và
  7 seller rơi vào unknown.
- `city` / `state_code` ưu tiên geolocation; zip không có trong geolocation → mode từ địa chỉ khách / seller, lat/lng null,
  `in_geolocation = false`.
- Join `stg_br_states` (tên bang, vùng) + seed `br_state_population` (mã IBGE, dân số 2018).

**`dim_product`**
- `category_en`: category `unknown` → `unknown`; thiếu bản dịch (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`)
  → giữ tên PT.
- `category_group` từ seed, không khớp → `Unknown`.
- `weight_band`: `< 0.5 kg`, `0.5–2 kg`, `2–5 kg`, `5–10 kg`, `>= 10 kg`, `Unknown`.
- `size_band`: `< 1 L`, `1–10 L`, `10–50 L`, `>= 50 L`, `Unknown`.

**`dim_customer`**
- Đơn đầu: `distinct on (customer_unique_id) order by customer_unique_id, purchase_timestamp, order_id`.
- **Không chứa segment ML**: segment sẽ nối ở `bi.v_dim_customer` để tránh vòng phụ thuộc `dw ↔ ml`.

**`dim_seller`** (SCD2)
- Tập seller = `stg_sellers` ∪ `stg_closed_deals.seller_id` (462 seller chốt deal nhưng không có trong sellers vẫn có key).
- Seller có trong `int_seller_tier_versions` → dùng các version đó.
- Seller không có version (chưa bán, hoặc chỉ bán sau 2018-08) → 1 version mặc định `1900-01-01 → 9999-12-31`, tier
  **`Unscored`** nếu chưa từng bán, **`New`** nếu có bán.
- `seller_key = int_sk(seller_id, valid_from)`. Vì version đầu luôn `1900-01-01`, key version đầu ổn định.
- Thuộc tính Type 1: `seller_geo_key`, `has_sales`, `is_from_funnel`, `tier_rule_version`.
- Kết quả: 3 557 seller, 8 189 version (+1 dòng −1), trung bình 2,3 version / seller, tối đa 12.
  Tier hiện hành: Bronze 2 226 · New 536 · Unscored 462 · Silver 168 · At-risk 159 · Gold 6.

> Vì sao không dùng `dbt snapshot`? Snapshot chỉ ghi trạng thái **quan sát lúc chạy**, không dựng lại được lịch sử 2017–2018
> từ dữ liệu tĩnh. Snapshot chỉ phù hợp khi chạy live hằng ngày (đã ghi là việc COULD ở `models/README.md`).

---

## 7. Gold: Facts

### 7.1 Khuôn lookup chung

```sql
select
    {{ date_key('o.order_purchase_timestamp') }} as purchase_date_key,  -- null → -1
    {{ coalesce_key('c.customer_key') }}          as customer_key,       -- lookup trượt → -1
    ...
from <stg>
left join dim_customer c on m.customer_unique_id = c.customer_unique_id         -- LEFT JOIN: không mất dòng fact
left join dim_seller   s on i.seller_id = s.seller_id
                        and o.order_purchase_timestamp::date between s.valid_from and s.valid_to  -- point-in-time
```

Hai quy tắc: **luôn `left join` tới dim**, và lookup seller **luôn kèm điều kiện ngày** (point-in-time SCD2).
Ngày dùng để tra seller khác nhau theo fact:

| Fact | Ngày tra version seller |
| --- | --- |
| `fact_order_item`, `fact_order_fulfillment`, `fact_review` | Ngày mua của đơn |
| `fact_seller_month` | **Ngày cuối tháng** (tier đã chấm cho tháng trước) |
| `fact_lead_funnel` | Ngày chốt deal (`won_date`) |

### 7.2 Danh mục fact

| Fact | Loại (Kimball) | Grain | Dòng |
| --- | --- | --- | ---: |
| `fact_order_item` | Transaction | 1 item (order_id, order_item_id) | 112 650 |
| `fact_payment` | Transaction | 1 lần thanh toán (order_id, payment_sequential) | 103 886 |
| `fact_review` | Transaction | 1 (review_id, order_id) | 99 224 |
| `fact_order_fulfillment` | Accumulating snapshot | 1 đơn | 99 441 |
| `fact_lead_funnel` | Accumulating snapshot | 1 MQL | 8 000 |
| `fact_seller_month` | Periodic snapshot | 1 seller × 1 tháng | 33 488 |
| `fact_seller_product_activity` | Factless | 1 seller × 1 product × 1 tháng | 62 067 |

### 7.3 `fact_order_item`: nguồn của GMV

- Nguồn: `stg_order_items` **inner join** `stg_orders` (item luôn có đơn; test FK đảm bảo không mất dòng).
- Keys: `purchase_date_key`, `shipping_limit_date_key`, `customer_key`, `product_key`, `seller_key` (version tại ngày mua),
  `customer_geo_key` (zip **của đơn**, qua `int_customer_map`), `seller_geo_key` (từ `dim_seller`), `order_status_key`.
- Measures (additive): `item_price`, `freight_value`, `item_total`, `item_count = 1`.
- **GMV** = Σ `item_price` với `counts_as_sale` (không gồm ship) = 13 494 400,74 BRL.

### 7.4 `fact_payment`

- `payment_type_key`: tra junk dim theo **loại + số kỳ nằm trong dải**
  (`payment_installments between min_instalments and max_instalments`).
- Measures: `payment_value`, `payment_count` (additive); `payment_installments` (non-additive, chỉ lấy trung bình).
- Không có `seller_key` (thanh toán ở cấp đơn, không phân bổ cho seller).

### 7.5 `fact_order_fulfillment`: hành trình giao hàng

1 dòng / đơn, kể cả 775 đơn không có item (`item_count = 0`, `order_value = 0`, `primary_seller_key = -1`).

| Nhóm | Cột | Cách tính |
| --- | --- | --- |
| 5 vai trò ngày | `purchase / approved / carrier / delivered / estimated _date_key` | `date_key(...)`, chưa xảy ra → −1 |
| Khoá | `customer_key`, `primary_seller_key`, `customer_geo_key`, `seller_geo_key`, `order_status_key` | Primary seller từ `int_order_primary_seller` |
| Tiền / số lượng | `item_count`, `order_value`, `freight_total` | Từ `int_order_agg`, null → 0 |
| Cờ 0/1 | `is_delivered`, `is_late` | Từ `stg_orders` |
| | `is_dispatch_late` | `carrier_date > max_shipping_limit_date` → 1, còn lại 0 |
| | `has_carrier_date` | Có ngày giao cho hãng vận chuyển |
| Lag (ngày, có phần lẻ) | `approval_lag` | approved − purchase |
| | `dispatch_lag` | carrier − approved |
| | `transit_lag` | delivered − carrier |
| | `delivery_lag` | delivered − purchase, **chỉ khi `is_delivered`** |
| | `promised_lag` | estimated − purchase |
| | `delay_days` | Từ stg: delivered::date − estimated::date |
| Non-additive | `seller_customer_distance_km` | `haversine_km(toạ độ seller, toạ độ khách)`, null nếu thiếu toạ độ |
| Audit | `_dq_issue`, `_dw_loaded_at`, `_dw_updated_at` | Accumulating snapshot được cập nhật → cần audit |

Mọi lag dùng `lag_days`: **lag âm (mốc ngược thứ tự) → null**, để không kéo lệch trung bình.

```
purchase ──approval_lag──▶ approved ──dispatch_lag──▶ carrier ──transit_lag──▶ delivered
    └─────────────────────────────── delivery_lag ──────────────────────────────────┘
    └─────────────────────── promised_lag ──────────────▶ estimated
                                            delay_days = delivered::date − estimated::date
```

### 7.6 `fact_review`

- Grain `(review_id, order_id)`; `review_creation_date_key`, `review_answer_date_key`.
- `primary_seller_key`: version của primary seller tại **ngày mua** của đơn.
- Measures: `review_count = 1`, `score_sum = review_score` (trung bình = Σ score_sum / Σ review_count), `is_low_score`,
  `has_comment`, `comment_length`, `response_hours` (làm tròn 2 số).
- Giữ `is_latest_for_order` → KPI review luôn lọc cờ này. Avg score = 4,086; low-score rate = 14,69%.

### 7.7 `fact_seller_month`

- Grain seller × tháng, **dày đặc** (tháng không bán có dòng, `is_active = 0`).
- `orders`, `delivered_orders`, `late_orders`, `cancelled_orders`, `review_count`, `score_sum` lấy từ
  `int_seller_month_metrics` (cùng định nghĩa với tier).
- `items`, `gmv`, `distinct_customers` lấy từ `fact_order_item` (đơn counts_as_sale), gom theo `seller_id` + tháng mua.
- `seller_key` = version hiệu lực **ngày cuối tháng**.
- Additivity: hầu hết additive; `is_active` **semi-additive** (cộng qua seller được, qua tháng thì lấy trung bình);
  `distinct_customers` **non-additive**.

> Seller late rate (6,69%) ≠ late rate cấp đơn (6,77%) là **đúng thiết kế**: fact này đếm theo cặp đơn × seller, chỉ đơn
> counts_as_sale, cắt ở 2018-08. Không trộn hai loại số trên cùng visual.

### 7.8 `fact_lead_funnel`

- Grain 1 MQL; 3 mốc: `first_contact_date_key` → `won_date_key` → `first_sale_date_key` (−1 nếu chưa xảy ra).
- `lead_profile_key`, `sales_rep_key`: tính bằng `int_sk` trên **cùng biểu thức** như ở dim (thay vì join), −1 nếu chưa chốt.
- `seller_key`: version tại `won_date`.
- `first_sale_date` = ngày mua đầu tiên (đơn counts_as_sale) của seller.
- `gmv_first_90_days` = Σ `price` của seller trong `[won_date, won_date + 90]` (đơn counts_as_sale); lead chưa chốt = 0.
- `has_full_90d_window` = chốt **và** `won_date + 90 ≤ 2018-08-31`.
- `days_to_close` = `won_date − first_contact_date`, null nếu âm (cờ `won_before_contact`).
- Số liệu: 842 / 8 000 chốt (10,53%), chốt TB 48,5 ngày, GMV 90 ngày ~515 BRL / deal (667 deal đủ cửa sổ).

### 7.9 `fact_seller_product_activity` (factless)

`select distinct month_date_key, seller_key, product_key` từ `fact_order_item`, đơn counts_as_sale, trong cửa sổ phân tích.
Không có measure: **đếm dòng = số listing đang hoạt động** → độ rộng danh mục của seller.

### 7.10 Bus matrix (fact nào dùng dim nào)

| Fact \ Dim | date | customer | product | seller | geo (KH) | geo (seller) | order_status | payment_type | lead_origin | lead_profile | sales_rep |
| --- | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| fact_order_item | ✔ (2) | ✔ | ✔ | ✔ | ✔ | ✔ | ✔ | | | | |
| fact_payment | ✔ | ✔ | | | | | ✔ | ✔ | | | |
| fact_order_fulfillment | ✔ (5) | ✔ | | ✔ | ✔ | ✔ | ✔ | | | | |
| fact_review | ✔ (2) | ✔ | | ✔ | ✔ | | ✔ | | | | |
| fact_seller_month | ✔ | | | ✔ | | ✔ | | | | | |
| fact_seller_product_activity | ✔ | | ✔ | ✔ | | | | | | | |
| fact_lead_funnel | ✔ (3) | | | ✔ | | | | | ✔ | ✔ | ✔ |

(Số trong ngoặc = số vai trò ngày.)

---

## 8. Lớp BI: dữ liệu Gold được trình bày ra sao

`bi` là **hợp đồng với Power BI**: Power BI đăng nhập bằng `powerbi_reader`, chỉ thấy schema `bi`. Chi tiết ở `docs/bi_layer.md`.

### 8.1 Nguyên tắc

1. **View mỏng**: chỉ `select ... from {{ ref(...) }}`, đổi tên cột, thêm vài cột hiển thị. **Không `group by`, không đổi grain**
   (test `dbt_utils.equal_rowcount` ở 7 view fact).
2. **Không tính KPI trong SQL**: tỷ lệ / trung bình là DAX measure (`docs/kpi_dictionary.md`). View chỉ đưa ra tử số và mẫu
   số cộng được.
3. Cột khoá giữ `snake_case` (`customer_key`, `purchase_date_key`) để ẩn trong Power BI; cột hiển thị Title Case có dấu cách
   (`"Item Price"`).
4. Materialized `view`; Power BI chạy Import nên view chỉ được đọc khi Refresh.

### 8.2 21 view

**Dimension (11)**

| View | Nguồn | Dòng | Thêm gì so với `dw` |
| --- | --- | ---: | --- |
| `v_dim_date` | `dim_date` | 1 461 | **Bỏ dòng −1** (Power BI cần cột ngày không trống để "Mark as date table"); thêm `Quarter`, `Month Short`, `Year Month Sort`, `Month Start`, `In Analysis Window` |
| `v_dim_customer` | `dim_customer` | 96 097 | `Customer Type` = Repeat (≥ 2 đơn) / One-time / Unknown |
| `v_dim_product` | `dim_product` | 32 952 | `Weight Band Sort`, `Size Band Sort` |
| `v_dim_seller` | `dim_seller` | 8 190 | `Previous Tier` (`lag`), `Current Tier` (tier của version `is_current`), 3 cột sort qua `tier_sort` |
| `v_dim_customer_geo` | `dim_geography` | 19 178 | Role customer, khoá `customer_geo_key`, cột tiền tố `Customer …` |
| `v_dim_seller_geo` | `dim_geography` | 19 178 | Role seller, khoá `seller_geo_key`, cột tiền tố `Seller …` |
| `v_dim_payment_type` | `dim_payment_type` | 26 | |
| `v_dim_order_status` | `dim_order_status` | 9 | `Counts As Sale` |
| `v_dim_lead_origin` | `dim_lead_origin` | 1 183 | |
| `v_dim_lead_profile` | `dim_lead_profile` | 503 | |
| `v_dim_sales_rep` | `dim_sales_rep` | 225 | |

**Fact (7)**

| View (tên trong Power BI) | Nguồn | Dòng | Đổi gì |
| --- | --- | ---: | --- |
| `v_fact_sales` (Sales) | `fact_order_item` | 112 650 | Đổi tên cột |
| `v_fact_fulfillment` (Fulfillment) | `fact_order_fulfillment` | 99 441 | `primary_seller_key` → `seller_key`; lag thành `"... Lag (days)"`; `"DQ Issue"` |
| `v_fact_review` (Review) | `fact_review` | 99 224 | `primary_seller_key` → `seller_key` |
| `v_fact_payment` (Payment) | `fact_payment` | 103 886 | |
| `v_fact_seller_month` (Seller Month) | `fact_seller_month` | 33 488 | Bỏ `seller_id` (đã có qua `seller_key`) |
| `v_fact_lead_funnel` (Lead Funnel) | `fact_lead_funnel` | 8 000 | |
| `v_fact_seller_product_activity` | `fact_seller_product_activity` | 62 067 | |

**Data quality (3)**

| View | Nguồn | Nội dung |
| --- | --- | --- |
| `v_dq_latest` | `meta.dq_results` | Kết quả mọi test dbt của lần chạy mới nhất; thêm `Layer` (suy từ tiền tố tên model), `Is Pass` 0/1 |
| `v_etl_runs` | `meta.etl_run_log` | Lịch sử chạy: `Step Group`, `Run Date`, `Duration (s)` |
| `v_dq_issue_summary` | `meta.dq_issue_summary` | Lỗi đã gắn cờ theo model: số dòng lỗi, tổng, % |

### 8.3 Các quyết định trình bày

| Quyết định | Lý do |
| --- | --- |
| Date: **1 bảng** + relationship inactive cho ngày khác ngày mua | Slicer ngày dùng chung mọi trang; dùng `USERELATIONSHIP` trong measure cần ngày giao / hứa / chốt |
| Geography: **tách 2 view** | Ma trận bang seller × bang khách cần cả hai cùng lúc, một bảng không làm được |
| `primary_seller_key` → `seller_key` | Chỉ cần 1 relationship tới `Seller`. Lưu ý: số đơn của Fulfillment theo seller chỉ tính primary seller, còn Seller Month tính mọi seller trong đơn |
| `Seller Tier` vs `Current Tier` | `Seller Tier` = tier **tại thời điểm sự kiện** (point-in-time); `Current Tier` = tier **hôm nay** (kiểu SCD Type 6) |
| Fact có date key −1 | Không khớp dòng nào trong `v_dim_date` → hiển thị *(Blank)*, đúng nghĩa "chưa xảy ra" |

### 8.4 Quy tắc KPI khi dùng lớp `bi`

1. **Tỷ lệ = Σ tử / Σ mẫu**, không lấy trung bình các tỷ lệ.
2. **Đơn tính là bán** = `Order Status[Counts As Sale] = TRUE`.
3. **GMV không gồm ship** (có ship thì dùng *Revenue incl. freight* = Σ `Item Total`).
4. **Review**: chỉ `Is Latest For Order = TRUE`.
5. **Ngày mặc định = ngày mua**.

Giá trị tham chiếu (toàn bộ dữ liệu, không lọc): GMV 13 494 400,74 · Orders 98 207 · AOV 137,41 · Late rate 6,77% ·
Dispatch late rate 9,06% · Avg delivery 12,56 ngày (hứa 23,77) · Avg review 4,086 · Lead conversion 10,53%.

---

## 9. Kiểm thử và đối soát

`dbt build` ngày 02/11/2026: **334 / 334 xanh** (60 model, 269 test, 5 seed). Sau mỗi lần build, `ingestion/meta_publish.py`
ghi kết quả test vào `meta.dq_results` → hiện ở `bi.v_dq_latest`.

### 9.1 Test khai báo trong YAML (generic)

| Loại | Ở đâu |
| --- | --- |
| `unique`, `not_null`, `unique_combination_of_columns` | Natural key ở stg, surrogate key ở dim, grain ở fact |
| `relationships` | stg → stg (vd. `stg_order_items.order_id` → `stg_orders`), stg → seed (status, category), **mọi FK của fact → dim** |
| `accepted_values` | `payment_type`, `review_score` 1–5, `event_type`, `status_group`, cờ 0/1 |
| `dbt_utils.accepted_range` | `price > 0`, `freight ≥ 0`, `installments ≥ 1`, `payment_value ≥ 0` |
| `dbt_utils.equal_rowcount` | fact ↔ stg nguồn (không mất / nhân dòng khi join dim); view `bi` ↔ fact |

### 9.2 Test tự viết (`tests/`, trả về dòng = lỗi)

| Test | Kiểm tra | Mức |
| --- | --- | --- |
| `assert_dim_seller_one_current_version` | Mỗi seller đúng 1 version `is_current` | error |
| `assert_dim_seller_no_overlapping_versions` | Version không chồng lấn, `valid_from ≤ valid_to` | error |
| `assert_dim_seller_versions_contiguous` | Liên tục: bắt đầu 1900-01-01, kết thúc 9999-12-31, version kế = valid_to + 1 | error |
| `assert_fact_seller_point_in_time` | `seller_key` của item hiệu lực đúng vào ngày mua | error |
| `assert_fulfillment_dates_in_order` | Ngày giao không trước ngày mua | error |
| `assert_reconcile_gmv_stg_vs_fact` | Σ price, Σ freight của fact = stg | error |
| `assert_reconcile_seller_month_vs_items` | Σ items, Σ gmv của `fact_seller_month` = `fact_order_item` **theo từng tháng** | error |
| `assert_reconcile_funnel_won` | Số lead chốt trong fact = số dòng closed_deals; mọi deal có `seller_key` | error |
| `assert_reconcile_item_vs_payment` | \|Σ payment − Σ item_total\| ≤ max(1 BRL, 1%) theo đơn | **warn** khi > 1 000 đơn |
| `assert_fact_unknown_key_share` | Tỷ lệ key −1 < 1% ở mọi fact × key | **warn** |

---

## 10. Theo chân 1 đơn hàng qua mọi lớp

Một đơn delivered, 2 item của 2 seller A (giá 80) và B (giá 50), trả 2 lần (credit_card 6 kỳ + voucher), có 1 review 5 sao.

| Lớp | Đơn trở thành gì |
| --- | --- |
| `raw.orders` | 1 dòng, mọi cột text, có `_batch_id`, `_loaded_at` |
| `stg_orders` | Dedup, timestamp đã ép kiểu, `is_delivered = true`, `is_late` so theo ngày, `delay_days`, `_dq_issue` nếu mốc ngược |
| `stg_order_items` | 2 dòng, `item_total = price + freight` |
| `int_customer_map` | `customer_id` → `customer_unique_id` + zip giao |
| `int_order_primary_seller` | Primary seller = **A** (item đắt nhất) |
| `int_order_agg` | `item_count = 2`, `order_value = 130`, `seller_count = 2` |
| `int_seller_month_metrics` | Đơn được đếm **cho cả A và B** trong tháng mua |
| `dim_customer` | Nếu là đơn đầu của người này → quyết định `first_order_date_key`, `customer_geo_key` |
| `fact_order_item` | 2 dòng; mỗi dòng `seller_key` = version của A / B **hiệu lực tại ngày mua** |
| `fact_payment` | 2 dòng; credit_card 6 kỳ → `payment_type_key` của (credit_card, `4-6`) |
| `fact_order_fulfillment` | 1 dòng; `primary_seller_key` = version của A; 5 date key; lag; khoảng cách A ↔ khách |
| `fact_review` | 1 dòng; `is_latest_for_order = true`; `primary_seller_key` = A |
| `fact_seller_month` | Tháng mua: `orders` +1 cho cả A và B; `gmv` +80 cho A, +50 cho B |
| `bi.*` | Cùng số dòng, tên cột thân thiện; GMV / late rate tính bằng DAX |

---

## 11. Điểm cần lưu ý khi đọc và dùng dữ liệu

1. **Hai loại địa chỉ khách.** `dim_customer.customer_geo_key` = zip của **đơn đầu tiên**; `customer_geo_key` trong fact = zip
   của **chính đơn đó**. Phân tích theo địa lý giao hàng dùng key ở fact.
2. **Hai loại "đơn theo seller".** Fulfillment / Review gán đơn cho **primary seller**; Seller Month gán cho **mọi seller** trong
   đơn. Không cộng lẫn.
3. **Tier ở `fact_seller_month`** là version hiệu lực cuối tháng M, tức tier chấm từ dữ liệu tháng M−1 trở về trước.
4. **Cửa sổ phân tích chỉ áp ở vài chỗ**: `int_seller_month_metrics` / `fact_seller_month` (dừng ở 2018-08),
   `fact_seller_product_activity`, `has_full_90d_window`, `v_dim_date."In Analysis Window"`. Các fact giao dịch chứa **toàn bộ**
   2016-09 → 2018-10; muốn chuỗi thời gian sạch thì lọc `In Analysis Window`.
5. **`is_dispatch_late = 0` cũng có thể là "không xác định"**: đơn chưa có carrier date, hoặc đơn có shipping limit bị null.
   Mẫu số đúng là `has_carrier_date`.
6. **Lag null** có thể là: mốc chưa xảy ra, hoặc mốc ngược thứ tự (xem `"DQ Issue"`). Trung bình lag đã tự loại các giá trị này.
7. **`dim_lead_profile` không dùng làm feature dự đoán conversion**: chỉ lead đã chốt có profile, dùng sẽ rò rỉ đáp án.
8. **`stg_calendar_events` hiện chưa được model nào dùng.** `dim_date` chỉ lấy lễ từ `stg_br_holidays` và tự tính Black Friday;
   các retail event khác trong file (16 sự kiện) chưa vào `dim_date`.
9. **Dữ liệu ML chưa vào `bi`**: `ml.*` có trong `_sources.yml` nhưng chưa có view; segment khách sẽ nối ở `v_dim_customer` (M4).
10. **Còn để ngỏ** (`models/README.md`): incremental cho stg / fact khi replay (F8), dbt snapshot cho tier khi chạy live (S6).
