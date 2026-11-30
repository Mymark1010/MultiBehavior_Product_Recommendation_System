# Phương pháp, Kiến trúc Mô hình và Quy trình Thực nghiệm

Tài liệu này trình bày đầy đủ cơ sở toán học, chi tiết cài đặt thực tế (đối chiếu trực tiếp với `src/rr/` và `configs/protocol.json` **`v1.5.0`**), cách chọn siêu tham số và cơ chế kiểm chứng của tất cả các phương pháp gợi ý theo phiên trong đề tài.

- Tài liệu dữ liệu & tiền xử lý: [`Data.md`](Data.md)
- Tài liệu giao thức đánh giá & kết quả thực nghiệm: [`Đánh giá.md`](<Đánh giá.md>)

---

## 1. Phát biểu bài toán và phạm vi phương pháp (`Protocol v1.5.0`)

### 1.1. Định nghĩa hình thức

Cho một phiên truy cập đang diễn ra đến mốc thời gian $t$, hệ thống quan sát tiền tố gồm $t$ nhóm timestamp liên tiếp:
$$P_q = (g_1, g_2, \dots, g_t), \qquad g_k = \big\{(i_e, b_e) \mid \text{timestamp}(e) = \tau_k\big\}$$
với $i_e \in \mathcal{I}$ là mã sản phẩm và $b_e \in \mathcal{B} = \{\text{view}, \text{addtocart}, \text{transaction}\}$ là loại hành vi. Tại thời điểm $t = \tau_t$, bài toán yêu cầu sinh danh sách có thứ tự gồm $K = 20$ sản phẩm phân biệt $L_q = (\hat{i}_1, \dots, \hat{i}_{20}) \subseteq \mathcal{C}(t)$ để dự đoán tập sản phẩm phân biệt ở nhóm kế tiếp $G_q = \{i_e \mid e \in g_{t+1}\}$ (mọi loại hành vi).

Ngoài bài toán chính, hai bài toán **hướng mua** được đánh giá cho reranker: `strong` (target thêm giỏ/mua ở nhóm kế tiếp) và `strong_rest` (mọi món được thêm giỏ/mua trong phần còn lại của phiên).

### 1.2. Hai câu hỏi nghiên cứu trọng tâm

- **RQ1 (Tín hiệu đa hành vi):** Phân biệt `view`, `addtocart`, `transaction` có cải thiện xếp hạng so với chỉ dùng chuỗi sản phẩm không — trong mô hình chuỗi (GRU4Rec) và trong bước xếp hạng lại?
- **RQ2 (Cấu trúc & thứ tự trong phiên):** Thứ tự trong phiên có đóng góp không (ablation xáo trộn), đặc biệt khi tách **target mới / lặp**, query **trùng / không trùng nhóm cuối** và theo **độ dài tiền tố**?

### 1.3. Hệ thống mô hình trong phạm vi `v1.5.0`

| Nhóm | Phương pháp | Vai trò | Notebook |
| --- | --- | --- | --- |
| **Mốc cơ sở** | Popularity | Mốc độ phổ biến & fallback | `05`, `10` |
| **Láng giềng phiên** | SKNN → STAN → VSTAN | Mốc kNN | `06`, `10` |
| **Mô hình chuỗi** | GRU4Rec gốc (`gru4rec_item`) | Chỉ item | `07`, `08`, `10` |
| **Mô hình chuỗi** | GRU4Rec đa hành vi (`gru4rec`) | Thêm embedding hành vi | `07`, `08`, `10` |
| **Xếp hạng lại** | LightGBM `no_behavior` / `behavior_features` / `full` | Đo riêng đóng góp của hành vi | `09`, `10` |

> **Minh bạch thay đổi phạm vi.** SR-GNN gỡ ở `v1.3.1`; S-POP, SR, V-SKNN và $K = 10$ gỡ ở `v1.3.2`; Repeat-last, ItemKNN gỡ ngày 27/11/2026; ngưỡng phiên 60 phút gỡ ở `v1.5.0`. Các thay đổi `v1.4.0` và `v1.5.0` được quyết định **sau khi đã đọc Test** ở `v1.3.x`, nên kết quả Test mới là phân tích sau kiểm định.

---

## 2. Cơ chế hậu xử lý chung: Lọc ứng viên và Fallback (`src/rr/candidates.py`)

Mọi mô hình (cả phi neural lẫn neural) đều xuất ma trận ứng viên đã xếp hạng có chiều rộng `width = 200`, sau đó đi qua cùng một hàm hậu xử lý `finalize_topk()` để đảm bảo so sánh công bằng tuyệt đối:

