# Đánh giá Thực nghiệm và So sánh với Các Công bố Khoa học trên RetailRocket

> **Trạng thái kiểm định:** Toàn bộ số liệu lấy trực tiếp từ `reports/01_events_clean/` → `reports/10_final/`, `data/processed/results/test_per_query.parquet` và `configs/protocol.json`.
>
> **Kiểm tra tính nhất quán hệ thống:** `11/11` notebook chạy trọn vẹn (`0` lỗi) · `36/36` kiểm định dữ liệu `PASS` · `7/7` báo cáo mô hình `PASS` · `14/14` tệp `frozen.json` khớp 100% giữa diễn tập (`10_final_rehearsal`) và chạy thật (`10_final`) · `65/65` kiểm thử `pytest` `PASS`.

---

## 1. Giao thức đánh giá và kết quả rà soát dữ liệu

### 1.1. Hai bài toán đánh giá và quy tắc mẫu số

- **Bài toán chính (`next`):** Từ tiền tố phiên 30 phút $P_q = (g_1, \dots, g_t)$ (đơn vị là nhóm timestamp `(session_id, timestamp)`), dự đoán danh sách có thứ tự gồm $K = 20$ sản phẩm phân biệt $L_q = (\hat{i}_1, \dots, \hat{i}_{20})$ cho tập sản phẩm ở nhóm kế tiếp $G_q = \{i_e \mid e \in g_{t+1}\}$ (mọi hành vi `view`, `addtocart`, `transaction`).
- **Bài toán hướng mua (`strong`, cho tầng xếp hạng lại):** Tập con các truy vấn có ít nhất một sự kiện `addtocart` hoặc `transaction` ở nhóm kế tiếp $g_{t+1}$, tập đích gồm đúng các sản phẩm thêm giỏ/mua đó (`8.435` query Validation; `7.827` query Test).
- **Bộ lọc ứng viên chung (`CandidateFilter.from_protocol`, `finalize_topk()`):** Mọi mô hình và danh sách dự phòng (Popularity Top-2000) đi qua đúng một bộ lọc tại thời điểm truy vấn $t$:
  1. `itemid ∈ Vocab(fit)` (`212.915` item trên `train`; `224.171` item phân biệt trên `train + validation` khi refit ở NB10);
  2. `known_at_ms <= t` (không dùng sản phẩm chưa từng xuất hiện trước $t$);
  3. Bản ghi `available` gần nhất có `timestamp <= t` khác `0` (nếu chưa có bản ghi thuộc tính thì giữ lại).
- **Quy tắc mẫu số nghiêm ngặt và trần lý thuyết:** Mọi truy vấn có $G_q \neq \emptyset$ đều được giữ trong mẫu số, kể cả khi mọi sản phẩm trong $G_q$ nằm ngoài vocabulary (OOV) hoặc bị lọc do `available = 0` (chắc chắn bị tính `0` điểm). Kết quả rà soát trực tiếp trên các tệp Parquet của dự án cho thấy:

| Phân vùng & Tập fit | Số query | Lượt target | OOV target | Trong vocab nhưng `available = 0` | Tổng lượt target không hợp lệ | Tỷ lệ query có $\ge 1$ target hợp lệ (**Trần `HR@20`**) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Validation** (`fit = train`, NB04–09) | 92.566 | 92.794 | 5,31% | 17,62% | 22,92% | **77,08%** *(tỷ lệ target hợp lệ NB04)* |
| **Test** *(đo trước refit trên vocab `train`, NB04)* | 92.468 | 92.634 | 9,33% | 18,10% | 27,42% | 72,58% *(đo ở NB04 trước refit)* |

> **Ghi chú về refit trên Test (NB10):** Khi chấm Test cuối cùng, Tầng 1 được fit lại trên `train + validation` (`224.171` item, mở rộng `11.256` item so với `212.915` item của `train`). Tuy nhiên, quy tắc mẫu số giữ nguyên toàn bộ `92.468` truy vấn Test (kể cả mọi target OOV và `available = 0`), nên mọi điểm Test (`reports/10_final/metrics.json`) đều được báo cáo trực tiếp dưới trần giao thức khắt khe này thay vì quy đổi sang tập con.

### 1.2. Bốn thang đo tại $K = 20$ (`src/rr/eval/metrics.py`)

Với truy vấn $q$, tập đích $G_q$ (mã sản phẩm gốc, kể cả OOV) và danh sách gợi ý không trùng $L_q = (\hat{i}_1, \dots, \hat{i}_{20})$ (vị trí thiếu đệm `-1`; mọi mô hình đều đạt `short_lists == 0`):

| Thang đo | Công thức cho một truy vấn | Ý nghĩa |
| --- | --- | --- |
| **HR@20** | $\mathbb{I}\big(\lvert L_q \cap G_q\rvert > 0\big)$ | Tỷ lệ truy vấn trúng ít nhất một sản phẩm đúng trong Top-20 |
| **Recall@20** | $\lvert L_q \cap G_q\rvert \,/\, \lvert G_q\rvert$ | Tỷ lệ sản phẩm đúng được phủ (gần trùng HR@20 vì ~99,8% query có $\lvert G_q\rvert = 1$) |
| **MRR@20** | $1 / r_1$ nếu sản phẩm trúng đầu tiên ở hạng $r_1 \le 20$, ngược lại $0$ | Chất lượng xếp hạng vị trí trúng đầu tiên (thước đo phổ biến nhất trong các bài báo RetailRocket) |
| **NDCG@20** *(chính)* | $\text{DCG}/\text{IDCG}$, với $\text{DCG} = \sum_{r=1}^{20} \frac{\mathbb{I}(\hat{i}_r \in G_q)}{\log_2(r+1)}$ | Chất lượng toàn bộ danh sách xếp hạng, chuẩn hóa về $[0; 1]$ |

### 1.3. Lát cắt đánh giá và kiểm định thống kê

- **Các lát cắt báo cáo:** (1) `all` (toàn bộ query); (2) `same_as_last_group` vs `other_queries` (tách phần lặp lại ngay bước liền trước); (3) `repeat_targets` vs `new_targets` (khả năng gợi ý sản phẩm lặp trong phiên so với khám phá sản phẩm mới); (4) `strong_behavior_targets` vs `view_only_targets`; (5) độ dài tiền tố `1`, `2–4`, `5–9`, `10+`; (6) trên bài toán `strong`, tách riêng nhóm đích **chưa nằm trong giỏ** (`cart_targets_not_in_cart`) kèm luật mốc `"gợi ý món đang trong giỏ"`.
- **Paired Bootstrap & `mde_80`:** Tính khoảng tin cậy 95% bằng bootstrap theo query (`1.000` lần lặp); so sánh hai mô hình bằng paired bootstrap trên đúng cùng tập truy vấn. Độ lớn hiệu ứng tối thiểu phát hiện được ở 80% công suất là $\text{mde}_{80} = 2{,}8 \times \text{SE}_{\text{bootstrap}}$; chênh lệch nhỏ hơn mức này được diễn giải là chưa đủ dữ liệu kết luận chắc chắn.

---

## 2. Kết quả trên tập Validation (chọn cấu hình — `92.566` query)

Mọi siêu tham số Tầng 1 được chọn hoàn toàn trên Validation (fit trên `train`); Reranker Tầng 2 đánh giá bằng **2-fold out-of-fold (OOF) theo phiên** trên Validation.

### 2.1. Tổng hợp đầy đủ 4 thang đo trên Validation

