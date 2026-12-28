# Đánh giá Thực nghiệm theo Hai Bài toán và Đối chiếu Công bố

Tài liệu tổng hợp thiết lập đánh giá, kết quả chính thức trên Validation và Test (`reports/05..11/metrics.json`, `seed = 2026`) cho **hai bài toán**: **Bài toán 1 — sản phẩm tương tác kế tiếp (`next`)** và **Bài toán 2 — thêm giỏ / mua (`strong`)**; đối chiếu với **4 công bố benchmark trên RetailRocket** (chỉ áp dụng cho bài toán `next`), cùng khó khăn và giới hạn thực nghiệm.

---

## 1. Thiết lập thực nghiệm và thước đo đánh giá (`K = 20`)

- **Môi trường:** Python `3.14.5` (CPU), `torch==2.15.0`, `lightgbm==4.7.0`, `scipy==1.18.1`; cấu hình và mô hình được chốt trước khi chấm Test.
- **Hai bài toán:**
  - **`next`:** đích là mọi sản phẩm khách tương tác ở bước kế tiếp $g_{t+1}$ (xem, thêm giỏ hoặc mua); `75.975` truy vấn Validation, `70.270` truy vấn Test.
  - **`strong`:** chỉ xét các bước kế tiếp có thêm giỏ hoặc mua; đích là các sản phẩm đó; `7.488` truy vấn Validation, `6.314` truy vấn Test.
- **Thang đo tại `K = 20`:** `NDCG@20` (chỉ số lựa chọn chính), `HR@20`, `Recall@20`, `MRR@20` tính trên từng truy vấn rồi lấy trung bình; đã lọc bỏ sản phẩm hiếm (`< 5` lượt trên Train → `78.110` sản phẩm), loại OOV trước khi tái lập nhóm (`0,00%` OOV) và tắt lọc `available = 0` (`100,00%` trần mục tiêu hợp lệ trên Validation và Test).
- **Cách so sánh mô hình:** mọi mô hình được chấm trên cùng tập truy vấn; chênh lệch được báo cáo trực tiếp bằng hiệu `NDCG@20` giữa hai mô hình. Thí nghiệm hành vi mỗi lần chỉ thay đổi một yếu tố, giữ nguyên phần còn lại.
- **Lưu ý minh bạch:** Quy trình lọc dữ liệu cùng một số thiết kế (bộ đặc trưng Reranker) được hoàn thiện sau khi quan sát tập Test nên các số liệu Test trong `reports/09_final/metrics.json` và `reports/11_test_reranker_mo_rong/metrics.json` là **phân tích hậu nghiệm (*post-hoc*)**.

---

## 2. Validation — chọn mô hình Tầng 1 và OOF Tầng 2 (`75.975` `next`; `7.488` `strong`)

| Bài toán | Mô hình / Cấu hình | HR@20 | MRR@20 | NDCG@20 |
| --- | --- | ---: | ---: | ---: |
| `next` | Popularity (`uniform`) | 0,0130 | 0,0025 | 0,0047 |
| `next` | Popularity (`pop_v1_c2_b1`) | 0,0136 | 0,0037 | 0,0057 |
| `next` | SKNN (`uniform`) | 0,6136 | 0,3740 | 0,4292 |
| `next` | STAN (`uniform`) | 0,6130 | 0,4001 | 0,4493 |
| `next` | VSTAN (`uniform`) / VSTAN (trọng số hành vi tốt nhất) | 0,6123 / 0,6120 | 0,4007 / 0,4004 | **0,4496** / 0,4493 |
| `next` | GRU4Rec gốc (`BPR-max`, ep 3) | **0,6274** | 0,4073 | **0,4574** |
| `next` | GRU4Rec đa hành vi (`BPR-max`, ep 3) | 0,6258 | **0,4074** | 0,4571 |
| `next` | Reranker LightGBM `no_behavior` (OOF, 13 ĐT) | 0,6712 | 0,4396 | 0,4927 |
| `next` | Reranker LightGBM `behavior_features` (OOF, 29 ĐT) | 0,6735 | 0,4422 | 0,4952 |
| `next` | Reranker mở rộng `session_signals` (OOF, 36 ĐT) | 0,6931 | 0,4502 | 0,5060 |
| `next` | **Reranker mở rộng `full_signals` (OOF, 42 ĐT)** | **0,7042** | **0,4545** | **0,5120** |
| `strong` | Reranker LightGBM `no_behavior` (OOF, 13 ĐT) | 0,8961 | 0,8072 | 0,8269 |
| `strong` | Reranker LightGBM `behavior_features` (OOF, 29 ĐT) | 0,8970 | 0,8203 | 0,8370 |
| `strong` | Reranker mở rộng `session_signals` (OOF, 36 ĐT) | 0,9032 | 0,8238 | 0,8413 |
| `strong` | **Reranker mở rộng `full_signals` (OOF, 42 ĐT)** | **0,9125** | **0,8278** | **0,8464** |

- Họ Session-KNN: STAN tăng `NDCG@20` từ `0,4292` lên `0,4493` chủ yếu nhờ `MRR@20` (`0,3740 → 0,4001`); VSTAN `0,4496` cao nhất họ KNN và được chọn với trọng số hành vi đều.
- GRU4Rec gốc học bằng `BPR-max` (cài lại bằng PyTorch theo các tính năng của bản chính thức) đạt `0,4574`, cao nhất Tầng 1; thêm embedding hành vi (`0,4571`) không tăng.

---

