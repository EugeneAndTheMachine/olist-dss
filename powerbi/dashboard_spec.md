# Power BI: semantic model và bố cục dashboard

Một file `powerbi/olist_dw.pbip`, 8 trang, cho 3 người ra quyết định. Measure: [`measures.dax`](measures.dax).
File `.pbip` được **sinh tự động** bằng `make pbip` ([`build_pbip.py`](build_pbip.py)) theo đúng spec này; xem mục 0.
Kết nối và lưu file: [`README.md`](README.md). Bản nháp cũ `work/p3_measures.dax` không dùng nữa (tên cột đã đổi).

Nguyên tắc: mỗi trang trả lời một câu hỏi, tối đa 6 visual, dùng đúng KPI trong `docs/kpi_dictionary.md`.

---

## 0. Mở file có sẵn

1. Trong máy ảo Windows, mở `powerbi\olist_dw.pbip` (thư mục repo chia sẻ từ Mac, hoặc copy vào Windows).
2. *Home → Transform data → Edit parameters*: `Server` = `192.168.212.1:5432` (địa chỉ của Mac nhìn từ VM của VMware Fusion,
   mạng NAT). Chạy Power BI trên Windows thật thì giữ `localhost:5432`.
3. *Refresh*. Lần đầu Power BI hỏi đăng nhập: chọn **Database**, `powerbi_reader` / `powerbi_reader`; lỗi SSL thì bỏ tick
   *Encrypt connections* (README mục 2.3).
4. Kiểm tra theo checklist mục 6. Chỉnh giao diện thoải mái rồi *Save*. Lưu ý: chạy lại `make pbip` sẽ ghi đè các chỉnh sửa đó.

Nếu Desktop báo lỗi khi mở, chụp màn hình thông báo gửi lại để sửa generator.

**Bản offline (không cần kết nối Postgres).** `make pbip-offline` chụp 23 view `bi` ra CSV và sinh
`powerbi/dist/olist_dw_offline.zip` (~22 MB, không commit). Giải nén vào `C:\olist` rồi mở `C:\olist\olist_dw.pbip` → *Refresh*;
không cần đăng nhập. Giải nén chỗ khác thì sửa tham số `DataFolder`. Dữ liệu là ảnh chụp: dữ liệu DW đổi thì chạy lại lệnh.

---

## 1. Chạy Power BI Desktop trên Mac

Power BI Desktop chỉ có bản Windows. Máy của bạn là Apple Silicon (arm64), RAM 16 GB, nên có 3 cách:

| Cách | Chi phí | Ghi chú |
| --- | --- | --- |
| **A. Máy ảo Windows 11 ARM trên Mac** (khuyên dùng) | VMware Fusion Pro hoặc UTM: miễn phí; Parallels: trả phí, có bản dùng thử | Power BI chạy qua lớp giả lập x64 của Windows 11 ARM. Cho VM 6 GB RAM, 64 GB ổ đĩa |
| B. Mượn máy Windows (thành viên khác, phòng lab) | 0 | Kết nối tới Postgres trên Mac qua cùng mạng Wi-Fi (cách làm như bước A.4) |
| C. Power BI trên web (app.powerbi.com, tài khoản trường) | 0 | Không kết nối thẳng được Postgres trên máy; phải upload dữ liệu dạng file và thiếu một số tính năng (what-if). Không khuyên dùng |

### Các bước cho cách A

1. Cài **VMware Fusion Pro** (miễn phí cho cá nhân, cần tài khoản Broadcom) hoặc **UTM** (miễn phí, `brew install --cask utm`).
2. Tạo VM Windows 11 ARM: VMware Fusion có sẵn mục *Get Windows from Microsoft*; với UTM, tải ISO Windows 11 ARM64 từ trang của
   Microsoft. Chưa kích hoạt bản quyền vẫn dùng được, chỉ có watermark.
3. Trong Windows: cài **Power BI Desktop** từ Microsoft Store. Mở thử một lần để chắc chắn chạy được trước khi làm tiếp.
4. Kết nối tới Postgres đang chạy trên Mac:
   - Trên Mac lấy IP: `ipconfig getifaddr en0` (ví dụ `192.168.1.23`). Postgres đã mở cổng 5432 cho mọi địa chỉ.
   - Trong Power BI: *Get data → PostgreSQL database*, Server `192.168.1.23:5432`, Database `olist_dw`, chế độ **Import**,
     đăng nhập kiểu *Database* bằng `powerbi_reader` / `powerbi_reader`.
   - Nếu macOS hỏi cho phép kết nối mạng đến Docker thì chọn *Allow*. Lỗi SSL: xem `README.md` mục 2.3.
5. Lưu project vào thư mục repo (chia sẻ thư mục Mac vào VM), để commit bằng git trên Mac.

