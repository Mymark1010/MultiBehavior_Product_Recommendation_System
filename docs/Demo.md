# Tài liệu Kỹ thuật Ứng dụng Demo (`demo/`)

Tài liệu này trình bày chi tiết cách hệ thống **chuyển đổi mã sản phẩm và danh mục đã ẩn danh của RetailRocket thành giao diện cửa hàng trực quan (tên, ngành hàng, giá, hình ảnh)**, quy trình xây dựng các hiện vật của demo và cơ chế hoạt động thời gian thực của đường ống gợi ý hai tầng.

---

## 1. Bài toán hiển thị: từ mã ID ẩn danh đến sản phẩm có tên và hình ảnh

Dữ liệu gốc **RetailRocket** đã được ẩn danh hoàn toàn: mỗi sản phẩm chỉ là một số nguyên `itemid`, liên kết với `categoryid` trong cây danh mục `category_tree.csv`, **không có tên sản phẩm, không có hình ảnh và thuộc tính giá đã bị băm**. Để người xem có thể trải nghiệm trực quan giống một sàn thương mại điện tử thật mà vẫn **giữ nguyên 100% dữ liệu hành vi và mô hình của đồ án**, ứng dụng áp dụng quy trình ánh xạ tất định (*deterministic*) qua 4 bước (`demo/taxonomy.py`, `demo/prepare/catalog.py`, `demo/prepare/images.py`):

### Bước 1 — Truy xuất cấu trúc danh mục thật từ dữ liệu RetailRocket
- Đọc toàn bộ **`78.110` sản phẩm** trong từ vựng chuẩn (`data/processed/item_vocab.parquet`).
- Với mỗi `itemid`, lấy bản ghi `categoryid` mới nhất từ `data/processed/item_property_history.parquet` và tra danh mục gốc `root_categoryid` trong `data/processed/category_tree.parquet`.
  - *Lưu ý chống rò rỉ:* `categoryid` mới nhất **chỉ dùng để gắn nhãn hiển thị trên giao diện**. Khi mô hình Tầng 2 (`LightGBM Reranker`) suy luận ở thời điểm `t`, đặc trưng danh mục vẫn tra theo nguyên tắc **as-of (`timestamp ≤ t`)** đúng như trong đồ án.
- Tổng hợp số liệu tương tác **thật** trên tập `train + validation` (`n_events`, `n_cart`, `n_buy`) để hiển thị lượt quan tâm, lượt thêm giỏ, lượt bán và sắp xếp độ phổ biến trong từng ngành hàng.

### Bước 2 — Ánh xạ tất định cây danh mục → Ngành hàng & Loại sản phẩm
- Các `root_categoryid` xuất hiện trong từ vựng được sắp xếp theo số lượng sản phẩm giảm dần và ánh xạ cố định vào danh sách ngành hàng trong `demo/taxonomy.py` (ví dụ: `root 140` → *Điện tử & Âm thanh*, `root 1532` → *Thời trang*, `root 1482` → *Nhà cửa & Đời sống*, ...). Các sản phẩm không có bản ghi `categoryid` trong dữ liệu gốc (`9.433` sản phẩm) được gom vào nhóm `Hàng tổng hợp` (`id = 25`).
- Trong từng ngành hàng, các `categoryid` lá được sắp xếp giảm dần theo số sản phẩm và gán xoay vòng (`i % n_types`) vào các loại sản phẩm cụ thể (`type_key` có dạng `d{dept:02d}t{type_idx}`, ví dụ `d00t0` = *Tai nghe*, `d00t1` = *Loa bluetooth*). Nhờ vậy, mọi sản phẩm cùng `categoryid` luôn nhận cùng một loại sản phẩm và các nhóm lá lớn nhất trong một ngành luôn mang loại sản phẩm khác nhau.
- **Lọc điều hướng trên giao diện cửa hàng (`demo/web/app.js`):** Thanh ngành hàng, ô danh mục và các hàng theo ngành ở trang chủ chỉ hiện **17 ngành hàng chính** (`id = 0..16`, từ `259` đến `17.211` sản phẩm/ngành); `Hàng tổng hợp` (`id = 25`) và 5 ngành dưới `100` sản phẩm (*Quà tặng & Lưu niệm*, *Du lịch & Hành lý*, *Điện thoại & Phụ kiện*, *Văn hóa & Giải trí*, *Nghệ thuật & Thủ công*) không có trang ngành riêng. Sản phẩm của các ngành này **vẫn hiện** trong hai ô gợi ý, kết quả tìm kiếm và trang sản phẩm (đường dẫn ngành trên trang sản phẩm khi đó không bấm được), vì đó là kết quả thật của mô hình trên đủ `78.110` sản phẩm.

