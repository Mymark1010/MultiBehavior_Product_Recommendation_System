# Đánh giá (protocol v1.5.0)

> **Trạng thái:** đã chạy đủ pipeline `v1.5.0` (validation 29–30/11/2026, Test sáng 30/11/2026). Số liệu dưới đây lấy từ `reports/v1.5/`. Kết quả cũ (`v1.3.2`, khác bộ lọc ứng viên nên **không so trực tiếp được**) nằm ở [`Đánh giá (v1.3.2).md`](<Đánh giá (v1.3.2).md>).

## 1. Cách đánh giá

- **Bài toán chính (`next`):** dự đoán tập sản phẩm của nhóm timestamp kế tiếp (mọi hành vi), phiên cắt theo ngưỡng 30 phút, Top-20.
- **Bài toán hướng mua (cho reranker):** `strong` (query có target thêm giỏ/mua ở nhóm kế tiếp $g_{t+1}$), `strong_rest` (query có ít nhất một món được thêm giỏ/mua trong phần còn lại của phiên sau $t$).
- **Mẫu số:** mọi query có tập đích không rỗng, kể cả target ngoài vocabulary hoặc đang `available = 0` (tính 0 điểm).
- **Bộ lọc ứng viên:** trong vocabulary của tập fit, `known_at_ms <= t`, và bản ghi `available` gần nhất $\le t$ khác `0` (chưa có bản ghi thì giữ lại) — cùng một luật duy nhất cho cả đánh giá lẫn demo (`CandidateFilter.from_protocol`).

### 1.1. Bốn thang đo tại $K = 20$ (`src/rr/metrics.py`)

Với truy vấn $q$, tập đích $G_q$ (ID gốc, kể cả item ngoài vocabulary) và danh sách gợi ý không trùng $L_q = (\hat{i}_1, \dots, \hat{i}_{20})$ (vị trí thiếu đệm `-1`, luôn tính trượt):

| Thang đo | Công thức cho một truy vấn | Ý nghĩa |
| --- | --- | --- |
| **HR@20** | $\mathbb{I}\big(\lvert L_q \cap G_q\rvert > 0\big)$ | Tỷ lệ truy vấn trúng ít nhất một sản phẩm đúng |
| **Recall@20** | $\lvert L_q \cap G_q\rvert \,/\, \lvert G_q\rvert$ | Tỷ lệ sản phẩm đúng được phủ (gần bằng HR@20 vì ~99,8% query có $\lvert G_q\rvert = 1$) |
| **MRR@20** | $1 / r_1$ nếu hit đầu tiên ở hạng $r_1 \le 20$, ngược lại $0$ | Mức độ ưu tiên vị trí đầu tiên trúng |
| **NDCG@20** *(chính)* | $\text{DCG}/\text{IDCG}$, với $\text{DCG} = \sum_{r=1}^{20} \frac{\mathbb{I}(\hat{i}_r \in G_q)}{\log_2(r+1)}$, IDCG trên $\min(\lvert G_q\rvert, 20)$ vị trí | Chất lượng toàn bộ thứ hạng, chuẩn hóa về $[0; 1]$ |

### 1.2. Các nhóm lát cắt được báo cáo

| Nhóm | Ý nghĩa |
| --- | --- |
| Mọi query (`all`) | Kết quả tổng thể chính |
| Target trùng hệt nhóm cuối / còn lại (`other_queries`) | Tách phần "lặp lại tầm thường" khỏi phần mô hình thật sự học được |
| Target mới / lặp (`new_targets` / `repeat_targets`) | Khả năng gợi ý món chưa xem trong phiên |
| Target thêm giỏ/mua / chỉ xem (`strong_behavior_targets`) | Tác dụng với bước có ý định mua |
| Độ dài prefix `1`, `2–4`, `5–9`, `10+` | Phân tích hiệu năng theo phiên ngắn / dài |
| Món đã trong giỏ / chưa trong giỏ (bài toán hướng mua) | Kết luận về hành vi dựa trên nhóm **chưa trong giỏ** (`cart_targets_not_in_cart`), đối chứng thêm luật mốc gợi ý món đang trong giỏ |
| Prefix có / không có thêm giỏ, mua (`cart_prefix` / `view_only_prefix`) | Kiểm tra xem đóng góp của hành vi có tăng mạnh khi tiền tố đã có tín hiệu mạnh không |