Mẹo: khi làm Power BI, tắt bớt app nặng trên Mac. Docker cần khoảng 4 GB, VM 6 GB.

---

## 2. Semantic model

### 2.1 Bảng cần import (schema `bi`)

| Nhóm | View |
| --- | --- |
| Dim | `v_dim_date`, `v_dim_state`, `v_dim_customer_geo`, `v_dim_order_status`, `v_dim_category` |
| Fact | `v_fact_fulfillment`, `v_fact_review`, `v_fact_geo_month`, `v_fact_category_month` |
| ML P1 | `v_order_late_risk`, `v_late_risk_drivers`, `v_hub_scenario`, `v_hub_location`, `v_courier_plan` |
| ML P2 | `v_area_forecast`, `v_area_segment`, `v_area_opportunity` |
| ML P3 | `v_category_forecast`, `v_category_opportunity` |
| Chung | `v_recommendations`, `v_dq_results`, `v_etl_run_log`, `v_model_registry` |

Các view seller (`v_fact_sales`, `v_fact_seller_month`, `v_dim_seller`, …) không cần cho 8 trang này.

### 2.2 Relationship (một chiều, dim → fact, many-to-one)

| Từ (many) | Tới (one) |
| --- | --- |
| `v_fact_fulfillment[purchase_date_key]` | `v_dim_date[date_key]` |
| `v_fact_review[review_creation_date_key]` | `v_dim_date[date_key]` |
| `v_fact_geo_month[month_date_key]` | `v_dim_date[date_key]` |
| `v_fact_category_month[month_date_key]` | `v_dim_date[date_key]` |
| `v_fact_fulfillment[customer_geo_key]` | `v_dim_customer_geo[geo_key]` |
| `v_fact_geo_month[geo_key]` | `v_dim_customer_geo[geo_key]` |
| `v_dim_customer_geo[state_code]` | `v_dim_state[state_code]` |
| `v_fact_category_month[customer_state_code]` | `v_dim_state[state_code]` |
| `v_area_opportunity[state_code]`, `v_area_forecast[state_code]` | `v_dim_state[state_code]` |
| `v_area_segment[state_code]` | `v_dim_state[state_code]`: **một–một, lọc hai chiều**, để `segment` làm legend cho số liệu bang |
| `v_courier_plan[State Code]` | `v_dim_state[state_code]` |
| `v_hub_location[Scenario ID]` | `v_hub_scenario[Scenario ID]` |
| `v_fact_fulfillment[order_status_key]` | `v_dim_order_status[order_status_key]` |
| `v_order_late_risk[Order ID]` | `v_fact_fulfillment[Order ID]` |
| `v_fact_category_month[category_key]`, `v_category_opportunity[category_key]`, `v_category_forecast[category_key]` | `v_dim_category[category_key]` |

- `v_dim_date`: *Mark as date table* với cột `Date`; sort `Year Month` theo `Year Month Sort`.
- Bảng dự báo **không** nối với `v_dim_date` (tháng dự báo 2018-09..11 nằm ngoài cửa sổ); dùng cột `month` của chính nó làm trục.
- `v_late_risk_drivers`, `v_recommendations`, bảng DQ: đứng riêng, lọc trong từng visual.

### 2.3 Quy ước

- **Filter cấp report:** `v_dim_date[In Analysis Window] = TRUE` (2017-01 → 2018-08). Các fact tháng chỉ có dữ liệu trong cửa
  sổ này. Vì vậy Orders trên dashboard là **97 905**; con số 98 199 trong báo cáo là toàn bộ dữ liệu, gồm 294 đơn ngoài cửa sổ.
- Mọi measure trong bảng `_Measures`, chia folder 1 Core / 2 P1 / 3 P2 / 4 P3 / 5 DQ. Ẩn các cột key khỏi Report view.
- Định dạng: GMV `R$ #,0`; tỷ lệ `0.0%`; điểm review `0.00`.
- Màu: một màu chính cho số liệu, đỏ chỉ dùng cho "trễ / rủi ro". Segment và portfolio class dùng cùng màu ở mọi trang.
- Slicer tháng và bang đồng bộ giữa các trang (*View → Sync slicers*).
- Trang nào cũng có tiêu đề là **câu hỏi** mà trang trả lời, và dòng chú thích "Dữ liệu đến 08/2018 · model chạy ngày …"
  (`Last Pipeline Run`).

---

## 3. Bố cục 8 trang

Khung chung (1280 × 720):

```
┌───────────────────────────────────────────────────────────────┐
│ Tiêu đề = câu hỏi                          [slicer] [slicer]  │
├──────────┬──────────┬──────────┬──────────┬──────────────────┤
│  card    │  card    │  card    │  card    │  card            │
├──────────┴──────────┴──────┬───┴──────────┴──────────────────┤
│                            │                                  │
│   visual chính (lớn)       │   visual phụ                     │
│                            │                                  │
├────────────────────────────┼──────────────────────────────────┤
│   visual phụ               │   bảng hành động / đề xuất       │
└────────────────────────────┴──────────────────────────────────┘
```