### Bước 3 — Sinh tên sản phẩm và giá minh họa cố định theo `itemid`
- Dùng hàm băm nhân Knuth tạo số giả ngẫu nhiên cố định trong `[0, 1)` theo `itemid`:
  $$\text{unit}(\text{itemid}, \text{salt}) = \frac{(\text{itemid} \times 2654435761 + \text{salt}) \bmod 2^{32}}{2^{32}}$$
- **Tên hiển thị:** ghép `{Loại sản phẩm} + {mô tả trung tính} – Mẫu {itemid}` (ví dụ: *Tai nghe cao cấp – Mẫu 297765*), đảm bảo tên mọi sản phẩm là duy nhất và có thể tìm trực tiếp bằng từ khóa hoặc mã `itemid`.
- **Giá hiển thị:** sinh phân bố log-uniform trong khoảng giá `[lo, hi]` của từng loại sản phẩm rồi làm tròn theo định dạng bán lẻ (`49.000₫`, `1.290.000₫`, ...).
- **Nguyên tắc tách biệt với mô hình:** tên, ngành hàng giả lập, giá và ảnh **hoàn toàn không được đưa vào mô hình**. VSTAN, GRU4Rec và LightGBM chỉ dùng `itemid`, nhãn hành vi, dấu thời gian và `categoryid` gốc.

### Bước 4 — Gán ảnh chụp thật (không trùng lặp cục bộ) & SVG dự phòng
- **Nguồn ảnh tự do (`demo/prepare/images.py`):** Hệ thống thu thập và tuyển chọn **`1.060` ảnh chụp thật** cho `125` loại sản phẩm, khai thác từ **Wikimedia Commons**, **Open Food Facts** và **Open Beauty Facts** theo các giấy phép tự do (`CC0`, `Public Domain`, `CC BY`, `CC BY-SA`). Danh sách URL, tác giả và giấy phép lưu tại `demo/prepare/image_selection.json` và `demo/artifacts/images/credits.json`.
- **Loại ảnh không phù hợp (`demo/prepare/image_exclude.json`):** rà soát bảng ảnh cho thấy `37` ảnh không khớp loại sản phẩm (ví dụ *Mũ bảo hiểm* nhưng ảnh là đoàn mô tô, *Vợt cầu lông* nhưng ảnh là vợt muỗi) hoặc không phù hợp để trưng bày. Máy chủ bỏ các tệp này khỏi danh sách ảnh và trang ghi công khi khởi động; còn **`1.023` ảnh**, mỗi loại từ `3` đến `24` ảnh. Việc loại ảnh chỉ đổi ảnh minh họa, không đổi catalog hay mô hình.
- **Ghi công:** trang sản phẩm ghi tên ảnh, tác giả, giấy phép và liên kết nguồn (`/api/item` trả trường `credit`); liên kết **Nguồn ảnh & giấy phép** ở chân trang mở danh sách đầy đủ (`/api/credits`), kèm dòng công khai về nhãn giả lập.
- **Chuẩn hóa ảnh:** mỗi ảnh được cắt vuông tâm và đưa về kích thước `480×480 px` dạng JPEG tại `demo/artifacts/images/{type_key}_{k}.jpg`.
- **Phân phối ảnh xoay vòng theo độ phổ biến (`photo_rank`):** trong mỗi `type_key`, các sản phẩm được xếp hạng độ phổ biến `photo_rank = 0, 1, 2, ...` theo `(n_events giảm dần, itemid tăng dần)`. Khi trình duyệt gọi `/img/{itemid}`, máy chủ chọn ảnh theo chỉ số:
  $$\text{photo}(\text{itemid}) = \text{files}[\text{photo\_rank} \bmod |\text{files}|]$$
  Nhờ phân phối xoay vòng dọc theo thứ hạng phổ biến, các sản phẩm xuất hiện cạnh nhau trên trang ngành hàng hoặc trong dải gợi ý hầu như không bị trùng ảnh.
