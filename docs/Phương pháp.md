# Cơ sở Lý thuyết và Kiến trúc Mô hình Hai tầng

Tài liệu trình bày cơ sở lý thuyết, kiến trúc đường ống hai tầng và cấu hình chốt cuối cùng cho toàn bộ các mô hình trong `src/rr/models/` (`NB05–NB09`).

---

## 1. Bài toán, câu hỏi nghiên cứu và danh mục phương pháp

Cho tiền tố phiên 30 phút $P_q = (g_1, \dots, g_t)$ gồm các *nhóm dấu thời gian*, hệ thống cần xuất danh sách có thứ tự gồm $K = 20$ sản phẩm phân biệt $L_q = (\hat{i}_1, \dots, \hat{i}_{20})$ cho nhóm kế tiếp $g_{t+1}$ trên hai tác vụ:
- **`next` (tác vụ chính):** dự đoán mọi sản phẩm xuất hiện ở $g_{t+1}$ (`view`, `addtocart`, `transaction`).
- **`strong` (tác vụ hướng mua):** tập con các truy vấn có ít nhất một hành vi ý định mạnh (`addtocart` hoặc `transaction`) ở $g_{t+1}$.

**Hai câu hỏi nghiên cứu:**
- **RQ1 (Đa hành vi):** Tín hiệu `view` / `addtocart` / `transaction` có lợi hơn khi đưa trực tiếp vào mô hình Tầng 1 hay khi tách thành đặc trưng định lượng ở Tầng 2?
- **RQ2 (Thứ tự chuỗi):** Trong `GRU4Rec`, bao nhiêu phần trăm lợi ích đến từ toàn bộ thứ tự tiền tố và bao nhiêu phần trăm tập trung ở nhóm tương tác cuối $g_t$?

### Tổng quan bốn họ phương pháp thống nhất cuối cùng

| Nhóm | Phương pháp | Vai trò & quyết định chốt |
| --- | --- | --- |
| Mốc tối thiểu | **Popularity** (`pop_v1_c10_b10`) | Đếm tương tác có trọng số `1:10:10`; làm mốc cơ sở và lớp dự phòng Top-2000 |
| Tầng 1 — Thống kê phiên | **Session-KNN** (`SKNN → STAN → VSTAN`) | Truy hồi láng giềng phiên bằng ma trận thưa CSR; chốt **VSTAN trọng số đều** (`1:1:1`) |
| Tầng 1 — Học sâu tuần tự | **GRU4Rec** (`BPR-max`, `h=224`) | Bản chính thức với *Constrained Embedding*; đối chứng `gru4rec_item` vs `gru4rec` và Order Ablation |
| Tầng 2 — Xếp hạng lại | **LightGBM LambdaRank Reranker** | Hợp nhất `Top-100 VSTAN ∪ Top-100 GRU gốc ∪ Prefix`, chấm lại bằng `29` đặc trưng + `CoCartGraph` |

*(Ghi chú: `ItemKNN` trong đề xuất giữa kỳ đã được loại bỏ vì `Session-KNN` tổng quát hơn theo ngữ cảnh phiên.)*

---

## 2. Các mô hình Tầng 1 (Truy hồi và đối chứng)

### 2.1. Popularity có trọng số hành vi (`src/rr/models/baselines.py`, `NB05`)
Điểm phổ biến của sản phẩm $i$ trên tập fit là tổng trọng số sự kiện $\sum w_b$ với $b \in \{\text{view}, \text{addtocart}, \text{transaction}\}$. Cấu hình chọn trên Validation là `pop_v1_c10_b10` (`1:10:10`), đạt `NDCG@20 = 0,0061` (cao hơn bản đều `0,0049`) và cung cấp danh sách dự phòng Top-2000 cho mọi mô hình.