| Nhóm | Mô hình / Cấu hình | Bài toán | HR@20 | Recall@20 | MRR@20 | NDCG@20 | Ghi chú chọn cấu hình |
| --- | --- | :---: | ---: | ---: | ---: | ---: | --- |
| Mốc sàn | Popularity (`pop_v1_c1_b1`, đều) | `next` | 0,0132 | 0,0132 | 0,0026 | 0,0049 | Đối chứng trọng số đều |
| Mốc sàn | **Popularity (`pop_v1_c10_b10`)** | `next` | 0,0160 | 0,0159 | 0,0036 | 0,0061 | Chọn làm mốc sàn & fallback Top-2000 |
| Láng giềng | SKNN (`k=200, sample=500`, đều) | `next` | 0,4452 | 0,4449 | 0,2678 | 0,3085 | Tăng trọng số hành vi giảm còn `0,3041` |
| Láng giềng | STAN (`λ₁=1, λ₂=30d, λ₃=0,5`, đều) | `next` | 0,4493 | 0,4490 | 0,2872 | 0,3244 | Suy giảm vị trí & thời gian (`+0,0159`) |
| Láng giềng | **VSTAN (`λ_idf=2`, đều `(1,1,1)`)** | `next` | 0,4491 | 0,4488 | 0,2879 | **0,3249** | Chọn làm mốc kNN (gán trọng số HV giảm còn `0,3219–0,3237`) |
| Chuỗi | GRU4Rec gốc — Cross-Entropy (Log-Q) | `next` | 0,4125 | 0,4121 | 0,2612 | 0,2955 | Dừng tối ưu ở epoch 3 |
| Chuỗi | GRU4Rec đa HV — Cross-Entropy (Log-Q) | `next` | 0,4112 | 0,4108 | 0,2599 | 0,2942 | Dừng tối ưu ở epoch 4 |
| Chuỗi | **GRU4Rec gốc (`bpr-max_official`)** | `next` | **0,4504** | **0,4500** | **0,2904** | **0,3269** | BPR-max vượt CE `+0,0314`; dừng tối ưu ở epoch 2 |
| Chuỗi | GRU4Rec đa hành vi (`bpr-max_official`) | `next` | 0,4475 | 0,4470 | 0,2898 | 0,3257 | Kém gốc `−0,0012 [−0,0018; −0,0005]` |
| Tầng 2 (OOF) | Reranker LightGBM `no_behavior` | `next` | 0,4938 | 0,4935 | 0,3142 | 0,3554 | 148,8 ứng viên/query; độ phủ target `70,36%` |
| Tầng 2 (OOF) | **Reranker LightGBM `behavior_features`** | `next` | **0,4937** | **0,4934** | **0,3160** | **0,3567** | Δ = `+0,0013 [+0,0009; +0,0018]` (`mde_80 = 0,0006`) |
| Hướng mua | Luật mốc: "gợi ý món đang trong giỏ" | `strong` | 0,2573 | 0,2547 | 0,2306 | 0,2348 | `8.435` query strong trên Validation |
| Hướng mua | Mốc Tầng 1: GRU4Rec gốc | `strong` | 0,7451 | 0,7414 | 0,6483 | 0,6690 | Kém VSTAN rõ ở bài toán hướng mua |
| Hướng mua | Mốc Tầng 1: VSTAN (trọng số đều) | `strong` | 0,7635 | 0,7603 | 0,6795 | 0,6978 | Mốc đơn tầng tốt nhất cho `strong` |
| Tầng 2 (OOF) | Reranker LightGBM `no_behavior` | `strong` | 0,7896 | 0,7870 | 0,7085 | 0,7263 | 159,3 ứng viên/query; độ phủ target `90,40%` |
| Tầng 2 (OOF) | **Reranker LightGBM `behavior_features`** | `strong` | **0,7910** | **0,7888** | **0,7196** | **0,7348** | Δ = `+0,0084 [+0,0070; +0,0101]`; riêng `not_in_cart`: `+0,0008 [−0,0004; +0,0019]` |

### 2.2. Tỷ trọng đóng góp đặc trưng (Feature Gain của LightGBM trên Validation)

| Nhóm đặc trưng (số lượng) | Tỷ trọng Gain — `next` | Tỷ trọng Gain — `strong` | Diễn giải cơ chế |
| --- | ---: | ---: | --- |
| **`repeat`** (4 đặc trưng) | **61,2%** | **85,7%** | Chi phối áp đảo: đếm số lần xem lại, độ gần bước cuối (`in_last_group`, `prefix_last_distance`) |
| **`base`** (hạng, `score_gap`, `n_lists`) | **29,0%** | **6,9%** | Kết hợp sức mạnh bổ trợ giữa VSTAN và GRU4Rec gốc |
| **`behavior`** (16 đặc trưng + `CoCartGraph`) | **3,2%** | **5,6%** | Đóng góp khiêm tốn nhưng tạo mức tăng ổn định, rõ hơn ở `strong` |
| **`category`** (`same_category_as_last`) | 3,8% | 0,5% | Hỗ trợ khám phá sản phẩm cùng danh mục trong bài toán `next` |
| **`context`** (độ dài tiền tố) | 2,2% | 0,7% | Điều chỉnh trọng số giữa phiên ngắn và phiên dài |
| **`popularity`** (`pop_all`) | 0,6% | 0,5% | Tác dụng nhỏ khi đã có điểm từ 2 nguồn Tầng 1 |

---

## 3. Kết quả trên tập Test (Phân tích sau kiểm định — `92.468` query)

Toàn bộ mô hình Tầng 1 được fit lại trên `train + validation` (`224.171` item); booster Reranker học trên toàn bộ Validation với số vòng lặp trung bình tối ưu của 2 fold rồi chấm trên Test. Vì tập Test đã được xem trong quá trình phát triển, mọi số liệu mục này được báo cáo là **phân tích sau kiểm định (post-hoc)**.

### 3.1. Bảng tổng hợp đầy đủ 4 thang đo trên Test (Tầng 1 & Tầng 2)

| Bài toán | Mô hình / Cấu hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 | Tỷ lệ query dùng fallback |
| :---: | --- | ---: | ---: | ---: | ---: | ---: |
| `next` | Popularity (`pop_v1_c10_b10`) | 0,0139 | 0,0138 | 0,0041 | 0,0061 `[0,0058; 0,0065]` | 100,00% |
| `next` | VSTAN (trọng số đều `(1,1,1)`) | 0,4238 | 0,4235 | 0,2648 | 0,3013 `[0,2989; 0,3040]` | 26,48% *(10,24% full)* |
| `next` | GRU4Rec gốc (`gru4rec_item`) | 0,4227 | 0,4224 | 0,2668 | 0,3024 `[0,3001; 0,3050]` | 0,22% *(0,02% full)* |
| `next` | GRU4Rec đa hành vi (`gru4rec`) | 0,4208 | 0,4205 | 0,2663 | 0,3015 `[0,2993; 0,3040]` | 0,17% *(0,001% full)* |
| `next` | Reranker LightGBM `no_behavior` | 0,4685 | 0,4683 | 0,2906 | 0,3314 | — *(short_lists = 0)* |
| `next` | **Reranker LightGBM `behavior_features`** | **0,4687** | **0,4686** | **0,2933** | **0,3334** | — *(short_lists = 0)* |
| `strong` | Luật mốc: "gợi ý món đang trong giỏ" | 0,2486 | 0,2463 | 0,2273 | 0,2306 | — |
| `strong` | Mốc Tầng 1: GRU4Rec gốc | 0,7299 | 0,7271 | 0,6335 | 0,6544 | — |
| `strong` | Mốc Tầng 1: VSTAN (trọng số đều) | 0,7472 | 0,7442 | 0,6639 | 0,6820 | — |
| `strong` | Reranker LightGBM `no_behavior` | 0,7827 | 0,7806 | 0,7000 | 0,7181 | — |
| `strong` | **Reranker LightGBM `behavior_features`** | **0,7845** | **0,7828** | **0,7121** | **0,7275** | — |