- **Dự phòng SVG:** nếu chưa tải bộ ảnh, đường dẫn `/img/{itemid}` tự động sinh ảnh vector SVG hiển thị emoji, màu sắc của ngành hàng và mã `mẫu {itemid}` nên giao diện vẫn vận hành đầy đủ.

---

## 2. Kiến trúc và quy trình xây dựng Demo

Demo được thiết kế gọn nhẹ, **không phụ thuộc framework web ngoài** và **tuyệt đối không sửa bất kỳ tệp nào của đồ án** (`configs/`, `data/`, `models/`, `reports/`, `src/`). Mọi hiện vật sinh thêm đều đặt trong `demo/artifacts/`.

### Cấu trúc thư mục `demo/`

```text
demo/
├── taxonomy.py                 # Định nghĩa bảng ngành hàng, loại sản phẩm, khoảng giá & từ khóa tìm ảnh
├── paths.py                    # Đường dẫn tới gốc dự án, data/processed và demo/artifacts
├── engine.py                   # Động cơ suy luận hai tầng cho một phiên (gọi trực tiếp gói src/rr)
├── server.py                   # Máy chủ HTTP cục bộ (Python ThreadingHTTPServer, mặc định cổng 8765)
├── prepare/
│   ├── catalog.py              # Tạo catalog.parquet (78.110 sản phẩm) và departments.json
│   ├── images.py               # Tìm ứng viên & tải, cắt vuông 1.060 ảnh minh họa từ kho mở
│   ├── image_selection.json    # Danh sách ảnh đã chọn kèm nguồn, tác giả, giấy phép
│   ├── image_exclude.json      # 37 ảnh đã tải nhưng không hiển thị (sai loại hoặc không phù hợp), kèm lý do
│   ├── refit_and_verify.py     # Huấn luyện lại Tầng 1 trên Train+Val & đối chiếu khớp 100% Test
│   ├── sessions.py             # Trích chọn phiên mẫu cho mục đích kiểm chứng nội bộ
│   └── check_engine.py         # Kiểm chứng suy luận từng phiên khớp 100% với chạy lô (batch)
├── artifacts/                  # Hiện vật đầu ra của demo (catalog, trọng số refit, ảnh, tệp kiểm chứng)
└── web/
    ├── index.html              # Giao diện sàn thương mại điện tử (Trang chủ, Ngành, Tìm kiếm, Giỏ, Phiên)
    ├── app.js                  # Logic tương tác, gọi API /api/live, quản lý & reset phiên (localStorage)
    └── style.css               # Bố cục và giao diện trực quan
```

### Quy trình chuẩn bị một lần (chỉ cần chạy khi dựng lại từ đầu)

Sau khi đã có `data/processed/` (notebook `01–04`) và `models/reranker/` (notebook `08`), chạy từ thư mục gốc dự án:

```powershell
.\.venv\Scripts\python.exe -m demo.prepare.catalog            # 1. Dựng catalog 78.110 sản phẩm (~vài giây)
.\.venv\Scripts\python.exe -m demo.prepare.images             # 2. Tải và cắt 1.060 ảnh từ image_selection.json (tùy chọn, có SVG dự phòng)
.\.venv\Scripts\python.exe -m demo.prepare.refit_and_verify   # 3. Refit Tầng 1 (Train+Val) & đối chiếu toàn bộ 70.270 truy vấn Test
.\.venv\Scripts\python.exe -m demo.prepare.check_engine       # 4. Kiểm chứng suy luận từng phiên == kết quả chạy lô
```