```mermaid
flowchart LR
    A["Điểm thô mô hình<br/>(Top-200 item ID gốc)"] --> B["Lọc hợp lệ tại t<br/>itemid ∈ Vocab<br/>known_at_ms ≤ t<br/>không hết hàng"]
    B --> C["Khử trùng thứ tự<br/>& cắt tối đa K = 20"]
    C --> D{"Đủ 20 item?"}
    D -- Có --> F["Danh sách Top-20 cuối<br/>(is_fallback = False)"]
    D -- Thiếu --> E["Bù từ Popularity Top-2000<br/>(cũng qua lọc tại t, không trùng)"]
    E --> F2["Danh sách Top-20 cuối<br/>(gắn cờ is_fallback = True)"]
```

- Nguồn fallback là danh sách **Popularity của tập fit** (cấu hình chọn trên Validation ở NB05 là **`pop_v1_c10_b10`** với $w = (1, 10, 10)$, vượt trọng số đều `0,0061` so với `0,0049`; lưu tại `reports/v1.5/05_popularity.json`), giới hạn quét trong `fallback_top_n = 2000` item đứng đầu để giới hạn bộ nhớ (mọi lần chạy đều kiểm tra `short_lists == 0`, tức 100% truy vấn nhận đủ 20 ứng viên hợp lệ).

---

## 3. Mốc cơ sở: Popularity (`src/rr/models.py`, Notebook `05`)

Xếp hạng toàn cục các item trên tập huấn luyện theo tổng số tương tác có trọng số hành vi:
$$\text{score}_{\text{Pop}}(i) = \sum_{e \in \mathcal{E}_{\text{fit}},\; i_e = i} w_{b_e}$$
với lưới tìm kiếm trên Validation: $w_{\text{view}} = 1$, $w_{\text{addtocart}} \in \{1, 2, 5, 10\}$, $w_{\text{transaction}} \in \{1, 2, 5, 10\}$, phá hòa theo `itemid` tăng dần. Dưới bộ lọc `available` của `v1.5.0`, NB05 chọn **`pop_v1_c10_b10`** ($w = (1, 10, 10)$, NDCG@20 Validation = `0,0061` so với trọng số đều `0,0049`; lưu tại `reports/v1.5/05_popularity.json`). *(Ở bản cũ `v1.3.2` không lọc `available`, cấu hình được chọn là `pop_v1_c2_b1`.)*

---

## 4. Họ phương pháp láng giềng theo phiên: SKNN → STAN → VSTAN (`src/rr/models.py`, Notebook `06`)

Để kiểm soát thời gian suy luận trên phiên rất dài (D3), mọi bộ chấm kNN chỉ sử dụng tối đa **`max_prefix_groups = 50`** nhóm gần nhất của tiền tố (các nhóm xa hơn có trọng số suy giảm xấp xỉ 0). Cả ba biến thể chia sẻ chung kho lưu trữ phiên huấn luyện có $\ge 2$ item phân biệt; với mỗi item $i$, chỉ lập chỉ mục tối đa **`sample_size`** phiên kết thúc gần nhất chứa $i$ để tìm tập phiên láng giềng ứng viên $\mathcal{S}(q)$, sau đó chọn Top-$k$ phiên giống nhất $N_k(q)$.

1. **SKNN (Session-KNN nhị phân):**
   - Trọng số truy vấn đồng đều $w_q(i) = 1$ với $i \in P_q$. Độ tương đồng giữa truy vấn $q$ và phiên $s$:
     $$\text{sim}_{\text{SKNN}}(q, s) = \frac{\sum_{i \in P_q \cap s} w_q(i)}{\|w_q\|_2 \sqrt{|s|}}$$
   - Tổng hợp điểm ứng viên: $\text{score}_{\text{SKNN}}(q, j) = \sum_{s \in N_k(q),\; j \in s} \text{sim}_{\text{SKNN}}(q, s) \cdot w_b(j, s)$.

2. **STAN (Sequence and Time Aware Neighborhood — Garg et al., 2019):**
   Bổ sung 3 hệ số suy giảm hàm mũ vào SKNN:
   - **Vị trí trong prefix ($\lambda_1$):** $w_q(i) = \exp\!\big(-d_q(i) / \lambda_1\big)$ (item gần thời điểm $t$ có trọng số lớn hơn).
   - **Độ mới của phiên láng giềng ($\lambda_2$):** nhân độ tương đồng với $\exp\!\big(-\max(t_q - t_{\text{end}}(s), 0) / \lambda_2\big)$.
   - **Vị trí trong phiên láng giềng ($\lambda_3$):** gọi $g_{\text{match}}(q, s)$ là chỉ số nhóm trong phiên $s$ của item chia sẻ gần cuối prefix nhất; trọng số đóng góp của ứng viên $j \in s$ nhân thêm $\exp\!\big(-|g_s(j) - g_{\text{match}}(q, s)| / \lambda_3\big)$.

