# Phân tích Dữ liệu và Quy trình Tiền xử lý Chống rò rỉ (RetailRocket)

Tài liệu này tóm lược đặc trưng dữ liệu **RetailRocket**, định hướng thiết kế từ EDA và toàn bộ pipeline tiền xử lý chống rò rỉ (`NB01–NB04`, `configs/protocol.json`).

Mục 5 trả lời câu hỏi *dữ liệu đã được xử lý thế nào để dẫn tới các phương pháp*: mỗi đặc điểm dữ liệu dẫn tới bước xử lý và quyết định mô hình nào, và mỗi mô hình nhận dữ liệu đã xử lý ở dạng gì.

---

## 1. Tổng quan nguồn dữ liệu gốc (`data/raw/`)

| Tệp CSV | Số dòng gốc | Khoảng thời gian / Quy mô | Vai trò trong pipeline |
| --- | ---: | --- | --- |
| `events.csv` | `2.756.101` | `2015-05-03` → `2015-09-18 UTC` (`139` ngày) | Log hành vi `view`, `addtocart`, `transaction` (`1.407.580` visitor, `235.061` item) |
| `item_properties_part1/2.csv` | `20.275.902` | Snapshot hàng tuần (`417.053` item) | Trích lịch sử *as-of* cho `available` và `categoryid` |
| `category_tree.csv` | `1.669` | `25` cây gốc, độ sâu tối đa `5`, không chu trình | Ánh xạ danh mục & danh mục cha |

---

## 2. Phân tích khám phá dữ liệu (EDA) và định hướng chiến lược

### 2.1. Mất cân bằng hành vi nghiêm trọng (`reports/01_events_clean/metrics.json`)

Sau khi loại bỏ `460` dòng trùng tuyệt đối cả 5 cột (`94` `view`, `366` `addtocart`), tập sự kiện sạch gồm **`2.755.641`** dòng:

| Hành vi | Số sự kiện sạch | Tỷ lệ | Ý nghĩa & định hướng |
| --- | ---: | ---: | --- |
| `view` | `2.664.218` | `96,68%` | Tín hiệu yếu, dồi dào → nền tảng học truy hồi Tầng 1 |
| `addtocart` | `68.966` | `2,50%` | Tín hiệu ý định mạnh → trọng tâm đặc trưng hành vi & `CoCartGraph` |
| `transaction` | `22.457` | `0,81%` | Sự kiện hiếm → cần tách bài toán hướng mua `strong` và xếp hạng lại Tầng 2 |

### 2.2. Cold-start, độ thưa và đuôi dài
- **Lịch sử visitor cực ngắn:** `71,16%` visitor chỉ có đúng `1` sự kiện và `79,53%` chỉ tương tác `1` sản phẩm → không thể dựa vào hồ sơ dài hạn, bắt buộc đi theo **gợi ý theo phiên**.
- **Độ thưa & đuôi dài (dữ liệu gốc):** Mật độ cặp visitor–item phân biệt chỉ `≈ 0,00065%` (độ thưa `≈ 99,99935%`); `65,8%` sản phẩm trong log gốc có `≤ 5` tương tác → giao thức lọc các sản phẩm `< 5` lần xuất hiện trên tập Train (chỉ còn `78.110` sản phẩm cốt lõi), đồng thời kết hợp láng giềng phiên (`VSTAN`) với mô hình biểu diễn liên tục (`GRU4Rec`).
- **Tương tác lặp lại & đồng thời:** Tỷ lệ mục tiêu lặp lại sản phẩm trong tiền tố đạt `42,80%` (Train), `44,47%` (Validation) và `42,61%` (Test) trên dữ liệu sau lọc; dữ liệu có `2.143` nhóm chứa nhiều sự kiện cùng dấu thời gian mili-giây (`2.132` nhóm nhiều sản phẩm, `12` nhóm nhiều hành vi) → giữ lặp lại trong tiền tố và lấy *nhóm dấu thời gian* làm đơn vị bước.
- **Lệch phủ thuộc tính:** `49.815` sản phẩm có tương tác trong `events.csv` gốc nhưng không có trong bảng thuộc tính.

---

## 3. Quy trình tiền xử lý và chống rò rỉ thời gian (`NB01–NB04`)