## 3. Bài toán 1 — sản phẩm tương tác kế tiếp (`next`), Test (`70.270` truy vấn)

Tầng 1 được học lại trên `train + validation` trước khi chấm Test.

| Mô hình / Hệ thống | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Popularity (`pop_v1_c2_b1`) | 0,0132 | 0,0132 | 0,0033 | 0,0054 |
| VSTAN (`uniform`) | 0,6046 | 0,6043 | 0,3853 | 0,4360 |
| GRU4Rec gốc (`gru4rec_item`, BPR-max) | 0,6199 | 0,6196 | 0,3941 | 0,4456 |
| GRU4Rec đa hành vi (`gru4rec`, BPR-max) | 0,6191 | 0,6189 | 0,3935 | 0,4450 |
| Reranker `no_behavior` (13 ĐT) | 0,6628 | 0,6627 | 0,4253 | 0,4798 |
| Reranker `behavior_features` (29 ĐT) | 0,6643 | 0,6641 | 0,4283 | 0,4824 |
| Reranker mở rộng `session_signals` (36 ĐT) | 0,6871 | 0,6870 | 0,4368 | 0,4943 |
| **Reranker mở rộng `full_signals` (42 ĐT, cấu hình cuối)** | **0,6963** | **0,6961** | **0,4425** | **0,5009** |

- **Bù trừ độ phủ Tầng 1:** `VSTAN` phải bù bằng Popularity ở `15,49%` truy vấn Test (`2,33%` bù hoàn toàn), trong khi `GRU4Rec gốc` chấm toàn bộ danh mục (`0,00%`). Kết hợp hai nguồn qua Reranker nâng `NDCG@20` thêm `+0,0464` (`+10,6%`) và `MRR@20` thêm `+11,2%` so với VSTAN.
- **Cấu hình cuối `full_signals`:** `NDCG@20` `+0,0649` (`+14,9%`), `HR@20` `+15,2%`, `MRR@20` `+14,8%` so với VSTAN. So với bản 29 đặc trưng, `NDCG@20` tăng `+0,0185`: `+0,0119` nhờ tín hiệu mới trong phiên và `+0,0066` nhờ các phiên trước của người dùng.
- **Tăng ở đâu:** đích chưa có trong tiền tố tăng từ `0,1668` lên `0,1988`; đích lặp giữ nguyên (`0,9081 → 0,9083`).

### 3.1. Tín hiệu hành vi đặt ở đâu

| So sánh (chỉ khác ở hành vi) | NDCG@20 | Chênh lệch |
| --- | ---: | ---: |
| Tầng 1: GRU4Rec gốc → GRU4Rec đa hành vi | 0,4456 → 0,4450 | `−0,0006` |
| Tầng 1, truy vấn có đích khác bước cuối (`48.373`) | 0,2298 → 0,2323 | `+0,0025` |
| Tầng 2: Reranker `no_behavior` → `behavior_features` | 0,4798 → 0,4824 | **`+0,0026`** |

- Đưa hành vi thẳng vào chuỗi của GRU4Rec gần như không đổi điểm chung (chỉ tăng nhẹ ở nhóm có đích khác bước cuối); tách hành vi thành đặc trưng ở Tầng 2 thì tăng điểm.
- **Feature Gain (Validation OOF, `next`):** `base` `77,0%`, `repeat` `13,7%`, `category` `3,8%`, `behavior` `3,2%`, `context` `1,9%`, `popularity` `0,5%` → ở `next`, Reranker dựa chủ yếu vào điểm Tầng 1.

---

## 4. Bài toán 2 — thêm giỏ / mua (`strong`), Test (`6.314` truy vấn)

| Mô hình / Hệ thống | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Luật "gợi ý lại món đang trong giỏ" | 0,2797 | 0,2778 | 0,2583 | 0,2618 |
| GRU4Rec gốc | 0,8480 | 0,8448 | 0,7154 | 0,7445 |
| VSTAN (`uniform`) | 0,8649 | 0,8627 | 0,7649 | 0,7877 |
| Reranker `no_behavior` (13 ĐT) | 0,8871 | 0,8857 | 0,7979 | 0,8178 |
| Reranker `behavior_features` (29 ĐT) | 0,8882 | 0,8871 | 0,8091 | 0,8264 |
| Reranker mở rộng `session_signals` (36 ĐT) | 0,8945 | 0,8936 | 0,8117 | 0,8300 |
| **Reranker mở rộng `full_signals` (42 ĐT, cấu hình cuối)** | **0,9034** | **0,9023** | **0,8158** | **0,8353** |

