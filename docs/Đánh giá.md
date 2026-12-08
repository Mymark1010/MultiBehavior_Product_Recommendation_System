# Đánh giá Thực nghiệm, Kiểm định Giả thuyết và Đối chiếu Công bố

Tài liệu tổng hợp thiết lập đánh giá, kết quả chính thức trên Validation và Test (`reports/05..09/metrics.json`, `seed = 2026`), kiểm định `RQ1`/`RQ2`, đối chiếu với **5 công bố benchmark theo 4 mức ưu tiên trên RetailRocket**, cùng khó khăn và giới hạn thực nghiệm.

---

## 1. Thiết lập thực nghiệm và thước đo đánh giá (`K = 20`)

- **Môi trường & tái lập:** Python `3.14.5` (CPU), `torch==2.15.0`, `lightgbm==4.7.0`, `scipy==1.18.1`; kiểm thử tự động `65/65 passed` (`pytest`); khóa `13/13` tệp giao thức, kết quả Validation và trọng số mô hình bằng SHA-256 tại `reports/09_final/frozen.json`.
- **Thang đo tại `K = 20`:** `NDCG@20` (chỉ số lựa chọn chính), `HR@20`, `Recall@20`, `MRR@20` tính trên từng truy vấn rồi lấy trung bình; mọi truy vấn có mục tiêu OOV hoặc `available = 0` đều giữ nguyên trong mẫu số và nhận điểm `0`.
- **Kiểm định thống kê:** Paired Bootstrap theo từng truy vấn (`1.000` lần lặp có hoàn lại) ước lượng khoảng tin cậy `95%` của $\Delta\text{NDCG@20}$ và ngưỡng hiệu ứng phát hiện được ở công suất 80% ($\text{mde}_{80} = 2,8 \times \text{SE}$).
- **Lưu ý minh bạch:** Kết quả Test ở `reports/09_final/metrics.json` là **phân tích sau kiểm định (*post-hoc*)** do một số thiết kế (lọc `available`, bộ đặc trưng Reranker) được hoàn thiện sau khi quan sát tập Test.

---

## 2. Kết quả so sánh các phương pháp

### 2.1. Tập Validation — Chọn mô hình Tầng 1 và OOF Tầng 2 (`92.566` `next`; `8.435` `strong`)

| Bài toán | Mô hình / Cấu hình | HR@20 | MRR@20 | NDCG@20 |
| --- | --- | ---: | ---: | ---: |
| `next` | Popularity (`uniform`) | 0,0132 | 0,0026 | 0,0049 |
| `next` | Popularity (`pop_v1_c10_b10`) | 0,0160 | 0,0036 | 0,0061 |
| `next` | SKNN (`uniform`) | 0,4452 | 0,2678 | 0,3085 |
| `next` | STAN (`uniform`) | 0,4493 | 0,2872 | 0,3244 |
| `next` | VSTAN (`uniform`) / VSTAN (`beh`) | 0,4491 / — | 0,2879 / — | **0,3249** / 0,3237 |
| `next` | GRU4Rec gốc (`Log-Q CE`) | 0,4125 | 0,2612 | 0,2955 |
| `next` | GRU4Rec gốc (`BPR-max`) | 0,4504 | 0,2904 | **0,3269** |
| `next` | GRU4Rec đa hành vi (`BPR-max`) | 0,4475 | 0,2898 | 0,3257 |
| `next` | Reranker LightGBM `no_behavior` (OOF, 13 ĐT) | 0,4938 | 0,3142 | 0,3554 |
| `next` | **Reranker LightGBM `behavior_features` (OOF, 29 ĐT)** | **0,4937** | **0,3160** | **0,3567** |
| `strong` | Reranker LightGBM `no_behavior` (OOF, 13 ĐT) | 0,7896 | 0,7085 | 0,7263 |
| `strong` | **Reranker LightGBM `behavior_features` (OOF, 29 ĐT)** | **0,7910** | **0,7196** | **0,7348** |