### 1.3. Kiểm định thống kê và các cặp so sánh chính

- **Cặp đối chứng chính (`configs/protocol.json`):**
  1. `gru4rec − gru4rec_item` (trên từng seed: `2026, 2027, 2028`) để đo đóng góp của embedding hành vi trong mô hình chuỗi.
  2. `behavior_features − no_behavior`, `full − no_behavior`, và `full − behavior_features` (trên từng seed LightGBM: `2026, 2027, 2028`) cho cả 3 bài toán `next`, `strong`, `strong_rest`.
  3. `shuffled` / `shuffled_keep_last` so với prefix giữ nguyên thứ tự trên cả hai biến thể GRU4Rec (ablation thứ tự).
- **Bootstrap:** khoảng tin cậy 95% bằng bootstrap theo query (1.000 lần, seed `2026`); so sánh hai mô hình bằng paired bootstrap trên đúng cùng tập query.
- **`mde_80`:** $\text{mde}_{80} = 2{,}8 \times \text{SE}_{\text{bootstrap}}$ — chênh lệch thật nhỏ nhất mà cỡ mẫu phát hiện được với 80% công suất. Hiệu ứng nhỏ hơn mức này được ghi là **chưa đủ dữ liệu để kết luận**, không kết luận là *không có tác dụng*.
- **Tiêu chuẩn kết luận đa seed:** GRU4Rec chạy 3 seed, reranker chạy 3 seed. Chỉ kết luận "đa hành vi giúp ích" khi khoảng tin cậy 95% lớn hơn 0 ở **mọi** seed. Bootstrap theo query không tính dao động giữa các lần train, nên báo cáo luôn kèm trung bình $\pm$ độ lệch chuẩn qua các seed.

## 2. Kết quả `v1.5.0`

Mọi số là NDCG@20. GRU4Rec và reranker ghi trung bình ± độ lệch chuẩn qua 3 seed. Test: 92.468 query, tầng 1 fit lại trên `train + validation`; đây là **phân tích sau kiểm định** (mục 4, ý 1).

### 2.1. Mô hình tầng 1 trên Test

| Mô hình | HR@20 | MRR@20 | NDCG@20 | Không trùng nhóm cuối | Target thêm giỏ/mua | Target mới |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0,0139 | 0,0041 | 0,0061 | 0,0051 | 0,0133 | 0,0040 |
| VSTAN | 0,4238 | 0,2648 | 0,3013 | 0,1694 | **0,6820** | 0,1256 |
| GRU4Rec gốc | 0,4232 ± 0,0005 | **0,2669** ± 0,0009 | **0,3026** ± 0,0007 | 0,1718 ± 0,0011 | 0,6516 ± 0,0047 | **0,1311** ± 0,0002 |
| GRU4Rec đa hành vi | 0,4202 ± 0,0006 | 0,2654 ± 0,0007 | 0,3007 ± 0,0007 | **0,1728** ± 0,0004 | 0,6431 ± 0,0034 | 0,1292 ± 0,0009 |

VSTAN và GRU4Rec gốc gần như ngang nhau (chênh 0,0013). VSTAN mạnh hơn rõ ở target thêm giỏ/mua, GRU4Rec gốc mạnh hơn ở target mới.

### 2.2. Đa hành vi trong GRU4Rec: không giúp ích

Paired bootstrap `gru4rec − gru4rec_item` trên Test:

| Nhóm | Seed 2026 | Seed 2027 | Seed 2028 | CI > 0 ở mọi seed? |
| --- | --- | --- | --- | :---: |
| Mọi query | −0,0008 [−0,0016; −0,0001] | −0,0015 [−0,0022; −0,0008] | −0,0032 [−0,0039; −0,0025] | không |
| Không trùng nhóm cuối | +0,0021 [0,0012; 0,0029] | +0,0005 [−0,0004; 0,0015] | +0,0003 [−0,0005; 0,0011] | không |
| Target thêm giỏ/mua | −0,0079 [−0,0107; −0,0048] | −0,0064 [−0,0094; −0,0036] | −0,0112 [−0,0142; −0,0082] | không |
| Target mới | −0,0010 [−0,0018; −0,0001] | −0,0020 [−0,0027; −0,0011] | −0,0027 [−0,0036; −0,0019] | không |

Embedding hành vi làm GRU4Rec **kém đi một chút** trên tổng thể (trung bình −0,0018, lớn hơn `mde_80 = 0,0006`), và kém rõ nhất ở chính nhóm target thêm giỏ/mua. Chỉ nhóm "không trùng nhóm cuối" có xu hướng dương (trung bình +0,0010 [0,0005; 0,0015]) nhưng không đạt ở mọi seed. Validation cho cùng kết luận (−0,0013 [−0,0017; −0,0009]). Ở Session-KNN, gán trọng số cao hơn cho thêm giỏ/mua cũng làm điểm Validation giảm nhẹ (VSTAN 0,3249 → 0,3237), nên cấu hình được chọn là trọng số đều.

### 2.3. Reranker LightGBM trên Test

| Cấu hình | `next` (92.468 query) | `strong` (7.827) | `strong_rest` (16.619) |
| --- | --- | --- | --- |
| `no_behavior` | 0,3319 ± 0,0001 | 0,7184 ± 0,0002 | 0,4681 ± 0,0002 |
| `behavior_features` | 0,3336 ± 0,0001 | 0,7271 ± 0,0002 | 0,4738 ± 0,0002 |
| `full` (+ ứng viên GRU4Rec đa hành vi) | **0,3344** ± 0,0001 | **0,7273** ± 0,0004 | **0,4741** ± 0,0003 |
| Mốc: VSTAN | 0,3013 | 0,6820 | 0,4394 |
| Mốc: GRU4Rec gốc (seed 2026) | 0,3024 | 0,6544 | 0,4189 |
| Mốc: luật "gợi ý món đang trong giỏ" | — | 0,2306 | 0,1622 |

- **Xếp hạng lại là phần đóng góp lớn nhất:** ngay cả không dùng hành vi, reranker đã hơn mô hình tầng 1 tốt nhất khoảng **+0,03** ở `next` và `strong`. Theo `gain` của cấu hình `full` (Validation), nhóm đặc trưng lặp lại (`repeat`) chiếm 54% ở `next` và 77–88% ở hai bài toán hướng mua; điểm của mô hình tầng 1 chiếm 38% ở `next`; nhóm hành vi chỉ chiếm 2–8%.
- **Đặc trưng hành vi giúp nhỏ nhưng ổn định:** `behavior_features − no_behavior` = +0,0016 ở `next`, +0,0083 đến +0,0090 ở `strong`, +0,0057 ở `strong_rest`; CI > 0 ở cả 3 seed trên mọi query.
- **Phần lớn mức tăng ở bài toán hướng mua đến từ món đã nằm trong giỏ.** Trên nhóm `cart_targets_not_in_cart`, mức tăng chỉ còn +0,0011 đến +0,0018 ở `strong` và +0,0002 đến +0,0007 ở `strong_rest`, không đạt ở mọi seed, và cỡ của nó gần `mde_80` (0,0009–0,0018). Vì vậy chưa đủ bằng chứng rằng hành vi giúp đoán món **mới** sắp được thêm giỏ/mua.
- **Thêm ứng viên GRU4Rec đa hành vi (`full − behavior_features`):** +0,0008 đến +0,0009 ở `next` (CI > 0 ở mọi seed); ở `strong` và `strong_rest` dao động quanh 0 (−0,0002 đến +0,0008), không đạt ở mọi seed.