- **Tín hiệu hành vi:** ở Tầng 2, đặc trưng hành vi tăng `NDCG@20` `+0,0086` (`0,8178 → 0,8264`), gấp hơn ba lần mức tăng ở `next`. Với các đích chưa có trong giỏ (`4.664` truy vấn), mức tăng chỉ còn `+0,0015`, nên phần lớn lợi ích đến từ các món đang trong giỏ. Ngược lại, đưa hành vi thẳng vào GRU4Rec ở Tầng 1 làm giảm `0,0068` trên toàn bộ `6.314` truy vấn strong (`0,7445 → 0,7377`).
- **Độ lợi hành vi tăng theo độ dài phiên:** phiên 1 nhóm ngang nhau (`0,8656` vs `0,8660`), `2–4` nhóm `+0,0049` (`0,8429` vs `0,8380`), `5–9` nhóm `+0,0192` (`0,7879` vs `0,7688`), `10+` nhóm **`+0,0245`** (`0,7507` vs `0,7261`).
- **Lặp lại vs item mới:** `behavior_features` đạt `0,9634` (`HR 0,9991`) trên đích lặp và `0,1205` (`HR 0,3131`) trên đích mới chưa xuất hiện trong tiền tố (`+0,0071` so với `no_behavior` `0,1134`).
- **Feature Gain (Validation OOF, `strong`):** `repeat` `85,2%`, `base` `7,5%`, `behavior` `5,8%`, `context` `0,7%`, `popularity` `0,5%`, `category` `0,3%` → ở `strong`, Reranker dựa chủ yếu vào việc khách quay lại sản phẩm đã tương tác.
- **Cấu hình cuối `full_signals`:** `NDCG@20` `+0,0476` (`+6,0%`) so với VSTAN và `+0,0089` so với bản 29 đặc trưng. Đích mới tăng từ `0,1205` (`HR 0,3131`) lên `0,1680` (`HR 0,4027`), phần lớn nhờ các phiên trước của người dùng.
- **Không có mốc công bố:** các công bố trên RetailRocket chỉ đo dự đoán item kế tiếp, nên bài toán `strong` chỉ so sánh nội bộ với luật giỏ hàng và mô hình Tầng 1.

---

## 5. Đối chiếu với 4 công bố benchmark trên RetailRocket — bài toán `next` (`@20`)

> **Phạm vi:** các công bố chỉ đo dự đoán item kế tiếp nên chỉ đối chiếu được **bài toán `next`**; bài toán `strong` không có mốc công bố tương ứng.
>
> **Nguyên tắc đối chiếu:** Dự án và cả 4 công bố đều bỏ sản phẩm xuất hiện dưới `5` lần và đo tại `K = 20`; không bài nào lọc tồn kho (`available`). Giao thức còn khác nhau ở nhiều điểm, xem bảng "Giao thức của các công bố" ngay dưới: ngưỡng phiên (30 phút ở dự án, Ludewig & Jannach 2018 và Latifi et al. 2021; **1 giờ** ở Hidasi & Czapp 2023; Ludewig et al. 2021 không nêu), loại hành vi (Ludewig & Jannach 2018 và Hidasi & Czapp 2023 **chỉ dùng lượt xem**), cách xử lý lượt lặp (Hidasi & Czapp gộp lượt lặp **liền nhau**), cách chia tập (dự án chia nguyên phiên `80/10/10`, Test `15,4` ngày; các bài dùng `5` lát với Test `2` ngày mỗi lát, hoặc Test `7` ngày) và lịch sử nhiều phiên (Latifi et al. 2021 và cấu hình cuối của dự án). Vì vậy trị tuyệt đối chỉ để tham khảo; bằng chứng chính là thứ bậc giữa các mô hình.
>
> **Kết luận đối chiếu:** hai quy luật của văn liệu được tái hiện: STAN/VSTAN > SKNN theo MRR@20 dù HR@20 ngang nhau; xếp hạng lại cùng đặc trưng item lặp tăng điểm so với VSTAN (bản 29 đặc trưng: HR `+9,9%`, MRR `+11,2%`; bản cuối: HR `+15,2%`, MRR `+14,8%`; EBR của Latifi: `+4,7%` / `+0,8%`). Điểm khác: GRU4Rec gốc nhỉnh hơn VSTAN, ngược với Ludewig et al. (2021) và Latifi et al. (2021); giải thích hợp lý là dự án cài lại GRU4Rec bám theo các tính năng của bản chính thức, phù hợp cảnh báo của Hidasi & Czapp (2023). Dự án cao hơn mốc đơn tầng của Ludewig et al. (2021) và xấp xỉ Latifi et al. (2021) sau khi cùng dùng các phiên trước của người dùng (`0,6963` / `0,4425` so với `0,7062` / `0,4432`).

### Giao thức của các công bố (đã đối chiếu với bản arXiv)

| Công bố | Ngưỡng phiên | Hành vi dùng | Lượt lặp | Lọc | Chia tập / Test | Vị trí trong bài |
| --- | --- | --- | --- | --- | --- | --- |
| **Dự án** | 30 phút, gộp sự kiện cùng mili-giây | view, addtocart, transaction | Giữ | Sản phẩm `< 5` trên Train, bỏ OOV | Nguyên phiên `80/10/10`, Test `15,4` ngày | `configs/protocol.json` |
| Ludewig et al. (2021) | Không nêu | Không nêu | Giữ | Bỏ phiên 1 tương tác, sản phẩm `< 5` | 5 lát liên tiếp, Test 2 ngày cuối mỗi lát | mục 3.1–3.2, tr. 7; Bảng 6, tr. 11 |
| Hidasi & Czapp (2023) | **1 giờ** | **Chỉ view** | **Gộp lặp liền nhau** (i,i,j → i,j) | Phiên `< 2`, sản phẩm `< 5` (lặp đến ổn định) | Test 7 ngày cuối | mục 3.1 và Bảng 2, tr. 8; Bảng 4, tr. 11 |
| Latifi et al. (2021) | 30 phút | Không nêu | Giữ | Bỏ phiên 1 sự kiện, **bỏ người dùng `< 3` phiên** | Theo lát, dùng lịch sử nhiều phiên | tr. 23; Bảng 3, tr. 29 |
| Ludewig & Jannach (2018) | 30 phút | **Chỉ view** | Giữ | Sản phẩm `< 5` | 5 lát, mỗi lát 25 ngày Train + 2 ngày Test | mục 4.1–4.2, tr. 14–16; Bảng 3(c), tr. 19 |