3. **VSTAN (IDF-weighted STAN — mốc kNN chính):**
   Mở rộng STAN bằng hệ số nghịch đảo tần suất phiên của sản phẩm:
   $$\text{idf}(i) = \ln\!\left(\frac{N_{\text{sessions}}}{\max(\text{df}(i), 1)}\right), \qquad f_{\text{idf}}(i) = \max(\text{idf}(i), 10^{-6})^{\lambda_{\text{idf}}}$$
   Hệ số $f_{\text{idf}}(\cdot)$ được nhân vào **hai vị trí**: (i) trọng số item chia sẻ $i$ trong tử số tính $\text{sim}(q, s)$, và (ii) điểm đóng góp của ứng viên $j \in s$ nhằm ưu tiên sản phẩm đặc trưng thay vì sản phẩm đại trà.

**Lưới tham số và cấu hình chọn (`v1.5.0`, `reports/v1.5/06_knn.json`).** Ở `v1.3.2`, giá trị tốt nhất (`k = 200`, $\lambda_2 = 7$ ngày, $\lambda_1 = \lambda_3 = 1$) đều nằm ở biên lưới, nên lưới được mở rộng: $k \in \{100, 200, 500\}$, `sample_size` $\in \{500, 1000, 2000\}$, $\lambda_1, \lambda_3 \in \{0{,}25; 0{,}5; 1; 2\}$, $\lambda_2 \in \{7, 14, 30\}$ ngày, $\lambda_{\text{idf}} \in \{0{,}25; 0{,}5; 1; 2\}$. Kết quả chọn trên Validation:
- **SKNN:** $k = 200$, `sample_size = 500`, trọng số hành vi đều `(1, 1, 1)` → NDCG@20 = `0,3085`.
- **STAN:** kế thừa $k = 200$, `sample_size = 500`, thêm $\lambda_1 = 1$, $\lambda_2 = 30$ ngày, $\lambda_3 = 0{,}5$, trọng số đều `(1, 1, 1)` → NDCG@20 = `0,3244`.
- **VSTAN (mốc kNN chính):** kế thừa STAN, thêm $\lambda_{\text{idf}} = 2$, trọng số đều `(1, 1, 1)` → NDCG@20 = **`0,3249`** (gán trọng số hành vi cao hơn đều làm điểm giảm xuống `0,3219–0,3237`). Hai tham số còn nằm ở biên lưới là $\lambda_2 = 30$ ngày và $\lambda_{\text{idf}} = 2$ (chênh lệch với giá trị lân cận dưới `0,0005`).

---

## 5. Mô hình chính: GRU4Rec gốc và GRU4Rec đa hành vi (`src/rr/gru.py`, Notebook `07` & `08`)

Cài đặt tự xây dựng bằng PyTorch trên CPU theo đúng tập tính năng chuẩn của bản GRU4Rec chính thức (`hidasib/GRU4Rec_PyTorch_Official`, Hidasi & Czapp, RecSys 2023; hàm mất mát BPR-max của Hidasi & Karatzoglou, CIKM 2018), mở rộng để xử lý **nhóm timestamp** và tách trực tiếp nhánh hành vi. Dự án không dùng các bản cài đặt có sẵn của bên thứ ba vì Hidasi & Czapp (2023) chỉ ra rằng không bản nào hỗ trợ constrained embedding, phần lớn có lỗi, và trên RetailRocket chúng thấp hơn bản chính thức 18–91% (Recall@20 / MRR@20).

### 5.1. Kiến trúc mạng

```mermaid
flowchart LR
    A["Nhóm timestamp gₜ<br/>Tập item Iₜ & hành vi Bₜ"] --> B["Mean E_item(Iₜ)<br/>(OOV → PAD bỏ qua)"]
    A --> C["Mean E_beh(Bₜ)<br/>(chỉ bản đa hành vi;<br/>khởi tạo σ = 0,05)"]
    B --> D["Cộng vectơ xₜ<br/>+ Dropout_embed"]
    C --> D
    D --> E["GRU 1 lớp (kích thước h)<br/>hₜ = GRU(xₜ, hₜ₋₁)<br/>Reset h₀ = 0 giữa phiên"]
    E --> F["Dropout_hidden (0,05)<br/>Constrained Emb (E_out = E_in)"]
    F --> G["r = hₜ E_outᵀ + bias<br/>Train: BPR-max / CE (2048 neg)<br/>Eval: Top-200 → finalize_topk"]
```