> **Hai nhận xét quan trọng từ bảng tổng hợp:**
> 1. **Tính bổ trợ rõ rệt giữa VSTAN và GRU4Rec:** Dù `VSTAN` (`0,3013`) và `GRU4Rec gốc` (`0,3024`) gần như ngang nhau trên tổng thể, `VSTAN` phải fallback trên tới `26,48%` truy vấn (`10,24%` fallback hoàn toàn do tiền tố không có láng giềng), trong khi `GRU4Rec gốc` chỉ fallback `0,22%`. Ngược lại, `VSTAN` vượt trội trên nhóm đích có ý định mua (`0,6820` vs `0,6544`). Đây là lý do tầng Reranker hợp nhất hai nguồn tạo bước nhảy lớn **`+0,029` đến `+0,031`** trên `next` và **`+0,036` đến `+0,045`** trên `strong`.
> 2. **Nguyên nhân điểm Test thấp hơn Validation (`~−0,023` đến `−0,025` trên `next`) chủ yếu do dịch chuyển phân bố thành phần query:** Trên tập Test, tỷ trọng các truy vấn trùng nhóm tương tác cuối (`same_as_last_group`) và tỷ lệ lượt target đủ điều kiện lọc (`NB04`: `72,58%` trên vocab `train` so với `77,08%` ở Validation) đều thấp hơn tập Validation, trong khi nhóm query không lặp chỉ đạt quanh `0,17–0,20` NDCG@20 so với `0,63–0,66` ở nhóm lặp nhóm cuối.

### 3.2. Phân rã chi tiết theo lát cắt hành vi, lặp/mới và độ dài tiền tố (Test, NDCG@20)

| Mô hình (Test — `next`) | Toàn bộ (`92.468`) | Trùng nhóm cuối (`26.542`) | Không trùng nhóm cuối (`65.926`) | Target lặp (`37.114`) | Target mới (`55.381`) | Target giỏ/mua (`7.827`) | Target chỉ xem (`84.641`) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Popularity | 0,0061 | 0,0088 | 0,0051 | 0,0093 | 0,0040 | 0,0133 | 0,0055 |
| VSTAN | 0,3013 | 0,6289 | 0,1694 | 0,5634 | 0,1256 | 0,6820 | 0,2661 |
| GRU4Rec gốc | 0,3024 | 0,6298 | 0,1705 | 0,5578 | 0,1312 | 0,6544 | 0,2698 |
| GRU4Rec đa hành vi | 0,3015 | 0,6217 | 0,1726 | 0,5571 | 0,1302 | 0,6465 | 0,2696 |
| Reranker `no_behavior` | 0,3314 | **0,6598** | 0,1991 | 0,6094 | 0,1450 | 0,6978 | 0,2975 |
| **Reranker `behavior_features`** | **0,3334** | 0,6576 | **0,2029** | **0,6129** | **0,1461** | **0,7073** | **0,2988** |

**Theo độ dài tiền tố (số nhóm timestamp, Test — NDCG@20):**

| Mô hình / Bài toán | Prefix = `1` (`37.864` / `2.313`) | Prefix `2–4` (`30.962` / `2.694`) | Prefix `5–9` (`11.778` / `1.261`) | Prefix `10+` (`11.864` / `1.559`) |
| --- | ---: | ---: | ---: | ---: |
| VSTAN (`next`) | 0,3115 | 0,3222 | 0,2955 | 0,2200 |
| GRU4Rec gốc (`next`) | 0,3259 | 0,3207 | 0,2770 | 0,2047 |
| Reranker `no_behavior` (`next`) | 0,3476 | 0,3483 | 0,3194 | 0,2472 |
| **Reranker `behavior_features` (`next`)** | **0,3478** | **0,3507** | **0,3247** | **0,2509** |
| Reranker `no_behavior` (`strong`) | 0,7796 | 0,7422 | 0,6884 | 0,6094 |
| **Reranker `behavior_features` (`strong`)** | **0,7801** | **0,7464** | **0,7069** | **0,6336** |

> **Quy luật nổi bật theo độ dài phiên:** Ở `prefix = 1`, đặc trưng hành vi gần như chưa tạo chênh lệch (`+0,0002` ở `next`, `+0,0005` ở `strong`), nhưng khi phiên dài hơn (`5–9` và `10+` nhóm), lợi ích của đặc trưng hành vi tăng rõ rệt (`+0,0053` ở `next` `5–9`; **`+0,0185`** ở `strong` `5–9` và **`+0,0242`** ở `strong` `10+`).

**Phân rã mục tiêu lặp vs mới ở bài toán hướng mua `strong` (Test, `7.827` query):**
- Trên `repeat_targets` (`6.442` query — chiếm **82,3%** bài toán `strong`): `behavior_features` đạt `HR@20 = 0,8957`, `MRR@20 = 0,8506`, `NDCG@20 = 0,8607` (so với `no_behavior`: `0,8506`).
- Trên `new_targets` (`1.410` query — món khách chưa từng chạm trong phiên nhưng sẽ thêm giỏ/mua): `behavior_features` đạt `HR@20 = 0,2702`, `MRR@20 = 0,0683`, `NDCG@20 = 0,1131` (tăng **`+0,0071`** so với `no_behavior` `0,1059`).

### 3.3. Kiểm định RQ1 — Đóng góp của tín hiệu đa hành vi (Paired Bootstrap 95% CI)

| So sánh · Bài toán · Lát cắt | Validation — Δ `[CI 95%]` (`mde_80`) | Test — Δ `[CI 95%]` (`mde_80`) | Kết luận |
| --- | --- | --- | --- |
| **GRU4Rec (`gru4rec − gru4rec_item`) · `all`** | −0,0012 `[−0,0018; −0,0005]` (`0,0010`) | **−0,0008** `[−0,0016; −0,0001]` (`0,0010`) | Âm trên cả Val & Test (không giúp ích) |
| GRU4Rec · `other_queries` | +0,0007 `[−0,0002; +0,0016]` (`0,0013`) | +0,0021 `[+0,0012; +0,0029]` (`0,0012`) | Không nhất quán giữa Val (cắt 0) và Test |
| GRU4Rec · `strong_behavior_targets` | −0,0045 `[−0,0074; −0,0017]` (`0,0040`) | **−0,0079** `[−0,0107; −0,0048]` (`0,0041`) | Giảm mạnh rõ rệt ở chính nhóm hướng mua |
| GRU4Rec · `new_targets` | −0,0015 `[−0,0023; −0,0007]` (`0,0012`) | −0,0010 `[−0,0018; −0,0001]` (`0,0012`) | Âm trên cả Val & Test |
| **Reranker (`beh − no_beh`) · `next` · `all`** | **+0,0013** `[+0,0009; +0,0018]` (`0,0006`) | **+0,0021** `[+0,0017; +0,0025]` (`0,0006`) | Dương rõ rệt, vượt `mde_80` (~`+0,6%`) |
| **Reranker (`beh − no_beh`) · `strong` · `all`** | **+0,0084** `[+0,0070; +0,0101]` (`0,0022`) | **+0,0094** `[+0,0079; +0,0110]` (`0,0023`) | Dương rõ rệt, vượt `mde_80` (~`+1,3%`) |
| **Reranker (`beh − no_beh`) · `strong` · `cart_targets_not_in_cart`** | +0,0008 `[−0,0004; +0,0019]` (`0,0017`) | **+0,0022** `[+0,0012; +0,0034]` (`0,0016`) | Dương nhỏ trên Test; chưa đủ dữ liệu kết luận trên Val |

### 3.4. Kiểm định RQ2 — Đóng góp của thứ tự trong phiên (Ablation xáo trộn)

