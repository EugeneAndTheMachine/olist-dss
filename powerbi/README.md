# Power BI — hướng dẫn setup

Bố cục trang: `dashboard_spec.md` mục 3.
Power BI Desktop **chỉ chạy trên Windows**; trên Mac dùng máy ảo, xem `dashboard_spec.md` mục 1.

> File **`olist_dw.pbip`** sinh bằng `make pbip`; cách mở: [`dashboard_spec.md`](dashboard_spec.md) mục 0.
> Semantic model, relationship, bố cục 3 trang (P1, P2, P3): **[`dashboard_spec.md`](dashboard_spec.md)**. Measure: **[`measures.dax`](measures.dax)**.

## 1. Cài đặt

1. Cài **Power BI Desktop** từ Microsoft Store (tự cập nhật) hoặc trang tải của Microsoft.
2. Bật lưu dạng project: *File → Options and settings → Options → Preview features* → tick
   **Power BI Project (.pbip) save option** (và **Store semantic model using TMDL format** nếu có) → khởi động lại.
   Bản mới đã đưa tính năng này ra chính thức thì không cần bước này.
3. Driver PostgreSQL (Npgsql) đã có sẵn trong Power BI Desktop, không cần cài thêm.

## 2. Kết nối warehouse

Điều kiện: `make up` đang chạy và `make build` đã tạo schema `bi`.

1. *Home → Get data → PostgreSQL database*
   - Server: `localhost:5432` (máy ảo trên Mac: `<IP của Mac>:5432`)
   - Database: `olist_dw`
   - Data connectivity mode: **Import**
2. Đăng nhập kiểu **Database** bằng user **chỉ đọc** `powerbi_reader` / `powerbi_reader`
   (biến `BI_READER_USER`, `BI_READER_PASSWORD` trong `.env`; dbt tự tạo / cập nhật user này mỗi lần chạy).
   User này chỉ thấy schema `bi`. Không dùng user `olist` (toàn quyền) cho Power BI.
3. Nếu báo lỗi chứng chỉ / SSL: *File → Options and settings → Data source settings* → chọn nguồn
   `localhost:5432;olist_dw` → *Edit Permissions* → bỏ tick **Encrypt connections**. Postgres trong Docker không bật SSL.
4. Navigator chỉ hiện schema `bi`. Tick các view cần dùng → **Transform Data**.
5. Relationships và DAX measures: `dashboard_spec.md` mục 2 và `measures.dax`.

## 3. Quy ước semantic model

- Mô hình galaxy: dim conformed dùng chung giữa các bài toán. Cách xử lý role-playing dimension (date, geography của customer / seller) chốt khi làm lớp `bi`.
- Mọi DAX measure để trong bảng `_Measures`, **đúng định nghĩa** trong `docs/kpi_dictionary.md`.
  Tỷ lệ luôn = tổng tử số / tổng mẫu số (vd. `Late Rate = DIVIDE(SUM(is_late), SUM(is_delivered))`).
- What-if: trọng số ML-2c (bảng `W *` trong `measures.dax`) và số hub (`v_hub_scenario`).

## 4. Lưu & làm việc chung

- Lưu thành `powerbi/olist_dw.pbip` (*File → Save as → Power BI project files*). Thư mục `.SemanticModel/` và `.Report/` là text → commit được.
- `.gitignore` đã bỏ qua `.pbi/localSettings.json` và `.pbi/cache.abf`.
- Tránh hai người sửa cùng lúc một file: mỗi người làm trang của bài toán mình trên bản copy rồi gửi người giữ file ghép, hoặc chia trang rõ ràng và pull trước khi mở.
- Refresh dữ liệu: *Home → Refresh* sau mỗi lần `make build` / `make ml`.