1. **Làm sạch & cắt phiên 30 phút (`NB01–NB02`):** Loại `460` bản ghi trùng; gộp sự kiện cùng `visitorid` có khoảng nghỉ `≤ 30` phút thành `1.761.675` phiên và `2.753.015` nhóm dấu thời gian (`timestamp_group`).
2. **Chia tập nguyên phiên 80/10/10 theo thời gian (`NB02`):** Chia theo mốc thời gian tích lũy, **giữ nguyên cả phiên** và loại bỏ `47` phiên (`328` sự kiện) vắt ngang hai mốc cắt biên (`boundary_drop.parquet`).
3. **Thuộc tính *as-of* & thời điểm biết mặt hàng (`NB03`):** Nén bảng thuộc tính thành `2.291.853` bản cập nhật thay đổi thực sự cho `available` và `categoryid`. Tại mọi mốc truy vấn $t$, chỉ tra bản ghi mới nhất có `timestamp ≤ t`; `known_at_ms(i)` là thời điểm sớm nhất item $i$ xuất hiện trong tập fit hoặc bảng thuộc tính.
4. **Lọc item hiếm `< 5` trên Train, loại OOV & tạo mẫu `prefix → target` (`NB04`):** Xây từ vựng chỉ gồm các `itemid` xuất hiện `≥ 5` lần trong `train` (`78.110` sản phẩm — zero leakage), lọc bỏ toàn bộ sự kiện ngoài từ vựng trên cả ba tập rồi dựng lại chuỗi nhóm liên tiếp trong `data/processed/events_filtered.parquet` (`2.399.762` sự kiện). Mỗi cặp nhóm liên tiếp $(g_t, g_{t+1})$ tạo một truy vấn với tiền tố $P_q = (g_1, \dots, g_t)$ và tập đích $G_q = \{i_e \mid e \in g_{t+1}\}$. Vì Validation và Test đã lọc bỏ OOV, từ vựng refit `train + validation` giữ nguyên đúng `78.110` item.

### Thống kê phân vùng dữ liệu sau lọc (`reports/02_session_split/`, `reports/04_samples/`)

| Phân vùng | Phiên gốc / sau lọc | Sự kiện gốc → sau lọc | Truy vấn `next` | Truy vấn `strong` | Tỷ lệ đích lặp |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | `1.396.273` / `1.217.762` | `2.204.470` → `1.959.292` | `739.446` | `62.599` | `42,80%` |
| Validation | `182.534` / `149.345` | `275.359` → `225.528` | `75.975` | `7.488` | `44,47%` |
| Test | `182.821` / `144.531` | `275.484` → `214.942` | `70.270` | `6.314` | `42,61%` |
| Bỏ tại biên | `47` / — | `328` → — | — | — | — |

---

## 4. Bộ lọc ứng viên thống nhất (`CandidateFilter`) và kiểm định toàn vẹn

Mọi mô hình đều qua chung `finalize_topk()` (`src/rr/data/candidates.py`). Tại thời điểm $t$, theo giao thức, ứng viên $i$ hợp lệ khi:
1. $i \in \text{Vocab}(\text{tập fit})$ (`78.110` item có `support ≥ 5` trên Train; `0,00%` OOV trên Validation & Test)
2. $\text{known\_at\_ms}(i) \le t$ (đạt `100%` trên Validation và Test)
3. **Tắt lọc `available` (`use_availability = false`)** để đồng nhất chuẩn chấm điểm với các công bố benchmark trên RetailRocket (`100,00%` trần mục tiêu hợp lệ trên cả Validation và Test).

Toàn bộ dữ liệu sau tiền xử lý lưu dưới dạng tệp Parquet trong `data/processed/` (kèm `events_filtered.parquet`) và đạt `36/36 PASS` trong `notebooks/kiem_tra_ket_qua_xu_ly.ipynb` cùng `72/72` kiểm thử `pytest`.

---

## 5. Từ dữ liệu đến phương pháp

### 5.1. Mỗi đặc điểm dữ liệu dẫn tới quyết định nào

Đọc theo hàng: **quan sát từ EDA → cách xử lý dữ liệu → hệ quả cho phương pháp**.