| Phép đối chứng (NDCG@20) | Validation — `gru4rec_item` | Validation — `gru4rec` | Test — `gru4rec_item` | Test — `gru4rec` |
| --- | --- | --- | --- | --- |
| Đúng thứ tự − xáo trộn toàn bộ (`all`) | +0,0231 `[+0,0220; +0,0243]` | +0,0221 `[+0,0210; +0,0232]` | **+0,0211** `[+0,0200; +0,0221]` | **+0,0199** `[+0,0189; +0,0209]` |
| Đúng thứ tự − xáo trộn trừ nhóm cuối (`all`) | +0,0027 `[+0,0022; +0,0032]` | +0,0030 `[+0,0025; +0,0035]` | **+0,0027** `[+0,0022; +0,0032]` | **+0,0029** `[+0,0024; +0,0034]` |
| Đúng thứ tự − xáo trộn toàn bộ (`other_queries`) | +0,0050 `[+0,0040; +0,0060]` | +0,0060 `[+0,0050; +0,0070]` | +0,0029 `[+0,0020; +0,0039]` | +0,0045 `[+0,0035; +0,0055]` |
| Đúng thứ tự − xáo trộn trừ nhóm cuối (`other_queries`) | +0,0039 `[+0,0032; +0,0046]` | +0,0039 `[+0,0033; +0,0046]` | +0,0035 `[+0,0029; +0,0040]` | +0,0034 `[+0,0027; +0,0040]` |

> **Kết luận RQ2:** Khoảng **85–88%** lợi ích của thứ tự trên toàn bộ truy vấn đến từ việc biết **nhóm tương tác cuối cùng** (`+0,0211` giảm xuống còn `+0,0027` khi giữ nguyên nhóm cuối). Thứ tự phần tiền tố trước đó chỉ thêm xấp xỉ `+0,0027` đến `+0,0035`.

---

## 4. So sánh trực tiếp kết quả dự án với các nghiên cứu đã công bố trên cùng bộ dữ liệu RetailRocket và cùng phương pháp

Các nghiên cứu trên **RetailRocket** khác nhau mạnh về tiền xử lý (lọc item hiếm, lọc phiên ngắn, gộp lặp liên tiếp, bỏ item mới ở Test, lọc hàng hết `available = 0`, độ dài cửa sổ Test). Vì giữ nguyên mẫu số nghiêm ngặt (không quy đổi số liệu sang tập con sau refit), mục này trình bày: **(4.1) bảng đặt cạnh kết quả gốc của dự án và các công bố chuẩn**, **(4.2) sơ đồ ánh xạ & bảng đối chiếu giao thức**, **(4.3) bảng số liệu gốc và các bảng công bố đối chiếu**, **(4.4) giải thích cơ chế chênh lệch giao thức**, và **(4.5) tổng kết vị thế hiện tại của dự án**.

> **Minh bạch nguồn số liệu công bố:** Mọi con số công bố trong mục 4 đều được đọc trực tiếp từ văn bản bài báo (arXiv hoặc PMLR), có ghi rõ số bảng và mã định danh (DOI / arXiv / PMLR). Riêng **HySAR** (Bauer & Jannach, 2023) chỉ đọc được phần tóm tắt (toàn văn bị giới hạn truy cập), nên chỉ dùng ở mức tham chiếu định tính.

### 4.1. Bảng so sánh theo từng phương pháp (Cùng dữ liệu RetailRocket — `@20`, đặt cạnh khác biệt giao thức)

| Phương pháp / Mô hình | Kết quả đạt được trong dự án (Giao thức gốc — giữ OOV & `available = 0`) | Kết quả đã công bố trên RetailRocket *(giao thức lọc item hiếm, bỏ OOV, không lọc `available = 0`)* | Nhận xét & đánh giá vị thế |
| --- | --- | --- | --- |
| **SKNN** | Val (`92.566` q): `HR 0,4452` / `MRR 0,2678` (`NDCG 0,3085`) | • **Ludewig & Jannach (2018)** *(Table 16)*: `HR 0,583 / MRR 0,337`<br>• **Ludewig et al. (2021)** *(Table 6)*: `HR 0,5788 / MRR 0,3370` | Phản ánh đúng vị thế mô hình láng giềng cơ sở; chênh lệch mức tuyệt đối do giao thức dự án giữ nguyên `22,92%` lượt target không hợp lệ ở Val. |
| **STAN** | Val (`92.566` q): `HR 0,4493` / `MRR 0,2872` (`NDCG 0,3244`) | • **Ludewig et al. (2021)** *(Table 6)*: `HR 0,5938 / MRR 0,3638`<br>• **Choi et al. (2021)** *(Table 2)*: `HR 0,5938 / MRR 0,3638`<br>• **Latifi et al. (2021)** *(Table 3, user ≥ 3 phiên)*: `HR 0,6747 / MRR 0,4411`<br>• **Shehzad & Jannach (2024)** *(Table 4, không so ngang)*: `0,931 / 0,548` | Vượt SKNN trên cả HR và MRR đúng như quy luật ghi nhận trong Ludewig et al. (2021). |
| **VSTAN** | Test (`92.468` q): `HR 0,4238` / `MRR 0,2648` (`NDCG 0,3013`)<br>Val: `0,4491 / 0,2879` (`0,3249`) | • **Ludewig et al. (2021)** *(Table 6)*: `HR 0,5932 / MRR 0,3636`<br>• **Latifi et al. (2021)** *(Table 3)*: `HR 0,6745 / MRR 0,4397`<br>• **Shehzad & Jannach (2024)** *(Table 4, không so ngang)*: `0,980 / 0,631` | Giữ đúng thứ hạng nội bộ `VSTAN ≈ STAN > SKNN` phù hợp văn liệu chuẩn. |
| **GRU4Rec gốc** *(BPR-max)* | Test: `HR 0,4227` / `MRR 0,2668` (`NDCG 0,3024`)<br>Val: `0,4504 / 0,2904` *(CE: `0,4125 / 0,2612`)* | • **Ludewig & Jannach (2018)** *(Table 16, bản cũ)*: `0,480 / 0,243`<br>• **Ludewig et al. (2021)** *(Table 6, còn lặp)*: `0,5669 / 0,3237`<br>• **Hidasi & Czapp (2023a)** *(Table 3, **gộp lặp**, 1h, 7d)*:<br>&nbsp;&nbsp;– Chính thức BPR-max: **`0,5187 / 0,2131`** *(repo `0,5182/0,2175`)*<br>&nbsp;&nbsp;– Chính thức CE: `0,4953 / 0,2012`<br>&nbsp;&nbsp;– Bên thứ 3 tốt nhất: `0,4639 / 0,1773` | Cài đặt chuẩn Hidasi & Czapp giúp GRU4Rec theo kịp VSTAN trên cả Val lẫn Test (thậm chí nhỉnh MRR). BPR-max vượt CE `+0,0314` NDCG trên Val, cùng chiều với Hidasi & Czapp (2023a). |
| **Reranker 2 tầng — `next`** *(LightGBM trên VSTAN + GRU gốc + 29 ĐT)* | Test `behavior_features`: **`HR 0,4687` / `MRR 0,2933`** (`NDCG 0,3334`)<br>Val OOF: `0,4937 / 0,3160` (`0,3567`) | Các mốc tham khảo kiến trúc tương đồng / đơn tầng:<br>• **Ludewig et al. (2021)** (`STAN`): `0,5938 / 0,3638`<br>• **Choi et al. (2021)** (`SLIST`, Table 2): `0,6020 / 0,3512`<br>• **HySAR** *(Bauer & Jannach 2023)*: ensemble GBM trên mô hình session-based *(chỉ kiểm tóm tắt)* | Tạo bước nhảy lớn nhất trong toàn dự án (`+10,7%` NDCG@20 và `+10,8%` MRR@20 so với VSTAN ngay trên mẫu số khắt khe). |
| **Hướng mua đa hành vi — `strong`** *(addtocart / transaction)* | Test (`7.827` q theo thời gian):<br>• **Reranker `beh_feat`:** **`HR 0,7845` / `NDCG 0,7275`**<br>&nbsp;&nbsp;*(lặp: `0,8957/0,8607`; mới: `0,2702/0,1131`)*<br>• VSTAN: `0,7472 / 0,6820`<br>• GRU4Rec gốc: `0,7299 / 0,6544` | **MB-GRL** *(Qin et al., ACML 2023/2024, Table 2 — chia ngẫu nhiên 8:1:1, đích `addtocart`, không tách lặp)*:<br>• **MB-GRL ("Purchase"):** `HR 0,767 / NDCG 0,611`<br>• SR-GNN: `0,488 / 0,385`<br>• MGNN-SPred: `0,360 / 0,210`<br>• GRU4Rec: `0,346 / 0,260` | Khác giao thức nên không so ngang trực tiếp, nhưng Reranker dự án đạt `HR 0,7845 / NDCG 0,7275` ngay trên **chia thời gian chặt hơn**, đồng thời làm rõ nhóm target lặp (`0,8607`) vs đích mới (`0,1131`). |

