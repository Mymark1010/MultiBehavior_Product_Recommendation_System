# Cơ sở Lý thuyết và Kiến trúc Mô hình Hai tầng

Tài liệu trình bày cơ sở lý thuyết, kiến trúc đường ống hai tầng và cấu hình chốt cuối cùng cho toàn bộ các mô hình trong `src/rr/models/` (`NB05–NB11`, `configs/protocol.json`, `configs/reranker_mo_rong.json`).

---

## 1. Hai bài toán và danh mục phương pháp

Cho tiền tố phiên 30 phút $P_q = (g_1, \dots, g_t)$ gồm các *nhóm dấu thời gian*, hệ thống cần xuất danh sách có thứ tự gồm $K = 20$ sản phẩm phân biệt $L_q = (\hat{i}_1, \dots, \hat{i}_{20})$ cho nhóm kế tiếp $g_{t+1}$. Cùng một tập truy vấn tiền tố được dùng cho hai bài toán:
- **Bài toán 1 — sản phẩm tương tác kế tiếp (`next`, bài toán chính):** dự đoán mọi sản phẩm xuất hiện ở $g_{t+1}$ (`view`, `addtocart`, `transaction`).
- **Bài toán 2 — sản phẩm thêm giỏ / mua (`strong`):** tập con các truy vấn có ít nhất một hành vi ý định mạnh (`addtocart` hoặc `transaction`) ở $g_{t+1}$.

**Yếu tố được phân tích thêm** (trên cùng truy vấn, mỗi lần chỉ thay đổi một yếu tố):
- **Tín hiệu hành vi** (`view` / `addtocart` / `transaction`) nên đưa trực tiếp vào mô hình Tầng 1 hay tách thành đặc trưng ở Tầng 2.

### Tổng quan bốn họ phương pháp thống nhất cuối cùng

| Nhóm | Phương pháp | Vai trò & quyết định chốt |
| --- | --- | --- |
| Mốc tối thiểu | **Popularity** (`pop_v1_c2_b1`) | Đếm tương tác có trọng số `1:2:1`; làm mốc cơ sở và lớp dự phòng Top-2000 |
| Tầng 1 — Thống kê phiên | **Session-KNN** (`SKNN → STAN → VSTAN`) | Truy hồi láng giềng phiên bằng ma trận thưa CSR; chốt **VSTAN trọng số đều** (`1:1:1`) |
| Tầng 1 — Học sâu tuần tự | **GRU4Rec** (`BPR-max`, `h=224`) | Cài lại theo các tính năng chính của bản chính thức (BPR-max, *Constrained Embedding*); thí nghiệm hành vi (`gru4rec_item` vs `gru4rec`) |
| Tầng 2 — Xếp hạng lại | **LightGBM LambdaRank Reranker** | Bản nền: hợp nhất `Top-100 VSTAN ∪ Top-100 GRU gốc ∪ Prefix`, chấm lại bằng `29` đặc trưng gồm `CoCartGraph`. **Cấu hình cuối `full_signals`:** thêm GRU4Rec đa hành vi, đồ thị đồng xem và các phiên trước của khách, `42` đặc trưng (mục 3.2) |

*(Ghi chú: `ItemKNN` trong đề xuất giữa kỳ đã được loại bỏ vì `Session-KNN` tổng quát hơn theo ngữ cảnh phiên.)*

---

## 2. Các mô hình Tầng 1 (Truy hồi và đối chứng)

### 2.1. Popularity có trọng số hành vi (`src/rr/models/baselines.py`, `NB05`)
Điểm phổ biến của sản phẩm $i$ trên tập fit là tổng trọng số sự kiện $\sum w_b$ với $b \in \{\text{view}, \text{addtocart}, \text{transaction}\}$. Cấu hình chọn trên Validation là `pop_v1_c2_b1` (`1:2:1`), đạt `NDCG@20 = 0,0057` (cao hơn bản đều `0,0047`) và cung cấp danh sách dự phòng Top-2000 cho mọi mô hình.

### 2.2. Họ Session-KNN tối ưu bằng ma trận CSR (`src/rr/models/baselines.py`, `NB06`)
Với mỗi sản phẩm trong tiền tố $P_q$, lấy $500$ phiên gần nhất của tập fit có chứa sản phẩm đó (chỉ xét phiên có từ hai sản phẩm khác nhau), hợp lại rồi giữ $k = 200$ phiên giống tiền tố nhất:
- **SKNN:** độ tương đồng Cosine trên tập sản phẩm phiên (`NDCG@20 Val = 0,4292`).
- **STAN:** bổ sung suy giảm vị trí trong tiền tố ($\lambda_1 = 1,0$), suy giảm độ mới phiên láng giềng ($\lambda_2 = 30$ ngày $= 2.592.000.000\text{ ms}$) và khoảng cách trong phiên láng giềng ($\lambda_3 = 0,25$) → tăng lên `0,4493`.
- **VSTAN:** nhân thêm trọng số độ hiếm nghịch đảo tài liệu ($\lambda_{\text{idf}} = 1,0$) → đạt `0,4496`. Thêm trọng số hành vi (xem:giỏ:mua `1:2:1`, `1:2:5`, `1:5:10`) làm điểm giảm nhẹ còn lần lượt `0,4493`, `0,4483`, `0,4472`, nên hệ thống chốt **VSTAN trọng số đồng nhất (`uniform`)**.