### Kết quả kiểm chứng tính nhất quán của Demo
- **Khớp tuyệt đối với báo cáo chính thức (`demo/artifacts/verification.json`):** trên toàn bộ `70.270` truy vấn Test, cả `4` mô hình nền (`Popularity`: `0,0054`, `VSTAN`: `0,4360`, `GRU4Rec gốc`: `0,4456`, `GRU4Rec đa hành vi`: `0,4450`) có `0` truy vấn lệch (`max_abs_diff = 0,0`); cả `4` bộ xếp hạng lại LightGBM (`next`: `0,4798` / `0,4824`; `strong`: `0,8178` / `0,8264`) và luật giỏ hàng (`0,2618`) đều có `abs_diff = 0,0`, đồng thời `frozen_files_unchanged = true`.
- **Khớp 100% giữa suy luận từng truy vấn và chạy lô (`demo/artifacts/engine_check.json`):** `663/663` truy vấn `next` và `104/104` truy vấn `strong` cho danh sách Top-20 trùng khớp hoàn toàn (`identical_rate = 1,0`).
- **Kiểm thử tự động (`tests/test_demo.py`, `8/8 passed`):** kiểm tra công thức NDCG, cấu trúc `Prefix`, độ phủ catalog `78.110` sản phẩm, giấy phép ảnh mở, danh sách ảnh loại (chỉ gồm ảnh đã tải, mỗi loại vẫn còn ảnh), bảo mật đường dẫn tĩnh và kiểm tra tĩnh AST đảm bảo mã `demo/` không ghi đè ngoài `demo/artifacts/`.

---

## 3. Cơ chế hoạt động thời gian thực của Demo

### 3.1. Khởi động máy chủ (`python -m demo.server`)
Khi khởi chạy `demo/server.py`, `Engine` (`demo/engine.py`) nạp sẵn vào RAM trong khoảng `10–30 giây`:
1. `events_filtered.parquet` (phần `train + validation`: `2.184.820` sự kiện, `78.110` sản phẩm), `item_catalog.parquet` và `item_property_history.parquet`.
2. Dựng mô hình **Popularity** (`pop_v1_c2_b1`, Top-2000 dự phòng) và **VSTAN** (`uniform`, ma trận thưa CSR).
3. Nạp trọng số **GRU4Rec gốc** (và biến thể đa hành vi) đã refit trên `train + validation` (`demo/artifacts/gru4rec_item.pt`, chế độ `eval()`).
4. Dựng đồ thị đồng thêm giỏ **`CoCartGraph`** và bộ trích xuất đặc trưng tối ưu **`FastFeatureBuilder`** (kế thừa `FeatureBuilder` của `src/rr`, chỉ lọc lịch sử `categoryid` trên tập ứng viên của truy vấn hiện tại thay vì sắp xếp lại toàn bộ ~`788k` dòng, giảm độ trễ từ ~`1s` xuống vài mili-giây).
5. Nạp `4` booster **LightGBM LambdaRank** đóng băng từ `models/reranker/` ở chế độ chỉ đọc.

### 3.2. Luồng tương tác người dùng → Gợi ý Top-20 (`~0,3–0,5 giây/lượt`)

```text
Thao tác trên giao diện (Xem / Thêm giỏ / Mua)
   │
   ▼  Lưu vào S.shop.groups (localStorage) → POST /api/live { groups, session_no }
demo/server.py :: Demo.live()
   ├─ Dựng đồng hồ giả lập:
   │    • base_t = clock_start + (session_no - 1) × 35 phút
   │    • bước k có thời điểm base_t + k × 1 phút (cùng phiên < 30 phút)
   ├─ Nếu phiên trống (0 bước) → trả danh sách Popularity
   └─ Nếu phiên có bước → gọi Engine.recommend(Prefix(groups, times)):
        1. Tầng 1a (VSTAN CSR)     → Top-100 ứng viên + điểm
        2. Tầng 1b (GRU4Rec gốc)   → Top-100 ứng viên + logit
        3. Hợp ứng viên            → Top-100 VSTAN ∪ Top-100 GRU4Rec ∪ món trong phiên (~150 ứng viên)
        4. FastFeatureBuilder      → tính đủ 29 đặc trưng (điểm Tầng 1, lặp lại, hành vi, giỏ, CoCartGraph, danh mục as-of)
        5. Tầng 2 (LightGBM)       → chấm bằng strong_behavior_features.txt và next_behavior_features.txt
        6. finalize_topk()         → lọc ứng viên hợp lệ tại mốc t, bù Popularity nếu thiếu → Top-20
   │
   ▼  Trả JSON về trình duyệt → áp quy tắc hiển thị (không đổi thứ tự của mô hình)
Cập nhật ngay 2 dải gợi ý:
   • "🛍️ Có thể bạn sẽ mua"     (Reranker strong; bỏ món đã mua mà chưa thêm giỏ lại)
   • "✨ Có thể bạn cũng thích"  (Reranker next; bỏ món đã có trong phiên và món đã ở Ô 1, thiếu thì bù Popularity)
```