---

### 4.2. Sơ đồ ánh xạ phương pháp & bảng đối chiếu giao thức thực nghiệm

```mermaid
flowchart LR
    subgraph PROJ["Xử lý dữ liệu & Phương pháp của Dự án (Data.md & Phương pháp.md)"]
        P0["Tiền xử lý & Chống rò rỉ (NB01-04)\nPhiên 30' | Nhóm timestamp | 80/10/10 nguyên phiên\nAs-of metadata | Giữ OOV & available=0 | Tách lặp/mới"]
        P1["Tầng 1a: Popularity & Fallback (NB05)\npop_v1_c10_b10 (w = 1, 10, 10) + Top-2000"]
        P2["Tầng 1b: Họ Session-KNN (NB06)\nSKNN -> STAN -> VSTAN (CSR, trọng số đều)"]
        P3["Tầng 1c: Mô hình chuỗi Neural (NB07-08)\nGRU4Rec gốc vs GRU4Rec đa HV\nConstrained Emb + BPR-max"]
        P4["Tầng 2: Reranker LightGBM (NB09-10)\nHợp VSTAN + GRU gốc + CoCartGraph\n29 ĐT | 2-fold OOF | next & strong"]
    end

    subgraph LIT["Phương pháp & chuẩn đối chiếu tương đương trong văn liệu"]
        L0["Chuẩn đánh giá ngoại tuyến & chống rò rỉ\nHidasi & Czapp (RecSys 2023b, arXiv:2307.14951)\nLudewig & Jannach (UMUAI 2018, arXiv:1803.09587)"]
        L1["Mốc phổ biến toàn cục (POP / S-POP)\nLudewig & Jannach (UMUAI 2018)\nLudewig et al. (UMUAI 2021)"]
        L2["Láng giềng theo phiên & Mô hình tuyến tính\nGarg et al. (SIGIR 2019 — STAN)\nLudewig et al. (UMUAI 2021 — VSTAN, Table 6)\nChoi et al. (WWW 2021 — SLIST, Table 2)\nLatifi et al. (InfoSci 2021, Table 3)\nShehzad & Jannach (ECIR 2024, Table 4)"]
        L3["Mô hình chuỗi RNN / GNN & Đa hành vi tầng 1\nHidasi et al. (ICLR 2016; CIKM 2018 — BPR-max)\nHidasi & Czapp (RecSys 2023a — Official GRU4Rec, Table 3-7)\nSR-GNN (Wu et al., AAAI 2019)\nMGNN-SPred (WWW 2020) | MB-GRL (ACML 2023, Table 2)"]
        L4["Xếp hạng lại 2 tầng dựa trên GBM & đặc trưng\nHySAR (Bauer & Jannach, UMUAI 2023 — chỉ kiểm tóm tắt)\nLambdaMART (Burges 2010) + LightGBM (Ke et al. 2017)"]
    end

    P0 -.->|"Chặt hơn về OOV, avail=0 & tách lặp/mới"| L0
    P1 -.->|"Cùng vai trò mốc sàn & fallback"| L1
    P2 -.->|"Khớp thứ hạng VSTAN ≈ STAN > SKNN"| L2
    P3 -.->|"Khớp BPR-max > CE; GRU ngang VSTAN"| L3
    P4 -.->|"Cùng hướng ensemble GBM 2 tầng"| L4
```

| Công bố | Dữ liệu & sự kiện | Phiên | Lọc | Lặp liên tiếp | Chia tập & cửa sổ Test | Item mới ở Test | Thang đo |
| --- | --- | --- | --- | --- | --- | --- | --- |
| **Dự án này** | Cả 3 hành vi; đơn vị là nhóm timestamp | 30 phút | **Không lọc item hiếm**; phiên ≥ 2 nhóm | **Giữ** (báo cáo tách `same_as_last_group` / `other_queries`) | Theo thời gian, cả phiên 80/10/10; **Test 15,4 ngày cuối**, fit lại trên `train + validation` | **Giữ trong mẫu số (0 điểm)**; thêm lọc `available = 0` | HR, Recall, MRR, **NDCG@20**; paired bootstrap 95% |
| **Ludewig & Jannach (UMUAI 2018)** — RETAILR | Sự kiện xem (*"only considered the item view events"*) | Ngưỡng nghỉ (*"e.g., 30 minutes"*) | Không nêu rõ trong văn bản | Không nêu | 5 lát trượt, mỗi lát **25 ngày train + 2 ngày test**; 212.182 sự kiện, 59.962 phiên, 31.968 item mỗi lát | Không nêu | HR@20, MRR@20 (next-item, tiết lộ dần) |
| **Ludewig et al. (UMUAI 2021)** — RETAIL | Không nêu loại sự kiện (~210k sự kiện, 60k phiên, 32k item mỗi lát) | Không nêu | Bỏ phiên dài 1, **bỏ item < 5 lần** | **Giữ** (*"Multiple interactions with the same item in one session were kept"*) | 5 lát, **2 ngày test cuối** mỗi lát; tune theo MRR@20 | **Bỏ** (*"only considered items in the test split that appeared at least once in the training data"*) | HR@20, MRR@20; P/R/MAP@20 |
| **Choi et al. (WWW 2021, SLIST)** — RR | Dùng lại dữ liệu của Ludewig (Table 1: 212.182 sự kiện, 59.962 phiên, 31.968 item) | — | Bỏ phiên dài 1, item < 5 lần | — | 5 lát; siêu tham số mốc lấy từ Ludewig | — | HR@20, MRR@20, R@20, MAP@20 |
| **Latifi et al. (InfoSci 2021)** — RETAIL, *session-aware* | Không nêu loại sự kiện | 30 phút | Bỏ item < 5 lần trong lát, phiên dài 1, **user < 3 phiên** (mỗi lát còn 1.400 user, 7.198 phiên) | Giữ | 5 lát; **phiên cuối của mỗi user** làm Test | Bỏ | HR@20, MRR@20; P/R/MAP@20 |
| **Hidasi & Czapp (RecSys 2023a)** | **Chỉ `view`** | **1 giờ** | Lọc lặp đến khi ổn định: bỏ phiên < 2 và item < 5 lần | **Gộp** (*"only the first occurrence is kept"*) | Test = phiên bắt đầu trong **7 ngày cuối**; train 750.832 sự kiện / 131 ngày | **Bỏ khi chấm** | Recall@20 (= HR@20), MRR@20 |
| **Shehzad & Jannach (ECIR 2024)** — RETAIL | Không nêu | Không nêu | Bỏ phiên dài 1, item < 5 lần, item Test không có trong train | Không nêu | Một lần chia; **ngày cuối** làm Test; 1.045.413 click, 304.902 phiên, 44.540 item | Bỏ | HR@10/20, MRR@10/20 |
| **Qin et al. (ACML 2023, PMLR 222 — MB-GRL)** | `view` = click, `addtocart` = purchase; **bỏ `transaction`** | Không nêu | Bỏ phiên < 3, item < 3 lần | Không nêu | **Chia ngẫu nhiên** 8:1:1 (không theo thời gian) | Không nêu | HR, NDCG@5/10/20 cho đích click và purchase |
| **Bauer & Jannach (UMUAI 2023, HySAR)** | *Chưa kiểm được toàn văn* | — | — | — | — | — | Tóm tắt: ensemble GBM trên điểm của các mô hình session-based + đặc trưng phụ |