### 2.3. Mô hình học sâu tuần tự GRU4Rec (`src/rr/models/gru.py`, `NB07`)
**Kiến trúc & bản chất Embedding ($e_v$ và $h_t$):**
- **Bảng embedding sản phẩm $E \in \mathbb{R}^{|V| \times 224}$ (*Constrained Embedding* / chia sẻ trọng số):** Mỗi sản phẩm $v$ ứng với một dòng $e_v \in \mathbb{R}^{224}$ trong bảng $E$. Khác với hướng học trước bằng Word2Vec (vốn cũng chỉ học trên cùng tập log ẩn danh RetailRocket), bảng $E$ được khởi tạo và huấn luyện **trực tiếp cùng toàn bộ mạng (*end-to-end*)** qua lan truyền ngược để tối ưu thẳng mục tiêu dự đoán bước kế tiếp.
- **Nhóm dấu thời gian & trạng thái ẩn $h_t$:** Tại mỗi nhóm mốc $g_t$, vector đầu vào $x_t$ tổng hợp embedding của các sự kiện trong $g_t$ (tối đa `max_len = 51`), sau đó đi qua **1 lớp GRU có kích thước ẩn $224$** để cập nhật trạng thái ẩn $h_t = \text{GRU}(x_t, h_{t-1}) \in \mathbb{R}^{224}$ (với $h_0 = 0$).
- **Cùng không gian tính điểm:** Nhờ chia sẻ trọng số đầu vào–đầu ra (*Constrained Embedding*), vector ngữ cảnh dự đoán $h_t$ và vector sản phẩm $e_v$ nằm trong **cùng một không gian $\mathbb{R}^{224}$**; điểm xếp hạng của ứng viên $v$ là tích vô hướng cộng độ lệch của sản phẩm $\hat{r}_v = h_t^\top e_v + b_v$ (tương tự cơ chế logit ở mô hình ngôn ngữ).

**Hàm mất mát & siêu tham số chốt (`models/gru4rec*/config.json`):**
- `hidden = 224`, `batch_size = 80`, `n_neg = 2048` (`sample_alpha = 0,5`), `dropout_embed = 0,5`, `dropout = 0,05`, `lr = 0,002`, `epochs = 3`, `seed = 2026`.
- Hàm mất mát **BPR-max** (`bpreg = 1,0`, `elu = 0,5`; Hidasi & Karatzoglou 2018; dự án cài lại bằng PyTorch theo các tính năng của bản chính thức mà Hidasi & Czapp 2023 khuyến nghị, bộ tối ưu và một số siêu tham số khác bản chính thức) tập trung phạt các mẫu âm có điểm cao theo trọng số softmax $s_j$; GRU4Rec gốc đạt `NDCG@20 = 0,4574` trên Validation, cao nhất Tầng 1.

**Thí nghiệm có kiểm soát trên GRU4Rec:**
- **Hành vi ở Tầng 1 (`gru4rec_item` vs `gru4rec`):** `gru4rec_item` chỉ dùng chỉ số sản phẩm; `gru4rec` cộng thêm vector embedding loại hành vi (`view`, `addtocart`, `transaction`) vào $x_t$ trước lớp GRU.

---

## 3. Kiến trúc Hai tầng và LightGBM LambdaRank Reranker (`src/rr/models/rerank.py`, `NB08`)

### 3.1. Luồng Pipeline End-to-End và sinh ứng viên đa nguồn
`VSTAN` mạnh về tín hiệu ý định giỏ/mua nhưng tỷ lệ phải dự phòng (fallback) trên Test là `15,49%` (`2,33%` full fallback), còn `GRU4Rec gốc` đạt `0,00%` fallback nhờ không gian ẩn liên tục. Vì vậy Tầng 2 hợp nhất ứng viên từ ba nguồn trước khi cắt Top-20:

$$C_q = \text{Top-100}(\text{VSTAN}) \cup \text{Top-100}(\text{GRU4Rec gốc}) \cup \text{Items}(P_q)$$

Trên Validation, tập hợp ứng viên có kích thước trung bình `148,1` ứng viên/truy vấn ở `next` (độ phủ tập đích `78,46%`) và `156,8` ở `strong` (độ phủ `92,69%`). Đó là bản nền; cấu hình cuối thêm ba nguồn (GRU4Rec đa hành vi, đồ thị đồng xem, các phiên trước, xem mục 3.2), trung bình `216,2` ứng viên/truy vấn và phủ `81,54%` đích `next`. Mọi danh sách đầu ra đều đi qua bộ lọc `finalize_topk()` (`CandidateFilter.from_protocol`: trong từ vựng `78.110` item, `known_at_ms ≤ t`, `use_availability = false` và bù Popularity nếu thiếu 20 item).

### 3.2. Trích xuất đặc trưng (bản nền 29, cấu hình cuối 42) và đồ thị `CoCartGraph`

| Nhóm | Số ĐT | Cấu hình | Nội dung chính |
| --- | ---: | --- | --- |
| `base` | `5` | `no_behavior` | Thứ hạng và khoảng cách điểm so với đỉnh của VSTAN & GRU4Rec gốc (`vstan_rank`, `vstan_score_gap`, `gru4rec_item_rank`, `gru4rec_item_score_gap`, `n_lists`) |
| `repeat` | `4` | `no_behavior` | Số lần xuất hiện trong tiền tố, lần cuối, cờ nằm ở nhóm cuối, độ trễ vị trí |
| `popularity` | `1` | `no_behavior` | Điểm phổ biến tổng hợp chuẩn hóa trên tập fit |
| `category` | `1` | `no_behavior` | Độ khớp danh mục *as-of* với các sản phẩm trong tiền tố tại mốc $t$ |
| `context` | `2` | `no_behavior` | Số nhóm dấu thời gian (`prefix_len_groups`) và số sản phẩm phân biệt (`prefix_items`) |
| `behavior` | `16` | `behavior_features` | Tách tần suất & độ trễ từng loại (`view`/`addtocart`/`transaction`), cờ đang trong giỏ chưa mua (`carted_not_bought`), ngữ cảnh giỏ hàng toàn phiên & danh mục giỏ, điểm lan truyền đồ thị đồng thêm giỏ **`CoCartGraph`** (`cocart_from_strong`, `cocart_from_views` chỉ xây trên tập fit), phổ biến từng hành vi & tỷ lệ chuyển đổi làm mịn Bayes (`item_cart_rate`, `item_buy_rate`) |