Ghi chú: Hidasi & Czapp báo **recall@20**; với bài toán đoán sản phẩm kế tiếp (một đích) chỉ số này trùng HR@20, nên vẫn đặt cùng cột HR@20. Bản GRU4Rec "chính thức" trong bài là bản **Theano** của tác giả (mục 1, tr. 3); con số `0,4639 / 0,1773` cũng là bản chính thức nhưng bị rút bớt tính năng cho khớp với Torch-GRU4Rec; bản bên thứ ba Torch-GRU4Rec đạt `0,4201 / 0,1633` (Bảng 4, tr. 11). Dự án cũng là một bản **cài lại bằng PyTorch** bám theo các tính năng của bản chính thức (BPR-max, mẫu âm dùng chung, embedding dùng chung); số `2.048` mẫu âm lấy từ Hidasi & Karatzoglou (2018, Hình 2, tr. 5), không có trong Hidasi & Czapp (2023).

### Phương pháp của các công bố

| Mức ưu tiên & Công bố | Phương pháp nghiên cứu | Mô hình chạy trên RetailRocket | Kết luận chính của bài |
| --- | --- | --- | --- |
| **ƯT1** — Ludewig et al. (2021), UMUAI 31 | So sánh thực nghiệm quy mô lớn các thuật toán gợi ý theo phiên: họ láng giềng gần (KNN theo phiên) và mạng nơ-ron, trên nhiều bộ dữ liệu | STAN, VSTAN, SKNN, GRU4Rec | KNN có trọng số thời gian (STAN, VSTAN) ngang hoặc vượt mạng nơ-ron |
| **ƯT2** — Hidasi & Czapp (2023), ACM RecSys | Kiểm tra ảnh hưởng của bản cài đặt bên thứ ba: so GRU4Rec chính thức (bản Theano của tác giả: BPR-max, mẫu âm dùng chung, embedding dùng chung) với 6 bản cài đặt lại | GRU4Rec chính thức, GRU4Rec bên thứ ba | Bản cài đặt lại cho điểm thấp hơn, làm GRU4Rec bị đánh giá thấp |
| **ƯT3** — Latifi et al. (2021), Information Sciences 573 | Gợi ý nhận biết người dùng (session-aware): dùng thêm các phiên trước của cùng người dùng qua ba cơ chế Extend, Boost, Remind (EBR) gắn vào KNN theo phiên | VSTAN_EBR, STAN, VSTAN, GRU4Rec | KNN + EBR đơn giản đạt điểm cao nhất, nhờ nhắc lại sản phẩm đã gặp |
| **ƯT4** — Ludewig & Jannach (2018), UMUAI 28 | Đánh giá có hệ thống các thuật toán theo phiên: luật kết hợp, chuỗi Markov, KNN theo phiên (có biến thể S-SKNN trọng số theo vị trí) và GRU4Rec | S-SKNN, S-KNN, GRU4Rec | Phương pháp KNN đơn giản vượt GRU4Rec bản đầu |

### Kết quả thực nghiệm của các công bố trên RetailRocket (`HR@20` / `MRR@20`)

Số liệu công bố lấy từ bài báo; dự án đo trên Test (`70.270` truy vấn `next`).

| Công bố | Mô hình tốt nhất | Các mô hình khác trong bài |
| --- | --- | --- |
| Ludewig et al. (2021) | STAN `0,5938 / 0,3638` | VSTAN `0,5932 / 0,3636` · SKNN `0,5788 / 0,3370` · GRU4Rec `0,5669 / 0,3237` |
| Hidasi & Czapp (2023) — recall@20 / MRR@20 | GRU4Rec chính thức (BPR-max) `0,5187 / 0,2131` | Bản chính thức rút bớt tính năng cho khớp Torch-GRU4Rec `0,4639 / 0,1773` · Torch-GRU4Rec `0,4201 / 0,1633` |
| Latifi et al. (2021) | VSTAN_EBR `0,7062 / 0,4432` | STAN `0,6747 / 0,4411` · VSTAN `0,6745 / 0,4397` · GRU4Rec `0,6172 / 0,4196` |
| Ludewig & Jannach (2018) | S-SKNN `0,591 / 0,345` | S-KNN `0,583 / 0,337` · GRU4Rec (bản đầu) `0,480 / 0,243` |
| **Dự án — `next` (Test)** | **Reranker `full_signals` `0,6963 / 0,4425`** | Reranker `session_signals` `0,6871 / 0,4368` · Reranker `behavior_features` `0,6643 / 0,4283` · GRU4Rec gốc `0,6199 / 0,3941` · VSTAN `0,6046 / 0,3853` |

Hai quy luật của công bố được lặp lại ở dự án, và một kết luận của công bố giúp giải thích điểm khác:

| Quy luật / kết luận trong công bố | Ở dự án | Mức độ |
| --- | --- | --- |
| STAN/VSTAN xếp hạng tốt hơn SKNN, chủ yếu ở MRR (Ludewig 2021: `0,3638 / 0,3636` so với `0,3370`) | Validation: MRR `0,4001 / 0,4007` so với `0,3740`, HR ngang ≈ `0,613` | Lặp lại trực tiếp |
| Nhắc lại sản phẩm đã gặp tăng điểm (Latifi 2021, VSTAN → EBR: HR `+4,7%`, MRR `+0,8%`) | VSTAN → Reranker 29 ĐT: HR `+9,9%`, MRR `+11,2%`; → `full_signals`: HR `+15,2%`, MRR `+14,8%` | Lặp lại (cơ chế khác: học xếp hạng thay vì cộng điểm cố định) |
| GRU4Rec đủ tính năng chính thức mạnh hơn khi bị rút bớt tính năng và mạnh hơn bản cài lại (Hidasi & Czapp 2023: `0,5187 > 0,4639 > 0,4201` recall@20) | GRU4Rec gốc `0,6199` HR, vượt VSTAN `0,6046`, ngược với Ludewig et al. (2021) và Latifi et al. (2021) | Gián tiếp: ở giao thức cũ v1.3.2, bản PyTorch chính thức đạt NDCG@20 `0,3888` so với `0,3951` của dự án trên Validation; chưa chạy lại ở giao thức v2.0.0 |