---

### 4.3. Bảng tổng hợp kết quả gốc và các benchmark đối chiếu (`@20`)

#### A. Kết quả dự án trên giao thức chính (`Validation` & `Test`)

| Mô hình / Bài toán | Validation — MRR@20 / HR@20 / NDCG@20 | Test (`92.468` q) — MRR@20 / HR@20 / NDCG@20 |
| --- | --- | --- |
| Popularity | 0,0036 / 0,0160 / 0,0061 | 0,0041 / 0,0139 / 0,0061 |
| SKNN | 0,2678 / 0,4452 / 0,3085 | — |
| STAN | 0,2872 / 0,4493 / 0,3244 | — |
| **VSTAN** | 0,2879 / 0,4491 / 0,3249 | 0,2648 / 0,4238 / 0,3013 |
| **GRU4Rec gốc** | 0,2904 / 0,4504 / 0,3269 | 0,2668 / 0,4227 / 0,3024 |
| GRU4Rec đa hành vi | 0,2898 / 0,4475 / 0,3257 | 0,2663 / 0,4208 / 0,3015 |
| **Reranker `behavior_features` (`next`)** | 0,3160 / 0,4937 / 0,3567 | **0,2933 / 0,4687 / 0,3334** |
| **Reranker `behavior_features` (`strong`)** | 0,7196 / 0,7910 / 0,7348 | **0,7121 / 0,7845 / 0,7275** *(lặp: `0,8506 / 0,8957 / 0,8607`; mới: `0,0683 / 0,2702 / 0,1131`)* |

#### B. Benchmark session-based / session-aware độc lập trên RetailRocket (HR@20 / MRR@20)

| Công bố (bảng) | Giao thức tóm tắt | Mô hình | Loại | HR@20 | MRR@20 | Ghi chú |
| --- | --- | --- | :---: | ---: | ---: | --- |
| **Ludewig & Jannach 2018** (Table 16, RETAILROCKET) | 5 lát × (25 ngày train + 2 ngày test) | **S-SKNN** | kNN | **0,591** | **0,345** | Đứng đầu cả hai thang đo |
| | | S-KNN / V-SKNN | kNN | 0,583 / 0,573 | 0,337 / 0,338 | |
| | | GRU4Rec | RNN | 0,480 | 0,243 | Bản GRU4Rec năm 2016–2017 |
| | | AR / SR / BPR-MF | Luật / MF | 0,439 / 0,419 / 0,357 | 0,241 / 0,245 / 0,303 | |
| **Ludewig et al. 2021** (Table 6, RETAIL) | 5 lát × 2 ngày test; bỏ item < 5, bỏ item mới; giữ lặp | **STAN** | kNN | **0,5938** | **0,3638** | 4 vị trí đầu đều là kNN |
| | | VSTAN | kNN | 0,5932 | 0,3636 | |
| | | SKNN / V-SKNN | kNN | 0,5788 / 0,5745 | 0,3370 / 0,3395 | |
| | | GRU4Rec / NARM | RNN | 0,5669 / 0,5549 | 0,3237 / 0,3196 | GRU4Rec có HR@20 cao nhất nhóm neural |
| | | SR-GNN / STAMP / SR | GNN / Att / Luật | 0,4998 / 0,4620 / 0,4174 | 0,3252 / 0,2527 / 0,2453 | SR-GNN có MRR@20 cao nhất nhóm neural |
| **Choi et al. 2021** (Table 2, RR) | Dữ liệu của Ludewig, 5 lát | **SLIST** / SLIS | Tuyến tính | **0,6020** / 0,5983 | 0,3512 / 0,3583 | SLIST đạt HR@20 cao nhất; MRR kém STAN 1,5% |
| | | STAN / GRU4Rec+ / SR-GNN | kNN / RNN / GNN | 0,5938 / 0,5669 / 0,5433 | **0,3638** / 0,3237 / 0,3066 | |
| **Latifi et al. 2021** (Table 3, RETAIL, session-aware) | Phiên cuối mỗi user làm Test; user ≥ 3 phiên | **VSTAN_EBR** / STAN_ER | kNN session-aware | **0,7062** / 0,7043 | **0,4432** / 0,4411 | kNN dẫn đầu các mô hình neural session-aware |
| | | STAN / VSTAN | kNN | 0,6747 / 0,6745 | 0,4411 / 0,4397 | |
| | | GRU4Rec_R / GRU4Rec | RNN | 0,6417 / 0,6172 | 0,4305 / 0,4196 | |
| | | HGRU4Rec / NCSF / SHAN | Neural session-aware | 0,5165 / 0,5042 / 0,4498 | 0,3296 / 0,3120 / 0,2673 | |
| **Hidasi & Czapp 2023a** (Table 3–7) | Chỉ `view`, phiên 1 giờ, **gộp lặp liên tiếp**, item ≥ 5, Test 7 ngày | **GRU4Rec chính thức (BPR-max)** | RNN | **0,5187** | **0,2131** | Repo chính thức: `0,5182 / 0,2175` |
| | | GRU4Rec chính thức (CE) | RNN | 0,4953 | 0,2012 | |
| | | Bên thứ 3 tốt nhất / tệ nhất | RNN | 0,4639 / 0,0439 | 0,1773 / 0,0212 | Thấp hơn 11–91% so với bản chính thức |
| **Shehzad & Jannach 2024** (Table 4, RETAIL) | Ngày cuối làm Test; bỏ item < 5, bỏ item mới | **VSTAN** / SFSKNN / STAN | kNN | **0,980** / 0,980 / 0,931 | **0,631** / 0,603 / 0,548 | Mức HR cao bất thường ⇒ **không dùng so số** |
| | | SR-GNN / COTREC / TAGNN / GCE-GNN | GNN | 0,931 / 0,861 / 0,882 / 0,678 | 0,631 / 0,556 / 0,545 / 0,429 | GNN gần đây không vượt mốc kNN đơn giản |

#### C. Công bố đa hành vi trên RetailRocket

| Công bố | Thiết lập | Kết quả công bố (Table 2, `@20`) | Đối chiếu với dự án |
| --- | --- | --- | --- |
| **MB-GRL** (Qin et al., ACML 2023, PMLR 222) | GNN + DQN; `view` = click, `addtocart` = purchase, bỏ `transaction`; bỏ phiên < 3 và item < 3; **chia ngẫu nhiên 8:1:1** | **Purchase:** MB-GRL `0,767 / 0,611`; GRU4Rec `0,346 / 0,260`; SR-GNN `0,488 / 0,385`; MGNN-SPred `0,360 / 0,210`. **Click:** MB-GRL `0,550 / 0,384`; GRU4Rec `0,253 / 0,170`; SR-GNN `0,343 / 0,274` | **Không so ngang trực tiếp** (chia ngẫu nhiên, bỏ `transaction`, không lọc hết hàng). Định tính cùng chiều: tín hiệu hành vi giúp ở đích hướng mua nhiều hơn đích xem. Dự án làm rõ phần mà MB-GRL không tách: 82,3% query `strong` là lặp (`NDCG = 0,8607`), còn đích mới chỉ đạt `0,1131`. |
| **HySAR** (Bauer & Jannach, UMUAI 2023, DOI `10.1007/s11257-023-09379-6`) | Theo tóm tắt: ensemble GBM trên các mô hình session-based/session-aware kèm đặc trưng phụ | Tóm tắt báo mức tăng hiệu năng đáng kể; **chưa kiểm được** bảng số & thiết lập chi tiết trên RetailRocket | Cùng hướng kiến trúc hai tầng với Reranker LightGBM của dự án; chỉ dùng tham chiếu định tính. |