- **Biểu diễn đầu vào tại bước $t$:**
  - **GRU4Rec gốc (`gru4rec_item`, `use_behavior = False`):**
    $$\mathbf{x}_t = \frac{1}{|I_t^{\text{in}}|} \sum_{i \in I_t^{\text{in}}} \mathbf{E}_{\text{item}}[i]$$
    Các item ngoài vocabulary ánh xạ sang `PAD` và bị bỏ qua khỏi phép tính trung bình.
  - **GRU4Rec đa hành vi (`gru4rec`, `use_behavior = True`):**
    $$\mathbf{x}_t = \frac{1}{|I_t^{\text{in}}|} \sum_{i \in I_t^{\text{in}}} \mathbf{E}_{\text{item}}[i] + \frac{1}{|B_t|} \sum_{b \in B_t} \mathbf{E}_{\text{beh}}[b]$$
    với $B_t$ là tập hành vi phân biệt trong nhóm $g_t$ (`EmbeddingBag(3, d, mode="mean")`). Nếu nhóm $g_t$ chỉ có item OOV, nhánh hành vi vẫn giữ lại thông tin hành vi.
- **Chuẩn hóa thang khởi tạo (bản vá 25/11/2026):** Khởi tạo cả $\mathbf{E}_{\text{item}}$ và $\mathbf{E}_{\text{beh}}$ theo cùng phân phối $\mathcal{N}(0, 0{,}05^2)$ (`bias = 0`), khắc phục lỗi mặc định PyTorch $\mathcal{N}(0, 1)$ ở `EmbeddingBag` khiến tín hiệu hành vi lấn át item embedding ở các epoch đầu (được khóa bằng unit test `test_behavior_embedding_same_scale_as_items`).
- **Constrained Embedding:** Chia sẻ trực tiếp ma trận trọng số đầu vào và đầu ra ($\mathbf{E}_{\text{out}} = \mathbf{E}_{\text{in}} \in \mathbb{R}^{|\mathcal{V}| \times h}$, chiều embedding bằng đúng kích thước ẩn $h$, lớp chiếu `proj = Identity()`), giúp giảm một nửa bộ nhớ tham số và nâng cao chất lượng biểu diễn cho item ít gặp.
- **Cửa sổ huấn luyện (D3):** Phiên dài hơn `max_len = 51` nhóm được cắt thành các cửa sổ tối đa 51 nhóm (chồng nhau 1 nhóm để không mất bước chuyển tiếp ở biên cửa sổ), reset trạng thái ẩn $\mathbf{h}_0 = \mathbf{0}$ ở đầu mỗi phiên/cửa sổ. Khi suy luận đánh giá (`query_states(..., mode="sequential")`), mạng chạy toàn bộ chiều dài phiên không cắt.

### 5.2. Lấy mẫu âm dùng chung và hàm mất mát (D4)

Trong mỗi mini-batch gồm $B$ cửa sổ (gom theo độ dài gần nhau — length-bucketing), tập ứng viên $\mathcal{C}_{\text{batch}}$ là hợp duy nhất của tất cả target dương trong batch và $n_{\text{neg}} = 2.048$ mẫu âm dùng chung rút theo phân phối độ phổ biến lũy thừa:
$$p(j) = \frac{\text{count}(j)^{\alpha}}{\sum_{u \in \mathcal{V}} \text{count}(u)^{\alpha}}, \qquad \alpha = \text{sample\_alpha}$$
Nhờ khử trùng hợp nhất, mẫu âm ngẫu nhiên trùng với target dương của một bước sẽ tự động được loại khỏi tập mẫu âm của bước đó (không tính phạt nhầm). Với target nhiều item ($|G| > 1$), trọng số bước chia đều $w_i = 1/|G|$.

Hai hàm mất mát được đối chứng trực tiếp trên Validation cho từng biến thể trong NB07:

1. **Sampled Softmax Cross-Entropy (có hiệu chỉnh log-Q):**
   $$\tilde{r}_j = r_j - \ln \max(p(j), 10^{-12}), \qquad \mathcal{L}_{\text{CE}} = -\frac{1}{|G|} \sum_{i \in G} \ln \frac{e^{\tilde{r}_i}}{\sum_{j \in \mathcal{C}_{\text{batch}}} e^{\tilde{r}_j}}$$