### 2.2. Tập Test — Tổng hợp sau refit `train + validation` (`92.468` `next`; `7.827` `strong`)

| Bài toán | Mô hình / Hệ thống | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | --- | ---: | ---: | ---: | ---: |
| `next` | Popularity (`pop_v1_c10_b10`) | 0,0139 | 0,0138 | 0,0041 | 0,0061 |
| `next` | VSTAN (`uniform`) | 0,4238 | 0,4235 | 0,2648 | 0,3013 |
| `next` | GRU4Rec gốc (`gru4rec_item`, BPR-max) | 0,4227 | 0,4224 | 0,2668 | 0,3024 |
| `next` | GRU4Rec đa hành vi (`gru4rec`, BPR-max) | 0,4208 | 0,4205 | 0,2663 | 0,3015 |
| `next` | Reranker `no_behavior` (13 ĐT) | 0,4685 | 0,4683 | 0,2906 | 0,3314 |
| `next` | **Reranker `behavior_features` (29 ĐT)** | **0,4687** | **0,4686** | **0,2933** | **0,3334** |
| `strong` | Luật mốc "món đang trong giỏ" | 0,2486 | 0,2463 | 0,2273 | 0,2306 |
| `strong` | Mốc Tầng 1: GRU4Rec gốc | 0,7299 | 0,7271 | 0,6335 | 0,6544 |
| `strong` | Mốc Tầng 1: VSTAN (`uniform`) | 0,7472 | 0,7442 | 0,6639 | 0,6820 |
| `strong` | Reranker `no_behavior` (13 ĐT) | 0,7827 | 0,7806 | 0,7000 | 0,7181 |
| `strong` | **Reranker `behavior_features` (29 ĐT)** | **0,7845** | **0,7828** | **0,7121** | **0,7275** |

- **Bù trừ độ phủ Tầng 1:** `VSTAN` phải dự phòng (fallback) ở `26,48%` truy vấn Test (`10,24%` full fallback), trong khi `GRU4Rec gốc` chỉ `0,22%` (`0,02%` full). Nhờ kết hợp hai nguồn bổ trợ, Reranker nâng `NDCG@20` `next` thêm `+0,0321` (`+10,7%`) và `MRR@20` thêm `+10,7%` so với VSTAN.

---

## 3. Kiểm định giả thuyết RQ1, RQ2 và phân tích sâu

### 3.1. Paired Bootstrap 95% CI trên tập Test (`1.000` lần lặp)

| Câu hỏi | Phép so sánh & lát cắt | $\Delta$NDCG@20 | 95% CI | $\text{mde}_{80}$ | Kết luận |
| --- | --- | ---: | --- | ---: | --- |
| RQ1 (Tầng 1) | `gru4rec − gru4rec_item` (`all`) | `−0,0008` | `[−0,0016; −0,0001]` | `0,0010` | Giảm nhẹ (CI < 0) |
| RQ1 (Tầng 1) | `gru4rec − gru4rec_item` (`other`) | `+0,0021` | `[+0,0012; +0,0029]` | `0,0012` | Tăng nhẹ khi không lặp cuối |
| RQ1 (Tầng 1) | `gru4rec − gru4rec_item` (`strong`) | `−0,0079` | `[−0,0107; −0,0048]` | `0,0041` | Giảm rõ vượt $\text{mde}_{80}$ |
| RQ1 (Tầng 2) | Reranker `beh − no_beh` (`next \| all`) | **`+0,0021`** | `[+0,0017; +0,0025]` | `0,0006` | Dương vượt xa $\text{mde}_{80}$ |
| RQ1 (Tầng 2) | Reranker `beh − no_beh` (`strong \| all`) | **`+0,0094`** | `[+0,0079; +0,0110]` | `0,0023` | Dương mạnh vượt $\text{mde}_{80}$ |
| RQ1 (Tầng 2) | Reranker `beh − no_beh` (`not_in_cart`) | **`+0,0022`** | `[+0,0012; +0,0034]` | `0,0016` | Dương cả ngoài giỏ hàng |
| RQ2 (Thứ tự) | `ordered − shuffled` (`all`, GRU gốc) | **`+0,0211`** | `[+0,0200; +0,0221]` | — | Thứ tự có vai trò rõ rệt |
| RQ2 (Thứ tự) | `ordered − shuffled_keep_last` (`all`) | **`+0,0027`** | `[+0,0022; +0,0032]` | — | `85–88%` tập trung ở nhóm cuối |