---

### 4.4. Giải thích cơ chế chênh lệch giao thức giữa dự án và các công bố

1. **Target OOV và hết hàng nằm trong mẫu số (nguyên nhân lớn nhất):** Khác với các nghiên cứu loại bỏ item hiếm (`< 5`), loại item mới chưa có trong `train` và không lọc `available = 0`, dự án giữ nguyên toàn bộ truy vấn trong mẫu số (`22,92%` lượt target không hợp lệ ở Validation trên vocab `train`; `27,42%` ở Test trước refit theo NB04). Khi đánh giá trên đúng phần còn lại (`~73–77%` query), thang đo thô của dự án tự nhiên thấp hơn một hệ số tỷ lệ so với các bài báo lọc sạch OOV.
2. **Lặp liên tiếp quyết định lớn tới MRR:** `Hidasi & Czapp (2023a)` gộp lượt xem trùng liên tiếp nên MRR@20 đạt `0,20–0,21`, thấp hơn hẳn các bài giữ lặp (`0,32–0,36` trong *Ludewig et al., 2021*). Trong dự án, tách lát cắt cho thấy `GRU4Rec gốc` đạt `0,6298` NDCG trên nhóm trùng nhóm cuối (`26.542` q) so với `0,1705` trên nhóm không trùng (`65.926` q).
3. **Hàm mất mát khớp bản chính thức:** BPR-max vượt Cross-Entropy `+0,0314` NDCG@20 và `+0,0380` HR@20 trên Validation, cùng chiều với kết quả chính thức của `Hidasi & Czapp (2023a)` (`0,5187` vs `0,4953`).
4. **Cơ chế bất thường trên một số bài báo gần đây:** Mức `HR@20 = 0,93–0,98` ở `Shehzad & Jannach (2024)` gắn với một bản dữ liệu RetailRocket khác biệt (`1,05M` click, `305k` phiên, 1 ngày Test cuối), nên bảng 4.1 ghi nhận rõ là không so ngang.

### 4.5. Những điểm đồng thuận, khác biệt và vị thế hiện tại của dự án

1. **Họ láng giềng `VSTAN ≈ STAN > SKNN`** khớp hoàn toàn với *Garg et al. (2019)*, *Ludewig et al. (2021)* và *Latifi et al. (2021)*.
2. **GRU4Rec gốc ngang VSTAN (khác văn liệu cũ):** Trong *Ludewig (2018/2021)* và *Latifi (2021)*, kNN vượt GRU4Rec khá rõ, còn trong dự án GRU4Rec gốc (`0,3024` NDCG / `0,2668` MRR) ngang VSTAN (`0,3013` / `0,2648`) trên Test, phản ánh hiệu quả khi cài đặt đủ bộ tính năng bản chính thức (*Hidasi & Czapp, 2023a*).
3. **Đưa hành vi trực tiếp vào Tầng 1 không giúp ích:** Cộng embedding hành vi vào GRU4Rec làm giảm nhẹ tổng thể (`−0,0008` Test, `−0,0012` Val) và giảm mạnh ở đích hướng mua (`−0,0079`); tăng trọng số hành vi ở VSTAN cũng giảm điểm Validation (`0,3249 → 0,3237`).
4. **Tầng xếp hạng lại (LightGBM Reranker) là điểm bứt phá lớn nhất:** Tăng **`+0,031` NDCG@20** (`+10,7%` NDCG, `+10,8%` MRR so với VSTAN) ở `next` và **`+0,045`** ở `strong`. Đây cũng là tầng duy nhất mà đặc trưng hành vi mang lại mức tăng dương rõ ràng và vượt `mde_80`.
5. **Mức độ hoàn thiện hiện tại:** Dự án đã hoàn tất trọn vẹn chuỗi 5 trụ cột nghiên cứu (tiền xử lý as-of chống rò rỉ, kNN, GRU4Rec chuẩn, Reranker 2 tầng, kiểm định bootstrap & tái lập SHA-256/tests); phần mở rộng còn lại là đa bộ dữ liệu, GNN/RepeatNet và A/B test trực tuyến.

---

## 5. Tổng hợp câu trả lời cho hai câu hỏi nghiên cứu

1. **RQ1 — Trong mô hình chuỗi (Tầng 1):** Cộng trực tiếp embedding hành vi vào đầu vào GRU4Rec **không giúp ích** trên tổng thể (`−0,0008 [−0,0016; −0,0001]` trên Test; `−0,0012` trên Validation) và làm giảm rõ nhất ở chính nhóm đích hướng mua (`−0,0079`). Tương tự, gán trọng số hành vi cao hơn ở VSTAN làm giảm điểm Validation.
2. **RQ1 — Trong tầng xếp hạng lại (Tầng 2):** Đặc trưng hành vi tăng điểm rõ ràng và vượt `mde_80`: `+0,0021 [+0,0017; +0,0025]` ở `next` (~`+0,6%`) và `+0,0094 [+0,0079; +0,0110]` ở `strong` (~`+1,3%`). Phần lớn mức tăng ở `strong` đến từ nhận diện món đã nằm trong giỏ; với món chưa trong giỏ (`cart_targets_not_in_cart`), Test tăng `+0,0022 [+0,0012; +0,0034]` (còn Validation `+0,0008 [−0,0004; +0,0019]`, chưa đủ dữ liệu kết luận).
3. **RQ2 & Động lực chính của hệ thống:** Khoảng **85–88%** lợi ích thứ tự đến từ việc nhận biết **nhóm tương tác cuối cùng** (`+0,0211` giảm xuống còn `+0,0027` khi giữ nguyên nhóm cuối). Đóng góp lớn nhất của toàn hệ thống là **tầng xếp hạng lại** (`~+0,031` NDCG@20), chủ yếu nhờ đặc trưng lặp lại (`61,2%` gain ở `next`, `85,7%` ở `strong`) kết hợp hai nguồn ứng viên bổ trợ (VSTAN + GRU4Rec gốc).

---

## 6. Tệp kết quả nguồn

| Nội dung | Tệp báo cáo | Notebook / Script |
| --- | --- | :---: |
| Làm sạch, cắt phiên, thuộc tính as-of, bộ mẫu & trần hợp lệ | `reports/01_events_clean/` → `reports/04_samples/metrics.json` | `01`–`04` |
| Popularity & lưới Session-KNN (SKNN / STAN / VSTAN, kèm cờ biên lưới) | `reports/05_popularity/metrics.json`, `reports/06_knn/metrics.json` | `05`, `06` |
| Đối chứng hàm mất mát BPR-max vs Log-Q CE cho hai biến thể GRU4Rec | `reports/07_gru_tuning/metrics.json` | `07` |
| Đóng góp hành vi & ablation thứ tự (Validation) | `reports/08_gru_ablation/metrics.json` | `08` |
| Reranker LightGBM (`next` & `strong`, `no_behavior` vs `behavior_features`, Feature Gain — Val OOF) | `reports/09_reranker/metrics.json` | `09` |
| Diễn tập đóng băng trên Validation (`RR_FINAL_SPLIT=validation`) | `reports/10_final_rehearsal/metrics.json`, `frozen.json` | `10` |
| **Test cuối cùng**, điểm từng query và bảng tóm tắt | `reports/10_final/metrics.json`, `BAO_CAO_KET_QUA.md`, `data/processed/results/test_per_query.parquet` | `10` |