- Cấu hình đối chứng **`no_behavior`**: dùng đúng **`13`** đặc trưng phi hành vi (`5 + 4 + 1 + 1 + 2`).
- Cấu hình **`behavior_features`**: dùng **`29`** đặc trưng (`13 + 16` đặc trưng hành vi).

**Cấu hình cuối: Reranker mở rộng (`src/rr/models/signals.py`, `NB10`, `configs/reranker_mo_rong.json`).** Giữ nguyên dữ liệu, mô hình Tầng 1 và cách học Tầng 2, chỉ thêm nguồn ứng viên và đặc trưng:

| Tín hiệu thêm | Ứng viên | Đặc trưng | `session_signals` | `full_signals` |
| --- | --- | ---: | :---: | :---: |
| GRU4Rec đa hành vi | Top-100 | `2` (hạng, `score_gap`) | ✓ | ✓ |
| Đồ thị đồng xem: hai sản phẩm cách nhau tối đa `5` bước trong một phiên của tập fit, trọng số `1/khoảng cách`, chiều ngược tính một nửa, chia cho căn bậc hai tổng trọng số của sản phẩm nguồn; khi gợi ý dùng `5` bước cuối, giảm dần theo `0,6^khoảng cách` | Top-100 | `2` (hạng, `score_gap`) | ✓ | ✓ |
| Tồn kho và nhịp phiên: `available` *as-of* $t$, số giây từ bước trước, tuổi phiên | — | `3` | ✓ | ✓ |
| Các phiên trước của cùng `visitorid`, chỉ sự kiện trước khi phiên hiện tại bắt đầu | tối đa 100, gần nhất trước | `6` (hạng, `score_gap`, số lần, số lần thêm giỏ, số lần mua, số ngày) | — | ✓ |
| **Tổng số đặc trưng** | | | **`36`** | **`42`** |

- Trên Validation, `full_signals` có `216,2` ứng viên/truy vấn ở `next` (độ phủ `81,54%`) và `235,6` ở `strong` (độ phủ `94,11%`).
- `session_signals` vẫn thuần theo phiên. `full_signals` dùng thêm lịch sử người dùng nên thuộc dạng *session-aware*. Chênh lệch giữa hai bản đo đúng đóng góp của các phiên trước.
- **Cách chọn:** `full_signals` cho NDCG@20 trên Validation cao hơn `behavior_features` ở mọi seed đã thử của cả hai bài toán (`reports/10_reranker_mo_rong/chon_cau_hinh.json`).

### 3.3. Huấn luyện LightGBM LambdaRank & chống rò rỉ (`2-fold OOF`)
- **Hàm mục tiêu:** `lambdarank` tối ưu trực tiếp `NDCG@20` (`eval_at = [20]`, `lambdarank_truncation_level = 20`, `num_leaves = 63`, `min_data_in_leaf = 50`, `learning_rate = 0,05`, `feature_fraction = 0,9`, `bagging_fraction = 0,8`, tối đa `60` mẫu âm/truy vấn).
- **Cơ chế huấn luyện & chuyển giao sang Test:** Huấn luyện riêng cho từng cặp `(bài toán ∈ {next, strong}, cấu hình ∈ {no_behavior, behavior_features})` bằng **2-fold Out-of-Fold (OOF)** chia theo nguyên phiên trên tập Validation. Khi đánh giá Test (`NB09`), mỗi cấu hình được huấn luyện lại thành 1 booster trên `100%` tập Validation (số vòng lặp bằng trung bình số vòng tối ưu của 2 fold OOF) và áp lên ứng viên từ hai mô hình Tầng 1 đã refit trên `train + validation`.

---

## 4. Giải thích trực quan từng phương pháp (dùng khi thuyết trình)

Mục này giải thích bằng lời thường, theo một phiên mẫu dùng xuyên suốt, để người trình bày nắm được *mô hình làm gì, vì sao chọn và các con số nói lên điều gì*. Dữ liệu được xử lý thế nào để dẫn tới các phương pháp này xem `Data.md` mục 5; đóng góp đo được của từng thành phần và lý do chọn thay cho phương án khác xem mục 5 dưới đây.

### 4.0. Phiên mẫu

Một khách vào trang lúc 10:00. Ba nhóm dấu thời gian đã quan sát (tiền tố $P_q$):

| Nhóm | Thời điểm | Hành vi |
| --- | --- | --- |
| $g_1$ | 10:00 | xem điện thoại **A** |
| $g_2$ | 10:02 | xem điện thoại **B** |
| $g_3$ | 10:05 | thêm giỏ điện thoại **A** |

Hệ thống phải đưa ra Top-20 cho nhóm kế tiếp $g_4$. Giả sử thực tế $g_4$ = xem **C** (ốp lưng của A). Truy vấn này thuộc bài toán `next`. Nếu $g_4$ là thêm giỏ hoặc mua thì truy vấn thuộc thêm bài toán `strong`.