### 2.2. Họ Session-KNN tối ưu bằng ma trận CSR (`src/rr/models/baselines.py`, `NB06`)
Tìm $k = 200$ phiên láng giềng trong cửa sổ $500$ phiên gần nhất của tập fit có độ tương đồng cao nhất với tiền tố $P_q$:
- **SKNN:** độ tương đồng Cosine trên tập sản phẩm phiên (`NDCG@20 Val = 0,3085`).
- **STAN:** bổ sung suy giảm vị trí trong tiền tố ($\lambda_1 = 1,0$), suy giảm độ mới phiên láng giềng ($\lambda_2 = 30$ ngày $= 2.592.000.000\text{ ms}$) và khoảng cách trong phiên láng giềng ($\lambda_3 = 0,5$) → tăng lên `0,3244`.
- **VSTAN:** nhân thêm trọng số độ hiếm nghịch đảo tài liệu ($\lambda_{\text{idf}} = 2,0$) → đạt `0,3249`. Tăng trọng số hành vi (`1:2:5` trở lên) làm giảm điểm còn `0,3237`, nên hệ thống chốt **VSTAN trọng số đồng nhất (`uniform`)**.

### 2.3. Mô hình học sâu tuần tự GRU4Rec (`src/rr/models/gru.py`, `NB07`)
**Kiến trúc & bản chất Embedding ($e_v$ và $h_t$):**
- **Bảng embedding sản phẩm $E \in \mathbb{R}^{|V| \times 224}$ (*Constrained Embedding* / chia sẻ trọng số):** Mỗi sản phẩm $v$ ứng với một dòng $e_v \in \mathbb{R}^{224}$ trong bảng $E$. Khác với hướng học trước bằng Word2Vec (vốn cũng chỉ học trên cùng tập log ẩn danh RetailRocket), bảng $E$ được khởi tạo và huấn luyện **trực tiếp cùng toàn bộ mạng (*end-to-end*)** qua lan truyền ngược để tối ưu thẳng mục tiêu dự đoán bước kế tiếp.
- **Nhóm dấu thời gian & trạng thái ẩn $h_t$:** Tại mỗi nhóm mốc $g_t$, vector đầu vào $x_t$ tổng hợp embedding của các sự kiện trong $g_t$ (tối đa `max_len = 51`), sau đó đi qua **1 lớp GRU có kích thước ẩn $224$** để cập nhật trạng thái ẩn $h_t = \text{GRU}(x_t, h_{t-1}) \in \mathbb{R}^{224}$ (với $h_0 = 0$).
- **Cùng không gian tính điểm:** Nhờ chia sẻ trọng số đầu vào–đầu ra (*Constrained Embedding*), vector ngữ cảnh dự đoán $h_t$ và vector sản phẩm $e_v$ nằm trong **cùng một không gian $\mathbb{R}^{224}$**; điểm xếp hạng của ứng viên $v$ là tích vô hướng $\hat{r}_v = h_t^\top e_v$ (tương tự cơ chế logit ở mô hình ngôn ngữ).

**Hàm mất mát & siêu tham số chốt (`models/gru4rec*/config.json`):**
- `hidden = 224`, `batch_size = 80`, `n_neg = 2048` (`sample_alpha = 0,5`), `dropout_embed = 0,5`, `dropout = 0,05`, `lr = 0,002`, `epochs = 2`, `seed = 2026`.
- Đối chiếu 2 hàm mất mát trên Validation: **BPR-max** (`bpreg = 1,0`, `elu = 0,5`) tập trung phạt các mẫu âm có điểm cao theo trọng số softmax $s_j$, đạt `NDCG@20 = 0,3269` — vượt **Log-Q Cross-Entropy** (`0,2955`) tới `+0,0314`.

**Thiết kế đối chứng RQ1 và RQ2:**
- **RQ1 (`gru4rec_item` vs `gru4rec`):** `gru4rec_item` chỉ dùng chỉ số sản phẩm; `gru4rec` cộng thêm vector embedding loại hành vi (`view`, `addtocart`, `transaction`) vào $x_t$ trước lớp GRU.
- **RQ2 (Order Ablation):** Trên cùng trọng số đã huấn luyện, đánh giá suy luận dưới 3 chế độ: giữ nguyên thứ tự (`ordered`), xáo trộn toàn bộ tiền tố (`shuffled`), và xáo trộn phần trước nhưng giữ nguyên nhóm cuối (`shuffled_keep_last`).

---

## 3. Kiến trúc Hai tầng và LightGBM LambdaRank Reranker (`src/rr/models/rerank.py`, `NB08`)