### Trang 1. Executive Overview: "Sàn đang chạy thế nào?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Year Month (range), Region | `v_dim_date[Year Month]`, `v_dim_state[region_name]` |
| Card | GMV · Orders · AOV · Late Rate · Avg Review Score | measure 1 Core |
| Lớn trái | Line: GMV và Orders theo tháng | `Year Month`, [GMV], [Orders] (trục phụ) |
| Phải | Bar: Late Rate theo bang | `v_dim_state[state_name]`, [Late Rate] |
| Dưới trái | Bar: GMV theo vùng | `region_name`, [GMV] |
| Dưới phải | Bảng: số đề xuất theo người ra quyết định | `v_recommendations[decision_maker]`, đếm `rec_id`; nút điều hướng tới trang 3/5/7 |

### Trang 2. P1 Logistics, phân tích: "Trễ ở đâu và vì sao?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Year Month, Region, State | |
| Card | Late Orders · Late Rate · Transit Share · Score On-time vs Late (Review Gap) | measure 2 P1 |
| Lớn trái | Scatter: x = Orders, y = Late Rate, bong bóng = Late Orders, mỗi điểm 1 bang | `v_dim_state[state_code]` |
| Phải | Line: Late Rate theo tháng | `Year Month` |
| Dưới | Column: số ngày ở seller và ở hãng vận chuyển theo bang | [Avg Dispatch Days], [Avg Transit Days] |

Câu đọc nhanh: SP nhiều đơn trễ vì nhiều đơn; RJ trễ vì tỷ lệ cao; phần lớn thời gian là ở hãng vận chuyển (~74%).

### Trang 3. P1 Logistics, quyết định: "Đặt hub ở đâu, tăng courier ở bang nào?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Hub Count (k) (mặc định 5), Weight Basis (mặc định delivered_orders), Method (mặc định p_median_milp) | `v_hub_scenario`, chọn 1 giá trị; `v_hub_location` lọc theo qua relationship `Scenario ID` |
| Card | Hub Avg Distance km · Hub Demand Within 300km · Hub Predicted Late Rate · High Risk Orders | |
| Lớn trái | Scatter làm bản đồ: x = kinh độ, y = vĩ độ, bong bóng = đơn được phân | [Hub Lng], [Hub Lat], [Hub Assigned Orders] |
| Giữa | Line: Demand Within 300km theo k | slicer k không lọc visual này; thấy điểm gãy ở k = 5 |
| Phải | Bar: yếu tố ảnh hưởng rủi ro trễ (top 8) | [Driver Importance] |
| Dưới trái | Bảng courier plan tháng 09/2018 | `Priority Rank`, `State Code`, `Forecast Late Orders`, `Current Late Rate`, `Recommended Focus` |
| Dưới phải | Bảng đề xuất | `v_recommendations` (decision_maker = logistics) |

### Trang 4. P2 Regional, phân tích: "Thị trường nào lớn và đang thiếu seller tại chỗ?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Year Month, Region | |
| Card | Market GMV · New Customers · Local Share · Orders per 1000 | measure 3 P2 |
| Lớn trái | Bar: Supply Gap Share theo bang | `v_dim_state[state_code]` |
| Phải | Scatter: x = Market GMV, y = Local Share, màu = segment, nhãn = state | `v_area_segment[segment]` |
| Dưới | Bảng bang: Market GMV, Orders per 1000, Local Share, Market Late Rate, segment | sắp theo GMV |

### Trang 5. P2 Regional, quyết định: "Nên mở rộng ở bang nào trước?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer (slider) | W Growth · W Size · W Supply Gap · W On-time | bảng what-if, mặc định 0,30 / 0,30 / 0,25 / 0,15 |
| | Bỏ chọn slider = dùng trọng số mặc định | measure `W … Value` trả về mặc định khi không chọn |
| Lớn trái | Bảng xếp hạng | `state_code`, `segment`, [Opportunity Score (What-if)], [Opportunity Rank (What-if)], [Rank Change vs ML], `recommended_action`, `top_drivers`; filter `low_volume_flag = 0` |
| Phải | Line: GMV 3 tháng test (thực tế và dự báo) + 3 tháng tới, cho bang chọn ở slicer (trống = tổng) | [Area Actual], [Area Forecast], [Area Forecast Low], [Area Forecast High]; filter `geo_level = state`, `metric = gmv` |
| Dưới phải | Bảng đề xuất | `v_recommendations` (decision_maker = expansion): `subject_id`, `action`, `rationale` |

Ghi chú trên trang: "Hành động theo phân khúc là của ML; trọng số chỉ đổi thứ tự ưu tiên."