*Nhóm dấu thời gian:* các sự kiện có **cùng** timestamp được gộp thành một bước (có `2.143` nhóm như vậy), vì không biết sự kiện nào xảy ra trước. Nếu xếp tùy ý sẽ tạo ra thứ tự giả.

### 4.1. Popularity — "bán chạy nhất toàn sàn"

- **Làm gì:** đếm tương tác của từng sản phẩm trên tập huấn luyện (trọng số `xem:giỏ:mua = 1:2:1`), rồi gợi ý cùng 20 sản phẩm phổ biến nhất cho **mọi** khách.
- **Với phiên mẫu:** bỏ qua hoàn toàn A, B, nên gần như không bao giờ trúng C.
- **Vì sao điểm rất thấp (`0,0054` Test):** danh mục có `78.110` sản phẩm, nhu cầu mỗi phiên rất riêng. Mô hình này chỉ là **mốc tối thiểu** và **lớp dự phòng** (Top-2000) khi mô hình khác chưa đủ 20 ứng viên.

### 4.2. SKNN → STAN → VSTAN — "tìm những phiên giống phiên này"

Ý tưởng chung (lọc cộng tác theo phiên): khách đang xem A, B; tìm trong quá khứ các phiên cũng có A hoặc B; sản phẩm nào hay xuất hiện trong các phiên đó thì gợi ý.

- **SKNN:** độ giống giữa phiên hiện tại và một phiên cũ $s$ là cosine trên tập sản phẩm:
  $\text{sim}(P_q, s) = \dfrac{|I(P_q) \cap I(s)|}{\sqrt{|I(P_q)|\cdot|I(s)|}}$. Lấy $k = 200$ phiên giống nhất (lọc từ hợp của `500` phiên gần nhất ứng với mỗi sản phẩm trong tiền tố). Điểm của ứng viên $v$ = tổng độ giống của các phiên láng giềng có chứa $v$. Với phiên mẫu: nếu nhiều phiên cũ có "A, ốp lưng C" thì C được điểm cao. *Hạn chế:* coi A ở đầu phiên và A ở cuối phiên như nhau, và coi phiên cũ từ 4 tháng trước như phiên hôm qua.
- **STAN** thêm ba trọng số suy giảm:
  1. *Vị trí trong phiên hiện tại* ($\lambda_1 = 1$): sản phẩm tương tác gần đây nặng hơn, $\exp(-d/\lambda_1)$ với $d$ là khoảng cách tới bước cuối. A ở $g_3$ nặng hơn B ở $g_2$.
  2. *Độ mới của phiên láng giềng* ($\lambda_2 = 30$ ngày): phiên cũ càng xa thời điểm truy vấn thì càng ít ảnh hưởng, vì xu hướng mua sắm thay đổi.
  3. *Vị trí trong phiên láng giềng* ($\lambda_3 = 0{,}25$): trong phiên cũ, sản phẩm nằm **gần** chỗ xuất hiện A được ưu tiên hơn sản phẩm ở xa.

  Kết quả Validation tăng từ `0,4292` lên `0,4493`.
- **VSTAN** kết hợp STAN với ý tưởng của V-SKNN và thêm trọng số **IDF**: sản phẩm xuất hiện trong quá nhiều phiên (ví dụ một mẫu điện thoại "hot" ai cũng xem) mang ít thông tin, nên giảm trọng số. Validation đạt `0,4496`, cao nhất họ KNN, nên được chọn.
- **Vì sao không dùng trọng số hành vi cho VSTAN:** cả ba bộ đã thử `1:2:1`, `1:2:5`, `1:5:10` đều thấp hơn trọng số đều (`0,4493`, `0,4483`, `0,4472` so với `0,4496`), trọng số càng lệch thì điểm càng giảm. Lượt thêm giỏ hiếm (`2,50%`), nên tăng trọng số cho nó làm phép so khớp láng giềng kém ổn định.
- **Điểm yếu — fallback `15,49%` trên Test:** nếu sản phẩm trong tiền tố hiếm (ít phiên cũ chứa nó), VSTAN không tìm đủ 20 ứng viên và phải bù bằng Popularity. Có `2,33%` truy vấn hoàn toàn không có ứng viên nào. Đây là lý do cần thêm GRU4Rec.
- **Cài đặt:** dùng ma trận thưa CSR và chỉ mục ngược (sản phẩm → các phiên chứa nó) để tính nhanh. Kho láng giềng chỉ gồm các phiên của tập fit có từ hai sản phẩm khác nhau, không phải toàn bộ `1,76` triệu phiên.

### 4.3. GRU4Rec — "đọc phiên như đọc một câu"