### 2.4. Thứ tự trong phiên

| So sánh (Test, seed 2026) | `gru4rec_item` | `gru4rec` |
| --- | --- | --- |
| Đúng thứ tự − xáo trộn toàn bộ | +0,0211 [0,0200; 0,0221] | +0,0199 [0,0189; 0,0209] |
| Đúng thứ tự − xáo trộn trừ nhóm cuối | +0,0027 [0,0022; 0,0032] | +0,0029 [0,0024; 0,0034] |

Khoảng 87% lợi ích của thứ tự nằm ở việc biết nhóm cuối là gì; thứ tự của phần còn lại chỉ thêm khoảng 0,003.

### 2.5. Validation (dùng để chọn cấu hình)

| Mô hình | NDCG@20 |
| --- | --- |
| Popularity | 0,0061 |
| VSTAN (`λ_idf = 2`, trọng số đều) | 0,3249 |
| GRU4Rec gốc / đa hành vi | 0,3265 ± 0,0004 / 0,3252 ± 0,0011 |
| Reranker `next`: `no_behavior` / `behavior_features` / `full` | 0,3553 / 0,3567 / 0,3577 |
| Reranker `strong`: `no_behavior` / `behavior_features` / `full` | 0,7260 / 0,7351 / 0,7347 |
| Reranker `strong_rest`: `no_behavior` / `behavior_features` / `full` | 0,4844 / 0,4882 / 0,4882 |

- **Khối khám phá (`discover_block`, NB08, seed chính `2026`):** khi loại bỏ toàn bộ sản phẩm đã xuất hiện trong tiền tố phiên (giống khối *Có thể bạn thích* trong demo), điểm trên nhóm `new_targets` tăng rõ rệt — `gru4rec_item` đạt **0,1668 NDCG@20 (`HR@20 = 0,3039`)** và `gru4rec` đạt **0,1649 (`HR@20 = 0,2990`)**, so với `0,1343` và `0,1328` khi giữ nguyên sản phẩm lặp. Mức tăng này phần lớn là đương nhiên: bỏ món đã xem thì có thêm chỗ cho món mới. Đổi lại, nếu dùng làm danh sách duy nhất thì NDCG@20 trên mọi query giảm từ `0,327` xuống `0,097`, vì mất hết target lặp. Vì vậy cách loại món đã xem phù hợp làm **khối riêng** để gợi ý món mới (*Có thể bạn thích*), đặt cạnh khối *Xem lại gần đây*, chứ không thay cho danh sách chính.

Số Validation của reranker là 2-fold OOF. Thứ tự giữa các mô hình và các kết luận chính trùng với Test. Khác biệt duy nhất ở lát cắt `view_only_prefix`: ba so sánh `next · behavior_features − no_behavior`, `strong_rest · behavior_features − no_behavior` và `strong_rest · full − no_behavior` đạt CI > 0 ở mọi seed trên Test nhưng không đạt trên Validation. Ở bài toán `next`, điểm Test thấp hơn Validation khoảng 0,023–0,024 ở mọi mô hình trừ Popularity, khớp với tỷ lệ target không thể trúng do hết hàng cao hơn ở Test (mục 4, ý 3); ở `strong` và `strong_rest` mức giảm là 0,008–0,016.

### 2.6. Trả lời câu hỏi trọng tâm