### 3.1. Luồng Pipeline End-to-End và sinh ứng viên đa nguồn
`VSTAN` mạnh về tín hiệu ý định giỏ/mua nhưng tỷ lệ phải dự phòng (fallback) trên Test lên tới `26,48%` (`10,24%` full fallback), còn `GRU4Rec gốc` chỉ fallback `0,22%` nhờ không gian ẩn liên tục. Vì vậy Tầng 2 hợp nhất ứng viên từ ba nguồn trước khi cắt Top-20:

$$C_q = \text{Top-100}(\text{VSTAN}) \cup \text{Top-100}(\text{GRU4Rec gốc}) \cup \text{Items}(P_q)$$

Trên Validation, tập hợp ứng viên có kích thước trung bình `148,8` ứng viên/truy vấn ở `next` (độ phủ tập đích `70,36%`) và `159,3` ở `strong` (độ phủ `90,40%`). Mọi danh sách đầu ra đều đi qua bộ lọc `finalize_topk()` (`CandidateFilter.from_protocol`: trong từ vựng, `known_at_ms ≤ t`, `available ≠ 0` và bù Popularity nếu thiếu 20 item).

### 3.2. Trích xuất 29 đặc trưng và đồ thị `CoCartGraph`

| Nhóm | Số ĐT | Cấu hình | Nội dung chính |
| --- | ---: | --- | --- |
| `base` | `5` | `no_behavior` | Thứ hạng và khoảng cách điểm so với đỉnh của VSTAN & GRU4Rec gốc (`vstan_rank`, `vstan_score_gap`, `gru4rec_item_rank`, `gru4rec_item_score_gap`, `n_lists`) |
| `repeat` | `4` | `no_behavior` | Số lần xuất hiện trong tiền tố, lần cuối, cờ nằm ở nhóm cuối, độ trễ vị trí |
| `popularity` | `1` | `no_behavior` | Điểm phổ biến tổng hợp chuẩn hóa trên tập fit |
| `category` | `1` | `no_behavior` | Độ khớp danh mục *as-of* với các sản phẩm trong tiền tố tại mốc $t$ |
| `context` | `2` | `no_behavior` | Số nhóm dấu thời gian (`prefix_len_groups`) và số sản phẩm phân biệt (`prefix_items`) |
| `behavior` | `16` | `behavior_features` | Tách tần suất & độ trễ từng loại (`view`/`addtocart`/`transaction`), cờ đang trong giỏ chưa mua (`carted_not_bought`), ngữ cảnh giỏ hàng toàn phiên & danh mục giỏ, điểm lan truyền đồ thị đồng thêm giỏ **`CoCartGraph`** (`cocart_from_strong`, `cocart_from_views` chỉ xây trên tập fit), phổ biến từng hành vi & tỷ lệ chuyển đổi làm mịn Bayes (`item_cart_rate`, `item_buy_rate`) |

- Cấu hình đối chứng **`no_behavior`**: dùng đúng **`13`** đặc trưng phi hành vi (`5 + 4 + 1 + 1 + 2`).
- Cấu hình đầy đủ **`behavior_features`**: dùng đủ **`29`** đặc trưng (`13 + 16` đặc trưng hành vi).

### 3.3. Huấn luyện LightGBM LambdaRank & chống rò rỉ (`2-fold OOF`)
- **Hàm mục tiêu:** `lambdarank` tối ưu trực tiếp `NDCG@20` (`eval_at = [20]`, `lambdarank_truncation_level = 20`, `num_leaves = 63`, `min_data_in_leaf = 50`, `learning_rate = 0,05`, `feature_fraction = 0,9`, `bagging_fraction = 0,8`, tối đa `60` mẫu âm/truy vấn).
- **Cơ chế huấn luyện & chuyển giao sang Test:** Huấn luyện riêng cho từng cặp `(tác vụ ∈ {next, strong}, cấu hình ∈ {no_behavior, behavior_features})` bằng **2-fold Out-of-Fold (OOF)** chia theo nguyên phiên trên tập Validation. Khi đánh giá Test (`NB09`), mỗi cấu hình được huấn luyện lại thành 1 booster trên `100%` tập Validation (số vòng lặp bằng trung bình số vòng tối ưu của 2 fold OOF) và áp lên ứng viên từ hai mô hình Tầng 1 đã refit trên `train + validation`.