2. **BPR-max (Hidasi & Karatzoglou, CIKM 2018):**
   Điểm ứng viên đi qua kích hoạt phi tuyến $\hat{r}_j = \text{ELU}(r_j; \alpha_{\text{elu}} = 0{,}5)$. Với từng bước có tập target dương $G$ và tập mẫu âm $\mathcal{N} = \mathcal{C}_{\text{batch}} \setminus G$, tính trọng số softmax trên mẫu âm $s_j = \frac{e^{\hat{r}_j}}{\sum_{u \in \mathcal{N}} e^{\hat{r}_u}}$ (đặt $s_i = 0$ với $i \in G$) và tối thiểu hóa:
   $$\mathcal{L}_{\text{BPR-max}} = \frac{1}{|G|} \sum_{i \in G} \left[ -\ln\!\left(\sum_{j \in \mathcal{N}} s_j \, \sigma(\hat{r}_i - \hat{r}_j) + 10^{-24}\right) + \lambda_{\text{bpreg}} \sum_{j \in \mathcal{N}} s_j \, \hat{r}_j^2 \right]$$
   Trọng số $s_j$ tập trung gradient vào các **mẫu âm khó** có điểm cao, còn số hạng $\lambda_{\text{bpreg}} \sum s_j \hat{r}_j^2$ ngăn điểm mẫu âm trôi về vô cực.

### 5.3. Lưới chọn siêu tham số (`v1.5.0`, NB07) và đối chiếu bản chính thức

Trong `v1.5.0`, cả hai biến thể (`gru4rec_item` và `gru4rec`) đều được **tune riêng trên cùng lưới 4 cấu hình** (seed `2026`, tối đa `8` epoch, early stopping `patience = 2` theo `NDCG@20` trên Validation), xuất phát từ cấu hình gốc `OFFICIAL` (`hidden = 224`, `batch = 80`, `n_neg = 2048`, `constrained = True`, `dropout_embed = 0,5`, `dropout = 0,05`, `lr = 0,002`, `sample_alpha = 0,5`, `bpreg = 1,0`, `elu = 0,5`):

1. `bpr-max_official` vs `cross-entropy_official` (chọn hàm mất mát tốt hơn `best_loss`).
2. `<best_loss>_hidden100` (`hidden = 100`) và `<best_loss>_dropemb0.25` (`dropout_embed = 0,25`).

Kết quả lưới (NDCG@20 tốt nhất trên Validation, epoch đạt được; `reports/v1.5/07_gru_tuning.json`):

| Cấu hình | `gru4rec_item` | `gru4rec` |
| --- | --- | --- |
| `bpr-max_official` | **0,3269** (epoch 2) | **0,3257** (epoch 2) |
| `cross-entropy_official` | 0,2955 (epoch 3) | 0,2942 (epoch 4) |
| `bpr-max_hidden100` | 0,3222 (epoch 5) | 0,3215 (epoch 4) |
| `bpr-max_dropemb0.25` | 0,3224 (epoch 2) | 0,3224 (epoch 2) |

Cả hai biến thể đều chọn `bpr-max_official` với **2 epoch**; ở NB08 cả ba seed cũng dừng tốt nhất tại epoch 2. Bảng dưới đây đặt cấu hình này cạnh paramfile chính thức của Hidasi & Czapp (2023):

| Tham số / Thiết kế | Cấu hình khởi điểm dự án (`src/rr/gru.py`) | Paramfile RetailRocket chính thức (`hidasib/GRU4Rec_PyTorch_Official`) |
| --- | --- | --- |
| Đơn vị đầu vào | Nhóm `(session_id, timestamp)` (mean embedding) | Từng sự kiện riêng lẻ |
| Nhánh hành vi | `gru4rec_item` (không) vs `gru4rec` (có `EmbeddingBag`) | Không có (chỉ item) |
| Kiến trúc mạng | 1 lớp GRU, `hidden = 224` (tune thêm `100`), `constrained = True` | 1 lớp GRU, `layers = [224]`, `constrained_embedding = True` |
| Hàm mất mát | `bpr-max` (`elu = 0,5`, `bpreg = 1,0`) vs `cross-entropy` | `bpr-max` (`elu_param = 0,5`, `bpreg = 1,95`) |
| Lấy mẫu âm | `n_neg = 2048`, `sample_alpha = 0,5` | `n_sample = 2048`, `sample_alpha = 0,4` |
| Dropout | `dropout_embed = 0,5` (tune thêm `0,25`), `dropout = 0,05` | `dropout_p_embed = 0,5`, `dropout_p_hidden = 0,05` |
| Tối ưu hóa & batch | `SparseAdam` (emb/bias) + `Adam` (GRU), `lr = 0,002`, `batch = 80` | `Adagrad` với `lr = 0,05`, `momentum = 0,4`, `batch = 80` |
| Cắt phiên dài khi train | Cửa sổ 51 nhóm chồng 1 nhóm (D3) | Không cắt phiên |
| Early stopping / Epoch | Tối đa `8` epoch, `patience = 2` theo `NDCG@20` Val; chọn **2 epoch** (cả `v1.3.2` lẫn `v1.5.0`) | **10 epoch** (paramfile `retailrocket_bprmax_shared_best`) |

