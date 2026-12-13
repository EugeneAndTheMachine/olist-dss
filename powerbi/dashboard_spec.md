# Power BI: semantic model và bố cục dashboard

Một file `powerbi/olist_dw.pbip`, **3 trang, mỗi trang một bài toán** (P1, P2, P3), cho 3 người ra quyết định. Measure: [`measures.dax`](measures.dax).
File `.pbip` được **sinh tự động** bằng `make pbip` ([`build_pbip.py`](build_pbip.py)) theo đúng spec này; xem mục 0.
Kết nối và lưu file: [`README.md`](README.md). Bản nháp cũ `work/p3_measures.dax` không dùng nữa (tên cột đã đổi).

Nguyên tắc: mỗi trang trả lời một câu hỏi, đọc từ trên xuống: vài con số → biểu đồ giải thích → bảng hành động.
Dùng đúng KPI trong `docs/kpi_dictionary.md`.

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

Các view seller (`v_fact_sales`, `v_fact_seller_month`, `v_dim_seller`, …) không cần cho 3 trang này.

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
| `v_area_opportunity[state_code]` | `v_dim_state[state_code]`: **một–một, lọc hai chiều**, để bấm một bang trong bảng xếp hạng thì biểu đồ dự báo lọc theo |
| `v_area_forecast[state_code]` | `v_dim_state[state_code]` |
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
- Trang nào cũng có tiêu đề là **câu hỏi** mà trang trả lời, và dòng chú thích "Dữ liệu đến 08/2018 · model chạy ngày …"
  (`Last Pipeline Run`).

---

## 3. Bố cục 3 trang

Khung chung (1280 × 720), đọc từ trên xuống:

```
┌───────────────────────────────────────────────────────────────┐
│ Tiêu đề = câu hỏi                          [slicer] [slicer]  │
├──────────────┬──────────────┬──────────────┬─────────────────┤
│  card        │  card        │  card        │  card           │  ← vài con số
├──────────────┴───────┬──────┴──────────────┴─────────────────┤
│  biểu đồ giải thích  │  biểu đồ giải thích                    │  ← vì sao
├──────────────────────┴────────────────────────────────────────┤
│  bảng hành động / đề xuất                                     │  ← làm gì
└───────────────────────────────────────────────────────────────┘
```

### Trang P1 Delivery: "Where are deliveries late, and where should we add hubs?"

Người dùng: trưởng bộ phận logistics.

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Year · Customer region · Number of hubs (mặc định 5) | `v_dim_date[Year]`, `v_dim_state[region_name]`, `v_hub_scenario[Hub Count (k)]` |
| Card | Orders · Late Rate · Transit Share · Score Late Orders · Hub Demand Within 300km | card hub lọc sẵn `Weight Basis = delivered_orders`, `Method = p_median_milp` |
| Giữa trái | Bar: Late Rate theo bang | `v_dim_state[state_name]` |
| Giữa | Line: Late Rate theo tháng | `v_dim_date[Year Month]` |
| Giữa phải | Scatter làm bản đồ hub: x = kinh độ, y = vĩ độ, bong bóng = số đơn được phân | [Hub Lng], [Hub Lat], [Hub Assigned Orders]; cùng filter kịch bản như card |
| Dưới bản đồ | Dòng ghi giả định: hàng đặt sẵn ở hub; model chỉ tối thiểu khoảng cách, không tính chi phí | textbox |
| Dưới trái | Bảng courier tháng 09/2018 | `Priority Rank`, `State Code`, `Forecast Late Orders`, `Recommended Focus` |
| Dưới phải | Bảng đề xuất | `v_recommendations` (decision_maker = logistics) |

Câu đọc nhanh: đơn trễ bị chấm ~2,3 sao so với ~4,3 sao khi đúng hạn; 5 hub phủ phần lớn nhu cầu trong 300 km.

### Trang P2 Expansion: "Which states should we expand into first?"

Người dùng: trưởng bộ phận phát triển thị trường. Đây là trang what-if chính (pha Design → Choice).

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Customer region · Market segment | `v_dim_state[region_name]`, `v_area_segment[segment]` (thuộc tính của bang, nối 1–1 với `v_dim_state`) |
| Slider (4) | Weight: Growth · Size · Supply Gap · On-time | bảng what-if, mặc định 0,30 / 0,30 / 0,25 / 0,15; bỏ chọn = mặc định |
| Lớn trái | Bảng xếp hạng | `v_dim_state[state_code]`, `segment`, [Market GMV], [Opportunity Rank (What-if)], [Opportunity Score (What-if)], `recommended_action`; filter `low_volume_flag = 0` |
| Phải trên | Line: GMV thực tế và dự báo 3 tháng; bấm một bang trong bảng để xem riêng bang đó | [Area Actual], [Area Forecast], [Area Forecast Low], [Area Forecast High]; filter `geo_level = state`, `metric = gmv` |
| Phải dưới | Bar: 10 thị trường lớn nhất (theo Market GMV), tỷ lệ GMV mua từ seller bang khác | [Supply Gap Share] theo `v_dim_state[state_code]`, Top N = 10 theo [Market GMV] |