- **Trực giác:** mạng hồi quy đọc lần lượt $g_1, g_2, g_3$ giống như đọc từng từ của một câu. Sau mỗi bước, trạng thái ẩn $h_t$ (vector 224 chiều) tóm tắt "khách này đang tìm gì". Sau $g_3$, $h_3$ mang thông tin kiểu "đang so sánh điện thoại, vừa chốt giỏ A".
- **Chấm điểm:** mỗi sản phẩm $v$ có vector $e_v$; điểm $\hat r_v = h_t^\top e_v + b_v$. Sản phẩm có vector "cùng hướng" với ngữ cảnh thì điểm cao. Mô hình chấm **toàn bộ** `78.110` sản phẩm, nên luôn đủ ứng viên (**fallback `0,00%`**), bù đúng điểm yếu của VSTAN.
- ***Constrained embedding*:** dùng **cùng một bảng** $E$ cho đầu vào (đọc A) và đầu ra (chấm điểm C). Lợi ích: ít tham số hơn, và sản phẩm hay đi cùng nhau được kéo lại gần nhau trong không gian vector.
- **Huấn luyện:** ở mỗi bước, mô hình phải cho sản phẩm thật ở bước sau (C) điểm cao hơn các sản phẩm "mẫu âm". Không thể so với cả `78.110` sản phẩm mỗi bước nên lấy `2.048` mẫu âm theo xác suất $\propto \text{độ phổ biến}^{0,5}$; sản phẩm phổ biến hay bị chọn làm mẫu âm hơn, vì đó là các "đối thủ khó".
- **Hàm mất mát BPR-max:**
  - So sánh từng cặp "C phải hơn mẫu âm $j$", nhưng mỗi cặp được nhân trọng số $s_j = \text{softmax}(\hat r_j)$. Mẫu âm nào đang được chấm **cao** (dễ bị nhầm với C) thì bị phạt **nặng**, mẫu âm dễ gần như bị bỏ qua. Có thêm điều chuẩn `bpreg = 1,0` để điểm không phình to.
  - Vì sao BPR-max: với danh mục `78.110` sản phẩm, đa số mẫu âm rất dễ phân biệt; BPR-max dồn tín hiệu học vào số ít mẫu âm khó, đúng khuyến nghị của tác giả GRU4Rec. Kết quả Validation: `NDCG@20 = 0,4574`.
- **Siêu tham số nên nhớ:** 1 lớp GRU, ẩn `224`, batch `80`, `2.048` mẫu âm, dropout embedding `0,5`, `lr = 0,002`, dừng ở `3` epoch (dừng sớm theo NDCG@20 Validation). Phiên dài hơn `51` nhóm được cắt thành các cửa sổ.

### 4.4. Thí nghiệm có kiểm soát trên GRU4Rec

- **Thêm hành vi vào Tầng 1 có lợi không?** So hai mô hình chỉ khác một điểm: `gru4rec_item` đọc "A" còn `gru4rec` đọc "A + vector *thêm giỏ*". Kết quả Test (NDCG@20): bài toán `next` `0,4456 → 0,4450` (`−0,0006`, gần như không đổi); bài toán `strong` `0,7445 → 0,7377` (`−0,0068`). **Cách hiểu:** đưa hành vi thẳng vào chuỗi khiến mô hình phải học thêm từ tín hiệu rất hiếm (`0,81%` là mua), gây nhiễu hơn là giúp ích. Hành vi hữu ích hơn khi được tách thành đặc trưng có nghĩa rõ ở Tầng 2.

### 4.5. Vì sao cần hai tầng

- **Tầng 1 (truy hồi)** phải *nhanh* và *phủ rộng*: rút gọn `78.110` sản phẩm xuống khoảng `150` ứng viên.
- **Tầng 2 (xếp hạng lại)** phải *chính xác*: xét kỹ từng ứng viên bằng nhiều đặc trưng. Làm việc này trên toàn bộ danh mục thì quá tốn kém.
- **Hợp ba nguồn:** `Top-100 VSTAN ∪ Top-100 GRU4Rec ∪ sản phẩm trong tiền tố`. VSTAN mạnh ở ý định ngắn hạn, GRU4Rec phủ mọi truy vấn, còn sản phẩm trong tiền tố bắt các lượt quay lại (`42,61%` đích Test là sản phẩm đã có trong tiền tố).
- **Trần độ phủ:** đích nằm trong tập ứng viên ở `78,46%` truy vấn `next` (`92,69%` ở `strong`). Đích không nằm trong tập ứng viên thì Tầng 2 không thể gợi ý được, nên đây là giới hạn trên của HR@20. HR@20 của Reranker (`0,6643`) còn cách trần này một khoảng. Cấu hình cuối nâng trần lên `81,54%` (`94,11%` ở `strong`) và đạt HR@20 `0,6963`.

### 4.6. Tầng 2: đặc trưng, CoCartGraph và LightGBM LambdaRank

**Đặc trưng với phiên mẫu.** Với ứng viên **A** (đã có trong tiền tố): `in_prefix = 1`, xuất hiện 2 lần, nằm ở nhóm cuối, `carted_not_bought = 1` (đã thêm giỏ nhưng chưa mua). Với ứng viên **C**: VSTAN xếp hạng 3, GRU4Rec xếp hạng 5, `score_gap` (cách điểm cao nhất bao xa), cùng danh mục với A, và điểm CoCartGraph từ A.

- *`score_gap` thay vì điểm thô:* điểm thô của VSTAN/GRU4Rec thay đổi thang đo sau khi huấn luyện lại trên `train + validation`. Khoảng cách tới điểm cao nhất của chính truy vấn đó ổn định hơn khi chuyển sang Test.
- **CoCartGraph:** đồ thị "hai sản phẩm từng được thêm giỏ/mua trong cùng một phiên". Điểm $\sum_{u \in P_q} \ln(1 + \text{co-count}(u, v))$ cho biết C hay được mua kèm các sản phẩm khách đã xem/thêm giỏ. Đồ thị **chỉ xây trên dữ liệu fit** (Train khi chấm Validation, Train + Validation khi chấm Test), nên không rò rỉ.
- **Hai cấu hình để đo tác động hành vi:** `no_behavior` (`13` đặc trưng: điểm Tầng 1, lặp lại, phổ biến, danh mục, độ dài) và `behavior_features` (`29` = `13` + `16` đặc trưng hành vi). Hai cấu hình chỉ khác nhau ở nhóm hành vi, nên chênh lệch đo đúng đóng góp của hành vi.

**LightGBM LambdaRank — học cách xếp hạng.**

