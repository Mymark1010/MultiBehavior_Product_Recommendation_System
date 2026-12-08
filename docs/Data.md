# Phân tích Dữ liệu và Quy trình Tiền xử lý Chống rò rỉ (RetailRocket)

Tài liệu này tóm lược đặc trưng dữ liệu **RetailRocket**, định hướng thiết kế từ EDA và toàn bộ pipeline tiền xử lý chống rò rỉ (`NB01–NB04`, `configs/protocol.json` v`1.5.0`).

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
- **Độ thưa & đuôi dài:** Mật độ cặp visitor–item phân biệt chỉ `≈ 0,00065%` (độ thưa `≈ 99,99935%`); `65,8%` sản phẩm có `≤ 5` tương tác → cần kết hợp mô hình láng giềng phiên (`VSTAN`) với mô hình biểu diễn liên tục (`GRU4Rec`).
- **Tương tác lặp lại & đồng thời:** Tỷ lệ mục tiêu lặp lại sản phẩm trong tiền tố đạt `41,01%` (Train), `42,17%` (Validation) và `40,18%` (Test); dữ liệu có `2.143` nhóm chứa nhiều sự kiện cùng dấu thời gian mili-giây (`2.132` nhóm nhiều sản phẩm, `12` nhóm nhiều hành vi) → giữ lặp lại trong tiền tố và lấy *nhóm dấu thời gian* làm đơn vị bước.
- **Lệch phủ thuộc tính:** `49.815` sản phẩm có tương tác trong `events.csv` nhưng không có trong bảng thuộc tính → không loại bỏ, quy ước giữ lại khi thiếu bản ghi `available`.

---

## 3. Quy trình tiền xử lý và chống rò rỉ thời gian (`NB01–NB04`)

1. **Làm sạch & cắt phiên 30 phút (`NB01–NB02`):** Loại `460` bản ghi trùng; gộp sự kiện cùng `visitorid` có khoảng nghỉ `≤ 30` phút thành `1.761.675` phiên và `2.753.015` nhóm dấu thời gian (`timestamp_group`).
2. **Chia tập nguyên phiên 80/10/10 theo thời gian (`NB02`):** Chia theo mốc thời gian tích lũy, **giữ nguyên cả phiên** và loại bỏ `47` phiên (`328` sự kiện) vắt ngang hai mốc cắt biên (`boundary_drop.parquet`).
3. **Thuộc tính *as-of* & thời điểm biết mặt hàng (`NB03`):** Nén bảng thuộc tính thành `2.291.853` bản cập nhật thay đổi thực sự cho `available` và `categoryid`. Tại mọi mốc truy vấn $t$, chỉ tra bản ghi mới nhất có `timestamp ≤ t`; `known_at_ms(i)` là thời điểm sớm nhất item $i$ xuất hiện trong tập fit hoặc bảng thuộc tính.
4. **Từ vựng & tạo mẫu truy vấn `prefix → target` (`NB04`):** Mỗi cặp nhóm liên tiếp $(g_t, g_{t+1})$ trong cùng phiên tạo một truy vấn với tiền tố $P_q = (g_1, \dots, g_t)$ và tập đích $G_q = \{i_e \mid e \in g_{t+1}\}$. Giữ toàn bộ từ vựng tập fit (`212.915` item ở `train`, tăng thêm `11.256` lên `224.171` item khi refit `train + validation`).

### Thống kê phân vùng dữ liệu (`reports/02_session_split/`, `reports/04_samples/`)

| Phân vùng | Số phiên | Số sự kiện | Truy vấn `next` | Truy vấn `strong` | Tỷ lệ đích lặp |
| --- | ---: | ---: | ---: | ---: | ---: |
| Train | `1.396.273` | `2.204.470` | `806.025` | `64.011` | `41,01%` |
| Validation | `182.534` | `275.359` | `92.566` | `8.435` | `42,17%` |
| Test | `182.821` | `275.484` | `92.468` | `7.827` | `40,18%` |
| Bỏ tại biên | `47` | `328` | — | — | — |

---

## 4. Bộ lọc ứng viên thống nhất (`CandidateFilter`) và kiểm định toàn vẹn

Mọi mô hình đều qua chung `finalize_topk()` (`src/rr/data/candidates.py`). Tại thời điểm $t$, ứng viên $i$ hợp lệ khi thỏa cả 3 điều kiện:
1. $i \in \text{Vocab}(\text{tập fit})$
2. $\text{known\_at\_ms}(i) \le t$
3. Trạng thái `available` gần nhất có `timestamp ≤ t` khác `0` (nếu chưa có bản ghi thì giữ lại)

**Quy tắc mẫu số trung thực:** Không loại bỏ truy vấn có mục tiêu OOV hay `available = 0`. Trên từ vựng `train` (`NB04`), tỷ lệ mục tiêu không hợp lệ là **`22,92%`** ở Validation (`5,31%` OOV + `17,62%` `available = 0`; trần hợp lệ `77,08%`) và **`27,42%`** ở Test trước refit (`9,33%` OOV + `18,10%` `available = 0`; trần hợp lệ `72,58%`).

Toàn bộ dữ liệu sau tiền xử lý lưu dưới dạng `20` tệp Parquet trong `data/processed/` và đạt `36/36 PASS` trong `notebooks/kiem_tra_ket_qua_xu_ly.ipynb` cùng `65/65` kiểm thử `pytest`.