### Độ lệch so với công bố và nguyên nhân (tư liệu phản biện)

Slide chỉ trình bày phương pháp và kết quả của các công bố; phần dưới đây dùng khi hội đồng hỏi vì sao trị tuyệt đối khác nhau.

| Độ lệch | Số liệu (`@20`) | Nguyên nhân chính | Bằng chứng trong dự án |
| --- | --- | --- | --- |
| Mô hình đơn tầng cao hơn Ludewig et al. (2021) | HR: VSTAN `+0,0114` (gần ngang), GRU4Rec `+0,0530` | VSTAN gần ngang nên tiền xử lý tương đương; phần dư có thể do Train dài hơn (`80%` số sự kiện, khoảng 107 ngày) thay vì từng lát nhỏ | Bài toán `next`: thêm hành vi vào Tầng 1 không tăng (`0,4456 → 0,4450`) |
| GRU4Rec nhỉnh hơn VSTAN, ngược Ludewig et al. (2021) và Latifi et al. (2021) | Test HR `0,6199` so với `0,6046` | Có thể do GRU4Rec cài lại theo các tính năng chính của bản chính thức: BPR-max, `2.048` mẫu âm dùng chung, constrained embedding | Hidasi & Czapp (2023): bản cài lại thấp hơn bản chính thức (`0,4201 < 0,5187` recall@20) |
| Hơi thấp hơn Latifi et al. (2021) | `full_signals`: HR `−0,0099`, MRR `−0,0007` (bản 29 ĐT: `−0,0419`, `−0,0149`) | Cả hai đều dùng các phiên trước, nhưng Latifi chỉ giữ người dùng có từ `3` phiên, còn dự án giữ mọi người dùng (`71,16%` visitor chỉ có `1` sự kiện) | VSTAN của Latifi đã cao hơn VSTAN của dự án `0,0699` HR, nên khoảng cách nằm ở dữ liệu |
| Xếp hạng lại tăng nhiều hơn BOOST/REMIND | So với VSTAN: HR `+9,9%`, MRR `+11,2%` (Latifi: `+4,7%`, `+0,8%`) | LambdaRank học trọng số cho `29` đặc trưng trên ứng viên hai nguồn; BOOST/REMIND cộng điểm cố định | Nhóm `repeat` chiếm `13,7%` gain ở `next`; điểm Tầng 1 chiếm `77,0%` |

Các nguyên nhân trên suy ra từ khác biệt thiết lập; dự án không chạy lại theo giao thức từng công bố nên chưa tách riêng ảnh hưởng của từng yếu tố.

### 5.1. Cách đọc các độ lệch: yếu tố nào đẩy điểm lên, yếu tố nào kéo điểm xuống

Hai con số `HR@20` của hai bài báo chỉ so được trực tiếp khi dữ liệu, cách chia tập và cách cài đặt giống hệt nhau. Bảng dưới liệt kê các yếu tố thiết lập khác nhau và hướng tác động dự kiến lên điểm của dự án. Nhờ đó có thể biết độ lệch nào do phương pháp, độ lệch nào do thiết lập.

| Yếu tố thiết lập | Dự án | Công bố | Tác động dự kiến lên điểm của dự án | Độ lớn |
| --- | --- | --- | --- | --- |
| Giữ hay gộp lượt lặp | Giữ: `42,61%` đích Test là item đã có trong tiền tố | Ludewig (2018, 2021), Latifi giữ; Hidasi & Czapp gộp lượt lặp liền nhau | **Tăng** so với Hidasi & Czapp: item lặp rất dễ đoán (ở bài toán `strong`, NDCG@20 của đích lặp `0,9634` so với đích mới `0,1205`) | Lớn, chỉ khi so với Hidasi & Czapp |
| Lượng dữ liệu huấn luyện | `80%` số sự kiện theo thời gian (khoảng 107 ngày) | 5 lát nhỏ, mỗi lát Test ~2 ngày; hoặc Test 7 ngày | **Tăng**: nhiều phiên láng giềng và nhiều mẫu học hơn | Vừa |
| Ngưỡng phiên | 30 phút | Ludewig & Jannach (2018), Latifi: 30 phút; Hidasi & Czapp: 1 giờ; Ludewig (2021): không nêu | **Không rõ chiều** khi so với Hidasi & Czapp (ngưỡng dài hơn cho phiên dài hơn) | Nhỏ |
| Độ dài Test | `15,4` ngày | ~2 ngày hoặc 7 ngày | **Giảm**: Test càng xa thời điểm huấn luyện thì xu hướng càng lệch; một phần đã được giảm bớt vì item ngoài từ vựng bị lọc | Nhỏ đến vừa |
| Ba loại hành vi | Dùng `view`/`addtocart`/`transaction` | Ludewig & Jannach (2018) và Hidasi & Czapp (2023) chỉ dùng `view`; Ludewig (2021), Latifi không nêu | **Gần như không** ở Tầng 1 (`−0,0006` NDCG@20 `next`); **tăng nhỏ** ở Tầng 2 (`+0,0026` NDCG@20 `next`) | Nhỏ |
| Lịch sử nhiều phiên của người dùng | Có ở cấu hình cuối; `36,7%` truy vấn Test có phiên trước | Latifi dùng, và bỏ người dùng có `< 3` phiên | **Giảm** so với Latifi (nhiều khách không có lịch sử); **tăng** so với các bài chỉ dùng phiên hiện tại (`+0,0066` NDCG@20) | Vừa |
| Bản cài đặt GRU4Rec | Cài lại bằng PyTorch theo tính năng chính thức: BPR-max, `2.048` mẫu âm, constrained embedding (bộ tối ưu khác bản chính thức) | Ludewig (2018, 2021) dùng bản và cấu hình cũ hơn; Hidasi & Czapp dùng bản Theano chính thức | **Tăng** riêng cho GRU4Rec so với Ludewig | Lớn với GRU4Rec |