- LightGBM là tập hợp nhiều cây quyết định học nối tiếp (gradient boosting). Mỗi cây sửa lỗi của các cây trước.
- *LambdaRank:* không dự đoán "có mua hay không" cho từng sản phẩm riêng lẻ. Mô hình xét **từng cặp** ứng viên trong cùng truy vấn: nếu C (đúng) đang xếp dưới D (sai), gradient đẩy C lên, nhân với **mức NDCG@20 sẽ thay đổi** nếu đổi chỗ hai sản phẩm. Sai ở hạng 1–3 bị phạt nặng hơn sai ở hạng 18–20, nên mô hình tối ưu đúng thước đo chính.
- *Mô hình học được gì (Feature Gain):* ở `next`, điểm và thứ hạng Tầng 1 chiếm `77,0%`, nhóm lặp lại `13,7%`. Ở `strong`, nhóm lặp lại chiếm `85,2%`: khách sắp thêm giỏ/mua thường quay lại đúng sản phẩm đã xem.
- *Vì sao tăng nhiều hơn BOOST/REMIND của Latifi:* BOOST/REMIND cộng một lượng điểm cố định cho sản phẩm lặp; LambdaRank tự học khi nào nên đẩy sản phẩm lặp và đẩy bao nhiêu, kết hợp với 28 đặc trưng khác.

**Huấn luyện chống rò rỉ (2-fold OOF).**

1. Tầng 1 được huấn luyện trên Train, chấm ứng viên cho Validation.
2. Chia các phiên Validation thành 2 nửa (theo nguyên phiên). Học trên nửa 1, chấm nửa 2, rồi đảo lại. Mỗi truy vấn Validation được chấm bởi một mô hình **chưa từng thấy nó**, nên điểm Validation OOF trung thực.
3. Huấn luyện lại một booster trên `100%` Validation với số cây bằng trung bình của 2 fold.
4. Tầng 1 huấn luyện lại trên Train + Validation, sinh ứng viên cho Test; booster chấm Test một lần với cấu hình đã chốt của giao thức v2.0.0 (Test từng được xem ở các phiên bản trước, nên kết quả là **hậu nghiệm**, xem mục 6.2).

*Vì sao không học Tầng 2 trên Train:* điểm Tầng 1 trên chính dữ liệu nó đã học sẽ "đẹp" hơn thực tế, nên Tầng 2 học sai mức tin cậy. Validation là dữ liệu Tầng 1 chưa thấy, giống điều kiện thật trên Test.

---

## 5. Mỗi phương pháp đóng góp gì và vì sao chọn nó

### 5.1. Đóng góp đo được của từng thành phần (Test, NDCG@20)

Đọc từ trên xuống: mỗi dòng thêm một thành phần vào hệ thống, cột "Đóng góp" là phần điểm thành phần đó mang lại.

| Bước | Thành phần | `next` | `strong` | Đóng góp | Thành phần làm được gì |
| --- | --- | ---: | ---: | --- | --- |
| 0 | Popularity `1:2:1` | `0,0054` | `0,0087` | Mốc tối thiểu | Cho thấy gợi ý chung cho mọi người gần như vô dụng; giữ vai trò lớp bù khi thiếu ứng viên |
| 0' | Luật giỏ hàng (chỉ `strong`) | — | `0,2618` | Mốc luật đơn giản | Gợi ý món đã thêm giỏ chưa mua; trúng một phần nhưng không xếp được phần còn lại |
| 1a | VSTAN | `0,4360` | `0,7877` | `+0,43` so với Popularity | Bắt ý định ngắn hạn từ phiên giống nhau; mô hình đơn mạnh nhất ở `strong` và ở phiên dài `≥ 10` nhóm (`0,2815` so với GRU4Rec `0,2720`) |
| 1b | GRU4Rec gốc (BPR-max) | `0,4456` | `0,7445` | `+0,0096` so với VSTAN ở `next` | Đọc chuỗi, chấm mọi sản phẩm nên **fallback `0,00%`** (VSTAN `15,49%`); mạnh ở phiên ngắn (1 nhóm: `0,5042` so với VSTAN `0,4819`) |
| 2 | Hai tầng, `13` đặc trưng (`no_behavior`) | `0,4798` | `0,8178` | `+0,0342` so với GRU4Rec (`next`); `+0,0301` so với VSTAN (`strong`) | Hợp ứng viên của 1a, 1b và tiền tố, rồi học cách xếp lại. **Phần đóng góp lớn nhất** |
| 3 | `+16` đặc trưng hành vi + `CoCartGraph` (`behavior_features`) | `0,4824` | `0,8264` | `+0,0026` (`next`); `+0,0086` (`strong`, `+0,0245` ở phiên `≥ 10` nhóm) | Phân biệt món đang trong giỏ, món hay được mua kèm; có ích nhất khi khách sắp mua |
| 4 | Tín hiệu mở rộng trong phiên (`session_signals`) | `0,4943` | `0,8300` | `+0,0119`; `+0,0036` | Đồ thị đồng xem và GRU4Rec đa hành vi đưa thêm ứng viên đúng; tồn kho và nhịp phiên giúp xếp lại |
| 5 | Phiên trước của cùng người dùng (`full_signals`, **cấu hình cuối**) | **`0,5009`** | **`0,8353`** | `+0,0066`; `+0,0053` | Đưa lại món khách từng quan tâm ở phiên trước; có ích nhất với món chưa có trong phiên (`strong`: `0,1374 → 0,1680`) |
| ✗ | Đưa hành vi vào Tầng 1 (GRU4Rec + embedding hành vi) | `0,4450` | `0,7377` | `−0,0006`; `−0,0068` | Không tăng: tín hiệu hành vi hiếm làm nhiễu chuỗi đầu vào |