### 5.4. Nhiều seed, ablation thứ tự và khối khám phá (`v1.5.0`, Notebook `08`)

- **Nhiều seed:** Mỗi biến thể train theo cấu hình đã chọn ở NB07 với 3 seed `2026, 2027, 2028` (seed chính `2026` dùng lại trọng số NB07); báo trung bình $\pm$ độ lệch chuẩn. Chỉ kết luận "hành vi giúp ích" khi khoảng tin cậy 95% của `gru4rec − gru4rec_item` lớn hơn 0 ở **mọi** seed (trên các lát cắt: `all`, `other_queries`, `strong_behavior_targets`, `new_targets`). Kèm `mde_80 = 2,8 × SE`: chênh lệch nhỏ hơn mức này nghĩa là *chưa đủ dữ liệu để kết luận*, không phải *không có tác dụng*.
- **Ablation thứ tự** (cùng trọng số seed chính, chỉ đổi đầu vào lúc suy luận): xáo trộn mọi nhóm của prefix (`shuffled`) và xáo trộn trừ nhóm cuối (`shuffled_keep_last`).
- **Khối khám phá (`discover`, seed chính):** loại bỏ toàn bộ sản phẩm đã xuất hiện trong tiền tố phiên khỏi danh sách gợi ý rồi đánh giá khả năng gợi ý `target mới`.

### 5.5. Lưu trữ mô hình

| Đường dẫn | Nội dung | Notebook |
| --- | --- | :---: |
| `models/v1.5/gru4rec_item/`, `models/v1.5/gru4rec/` | Mô hình seed chính, fit trên `train` | `07` |
| `models/v1.5/reranker/` | Booster của 3 bài toán × 3 cấu hình × 3 seed, và 2 booster out-of-fold cho demo | `09` |
| `models/gru4rec*/`, `models/session60/` | Mô hình `v1.3.2`, giữ nguyên để đối chiếu | — |

Tệp trọng số `model.pt` và booster không theo dõi trên Git.

---

## 6. Xếp hạng lại đa hành vi (`src/rr/rerank.py`, Notebook `09`)

- **Tập ứng viên:** hợp top-100 của các nguồn được chọn và các item đã xuất hiện trong tiền tố phiên (tối đa `max_prefix_groups = 50` nhóm gần nhất). Nguồn `VSTAN` đầu vào cho reranker cố tình dùng **trọng số hành vi đều `(1, 1, 1)`** (`uniform_source_config`) để cô lập hoàn toàn tín hiệu hành vi khi chạy ablation.
- **Đặc trưng đầu vào:**
  - *Nhóm nguồn (`base`):* với mỗi nguồn chọn, góp `<source>_rank` (mặc định `101` nếu vắng mặt) và `<source>_score_gap` (điểm trừ điểm cao nhất của nguồn trong query — bất biến khi thang điểm dịch chuyển sau refit trên `train + validation`), kèm `n_lists` (số nguồn liệt kê item).
  - *Năm nhóm đặc trưng (`FEATURE_GROUPS`, tổng 24 đặc trưng):*
    - `repeat` (4): `in_prefix`, `prefix_count`, `prefix_last_distance`, `in_last_group`.
    - `behavior` (16): đếm & độ gần theo từng hành vi (`prefix_view`, `prefix_addtocart`, `prefix_transaction`, `last_cart_distance`, `last_buy_distance`), `carted_not_bought`, tổng giỏ/mua của phiên (`session_n_cart`, `session_n_buy`), cùng danh mục với món trong giỏ (`cart_same_category`), điểm đồ thị cùng thêm giỏ/mua `CoCartGraph` (`cocart_from_strong`, `cocart_from_views`), độ phổ biến và tỷ lệ chuyển đổi làm mịn theo hành vi (`pop_view`, `pop_addtocart`, `pop_transaction`, `item_cart_rate`, `item_buy_rate`).
    - `popularity` (1): `pop_all` (không phân biệt hành vi).
    - `category` (1): `same_category_as_last` (tra cứu as-of tại $t$).
    - `context` (2): `prefix_len_groups`, `prefix_items`.