Ý nghĩa: khi tất cả yếu tố của một cặp so sánh cùng chiều, phần chênh lệch không thể quy hết cho phương pháp. Khi một mô hình đơn giản (VSTAN) gần ngang công bố, có thể tin rằng tiền xử lý tương đương, và phần chênh lệch còn lại của các mô hình khác mới đáng xét.

### 5.2. Giải thích chi tiết theo từng công bố và đánh giá tốt hay xấu

**(1) So với Ludewig et al. (2021) — mốc đối chiếu chính.**

| Mô hình | Dự án (Test) HR / MRR | Công bố HR / MRR | Chênh lệch HR | Chênh lệch MRR |
| --- | --- | --- | --- | --- |
| VSTAN | 0,6046 / 0,3853 | 0,5932 / 0,3636 | `+0,0114` (`+1,9%`) | `+0,0217` (`+6,0%`) |
| GRU4Rec | 0,6199 / 0,3941 | 0,5669 / 0,3237 | `+0,0530` (`+9,3%`) | `+0,0704` (`+21,7%`) |
| Tốt nhất, chỉ phiên hiện tại (`session_signals` / STAN) | 0,6871 / 0,4368 | 0,5938 / 0,3638 | `+0,0933` (`+15,7%`) | `+0,0730` (`+20,1%`) |
| Tốt nhất (`full_signals` / STAN) | 0,6963 / 0,4425 | 0,5938 / 0,3638 | `+0,1025` (`+17,3%`) | `+0,0787` (`+21,6%`) |

- *Tại sao VSTAN gần ngang:* cùng giữ lượt lặp, cùng bỏ item `< 5` và phiên 1 tương tác (Ludewig 2021 không nêu ngưỡng phiên; mốc 30 phút là của Ludewig & Jannach 2018); VSTAN không dùng hành vi. Lệch `1,9%` HR là trong phạm vi do khác lát dữ liệu. **Đánh giá: tốt.** Đây là bước kiểm tra tính đúng: bản VSTAN tự cài đặt của dự án tái hiện gần đúng con số công bố, nên phần tiền xử lý và thước đo đáng tin.
- *Tại sao GRU4Rec cao hơn nhiều:* VSTAN chỉ lệch `1,9%` mà GRU4Rec lệch `9,3%`, nên phần chênh thêm nhiều khả năng đến từ bản cài đặt hơn là từ dữ liệu. Dự án cài lại GRU4Rec theo các tính năng chính của bản chính thức (BPR-max, `2.048` mẫu âm dùng chung, constrained embedding); bộ tối ưu, `sample_alpha`, `bpreg` và số epoch khác bản chính thức. Hidasi & Czapp (2023) cũng chỉ ra bản cài lại Torch-GRU4Rec cho điểm thấp hơn bản chính thức (`0,4201` so với `0,5187` recall@20). **Đánh giá: tốt** cho dự án, nhưng đây là giải thích hợp lý chứ chưa phải kết luận đã kiểm chứng ở giao thức v2.0.0.
- *Tại sao Reranker cao hơn mốc tốt nhất:* một phần nhờ tầng xếp hạng lại (cùng dữ liệu, so với VSTAN của chính dự án: HR `+15,2%`), một phần nhờ Train lớn hơn. **Đánh giá: tốt có điều kiện.** Có thể nói "cao hơn mốc đơn tầng trong thiết lập tương đương", không nói "vượt trạng thái nghệ thuật".

**(2) So với Hidasi & Czapp (2023) — kiểm tra bản cài đặt GRU4Rec.**

| | Dự án | Công bố |
| --- | --- | --- |
| GRU4Rec BPR-max HR (recall) / MRR | 0,6199 / 0,3941 (Test) | 0,5187 / 0,2131 |
| So với mốc khác | GRU4Rec `0,6199` > VSTAN `0,6046` HR (Test) | Bản chính thức `0,5187` > Torch-GRU4Rec `0,4201` recall@20 |