### Trang 6. P3 Category, phân tích: "Ngành hàng nào bán tốt và có vấn đề chất lượng?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Year Month, State, Category group | `v_dim_category[category_group]` |
| Card | Cat GMV · Cat Avg Score · Cat Late Rate · Cat Freight Ratio | measure 4 P3 |
| Lớn trái | Bar: top 15 category theo Cat GMV | `v_dim_category[category_name]`, Top N = 15 |
| Phải | Scatter: x = Cat GMV Share, y = Cat Avg Score, size = Cat Orders, màu = Cat Late Rate | |
| Dưới | Line: Cat GMV theo tháng theo nhóm ngành | `Year Month`, legend `category_group` |

### Trang 7. P3 Category, quyết định: "Ngành nào đẩy, ngành nào sửa?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | portfolio_class, quality_flag | `v_category_opportunity` |
| Card | Categories Grow · Categories Quality Flag | |
| Lớn trái | Scatter growth–share: x = `gmv_share`, y = `relative_growth`, màu = `portfolio_class` | đường hằng: x tại ngưỡng Pareto, y = ±5% |
| Phải | Line: GMV test + dự báo theo nhóm ngành chọn ở slicer | [Cat Actual], [Cat Forecast], …; filter `category_level = group`, `metric = gmv` |
| Dưới | Bảng: `rank`, `category_code`, `portfolio_class`, `opportunity_score`, `quality_flag`, `recruit_sellers_flag`, `recommended_action` | filter `low_volume_flag = 0` |

### Trang 8. Data Quality: "Số liệu này tin được tới đâu?"

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Card | Test Pass Rate · Tests Total · DQ Issue Share · Last Pipeline Run · Failed Steps | measure 5 DQ |
| Trái | Bar: số test theo `test_type` và `status` | `v_dq_results`, filter `is_latest_run = 1` |
| Phải | Bảng: loại lỗi dữ liệu và số đơn | `v_fact_fulfillment[DQ Issue]`, đếm `Order ID`, bỏ dòng trống |
| Dưới trái | Bảng nhật ký lần chạy gần nhất | `v_etl_run_log`: `step`, `status`, `duration_s`, `rows_out` (filter run gần nhất bằng Top N theo `started_at`) |
| Dưới phải | Bảng model | `v_model_registry`: `model_name`, `model_version`, `trained_at`, `train_window` |

---

## 4. Tương tác (cho tiêu chí "tương tác với decision maker")

- Slicer tháng / bang đồng bộ giữa các trang; click một bang trên map lọc cả trang.
- What-if: 4 slider trọng số (trang 5), chọn số hub (trang 3).
- Thêm tay trong Desktop nếu còn thời gian (generator không sinh): drill-through từ trang 2/4 sang trang 5 theo
  `v_dim_state[state_code]`; nút điều hướng từ trang 1 sang trang 3/5/7.
- Không dùng visual bản đồ (Bing Maps đã ngừng, Azure Maps cần bật riêng): bản đồ hub vẽ bằng scatter kinh độ / vĩ độ.

---

## 5. Ảnh chụp cho báo cáo

Xuất ảnh mỗi trang (*File → Export → PDF* rồi cắt, hoặc chụp màn hình ở 100%), lưu vào `report/image/ch04/`:

| File | Trang | Mục báo cáo |
| --- | --- | --- |
| `exec_overview.png` | 1 | Ch.4 executive_dq |
| `p1_page_main.png` | 3 | Ch.4 dashboard_p1 |
| `p2_page_main.png` | 5 | Ch.4 dashboard_p2 |
| `p3_page_main.png` | 7 | Ch.4 dashboard_p3 |
| `dq_page.png` | 8 | Ch.4 executive_dq |
| `p1_analysis.png`, `p2_analysis.png`, `p3_analysis.png` | 2, 4, 6 | Phụ lục A3 |

Ghi lại thời gian Refresh và kích thước file `.pbip` để viết Ch.5.4.

---

## 6. Checklist

- [ ] VM Windows chạy được Power BI Desktop, kết nối được `olist_dw` bằng `powerbi_reader`
- [ ] Import 23 view, tạo relationship theo 2.2, mark date table, filter cấp report
- [ ] Bảng `_Measures` + 4 bảng what-if; so số: GMV ≈ R$ 13,45 tr, Orders 97 905, Late Rate 6,8%, Avg Review Score 4,09
      (toàn cửa sổ). Trang 5 với trọng số mặc định: thứ tự giống cột `rank` (PB, MG, PR, ES, DF)
- [ ] 8 trang mở được, slicer Month / Region đồng bộ giữa trang 1, 2, 4, 6; (tuỳ chọn) drill-through, nút điều hướng
- [ ] Lưu `powerbi/olist_dw.pbip`, commit
- [ ] Xuất ảnh theo mục 5