| # | Quan sát từ dữ liệu | Xử lý dữ liệu | Hệ quả cho phương pháp |
| --- | --- | --- | --- |
| 1 | `71,16%` visitor chỉ có `1` sự kiện; `79,53%` chỉ chạm `1` sản phẩm | Không dựng hồ sơ người dùng; cắt **phiên 30 phút** theo `visitorid` | Bài toán là **gợi ý theo phiên**: đầu vào chính là tiền tố phiên hiện tại; các phiên trước của cùng `visitorid` (có ở `36,7%` truy vấn Test) chỉ dùng làm tín hiệu phụ ở Tầng 2 của cấu hình cuối. Loại các phương pháp cần lịch sử dài của người dùng (phân rã ma trận user–item, lọc cộng tác theo người dùng) |
| 2 | `2.143` nhóm sự kiện trùng mili-giây | Gộp thành **nhóm dấu thời gian** $g_t$, một nhóm là một bước | Không tạo thứ tự giả: GRU4Rec đọc theo nhóm, STAN/VSTAN tính khoảng cách vị trí theo nhóm, truy vấn được cắt tại ranh giới nhóm |
| 3 | Log có thứ tự thời gian, dữ liệu thật dùng để dự đoán tương lai | Chia **80/10/10 theo thời gian**, giữ nguyên phiên, bỏ `47` phiên vắt biên | Mọi mô hình chỉ học quá khứ. Tạo ra ba vai trò: Train học Tầng 1, Validation chọn cấu hình và học Tầng 2, Test chỉ dùng để chấm |
| 4 | `65,8%` sản phẩm có `≤ 5` tương tác (đuôi dài, thưa `≈ 99,99935%`) | Từ vựng = sản phẩm `≥ 5` lần trên **Train** (`78.110`); bỏ sự kiện OOV ở cả ba tập | Mô hình chỉ cạnh tranh trên sản phẩm học được, giống giao thức các công bố benchmark. Độ thưa lớn là lý do dùng **ma trận thưa CSR** cho KNN và **embedding** cho GRU4Rec |
| 5 | `42–44%` đích là sản phẩm **đã có trong tiền tố** (khách quay lại món đã xem) | **Giữ** sự kiện lặp trong tiền tố, không khử trùng | Đưa sản phẩm trong tiền tố vào tập ứng viên Tầng 2 và tạo nhóm đặc trưng `repeat`; ở `strong` khoảng `84%` đích là lặp nên đây là nhóm đặc trưng quan trọng nhất |
| 6 | `view` chiếm `96,68%`, `addtocart` `2,50%`, `transaction` `0,81%` | Giữ nhãn hành vi trên từng sự kiện; đánh dấu truy vấn có `addtocart`/`transaction` ở bước kế tiếp | Tách bài toán **`strong`** (`6.314` truy vấn Test) khỏi **`next`**. Hành vi hiếm nên thử hai cách dùng: trộn vào Tầng 1 hoặc tách thành `16` đặc trưng Tầng 2 |
| 7 | Bảng thuộc tính là ảnh chụp hàng tuần, giá trị thay đổi theo thời gian | Nén thành `2.291.853` bản cập nhật, tra **as-of** (`timestamp ≤ t`) | Đặc trưng danh mục ở Tầng 2 chỉ dùng thông tin có tại mốc $t$, không nhìn trước tương lai |
| 8 | `available` chỉ chụp hàng tuần, các công bố benchmark không lọc tồn kho | Tắt lọc `available`; giữ lọc từ vựng và `known_at_ms ≤ t`; cấu hình cuối đọc `available` *as-of* như một đặc trưng | Mọi đích đều gợi ý được (trần hợp lệ `100%`), điểm so được với công bố |

### 5.2. Mỗi mô hình nhận dữ liệu đã xử lý ở dạng nào

| Mô hình | Đầu vào lấy từ dữ liệu đã xử lý | Dùng đặc điểm nào ở 5.1 |
| --- | --- | --- |
| **Popularity** | Số sự kiện mỗi sản phẩm trên tập fit, nhân trọng số hành vi `1:2:1` | 4, 6 |
| **SKNN / STAN / VSTAN** | Ma trận thưa phiên × sản phẩm (CSR) + chỉ mục ngược sản phẩm → phiên; thời điểm kết thúc mỗi phiên (cho trọng số độ mới $\lambda_2$); vị trí nhóm trong phiên (cho $\lambda_1$, $\lambda_3$) | 1, 2, 4 |
| **GRU4Rec** | Chuỗi nhóm dấu thời gian của mỗi phiên dưới dạng chỉ số từ vựng (cắt cửa sổ `51` nhóm); bản đa hành vi nhận thêm mã hành vi của từng sự kiện | 1, 2, 4, 6 |
| **Reranker (Tầng 2)** | Tập ứng viên $\text{Top-100 VSTAN} \cup \text{Top-100 GRU4Rec} \cup \text{sản phẩm trong tiền tố}$; đặc trưng tính từ tiền tố (lặp lại, hành vi, giỏ), danh mục as-of, độ phổ biến và `CoCartGraph` xây trên tập fit; nhãn = sản phẩm ở $g_{t+1}$ (với `strong`: chỉ sản phẩm được thêm giỏ/mua). Cấu hình cuối thêm ba nguồn: GRU4Rec đa hành vi, đồ thị đồng xem (xây trên tập fit) và sản phẩm trong các phiên trước của cùng `visitorid` (chỉ sự kiện trước khi phiên hiện tại bắt đầu) | 2, 3, 5, 6, 7 |
| **Bộ lọc chung `finalize_topk`** | Từ vựng `78.110`, `known_at_ms`, danh sách Popularity Top-2000 để bù | 4, 8 |

**Truy vấn chung cho mọi mô hình:** mỗi cặp nhóm liên tiếp $(g_t, g_{t+1})$ trong một phiên tạo một truy vấn: tiền tố $P_q = (g_1, \dots, g_t)$, đích $G_q$ = các sản phẩm ở $g_{t+1}$. Mọi mô hình được chấm trên đúng cùng tập truy vấn (Test: `70.270` cho `next`, `6.314` cho `strong`), nên chênh lệch điểm chỉ đến từ mô hình.