Phiên trống chỉ hiện một dải *Sản phẩm nổi bật* (Popularity).

### 3.3. Cơ chế ghi nhận hành vi, lịch sử phiên và Reset sang phiên mới
- **Ba loại sự kiện thật của phiên:**
  - Mở trang chi tiết một sản phẩm → ghi 1 bước `view` (**Xem**).
  - Bấm `+ Giỏ` trên thẻ sản phẩm hoặc `🛒 Thêm vào giỏ hàng` → ghi 1 bước `addtocart` (**Thêm giỏ**).
  - Bấm `Mua ngay` hoặc `Thanh toán` trong giỏ hàng → ghi 1 bước `transaction` (**Mua**, gộp chung một nhóm dấu thời gian cho toàn bộ món trong giỏ).
- **Trạng thái giỏ đọc tuần tự:** thêm giỏ → món vào giỏ (*Trong giỏ*); mua → món rời giỏ (*Đã mua*); thêm giỏ lại sau khi mua → món lại vào giỏ.
- **Lịch sử tương tác trong phiên (`🕒 Lịch sử phiên`):** nút nổi ở góc dưới bên phải mở ngăn kéo hiển thị tuần tự toàn bộ các bước đã thao tác trong phiên hiện tại (kèm ảnh, nhãn hành vi và liên kết mở lại sản phẩm).
- **Reset sang phiên mới (`↻ Phiên mới`):** đặt sẵn trên thanh điều hướng trên cùng, trong ngăn kéo lịch sử phiên và ngay hộp thoại *Đặt hàng thành công*. Khi bấm:
  1. Nếu phiên hiện tại có tương tác, bản tóm tắt phiên đó được lưu vào mục **Các phiên trước đã thử** *(chỉ lưu cục bộ trong `localStorage` để người trình bày đối chiếu hoặc bấm **Mở lại** khi cần — hoàn toàn không gửi cho mô hình)*.
  2. Tăng số phiên (`Phiên #1 → #2 → #3`), xóa sạch tiền tố và giỏ hàng hiện tại, đồng thời đẩy đồng hồ giả lập sang mốc `+35 phút` (`SHOP_SESSION_GAP_MS > 30 phút`) để tách hẳn ngữ cảnh như một phiên mua sắm hoàn toàn mới mà không cần chờ thời gian nghỉ.
  3. Nút **`🗑 Xóa toàn bộ lịch sử phiên`** xóa sạch cả phiên hiện tại lẫn danh sách các phiên đã thử trước đó và đưa về `Phiên #1`.

---

## 4. Cách bật và sử dụng nhanh

```powershell
# Chạy từ thư mục gốc dự án (sau khi đã cài môi trường ở README.md)
.\.venv\Scripts\python.exe -m demo.server
```

- Mở trình duyệt tại: **http://localhost:8765** *(chờ `10–30 giây` lần đầu để máy chủ nạp mô hình; dừng máy chủ bằng `Ctrl + C`)*.
- Đổi cổng nếu cổng `8765` đang bận: `.\.venv\Scripts\python.exe -m demo.server --port 8766`.
- Kịch bản trình diễn nhanh:
  1. Chọn 1 ngành hàng → xem `2–3` sản phẩm → quan sát 2 dải gợi ý **Có thể bạn sẽ mua** và **Có thể bạn cũng thích** tự động thay đổi.
  2. Bấm **Thêm vào giỏ hàng** → món đang trong giỏ được đẩy lên đầu ô *Có thể bạn sẽ mua*; **Thanh toán** → món rời giỏ, có nhãn *Đã mua* và rời ô này.
  3. Mở nút **Phiên #1** ở góc phải dưới để xem lại chuỗi `Xem` → `Thêm giỏ` → `Mua`.
  4. Bấm **`↻ Phiên mới`** trên thanh trên cùng để chuyển ngay sang **Phiên #2** với trạng thái trống và thử một ngành hàng hoàn toàn khác.