- **Mô hình & siêu tham số (`NB09`):** LightGBM `lambdarank` (`metric = ndcg`, `eval_at = [20]`, `lambdarank_truncation_level = 20`, `num_leaves = 63`, `min_data_in_leaf = 50`, `learning_rate = 0,05`, `feature_fraction = 0,9`, `bagging_fraction = 0,8`, `bagging_freq = 1`, `num_boost_round = 1000`, `early_stopping = 50`), chạy 3 seed `2026, 2027, 2028`.

| Cấu hình | Nguồn ứng viên | Đặc trưng |
| --- | --- | --- |
| `no_behavior` | VSTAN (trọng số đều), GRU4Rec gốc | `base` + `repeat`, `popularity`, `category`, `context` |
| `behavior_features` | như trên | thêm nhóm `behavior` |
| `full` | thêm GRU4Rec đa hành vi | thêm nhóm `behavior` |

- **Cơ chế học 2-fold out-of-fold trên `validation` và lý do không học trên `train`:**
  - **Vì sao không train reranker trên `train`?** Các mô hình tầng 1 (`VSTAN`, `GRU4Rec`) đã fit trực tiếp trên `train`, nên trên chính tập `train` chúng bị *in-sample memorization* (`VSTAN` tự khớp phiên mình trong kho phiên, `GRU4Rec` quá tự tin). Nếu train LightGBM trên `train`, cây sẽ dồn trọng số sai lệch vào điểm tầng 1 và bỏ qua các đặc trưng hành vi, gây lệch phân phối nặng (*distribution shift*) khi suy luận trên dữ liệu mới.
  - **Cách học hiện hành:** Sinh ứng viên từ các mô hình tầng 1 (đã fit trên `train`) lên tập `validation` (hoàn toàn out-of-sample, khớp trạng thái khi chạy trên `Test`), chia **2 fold theo phiên** (`session_folds`): booster chấm fold $k$ chỉ train trên fold còn lại, dừng sớm trên `1/8` số phiên của chính fold train (không chạm fold được chấm). Khi train, mỗi tập nguồn lấy riêng các query có positive trong ứng viên của nó, giữ mọi positive và lấy mẫu tối đa `60` negative mỗi query (`keep_column`); khi đánh giá chấm toàn bộ ứng viên.
  - **Đánh đổi thiết kế:** Thay vì cắt thêm khúc `train_rerank` từ đuôi `train` (sẽ làm ngắn thêm lịch sử 4,5 tháng và phải train tầng 1 thêm một lượt trên CPU), cách học 2-fold OOF trên `validation` giữ nguyên dữ liệu cho tầng 1 và **không gây rò rỉ sang Test**; tuy nhiên cần lưu ý rằng điểm reranker trên chính `validation` có thể có độ lạc quan gián tiếp nhẹ (vì siêu tham số tầng 1 đã được chọn trên `validation`) và cỡ mẫu cho bài toán hướng mua `strong` nhỏ hơn so với `train`.
- **Ba bài toán & cặp kiểm định:** `next`, `strong`, `strong_rest`; đối chiếu 3 cặp `behavior_features − no_behavior`, `full − no_behavior`, và `full − behavior_features` trên từng seed. Bài toán hướng mua tách món **đã trong giỏ** và **chưa trong giỏ**, kèm luật mốc "gợi ý món trong giỏ chưa mua"; kết luận về hành vi dựa trên nhóm **chưa trong giỏ** (`cart_targets_not_in_cart`), kèm phân tầng phiên có / không có hành vi giỏ trong prefix (`cart_prefix` / `view_only_prefix`).
- **Áp cho Test:** booster cuối cho mỗi `(bài toán, cấu hình, seed)` được train trên toàn bộ `validation` với số vòng lặp bằng trung bình số vòng tối ưu của hai fold, rồi áp lên ứng viên của các mô hình tầng 1 đã refit trên `train + validation`.

### 6.1. Luật hiển thị trong demo (`src/rr/display.py`, `src/rr/demo.py`, `app/streamlit_app.py`)