- *Tại sao điểm tuyệt đối cao hơn rất nhiều (HR `+0,1012`, MRR `+0,1810`):* Hidasi & Czapp gộp lượt lặp liền nhau và chỉ dùng lượt xem, nên các đích "dễ" (xem lại đúng sản phẩm vừa xem) bị loại khỏi Test; họ còn dùng ngưỡng phiên 1 giờ và Test 7 ngày. Dự án giữ lặp: `42,61%` đích Test đã có trong tiền tố. Chênh lệch MRR (`+85%`) lớn hơn hẳn HR (`+19,5%`), và điều này khớp với giải thích: đích lặp thường được xếp ngay hạng 1–2 nên MRR tăng mạnh nhất. **Đánh giá: trung tính.** Không thể kết luận GRU4Rec của dự án tốt hơn của tác giả, vì hai bài toán khác độ khó.
- *Điều so sánh được:* chiều của kết luận "cài các tính năng chính thức làm GRU4Rec mạnh". Ở công bố, bản chính thức hơn bản cài lại; ở dự án, GRU4Rec cài theo các tính năng chính vượt VSTAN. **Đánh giá: tốt nhưng gián tiếp.** Dự án từng chạy bản PyTorch chính thức ở giao thức cũ v1.3.2 (NDCG@20 Validation: `0,3888` so với `0,3951`), chưa chạy lại ở giao thức v2.0.0.

**(3) So với Latifi et al. (2021) — mốc cao nhất, có lịch sử người dùng.**

| Mức so sánh | HR: dự án − công bố | MRR: dự án − công bố |
| --- | --- | --- |
| VSTAN (chưa xếp hạng lại) | `0,6046 − 0,6745 = −0,0699` (`−10,4%`) | `0,3853 − 0,4397 = −0,0544` (`−12,4%`) |
| Reranker 29 đặc trưng, chỉ phiên hiện tại (so với VSTAN_EBR) | `0,6643 − 0,7062 = −0,0419` (`−5,9%`) | `0,4283 − 0,4432 = −0,0149` (`−3,4%`) |
| **Cấu hình cuối, có phiên trước (so với VSTAN_EBR)** | `0,6963 − 0,7062 = −0,0099` (`−1,4%`) | `0,4425 − 0,4432 = −0,0007` (`−0,2%`) |
| Mức tăng so với VSTAN của chính mỗi bên | Dự án `+15,2%`; Latifi `+4,7%` | Dự án `+14,8%`; Latifi `+0,8%` |

- *Tại sao Tầng 1 thấp hơn:* Latifi chỉ giữ người dùng có từ 3 phiên. Dự án giữ mọi người dùng, và trong RetailRocket `71,16%` visitor chỉ có 1 sự kiện. Ngay ở VSTAN, cùng thuật toán, Latifi đã cao hơn `0,0699` HR, nên khoảng cách nằm ở dữ liệu đầu vào. **Đánh giá: xấu về trị tuyệt đối, nhưng có nguyên nhân rõ và không phải lỗi phương pháp.**
- *Điểm tích cực:* tầng xếp hạng lại thu hẹp khoảng cách HR từ `0,0699` xuống `0,0099` (`~86%`), và khoảng cách MRR từ `0,0544` xuống `0,0007` (`~99%`); riêng bản 29 đặc trưng thu hẹp `~40%` và `~73%`. Lý do: LambdaRank học trọng số cho từng đặc trưng, còn BOOST/REMIND chỉ cộng một lượng điểm cố định cho item lặp. **Đánh giá: tốt.**
- *Đã làm:* thêm các phiên trước của người dùng vào Tầng 2 (`NB10`), nhờ đó thu hẹp phần lớn khoảng cách. Hai con số gần bằng nhau không có nghĩa hai hệ thống ngang nhau, vì tập người dùng và cách chia tập khác nhau.

**(4) So với Ludewig & Jannach (2018) — mốc gốc, bổ trợ.**

- S-SKNN `0,591 / 0,345`, S-KNN `0,583 / 0,337`; SKNN của dự án trên Validation `0,6136 / 0,3740`. Mức chênh khoảng `+0,03` cũng giống khi so với Ludewig (2021) và do cùng nguyên nhân (Train lớn hơn). **Đánh giá: trung tính.**
- GRU4Rec năm 2018 chỉ đạt `0,480 / 0,243`, thấp hơn rất xa bản của dự án (`0,6199 / 0,3941`). Bài này dùng dữ liệu chỉ có `view` (mục 4.2, tr. 16), mỗi lát 25 ngày Train + 2 ngày Test, và bản GRU4Rec của thời điểm đó. **Đánh giá: tốt**, củng cố kết luận rằng chất lượng cài đặt GRU4Rec quyết định thứ bậc GRU4Rec – KNN.

**(5) So với các mô hình đồ thị gần đây (chỉ tham khảo).** Các bài này dùng một bản tiền xử lý RetailRocket khác (`433.643`–`433.648` mẫu huấn luyện, `15.132` mẫu Test, `36.968` sản phẩm) và ghi `P@20` / `MRR@20`; với một đích mỗi mẫu, `P@20` của họ chính là `HR@20`.

| Công bố | Mô hình | HR@20 | MRR@20 | Nguồn |
| --- | --- | ---: | ---: | --- |
| Yang & Liang (2024) | MGCOT | 0,6378 | 0,3389 | arXiv:2412.11105, Bảng 2 |
| — (số do bài trên báo lại) | MSGAT (2023) | 0,6368 | 0,3321 | arXiv:2412.11105, Bảng 2 |
| GSN-IAS (2022) | GSN-IAS | 0,5713 | 0,2997 | arXiv:2202.09502, Bảng 3 |
| Xia et al. (2021) | COTREC | 0,5617 | 0,2997 | arXiv:2108.10560, Bảng 2 |
| **Dự án** | `session_signals` / `full_signals` | **0,6871 / 0,6963** | **0,4368 / 0,4425** | `reports/11_test_reranker_mo_rong/` |