**Bên trong Tầng 2, mô hình dựa vào đâu** (tỷ trọng Feature Gain): ở `next`, điểm và thứ hạng của VSTAN/GRU4Rec chiếm `77,0%`, nhóm lặp lại `13,7%`; ở `strong`, nhóm lặp lại chiếm `85,2%`, nhóm hành vi `5,8%`. Nghĩa là Tầng 1 quyết định *ứng viên nào đáng xét*, còn Tầng 2 học *khi nào nên đẩy món đã xem lên đầu* (khoảng `84%` đích `strong` là món đã có trong tiền tố).

*Giới hạn của bảng:* chưa chạy thí nghiệm Tầng 2 với **một** nguồn ứng viên (chỉ VSTAN hoặc chỉ GRU4Rec), nên chưa tách được đóng góp riêng của từng nguồn trong bước 2. Lý do dùng cả hai nguồn dựa trên tính bổ trợ ở bước 1a–1b (fallback, độ dài phiên, bài toán).

### 5.2. Vì sao chọn phương pháp này mà không phải phương án khác

| Quyết định | Đã chọn | Phương án khác | Lý do và bằng chứng |
| --- | --- | --- | --- |
| Kiểu bài toán | Gợi ý **theo phiên** | Lọc cộng tác theo người dùng, phân rã ma trận user–item | `71,16%` visitor chỉ có `1` sự kiện, không có lịch sử để học hồ sơ người dùng. Với `36,7%` truy vấn Test có phiên trước, cấu hình cuối dùng chúng làm tín hiệu phụ ở Tầng 2 |
| Mốc cơ sở | Popularity trọng số `1:2:1` | Popularity đếm đều | Validation `0,0057` so với `0,0047`; mốc chuẩn trong các công bố, dùng làm lớp bù |
| Họ láng giềng | **VSTAN** | SKNN, STAN; ItemKNN | Validation SKNN `0,4292` < STAN `0,4493` < VSTAN `0,4496`. STAN/VSTAN thêm trọng số vị trí, ưu tiên sản phẩm gần bước cuối của tiền tố. ItemKNN chỉ nhìn từng cặp sản phẩm, không nhìn cả phiên, nên bị loại sau giữa kỳ |
| Trọng số hành vi cho VSTAN | Trọng số đều | `1:2:1`, `1:2:5`, `1:5:10` | Validation giảm còn `0,4493`, `0,4483`, `0,4472`: lượt thêm giỏ hiếm (`2,50%`) làm phép so khớp láng giềng kém ổn định |
| Mô hình nơ-ron | **GRU4Rec** cài lại theo các tính năng chính của bản chính thức | NARM, SR-GNN, Transformer (SASRec…) | Chưa thử các mạng khác. Chọn GRU4Rec vì là mốc nơ-ron được dùng trong các công bố đối chiếu trên RetailRocket, có bản chính thức của tác giả và danh sách tính năng cần có để cài lại đúng (Hidasi & Czapp 2023), và Ludewig et al. (2021) cho thấy các mạng phức tạp hơn không vượt rõ ràng nhóm KNN trên dữ liệu phiên |
| Hàm mất mát GRU4Rec | **BPR-max**, `2.048` mẫu âm | Hàm mất mát cặp đơn giản, không lấy mẫu âm khó | Danh mục `78.110` sản phẩm, đa số mẫu âm quá dễ; BPR-max dồn tín hiệu học vào mẫu âm khó, là hàm mất mát do tác giả GRU4Rec đề xuất. Validation `0,4574`, cao nhất Tầng 1 |
| Kiến trúc | **Hai tầng** | Chỉ dùng một mô hình Tầng 1 | Một mô hình đơn không kết hợp được điểm mạnh của KNN, GRU4Rec và món lặp. Tính `42` đặc trưng (bản nền `29`) cho cả `78.110` sản phẩm mỗi truy vấn thì quá tốn; Tầng 1 rút xuống khoảng `220` ứng viên (bản nền `~150`). Kết quả so với mô hình Tầng 1 tốt nhất: cấu hình cuối `+0,0553` (`next`), `+0,0476` (`strong`); riêng bước hợp ứng viên và xếp lại với `13` đặc trưng `+0,0342`, `+0,0301` |
| Nguồn ứng viên | VSTAN ∪ GRU4Rec ∪ tiền tố | Chỉ một nguồn | Hai nguồn bù nhau: VSTAN fallback `15,49%`, GRU4Rec `0,00%`; VSTAN mạnh ở `strong` và phiên dài, GRU4Rec mạnh ở phiên ngắn. Tiền tố bắt `42,61%` đích lặp. Hợp lại phủ `78,46%` đích `next`, `92,69%` đích `strong` (Validation); cấu hình cuối thêm ba nguồn, phủ `81,54%` và `94,11%` |
| Tiền xử lý thêm trước khi học | Giữ nguyên dữ liệu | Gộp lượt xem lặp liền nhau; chỉ học `60`/`30`/`14` ngày gần nhất; bỏ phiên trên `50` bước | Các lượt thử trên Validation không cho thấy cải thiện rõ. Số liệu của các lượt thử này chưa được lưu trong `reports/` nên không trích ở đây |
| Bộ xếp hạng Tầng 2 | **LightGBM LambdaRank** | Cộng điểm cố định cho món lặp (BOOST/REMIND của Latifi et al. 2021); trung bình điểm hai nguồn; phân loại từng sản phẩm độc lập | LambdaRank tối ưu trực tiếp NDCG@20 trên từng cặp ứng viên trong cùng truy vấn, tự học *khi nào* và *bao nhiêu* nên đẩy món lặp thay vì cộng một lượng cố định. Cây quyết định hợp với đặc trưng dạng bảng, khác thang đo, huấn luyện nhanh và đọc được Feature Gain. (Các phương án khác chỉ đối chiếu qua văn liệu, chưa chạy trong đồ án) |
| Cách dùng tín hiệu hành vi | **Đặc trưng ở Tầng 2** | Đưa thẳng vào Tầng 1 | Tầng 2: `+0,0026` / `+0,0086`; Tầng 1: VSTAN trọng số hành vi giảm, GRU4Rec + embedding hành vi `−0,0006` / `−0,0068` |
| Điểm Tầng 1 làm đặc trưng | Thứ hạng và `score_gap` | Điểm thô | Điểm thô đổi thang đo khi Tầng 1 học lại trên Train + Validation; khoảng cách tới điểm cao nhất của chính truy vấn ổn định khi chuyển sang Test |
| Dữ liệu học Tầng 2 | **Validation, 2-fold OOF** | Học trên Train | Trên Train, điểm Tầng 1 "đẹp" hơn thực tế vì Tầng 1 đã học chính dữ liệu đó; Validation giống điều kiện Test. OOF bảo đảm mỗi truy vấn được chấm bởi mô hình chưa thấy nó |
| Mô hình riêng cho hai bài toán | Hai Reranker (`next`, `strong`) trên cùng ứng viên | Một Reranker cho cả hai | Nhãn khác nhau (mọi sản phẩm kế tiếp so với chỉ món thêm giỏ/mua) nên thứ tự tối ưu khác nhau: ở `strong` mô hình dựa `85,2%` vào nhóm lặp, ở `next` chỉ `13,7%` |