Ứng dụng Streamlit phát lại các phiên `validation` thực tế theo từng bước và dùng **booster out-of-fold** (`demo_fold0.txt` / `demo_fold1.txt` không hề train trên phiên đang xem):
- **Ba khối hiển thị** (mỗi khối tối đa `list_length = 10` món, đều đi qua cùng `CandidateFilter` như đánh giá và thống kê số món hết hàng đã ẩn):
  1. **Xem lại gần đây (`recently_viewed`):** các món đã tương tác trong phiên, mới nhất trước (không dùng mô hình).
  2. **Có thể bạn thích (`discover`):** duyệt toàn bộ danh sách ứng viên đã xếp hạng của mô hình (tối đa `200`), loại bỏ món đã có trong phiên, giới hạn tối đa `max_per_category = 3` món mỗi danh mục (danh mục không rõ không bị giới hạn), kèm giải thích lý do bằng ngôn ngữ tự nhiên (`reasons()`).
  3. **Thường mua kèm (`bought_together`):** hàng xóm từ đồ thị `CoCartGraph` của các món đang trong giỏ chưa mua (chỉ hiển thị khi giỏ có hàng, loại món đã xem).
- **Tương tác đối chứng:** hỗ trợ đổi mô hình (`rerank`, `gru4rec`, `gru4rec_item`, `knn`) và **"Thử đổi hành vi ở bước cuối"** (`view` ↔ `addtocart`) để quan sát trực quan sự thay đổi danh sách gợi ý. Luật hiển thị **không** áp vào Top-20 dùng để chấm điểm.

---

## 6b. Quy trình đóng băng và Refit (D2, Notebook `10`)

1. **Đóng băng trước Test:** ghi SHA-256 của `configs/protocol.json`, 5 báo cáo `05–09`, trọng số GRU4Rec seed chính và toàn bộ booster reranker vào `frozen.json`.
2. **Diễn tập bắt buộc (`RR_FINAL_SPLIT=validation`):** chạy kiểm tra end-to-end toàn bộ notebook 10 trên `validation` (fit trên `train`, chạy `1` epoch cho GRU để kiểm thử quy trình và chốt `frozen.json`), lưu tại `reports/v1.5/10_final_rehearsal/` (số diễn tập **không** dùng để báo cáo). Notebook 10 từ chối chạy Test nếu thiếu bản diễn tập khớp đúng `frozen.json` hoặc nếu `reports/v1.5/10_final/metrics.json` đã tồn tại.
3. **Fit lại trước khi chấm Test (`RR_FINAL_SPLIT=test`):** giữ nguyên siêu tham số; vocabulary, `known_at_trainval_ms`, Popularity, kho phiên VSTAN, đồ thị `CoCartGraph` và GRU4Rec (3 seed, mỗi seed dùng đúng số epoch đã chọn cho seed đó ở NB08) được fit lại trên `train + validation`.
4. Test đã được đọc ở `v1.3.x` (và một phần ở `v1.3.0`), nên lần chạy `v1.5.0` được báo cáo là **phân tích sau kiểm định (post-hoc)**.

---

## 7. Tài liệu tham khảo học thuật

1. **Hidasi, B., Karatzoglou, A., Baltrunas, L., & Tikk, D. (2016).** *Session-based Recommendations with Recurrent Neural Networks.* ICLR 2016.
2. **Jannach, D., Ludewig, M., & Lerche, L. (2017).** *Session-based item recommendation in e-commerce: on short-term intents, reminders, trends and discounts.* UMUAI, 27(3–5), 351–392.
3. **Hidasi, B., & Karatzoglou, A. (2018).** *Recurrent Neural Networks with Top-k Gains for Session-based Recommendations.* ACM CIKM 2018.
4. **Ludewig, M., & Jannach, D. (2018).** *Evaluation of Session-based Recommendation Algorithms.* UMUAI, 28(4–5), 331–390.
5. **Garg, D., Gupta, P., Malhotra, P., Vig, L., & Shroff, G. (2019).** *Sequence and Time Aware Neighborhood for Session-based Recommendations: STAN.* ACM SIGIR 2019.
6. **Ren, P., Chen, Z., Li, J., Ren, Z., Ma, J., & de Rijke, M. (2019).** *RepeatNet: A Repeat Aware Neural Recommendation Machine for Session-based Recommendation.* AAAI 2019.
7. **Ludewig, M., Mauro, N., Latifi, S., & Jannach, D. (2021).** *Empirical analysis of session-based recommendation algorithms.* UMUAI, 31, 149–181.
8. **Hidasi, B., & Czapp, Á. T. (2023).** *The Effect of Third Party Implementations on Reproducibility.* ACM RecSys 2023. https://doi.org/10.1145/3604915.3609487
9. **Shehzad, F., & Jannach, D. (2024).** *Performance comparison of session-based recommendation algorithms based on GNNs.* ECIR 2024.