Với trọng số mặc định, thứ tự phải giống cột `rank` của ML (PB, MG, PR, ES, DF).

### Trang P3 Categories: "Which categories should we grow, and which should we fix?"

Người dùng: trưởng bộ phận ngành hàng.

| Vị trí | Visual | Trường |
| --- | --- | --- |
| Slicer | Year · Customer region · Category group | `v_dim_date[Year]`, `v_dim_state[region_name]`, `v_dim_category[category_group]` |
| Card | Cat GMV · Cat Avg Score · Categories Grow · Categories Quality Flag | |
| Giữa trái | Scatter: x = GMV share, y = tăng trưởng so với sàn, màu = portfolio class, bong bóng = GMV 12 tháng | [Opp GMV Share], [Opp Relative Growth], [Opp GMV 12m] |
| Giữa phải | Bar: top 15 ngành theo GMV | `v_dim_category[category_name]`, Top N = 15 |
| Dưới | Bảng xếp hạng ngành | `rank`, `category_code`, `portfolio_class`, `quality_flag`, `recommended_action`; filter `low_volume_flag = 0` |

---

## 4. Filter và tương tác

Filter chỉ lấy từ dimension, nhờ star schema một slicer lọc được mọi fact nối tới dim đó. Mỗi trang tối đa 3 filter.
`Year` và `Customer region` **đồng bộ giữa các trang** (chọn ở trang này thì trang khác giữ nguyên).

| Filter (dim) | P1 Delivery | P2 Expansion | P3 Categories |
| --- | --- | --- | --- |
| Year (`v_dim_date`) | card đơn hàng, 2 biểu đồ trễ | không dùng (xếp hạng và dự báo là kết quả ML, không theo năm) | card GMV/điểm, top 15 ngành |
| Customer region (`v_dim_state`) | card, 2 biểu đồ trễ, bảng courier | bảng xếp hạng, dự báo, supply gap | card GMV/điểm, top 15 ngành |
| Market segment (`v_area_segment`, thuộc tính bang) | | bảng xếp hạng, dự báo, supply gap | |
| Category group (`v_dim_category`) | | | mọi visual |

Không bị lọc, có chủ ý: kế hoạch hub (phương án cho cả nước), bảng đề xuất, và ở P3 thì scatter + bảng xếp hạng ngành
không theo Year/Region (điểm ML tính cho cả sàn). Hạng what-if ở P2 luôn là hạng trên cả 27 bang; filter chỉ ẩn bớt dòng.

Tương tác khác:
- P1: chọn số hub → card và bản đồ hub đổi theo. P2: kéo trọng số → bảng đổi thứ tự; bấm một bang → dự báo của bang đó.
  P3: bấm một màu ở chú thích scatter → lọc theo portfolio class.
- Bấm một thanh / một dòng ở bất kỳ visual nào cũng lọc chéo các visual còn lại trên trang.
- Không dùng visual bản đồ (Bing Maps đã ngừng, Azure Maps cần bật riêng): bản đồ hub vẽ bằng scatter kinh độ / vĩ độ.
- Số liệu chất lượng dữ liệu (dbt test, nhật ký pipeline) vẫn có trong model (`v_dq_results`, `v_etl_run_log`,
  `v_model_registry`, folder measure 5 DQ) nhưng không có trang riêng; báo cáo trích trực tiếp.

---

## 5. Ảnh chụp cho báo cáo

Chụp mỗi trang ở 100% (hoặc *File → Export → PDF* rồi cắt), lưu vào `report/image/ch04/`:

| File | Trang | Mục báo cáo |
| --- | --- | --- |
| `p1_page_main.png` | P1 Delivery | Ch.4 dashboard_p1 |
| `p2_page_main.png` | P2 Expansion (trọng số mặc định) | Ch.4 dashboard_p2 |
| `p2_whatif.png` | P2 Expansion sau khi đổi trọng số | Ch.4 dashboard_p2 |
| `p3_page_main.png` | P3 Categories | Ch.4 dashboard_p3 |

Ghi lại thời gian Refresh để viết Ch.5.4.

---

## 6. Checklist

- [ ] VM Windows chạy được Power BI Desktop, kết nối được `olist_dw` bằng `powerbi_reader`
- [ ] Import 23 view, tạo relationship theo 2.2, mark date table, filter cấp report
- [ ] Bảng `_Measures` + 4 bảng what-if; so số: GMV ≈ R$ 13,45 tr, Orders 97 905, Late Rate 6,8%, Avg Review Score 4,09
      (toàn cửa sổ; Orders/Late Rate ở trang P1). Trang P2 với trọng số mặc định: thứ tự giống cột `rank` (PB, MG, PR, ES, DF)
- [ ] 3 trang mở được, không ô nào báo lỗi; slider trọng số trang P2 đổi được thứ tự
- [ ] Lưu `powerbi/olist_dw.pbip`, commit
- [ ] Xuất ảnh theo mục 5