### 3.2. Phân tích tác vụ `strong`, độ dài tiền tố và Feature Gain
- **Lặp lại vs Item mới (`strong` Test):** `behavior_features` đạt `0,8607` (`HR 0,8957`) trên đích lặp nhưng chỉ `0,1131` (`HR 0,2702`) trên đích mới chưa xuất hiện trong tiền tố (vẫn tăng `+0,0071` so với `no_behavior` `0,1059`).
- **Độ lợi hành vi tăng theo độ dài phiên (`strong`):** Phiên 1 nhóm gần như ngang nhau (`0,7801` vs `0,7796`), phiên `2–4` nhóm tăng `+0,0042`, phiên `5–9` nhóm tăng `+0,0185` (`0,7069` vs `0,6884`) và phiên `10+` nhóm tăng **`+0,0242`** (`0,6336` vs `0,6094`).
- **Feature Gain (Validation OOF):** Ở `next`: `repeat` `61,2%`, `base` `29,0%`, `category` `3,8%`, `behavior` `3,2%`, `context` `2,2%`, `popularity` `0,6%`. Ở `strong`: `repeat` `85,7%`, `base` `6,9%`, `behavior` tăng gần gấp đôi lên **`5,6%`**.

---

## 4. Đối chiếu với 5 công bố benchmark trên RetailRocket theo 4 mức ưu tiên (`@20`)

> **Nguyên tắc đối chiếu:** Cả 5 công bố đều lọc item hiếm (`< 5` lần), loại OOV ở Test và không lọc `available = 0`, trong khi dự án giữ nguyên `22,92%` (Val) / `27,42%` (Test trước refit) mục tiêu không hợp lệ trong mẫu số. Do đó chỉ **đối chiếu xu hướng phương pháp**, không so ngang điểm tuyệt đối.

| Mức ưu tiên & Công bố | Vai trò đối chiếu với dự án | Mô hình tiêu biểu | HR / Recall@20 | MRR@20 |
| --- | --- | --- | ---: | ---: |
| **Dự án — `next` (Test)** | Giữ hiếm & OOV; lọc `available=0`; phiên 30'; Test 15,4 ngày | **Reranker `beh_feat`** (VSTAN / GRU gốc) | **0,4687** (0,4238 / 0,4227) | **0,2933** (0,2648 / 0,2668) |
| **Dự án — `strong` (Test)** | Đích `addtocart`/`transaction`; giữ OOV & `avail=0` | **Reranker `beh_feat`** (VSTAN / GRU gốc) | **0,7845** (0,7472 / 0,7299) | **0,7121** (0,6639 / 0,6335) |
| **Ưu tiên 1 (Cốt lõi)** — Ludewig et al. (2021) | Trùng ngưỡng phiên 30', giữ repeated items, đủ `SKNN/STAN/VSTAN/GRU4Rec` | STAN (VSTAN / SKNN / GRU4Rec) | 0,5938 (0,5932 / 0,5788 / 0,5669) | 0,3638 (0,3636 / 0,3370 / 0,3237) |
| **Ưu tiên 2 (GRU4Rec)** — Hidasi & Czapp (2023) | Chứng minh chất lượng cài đặt chuẩn (`Constrained Emb`, `BPR-max`, `n_neg=2048`) vượt CE & bản bên thứ ba | GRU4Rec chuẩn BPR-max (CE / bên thứ 3) | 0,5187 (0,4953 / 0,4639) | 0,2131 (0,2012 / 0,1773) |
| **Ưu tiên 3 (Re-rank & Repeat)** — Latifi et al. (2021) | Cơ sở Tầng 2: đẩy điểm item lặp (`BOOST/REMIND`) tăng mạnh HR & MRR trên RetailRocket | VSTAN_EBR (STAN / VSTAN / GRU) | 0,7062 (0,6747 / 0,6745 / 0,6172) | 0,4432 (0,4411 / 0,4397 / 0,4196) |
| **Ưu tiên 4 (Bổ trợ)** — Ludewig & Jannach (2018) | Công thức gốc `SKNN` và mốc kinh điển (`view`-only, 5 lát × 2 ngày) | S-SKNN (S-KNN / GRU4Rec cũ) | 0,591 (0,583 / 0,480) | 0,345 (0,337 / 0,243) |
| **Ưu tiên 4 (Bổ trợ)** — Choi et al. (2021) | Củng cố lý do không xóa repeated items (`SLIST / SLIS / STAN` trên bộ 5 lát) | SLIST (SLIS / STAN) | 0,6020 (0,5983 / 0,5938) | 0,3512 (0,3583 / 0,3638) |