1. **Trong mô hình chuỗi:** đưa loại hành vi vào GRU4Rec bằng embedding cộng vào đầu vào **không giúp ích**, còn làm giảm nhẹ.
2. **Ở bước xếp hạng lại:** đặc trưng hành vi tăng điểm ổn định qua các seed, nhỏ ở `next` (+0,5%) và rõ hơn ở bài toán hướng mua (+1,2% ở `strong`). Phần tăng ở bài toán hướng mua chủ yếu là nhận ra món khách đã thêm vào giỏ.
3. **Đóng góp lớn nhất của hệ thống là reranker** (+0,03 so với VSTAN hoặc GRU4Rec), chủ yếu nhờ đặc trưng lặp lại (món đã xem bao nhiêu lần, cách bao xa) kết hợp điểm tầng 1, không phải nhờ hành vi.

## 3. Tệp kết quả

| Nội dung | Tệp | Notebook |
| --- | --- | :---: |
| Popularity, lưới Session-KNN mở rộng (kèm tham số còn ở biên) | `reports/v1.5/05_popularity.json`, `06_knn.json` | `05`, `06` |
| Tune riêng hai biến thể GRU4Rec trên cùng lưới 4 cấu hình | `reports/v1.5/07_gru_tuning.json` | `07` |
| Nhiều seed, đóng góp hành vi, ablation thứ tự, khối khám phá (validation) | `reports/v1.5/08_gru_seeds/metrics.json` | `08` |
| Reranker 3 bài toán × 3 cấu hình × 3 seed (validation, 2-fold OOF) | `reports/v1.5/09_reranker/metrics.json` | `09` |
| Diễn tập đóng băng trên validation (`RR_FINAL_SPLIT=validation`) | `reports/v1.5/10_final_rehearsal/metrics.json`, `frozen.json` | `10` |
| **Test** và bảng tóm tắt cuối cùng | `reports/v1.5/10_final/BAO_CAO_KET_QUA.md`, `metrics.json`, `frozen.json` | `10` |
| Kiểm tra demo khớp Top-20 validation & nhật ký chạy pipeline | `notebooks/11_demo.ipynb`, `reports/v1.5/progress.log` | `11` |

## 4. Giới hạn và tính trung thực của kết quả

1. **Test không còn "chưa ai nhìn".** Test đã được đọc một phần ở `v1.3.0`, đọc ở `v1.3.2`, và các thay đổi `v1.4.0`, `v1.5.0` được quyết định sau đó. Mọi số Test mới là **phân tích sau kiểm định (post-hoc)**.
2. **Report `v1.3.2` đã bị chỉnh sau lần chạy Test.** Bản gốc (commit `434dd85`) có thêm biến thể `train_only` và dùng một phiên bản `protocol.json` khác; các tệp trong `reports/10_final/` hiện nay đã bỏ biến thể đó và ghi mã băm protocol mới mà không chạy lại. Số liệu còn giữ lại trùng với bản gốc. Khi trích dẫn kết quả cũ nên dẫn bản ở commit `434dd85`.
3. **Thuộc tính `available` là snapshot theo tuần**, không phải tồn kho thời gian thực. Lọc theo nó làm khoảng 22,9% lượt target Validation và 27,4% lượt target Test không thể trúng (so với 5,3% và 9,3% khi không lọc).
4. **Đánh đổi khi học Reranker trên `validation` (2-fold OOF):** Thay vì cắt thêm khúc `train_rerank` từ đuôi tập `train` (sẽ làm hụt lịch sử ngắn 4,5 tháng của RetailRocket và phải train lại tầng 1 thêm một lượt trên CPU), dự án học LightGBM bằng 2-fold OOF trên `validation`. Thiết kế này **không rò rỉ dữ liệu Test**, nhưng có hai giới hạn cần nêu rõ: (i) điểm reranker trên chính `validation` có thể có độ lạc quan gián tiếp nhẹ vì siêu tham số tầng 1 đã chọn trên `validation`, và (ii) cỡ mẫu học cho bài toán hướng mua `strong` nhỏ hơn so với tập `train`.
5. **Một bộ dữ liệu** (RetailRocket), một cách chia thời gian.
6. **Đa số là lượt xem** (96,68% sự kiện), nên bài toán chính (`next`) chủ yếu đo khả năng đoán lượt xem tiếp theo; đó là lý do bổ sung hai bài toán hướng mua `strong` và `strong_rest` ở NB09–NB10.
7. **Đánh giá ngoại tuyến (offline):** Chưa có log hiển thị (*exposure*) và chưa đo tác động thực tế qua A/B test trực tuyến.
8. **Reranker trên Test dùng ứng viên từ tầng 1 đã fit lại.** Booster học trên danh sách của tầng 1 fit trên `train`, nhưng khi chấm Test thì nhận danh sách của tầng 1 fit lại trên `train + validation`, nên phân phối điểm đầu vào lệch một chút. Mức tăng +0,03 vẫn giữ nguyên trên Test, nên độ lệch này không làm đổi kết luận.
9. **Bootstrap theo query, không theo phiên.** Các query trong cùng một phiên không độc lập (rõ nhất ở `strong_rest`), nên khoảng tin cậy có thể hẹp hơn thực tế.
10. **Một vài booster `strong_rest` dừng rất sớm** (2–12 vòng lặp ở một số fold Validation) vì tập dừng sớm nhỏ, nên số của bài toán này nhiễu hơn. Độ lệch chuẩn qua seed trên Test vẫn nhỏ (≤ 0,0003).
11. **VSTAN còn hai tham số ở biên lưới đã nới** (`λ₂ = 30` ngày, `λ_idf = 2`). Các giá trị lân cận chỉ chênh dưới 0,0005 NDCG@20, nên mở rộng thêm khó thay đổi kết luận.
12. **Nhãn seed trong `reports/v1.5/09_reranker/metrics.json`:** trường `seed` của `behavior_contribution` bị seed bootstrap (`2026`) ghi đè. Các bản ghi lần lượt theo seed LightGBM `2026, 2027, 2028`, và kết luận "CI > 0 ở mọi seed" không bị ảnh hưởng. Lỗi đã sửa trong NB09 và NB10 trước khi chấm Test, nên report Test ghi đúng.