- Điểm của dự án cao hơn, nhưng **không kết luận được là vượt các mô hình này**. STAN chỉ đạt `0,5348 / 0,2681` trong bài GSN-IAS, còn STAN của dự án đạt `0,6130 / 0,4001` trên Validation, nên bản dữ liệu của dự án dễ hơn đáng kể.
- **Đánh giá: trung tính.** Muốn so trực tiếp phải chạy các mô hình đồ thị trên đúng cách chia tập của dự án.

### 5.3. Tổng hợp: độ lệch nào tốt, độ lệch nào xấu

| Độ lệch | Đánh giá | Lý do ngắn gọn |
| --- | --- | --- |
| VSTAN gần ngang Ludewig (2021), `+1,9%` HR | Tốt | Chứng tỏ tiền xử lý và thước đo tương đương, cài đặt VSTAN đúng |
| GRU4Rec cao hơn Ludewig (2018, 2021) và vượt VSTAN | Tốt | Có thể nhờ cài lại theo các tính năng chính của bản chính thức; khớp cảnh báo của Hidasi & Czapp |
| Xếp hạng lại tăng nhiều hơn BOOST/REMIND | Tốt | LambdaRank học từ 29 đặc trưng thay vì cộng điểm cố định |
| Điểm tuyệt đối cao hơn Hidasi & Czapp rất nhiều | Trung tính | Do giữ lượt lặp, bài toán dễ hơn; không phải bằng chứng phương pháp tốt hơn |
| Xấp xỉ Latifi (2021): HR `−1,4%`, MRR `−0,2%` | Tốt có điều kiện | Đã dùng các phiên trước của người dùng; vẫn khác tập người dùng nên không kết luận hơn kém |
| Cao hơn các mô hình đồ thị 2021–2024 | Trung tính | Bản tiền xử lý khác và dễ hơn; chưa chạy trên cùng cách chia tập |
| Bài toán `strong` | Không so sánh được | Không công bố nào có bài toán tương ứng |

**Câu chốt khi trình bày:** "Trị tuyệt đối chỉ so sánh tương đối vì khác cách chia tập. Bằng chứng chính là: (i) VSTAN tái hiện gần đúng công bố nên thiết lập tương đương; (ii) hai quy luật của công bố được lặp lại; (iii) điểm khác duy nhất (GRU4Rec > VSTAN) có thể giải thích bằng việc cài GRU4Rec theo các tính năng chính của bản chính thức, phù hợp cảnh báo của Hidasi & Czapp (2023)."

---

## 6. Khó khăn – Cách giải quyết và giới hạn

| Khó khăn gặp phải | Cách giải quyết đã triển khai |
| --- | --- |
| Rò rỉ thời gian qua biên phiên, sự kiện đồng thời và thuộc tính tương lai | Chia nguyên phiên `80/10/10` bỏ `47` phiên biên; gộp `2.143` nhóm đồng thời; tra cứu *as-of* `≤ t` |
| Mất cân bằng cực đoan (`96,68%` `view` vs `0,81%` `transaction`) | Không ép trọng số vào Tầng 1; tách 2 bài toán `next` & `strong` và đưa `16` ĐT hành vi + `CoCartGraph` vào Tầng 2 |
| `VSTAN` thiếu ứng viên ở `15,49%` truy vấn Test còn `GRU4Rec` yếu hơn ở `strong` | Hợp nhất ứng viên đa nguồn `Top-100 VSTAN ∪ Top-100 GRU gốc ∪ Prefix` để bù trừ độ phủ (`GRU` `0,00%` fallback) |
| Tránh rò rỉ khi huấn luyện Tầng 2 trên Validation | Huấn luyện `2-fold OOF` theo nguyên phiên trên Validation, refit `100%` Val và chốt cấu hình trước khi chấm Test |

**Giới hạn cần lưu ý:** (1) Kết quả Test mang tính *post-hoc* và mới đánh giá ngoại tuyến trên 1 bộ dữ liệu công khai (`seed = 2026`), chưa A/B trực tuyến; (2) quy trình tiền xử lý lọc bỏ item `< 5` trên Train và OOV nên chưa đo riêng tác động cold-start sản phẩm mới; (3) hiệu năng sản phẩm mới ở bài toán `strong` còn thấp (`0,1680` ở cấu hình cuối), là hướng mở ưu tiên kết hợp thêm đặc trưng danh mục/nội dung.

---

## 7. Tài liệu tham khảo đối chiếu (4 công bố trên RetailRocket)

1. **[Ưu tiên 1]** Ludewig, M., Mauro, N., Latifi, S., & Jannach, D. (2021). *Empirical analysis of session-based recommendation algorithms*. UMUAI, 31, 149–181.
2. **[Ưu tiên 2]** Hidasi, B., & Czapp, Á. T. (2023). *The Effect of Third Party Implementations on Reproducibility*. ACM RecSys 2023.
3. **[Ưu tiên 3]** Latifi, S., Mauro, N., & Jannach, D. (2021). *Session-aware recommendation: A surprising quest for the state-of-the-art*. Information Sciences, 573, 291–315.
4. **[Ưu tiên 4]** Ludewig, M., & Jannach, D. (2018). *Evaluation of Session-based Recommendation Algorithms*. UMUAI, 28(4–5), 331–390.

Tham khảo thêm (mục 5.2, phần 5): MGCOT (arXiv:2412.11105), GSN-IAS (arXiv:2202.09502), COTREC (arXiv:2108.10560).