---

## 6. Thước đo và cách so sánh mô hình

### 6.1. Ba thước đo tại `K = 20`

Giả sử đích C nằm ở **hạng 3** trong danh sách 20:

| Thước đo | Ý nghĩa | Ví dụ |
| --- | --- | --- |
| **HR@20** (Hit Rate) | Có trúng ít nhất một đích trong Top-20 không | `1` |
| **MRR@20** | Nghịch đảo hạng của lần trúng đầu tiên | `1/3 = 0,333` |
| **NDCG@20** (chỉ số chính) | Trúng càng cao càng nhiều điểm: $\sum_{\text{trúng ở hạng } r} 1/\log_2(r+1)$, chia cho giá trị tốt nhất có thể (IDCG) | $1/\log_2 4 = 0{,}5$ |

- Nếu nhóm kế tiếp có nhiều sản phẩm, IDCG tính cho $\min(|G|, 20)$ đích, nên NDCG vẫn nằm trong $[0, 1]$.
- Chọn **NDCG@20** làm chỉ số chính vì nó vừa tính có trúng hay không (như HR), vừa thưởng cho việc xếp đúng ở hạng cao (như MRR). Người dùng thường chỉ nhìn vài gợi ý đầu.

### 6.2. Cách so sánh mô hình

- **Cùng mẫu số:** mọi mô hình được chấm trên đúng cùng tập truy vấn của từng bài toán (`70.270` truy vấn Test cho `next`, `6.314` cho `strong`), nên chênh lệch NDCG@20 phản ánh khác biệt giữa mô hình chứ không do khác dữ liệu.
- **Validation để chọn, Test để báo cáo:** siêu tham số, trọng số hành vi và số cây LightGBM được chọn trên Validation; cấu hình được chốt trước khi chấm Test. Tuy vậy, quy trình lọc dữ liệu và bộ đặc trưng Reranker được chốt sau khi đã quan sát Test ở các phiên bản trước, nên kết quả Test là **phân tích hậu nghiệm (*post-hoc*)**, không phải đánh giá trên tập hoàn toàn chưa thấy.
- **Thí nghiệm có kiểm soát:** khi đo tác động của hành vi, mỗi lần chỉ thay đổi một yếu tố và giữ nguyên phần còn lại; báo cáo chênh lệch NDCG@20 giữa hai cấu hình.
- **NDCG@20 là chỉ số chọn mô hình;** HR@20 và MRR@20 dùng để diễn giải (trúng hay không, trúng ở hạng nào).

---

## 7. Tóm tắt một câu cho từng phương pháp

| Phương pháp | Một câu để nói khi trình bày |
| --- | --- |
| Popularity | Gợi ý sản phẩm bán chạy cho mọi người; là mốc tối thiểu và lớp dự phòng. |
| SKNN | Tìm các phiên cũ giống phiên hiện tại và gợi ý sản phẩm của các phiên đó. |
| STAN | SKNN có thêm trọng số cho bước gần đây, phiên gần đây và sản phẩm đứng gần nhau. |
| VSTAN | STAN có thêm IDF để giảm ảnh hưởng của sản phẩm quá phổ biến; mạnh nhất họ KNN nhưng phải fallback `15,49%`. |
| GRU4Rec (BPR-max) | Mạng hồi quy đọc chuỗi phiên, chấm điểm mọi sản phẩm; BPR-max tập trung phạt các mẫu âm khó. |
| Reranker LightGBM (bản nền) | Hợp ứng viên từ hai mô hình, tính 29 đặc trưng và học xếp hạng trực tiếp theo NDCG@20. |
| Reranker mở rộng (cấu hình cuối) | Thêm đồ thị đồng xem, GRU4Rec đa hành vi, tồn kho, nhịp phiên và các phiên trước của khách; giúp nhất ở món chưa có trong phiên. |