---

## 5. Khó khăn – Cách giải quyết và giới hạn

| Khó khăn gặp phải | Cách giải quyết đã triển khai |
| --- | --- |
| Rò rỉ thời gian qua biên phiên, sự kiện đồng thời và thuộc tính tương lai | Chia nguyên phiên `80/10/10` bỏ `47` phiên biên; gộp `2.143` nhóm đồng thời; tra cứu *as-of* `≤ t` |
| Mất cân bằng cực đoan (`96,68%` `view` vs `0,81%` `transaction`) | Không ép trọng số vào Tầng 1; tách 2 bài toán `next` & `strong` và đưa `16` ĐT hành vi + `CoCartGraph` vào Tầng 2 |
| `VSTAN` fallback cao (`26,48%` Test) còn `GRU4Rec` yếu hơn ở `strong` | Hợp nhất ứng viên đa nguồn `Top-100 VSTAN ∪ Top-100 GRU gốc ∪ Prefix` để bù trừ độ phủ |
| Tránh rò rỉ khi huấn luyện Tầng 2 trên Validation | Huấn luyện `2-fold OOF` theo nguyên phiên trên Validation, refit `100%` Val và khóa `13/13` tệp bằng SHA-256 |

**Giới hạn cần lưu ý:** (1) Kết quả Test mang tính *post-hoc* và mới đánh giá ngoại tuyến trên 1 bộ dữ liệu công khai (`seed = 2026`), chưa A/B trực tuyến; (2) thuộc tính `available` cập nhật theo tuần nên chưa phản ánh tồn kho tức thời; (3) hiệu năng sản phẩm mới ở tác vụ `strong` còn thấp (`0,1131`), là hướng mở ưu tiên kết hợp thêm đặc trưng danh mục/nội dung.

---

## 6. Tài liệu tham khảo đối chiếu (4 mức ưu tiên — 5 công bố trên RetailRocket)

1. **[Ưu tiên 1]** Ludewig, M., Mauro, N., Latifi, S., & Jannach, D. (2021). *Empirical analysis of session-based recommendation algorithms*. UMUAI, 31, 149–181.
2. **[Ưu tiên 2]** Hidasi, B., & Czapp, Á. T. (2023). *The Effect of Third Party Implementations on Reproducibility*. ACM RecSys 2023.
3. **[Ưu tiên 3]** Latifi, S., Mauro, N., & Jannach, D. (2021). *Session-aware recommendation: A surprising quest for the state-of-the-art*. Information Sciences, 573, 291–315.
4. **[Ưu tiên 4]** Ludewig, M., & Jannach, D. (2018). *Evaluation of Session-based Recommendation Algorithms*. UMUAI, 28(4–5), 331–390.
5. **[Ưu tiên 4]** Choi, M., Kim, J., Lee, J., Shim, H., & Lee, J. (2021). *Session-aware Linear Item-Item Models for Session-based Recommendation*. WWW 2021.