## 5. Ngoài phạm vi `v1.5.0`

Bộ dữ liệu thứ hai; mô hình tách lặp/khám phá (kiểu RepeatNet); embedding danh mục cho sản phẩm mới; ghép embedding hành vi qua MLP; đánh giá nhiều cửa sổ thời gian; khôi phục ItemKNN và lần chạy GRU4Rec bản chính thức.

## 6. Đối chiếu công bố

Đối chiếu với Ludewig et al. (2021), Shehzad & Jannach (2024) và mốc của Hidasi & Czapp (2023) đã làm trên số `v1.3.2` (xem [tài liệu cũ](<Đánh giá (v1.3.2).md>), mục 3). Số `v1.5.0` không so trực tiếp được với các công bố này hay với `v1.3.2`, vì đã lọc hàng hết và tính target hết hàng là trượt. Hai thay đổi định tính so với `v1.3.2`:

- **Khoảng cách GRU4Rec − VSTAN gần như biến mất.** Ở `v1.3.2`, GRU4Rec hơn VSTAN khoảng +0,018 MRR@20 trên Test; ở `v1.5.0`, NDCG@20 chỉ chênh +0,0013 và MRR@20 +0,0021. Kết quả mới vì thế gần hơn với Ludewig et al. (2021), nơi STAN/VSTAN xếp trên GRU4Rec, dù vẫn chưa đảo chiều.
- **Đóng góp của hành vi trong GRU4Rec đổi dấu.** `v1.3.2` báo +0,0008 đến +0,0011 trên Test (một seed, hai biến thể dùng chung cấu hình); `v1.5.0` cho −0,0008 đến −0,0032 ở cả 3 seed, khi mỗi biến thể được tune riêng và hàng hết bị lọc. Hiệu ứng ở cả hai bản đều chỉ cỡ `mde_80`, nên kết luận chắc chắn hơn là "hành vi không giúp GRU4Rec một cách đáng kể".