---

## 7. Giới hạn và tính trung thực của kết quả

1. **Kết quả Test là phân tích sau kiểm định (post-hoc):** Tập Test đã được xem trong quá trình phát triển trước khi chốt lọc `available` và reranker đa hành vi; số liệu Test không được diễn giải như kiểm định mù một lần duy nhất.
2. **Thuộc tính `available` là snapshot theo tuần**, không phải tồn kho thời gian thực. Lọc theo bản ghi gần nhất $\le t$ loại bỏ `17,62%` lượt target trong vocab ở Validation và `18,10%` ở Test trước refit theo NB04 (tổng không hợp lệ `22,92%` Val và `27,42%` Test trước refit).
3. **Đánh đổi khi học Reranker 2-fold OOF trên `validation`:** Không gây rò rỉ sang Test và giữ nguyên độ dài tập `train` (4,5 tháng), nhưng có hai hạn chế: (i) điểm reranker trên chính `validation` có thể lạc quan gián tiếp nhẹ do siêu tham số Tầng 1 chọn trên `validation`, và (ii) cỡ mẫu học bài toán `strong` nhỏ hơn so với tập `train`.
4. **Dịch chuyển nhẹ phân phối điểm sau refit trên Test:** Booster học trên ứng viên Tầng 1 fit trên `train`, nhưng khi chấm Test nhận ứng viên Tầng 1 đã refit trên `train + validation`. Đặc trưng `score_gap` giảm nhạy cảm với độ dịch thang điểm và mức tăng `~+0,031` vẫn giữ vững trên Test.
5. **Một bộ dữ liệu và đánh giá ngoại tuyến (offline):** Chỉ đánh giá trên RetailRocket (`96,68%` `view`) với một mốc chia thời gian; chưa có log hiển thị (*exposure*) và chưa đo qua A/B test trực tuyến.
6. **Bootstrap theo query, không theo phiên:** Các query trong cùng phiên có tương quan nên khoảng tin cậy 95% có thể hơi hẹp hơn thực tế.
7. **VSTAN còn hai tham số ở biên lưới** (`λ₂ = 30` ngày, `λ_idf = 2`): các điểm lân cận chênh dưới `0,0005` NDCG@20 nên mở rộng lưới khó thay đổi kết luận.

---

## 8. Ngoài phạm vi đề tài và hướng mở rộng

Bộ dữ liệu thứ hai (YooChoose / Diginetica); mô hình neural tách riêng nhánh lặp/khám phá kiểu RepeatNet (Ren et al., 2019); embedding danh mục/thuộc tính cho sản phẩm lạnh (OOV); ghép embedding hành vi phi tuyến qua MLP/Attention; tách thêm khúc `train_rerank` và đánh giá trượt nhiều cửa sổ thời gian.

---

## 9. Tài liệu tham khảo đối chiếu (trích nguồn minh bạch, kèm DOI / arXiv / PMLR)

1. **Burges, C. J. C. (2010).** *From RankNet to LambdaRank to LambdaMART: An Overview.* Microsoft Research Technical Report MSR-TR-2010-82.
2. **Hidasi, B., Karatzoglou, A., Baltrunas, L., & Tikk, D. (2016).** *Session-based Recommendations with Recurrent Neural Networks.* ICLR 2016 (`arXiv:1511.06939`).
3. **Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017).** *LightGBM: A Highly Efficient Gradient Boosting Decision Tree.* NeurIPS 2017.
4. **Hidasi, B., & Karatzoglou, A. (2018).** *Recurrent Neural Networks with Top-k Gains for Session-based Recommendations.* ACM CIKM 2018, pp. 843–852. DOI: `10.1145/3269206.3271761`.
5. **Ludewig, M., & Jannach, D. (2018).** *Evaluation of Session-based Recommendation Algorithms.* User Modeling and User-Adapted Interaction (UMUAI), 28(4–5), 331–390 (`arXiv:1803.09587`; số RetailRocket: Table 16).
6. **Garg, D., Gupta, P., Malhotra, P., Vig, L., & Shroff, G. (2019).** *Sequence and Time Aware Neighborhood for Session-based Recommendations: STAN.* ACM SIGIR 2019, pp. 1069–1072. DOI: `10.1145/3331184.3331307`.
7. **Ren, P., Chen, Z., Li, J., Ren, Z., Ma, J., & de Rijke, M. (2019).** *RepeatNet: A Repeat Aware Neural Recommendation Machine for Session-based Recommendation.* AAAI 2019.
8. **Wu, S., Tang, Y., Zhu, Y., Wang, L., Xie, X., & Tan, T. (2019).** *Session-based Recommendation with Graph Neural Networks (SR-GNN).* AAAI 2019, 33(01), 346–353. DOI: `10.1609/aaai.v33i01.3301346`.
9. **Wang, W., Zhang, W., Liu, S., Liu, Q., Zhang, B., Lin, L., & Zha, H. (2020).** *Beyond Clicks: Modeling Multi-Relational Item Graph for Session-Based Target Behavior Prediction (MGNN-SPred).* The Web Conference (WWW 2020), pp. 3056–3062. DOI: `10.1145/3366423.3380077`.
10. **Choi, M., Kim, J., Lee, J., Shim, H., & Lee, J. (2021).** *Session-aware Linear Item-Item Models for Session-based Recommendation (SLIST).* The Web Conference (WWW 2021) (`arXiv:2103.16104`; số RR: Table 2).
11. **Latifi, S., Mauro, N., & Jannach, D. (2021).** *Session-aware recommendation: A surprising quest for the state-of-the-art.* Information Sciences, 573, 291–315. DOI: `10.1016/j.ins.2021.05.048` (`arXiv:2011.03424`; số RETAIL: Table 3).
12. **Ludewig, M., Mauro, N., Latifi, S., & Jannach, D. (2021).** *Empirical analysis of session-based recommendation algorithms.* UMUAI, 31, 149–181. DOI: `10.1007/s11257-020-09277-1` (`arXiv:1910.12781`; số RETAIL: Table 6).
13. **Hidasi, B., & Czapp, Á. T. (2023a).** *The Effect of Third Party Implementations on Reproducibility.* ACM RecSys 2023. DOI: `10.1145/3604915.3609487` (`arXiv:2307.14956`; số RetailRocket: Table 3–7; paramfile `retailrocket_bprmax_shared_best.py` của repo chính thức).
14. **Hidasi, B., & Czapp, Á. T. (2023b).** *Widespread Flaws in Offline Evaluation of Recommender Systems.* ACM RecSys 2023. DOI: `10.1145/3604915.3608839` (`arXiv:2307.14951`).
15. **Bauer, J., & Jannach, D. (2023).** *Hybrid session-aware recommendation with feature-based models (HySAR).* User Modeling and User-Adapted Interaction (UMUAI), 34(3), 691–728. DOI: `10.1007/s11257-023-09379-6` *(chỉ kiểm chứng ở mức tóm tắt do giới hạn truy cập toàn văn)*.
16. **Qin, S., Lin, F., Xu, L., Deng, B., Li, S., & Yang, F. (2024).** *Multi-behavior Session-based Recommendation via Graph Reinforcement Learning (MB-GRL).* Proceedings of the 15th Asian Conference on Machine Learning (ACML 2023), PMLR Vol. 222, pp. 1119–1134 *(số RetailRocket: Table 2)*.
17. **Shehzad, F., & Jannach, D. (2024).** *Performance Comparison of Session-based Recommendation Algorithms based on GNNs.* ECIR 2024 (`arXiv:2312.16695`; số RETAIL: Table 4).
