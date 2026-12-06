# Phương pháp, Kiến trúc Mô hình và Quy trình Thực nghiệm

Tài liệu này mô tả chi tiết toàn bộ hệ thống phương pháp gợi ý sản phẩm theo phiên đang được cài đặt và vận hành trong dự án, đối chiếu trực tiếp từng công thức, cấu trúc dữ liệu, quy tắc phá hòa và siêu tham số với mã nguồn `src/rr/` và cấu hình khóa `configs/protocol.json` (phiên bản `1.5.0`).

- Tài liệu dữ liệu & tiền xử lý: [`Data.md`](Data.md)
- Tài liệu đánh giá thực nghiệm & đối chiếu 6 công bố trên RetailRocket: [`Đánh giá.md`](<Đánh giá.md>)

---

## 1. Phát biểu bài toán, câu hỏi nghiên cứu và kiến trúc tổng thể

### 1.1. Định nghĩa hình thức hai bài toán (`next` và `strong`)

Cho một phiên truy cập (cắt theo ngưỡng nghỉ `30 phút = 1.800.000 ms`) đang diễn ra đến thời điểm truy vấn $t$, hệ thống quan sát tiền tố gồm $t$ **nhóm timestamp** liên tiếp:
$$P_q = (g_1, g_2, \dots, g_t), \qquad g_k = \big\{(i_e, b_e) \mid \text{timestamp}(e) = \tau_k\big\}$$
trong đó $i_e \in \mathcal{I}$ là mã sản phẩm và $b_e \in \mathcal{B} = \{\text{view}, \text{addtocart}, \text{transaction}\}$ là loại hành vi (mã hóa thứ tự cường độ `0 < 1 < 2`). Các sự kiện có cùng `(session_id, timestamp)` được gộp chung một bước $g_k$ để không áp đặt thứ tự giả.

Tại thời điểm $t = \tau_t$, mọi mô hình phải xuất danh sách có thứ tự gồm đúng $K = 20$ sản phẩm phân biệt $L_q = (\hat{i}_1, \dots, \hat{i}_{20}) \subseteq \mathcal{C}(t)$ cho hai bài toán:
1. **Bài toán chính (`next`):** dự đoán tập sản phẩm phân biệt của nhóm kế tiếp $G_q = \{i_e \mid e \in g_{t+1}\}$ (mọi loại hành vi) trên toàn bộ truy vấn (`92.566` query Validation; `92.468` query Test).
2. **Bài toán hướng mua (`strong`, cho tầng xếp hạng lại):** tập con truy vấn có ít nhất một hành vi `addtocart` hoặc `transaction` ở nhóm $g_{t+1}$, tập đích $G_q^{\text{strong}}$ gồm đúng các sản phẩm thêm giỏ/mua đó (`8.435` query Validation; `7.827` query Test), tách riêng nhóm đích **đã nằm trong giỏ** và **chưa nằm trong giỏ** (`cart_targets_not_in_cart`).

### 1.2. Hai câu hỏi nghiên cứu trọng tâm

- **RQ1 (Tín hiệu đa hành vi):** Phân biệt `view`, `addtocart`, `transaction` có cải thiện xếp hạng so với chỉ dùng chuỗi sản phẩm hay không — xét riêng ở **Tầng 1** (trọng số hành vi trong Session-KNN; embedding hành vi trong GRU4Rec) và ở **Tầng 2** (đặc trưng hành vi + đồ thị `CoCartGraph` trong LightGBM Reranker)?
- **RQ2 (Cấu trúc & thứ tự phiên):** Thứ tự các nhóm timestamp trong tiền tố đóng góp bao nhiêu (ablation xáo trộn toàn bộ vs giữ nguyên nhóm cuối), đặc biệt khi tách **target lặp/mới**, truy vấn **trùng/không trùng nhóm cuối** và theo **độ dài tiền tố** (`1`, `2–4`, `5–9`, `10+`)?

### 1.3. Danh mục đầy đủ các phương pháp áp dụng và sơ đồ tổng thể hệ thống

| Tầng | Phương pháp | Mã nguồn | Notebook | Đầu vào chính | Vai trò trong thực nghiệm |
| :---: | --- | --- | :---: | --- | --- |
| **Chung** | Lọc ứng viên `CandidateFilter` & `finalize_topk()` | `src/rr/data/candidates.py` | `05`–`10` | Top-200 ID gốc + thời điểm $t$ | Đảm bảo 100% mô hình dùng chung tập hợp lệ $\mathcal{C}(t)$ và fallback Top-2000 |
| **Tầng 1** | **Popularity** có trọng số hành vi (`pop_v1_c10_b10`) | `src/rr/models/baselines.py` | `05`, `10` | Tập sự kiện fit | Mốc sàn độ phổ biến & nguồn fallback bắt buộc |
| **Tầng 1** | **SKNN** (Session-KNN nhị phân) | `src/rr/models/baselines.py` | `06` | Tiền tố $\le 50$ nhóm + kho phiên | Mốc láng giềng cơ bản (chỉ tính tương đồng tập item) |
| **Tầng 1** | **STAN** (Sequence & Time Aware Neighborhood) | `src/rr/models/baselines.py` | `06` | Tiền tố $\le 50$ nhóm + mốc thời gian | Mở rộng SKNN với 3 hệ số suy giảm $\lambda_1, \lambda_2, \lambda_3$ |
| **Tầng 1** | **VSTAN** (IDF-weighted STAN, trọng số đều) | `src/rr/models/baselines.py` | `06`, `09`, `10` | STAN + hệ số IDF 2 vị trí ($\lambda_{\text{idf}}$) | Mốc kNN chính & nguồn ứng viên số 1 cho Tầng 2 |
| **Tầng 1** | **GRU4Rec gốc (`gru4rec_item`)** | `src/rr/models/gru.py` | `07`, `08`, `09`, `10` | Chuỗi nhóm timestamp (chỉ item) | Mô hình chuỗi neural đối chứng gốc & nguồn ứng viên số 2 cho Tầng 2 |
| **Tầng 1** | **GRU4Rec đa hành vi (`gru4rec`)** | `src/rr/models/gru.py` | `07`, `08`, `10` | Chuỗi nhóm (item + `EmbeddingBag` hành vi) | Kiểm định trực tiếp RQ1 trong mô hình chuỗi (so cặp với `gru4rec_item`) |
| **Tầng 2** | **Luật mốc giỏ hàng (`cart_rule_lists`)** | `src/rr/models/rerank.py` | `09`, `10` | Món đã thêm giỏ chưa mua trong prefix | Mốc đối chứng tối thiểu cho bài toán hướng mua `strong` |
| **Tầng 2** | **Reranker LightGBM (`no_behavior` vs `behavior_features`)** | `src/rr/models/rerank.py` | `09`, `10` | Hợp Top-100 (VSTAN + GRU gốc) + prefix + 24 đặc trưng + `CoCartGraph` | Hợp nhất 2 nguồn Tầng 1 và cô lập chính xác đóng góp đặc trưng hành vi (2-fold OOF) |

```mermaid
flowchart LR
    P["Tiền tố phiên Pq = (g1, ..., gt)\nItem + Hành vi + Thời điểm t"] --> S1A["Tầng 1a: Popularity\n(w = 1, 10, 10)\nMốc sàn & Fallback Top-2000"]
    P --> S1B["Tầng 1b: Session-KNN\nSKNN -> STAN -> VSTAN\n(Trọng số đều 1,1,1)"]
    P --> S1C["Tầng 1c: GRU4Rec gốc\n(gru4rec_item, BPR-max)\nChỉ item"]
    P --> S1D["Tầng 1d: GRU4Rec đa HV\n(gru4rec, BPR-max)\nĐối chứng RQ1"]

    S1B -->|"Top-100"| U["Hợp ứng viên Tầng 2\nVSTAN ∪ GRU4Rec gốc ∪ Prefix"]
    S1C -->|"Top-100"| U
    P -->|"Item tiền tố"| U

    U --> F["Trích xuất 29 đặc trưng\n5 base + 24 đặc trưng (5 nhóm)\n+ Đồ thị CoCartGraph"]
    F --> R["Tầng 2: LightGBM LambdaRank\nno_behavior vs behavior_features\n2-fold OOF (Val) -> Refit (Test)"]

    R --> POST["Hậu xử lý chung finalize_topk()\nVocab + known_at <= t + available != 0\nKhử trùng -> K = 20"]
    S1A -.->|"Bù nếu thiếu < 20"| POST
    S1B -.->|"Đánh giá độc lập"| POST
    S1C -.->|"Đánh giá độc lập"| POST
    S1D -.->|"Đánh giá độc lập"| POST

    POST --> OUT["Danh sách Top-20 cuối cùng Lq\nChấm HR / Recall / MRR / NDCG@20"]
```

> **Ghi chú minh bạch & sai khác giao thức đã khóa (`K1`, `K3`):** Tập Test đã được xem trong quá trình phát triển trước khi chốt một số thiết kế (lọc `available`, reranker đa hành vi), nên kết quả Test ở NB10 được báo cáo là **phân tích sau kiểm định (post-hoc)**. Toàn bộ quy trình sử dụng một hạt giống ngẫu nhiên cố định (`seed = 2026` trong `configs/protocol.json`). Trong `configs/protocol.json` (đã khóa mã băm trong `frozen.json`), một vài trường ghi chú lịch sử vẫn nhắc kế hoạch ban đầu (multi-seed hoặc một số ngưỡng sơ bộ), và một số đường dẫn cũ `08_gru_multiseed` / `reranker_*_seed2026.txt` trong `frozen.json` đã được chuẩn hóa tên sạch thành `08_gru_ablation` / `reranker_*.txt` (cùng mã băm SHA-256). Thực tế toàn bộ kết quả đóng băng chạy đơn seed `2026`.

---

## 2. Cơ chế hậu xử lý và lọc ứng viên chung (`src/rr/data/candidates.py`)

Mọi mô hình Tầng 1 và Tầng 2 đều xuất ma trận ứng viên thô kích thước `[n_queries, 200]` (mã `itemid` gốc, đệm `-1` cho ô trống) kèm điểm xếp hạng, sau đó bắt buộc đi qua cùng một hàm `finalize_topk()` để loại bỏ hoàn toàn sai lệch so sánh.

### 2.1. Ba điều kiện hợp lệ tại thời điểm $t$ (`CandidateFilter.from_protocol`)

Một sản phẩm $i$ chỉ được phép xuất hiện trong danh sách gợi ý của truy vấn tại thời điểm $t$ khi thỏa đồng thời:
1. **`itemid ∈ Vocab(fit)`:** nằm trong từ điển của tập huấn luyện (`212.915` item khi fit `train`; `224.171` item khi refit `train + validation`).
2. **`known_at_ms <= t`:** đã từng xuất hiện trước hoặc tại thời điểm $t$ (`known_at_ms = min(first_fit_event, first_property_record)`).
3. **`available != 0` (as-of $\le t$):** tra cứu bản ghi `available` mới nhất có `timestamp <= t` bằng tìm kiếm nhị phân trên khóa nén bit `key = (item_pos << 41) | timestamp` (`TIME_BITS = 41` đủ chứa toàn bộ mốc ms năm 2015); nếu giá trị bằng `0` (hết hàng) thì loại bỏ, nếu chưa từng có bản ghi (`-1`) thì giữ lại.

### 2.2. Khử trùng, cắt Top-20 và cơ chế bù Fallback cửa sổ trượt

- **Khử trùng giữ nguyên thứ tự (`_dedupe_rows`):** dùng `np.argsort(..., kind="stable")` để chỉ giữ lần xuất hiện đầu tiên của mỗi `itemid` trong hàng.
- **Đóng khối giới hạn bộ nhớ:** chia nhỏ theo lô sao cho `chunk * len(fallback_items) <= 60.000.000` (`MAX_FALLBACK_CELLS`), với danh sách fallback cắt tối đa `fallback_top_n = 2.000` sản phẩm dẫn đầu từ Popularity của tập fit.
- **Quét fallback theo cửa sổ 64 item (`FALLBACK_WINDOW = 64`):** chỉ những truy vấn còn thiếu (`filled < 20`) mới được quét tiếp cửa sổ 64 item kế tiếp (lọc hợp lệ tại $t$ và kiểm tra không trùng với các vị trí đã điền qua `_row_member`), dừng sớm ngay khi đủ 20 item. Mọi lần chạy đều kiểm tra khẳng định `short_lists == 0` (100% truy vấn nhận đủ 20 sản phẩm hợp lệ).

### 2.3. Sơ đồ luồng xử lý `finalize_topk()`

```mermaid
flowchart TD
    IN["Ma trận ứng viên thô [n, 200]\n+ Điểm thô + Thời điểm truy vấn t"] --> M1["Loại ô đệm (-1) & Khử trùng ổn định\n_dedupe_rows() giữ hạng cao nhất"]
    M1 --> M2["Kiểm tra CandidateFilter.eligible(item, t)\n1. item in Vocab(fit)\n2. known_at_ms <= t\n3. as-of available(<= t) != 0 (nén khóa 41-bit)"]
    M2 --> M3["Dồn trái _compact() tối đa K = 20\nGhi nhận số ô đã điền: filled"]
    M3 --> CHK{"Tất cả query đều\nfilled == 20?"}
    CHK -- "Có" --> DONE["Trả về (topk [n,20], scores, is_fallback)\nKiểm chứng short_lists == 0"]
    CHK -- "Chưa (còn query thiếu)" --> FB["Lấy lô FALLBACK_WINDOW = 64 item tiếp theo\ntừ Popularity Top-2000 của tập fit"]
    FB --> FBM["Lọc CandidateFilter.eligible(fb, t)\n& loại item đã có trong topk (_row_member)"]
    FBM --> FBC["Điền bổ sung vào các vị trí trống\nGắn cờ is_fallback = True, cập nhật filled"]
    FBC --> CHK
```

---

## 3. Phương pháp 1: Popularity có trọng số hành vi (`src/rr/models/baselines.py`, NB05)

### 3.1. Công thức tính điểm và quy tắc phá hòa

Xếp hạng toàn cục mọi sản phẩm xuất hiện trong tập sự kiện huấn luyện $\mathcal{E}_{\text{fit}}$ theo tổng trọng số hành vi:
$$\text{score}_{\text{Pop}}(i) = \sum_{e \in \mathcal{E}_{\text{fit}},\; i_e = i} w_{b_e}$$
- **Lưới tìm kiếm trên Validation (16 cấu hình):** $w_{\text{view}} = 1$, $w_{\text{addtocart}} \in \{1, 2, 5, 10\}$, $w_{\text{transaction}} \in \{1, 2, 5, 10\}$.
- **Quy tắc phá hòa tất định:** sắp xếp theo `["score", "itemid"]` với chiều `ascending = [False, True]` (`kind = "stable"`).
- **Cấu hình được chọn ở NB05:** **`pop_v1_c10_b10`** ($w = (1, 10, 10)$) đạt `NDCG@20 = 0,0061` trên Validation, cao hơn rõ rệt so với trọng số đều `(1, 1, 1)` (`0,0049`).
- **Vai trò kép:** (i) mốc cơ sở phi ngữ cảnh đo hiệu quả tối thiểu; (ii) nguồn dự phòng Top-2000 cho `finalize_topk()` của toàn bộ hệ thống.

### 3.2. Sơ đồ phương pháp Popularity

```mermaid
flowchart LR
    E["Tập sự kiện huấn luyện E_fit\n(train hoặc train+val khi refit)"] --> W["Ánh xạ trọng số hành vi w_b\nview: 1 | addtocart: 10 | transaction: 10"]
    W --> G["Cộng dồn điểm theo itemid\nscore_Pop(i) = sum(w_b)"]
    G --> S["Sắp xếp tất định\n(score giảm dần, itemid tăng dần)"]
    S --> TOP["Cắt Top-2000 sản phẩm\nLưu danh sách chuẩn"]
    TOP --> R1["Vai trò 1: Mốc sàn độc lập\n(chấm qua finalize_topk)"]
    TOP --> R2["Vai trò 2: Nguồn Fallback\ncho SKNN, STAN, VSTAN, GRU, Reranker"]
```

---

## 4. Phương pháp 2: Họ láng giềng theo phiên — SKNN → STAN → VSTAN (`src/rr/models/baselines.py`, NB06)

Ba biến thể dùng chung lớp `SessionKNN`, được vector hóa hoàn toàn bằng NumPy trên cấu trúc chỉ mục đảo dạng CSR (Compressed Sparse Row) để chạy nhanh trên CPU.

### 4.1. Xây dựng kho phiên và chỉ mục đảo (`SessionKNN.fit`)

1. **Tổng hợp mức `(session_id, item)`:** Trong mỗi phiên huấn luyện, nếu cùng một item xuất hiện nhiều lần, lấy trọng số hành vi lớn nhất $w_b(j, s) = \max_{e \in (s, j)} w_{b_e}$ và vị trí nhóm xuất hiện muộn nhất $g_s(j) = \max_{e \in (s, j)} \text{group\_index}(e)$.
2. **Lọc phiên có ích:** Chỉ lưu các phiên huấn luyện có ít nhất **2 sản phẩm phân biệt** (`n_items >= 2`), lưu mốc kết thúc phiên $t_{\text{end}}(s) = \max_{e \in s} \text{timestamp}(e)$ và số item phân biệt $|s|$.
3. **Chỉ mục đảo giới hạn `sample_size`:** Với mỗi item $i$, sắp các phiên chứa $i$ theo `(session_end DESC, session_pos ASC)` và chỉ lập chỉ mục tối đa **`sample_size`** phiên kết thúc gần nhất. Khi truy vấn $q$, tập phiên láng giềng ứng viên $\mathcal{S}(q)$ là hợp các phiên đã lập chỉ mục của mọi item trong tiền tố $P_q$.
4. **Tính trọng số IDF:** $\text{df}(i)$ là số phiên lưu trữ có chứa $i$; $\text{idf}(i) = \ln\!\big(N_{\text{sess}} / \max(\text{df}(i), 1)\big)$; $f_{\text{idf}}(i) = \max(\text{idf}(i), 10^{-6})^{\lambda_{\text{idf}}}$ (với SKNN và STAN đặt $\lambda_{\text{idf}} = 0 \Rightarrow f_{\text{idf}} \equiv 1$).

### 4.2. Chi tiết toán học từng biến thể

Để khống chế độ phức tạp trên phiên rất dài (**Quyết định D3**), đầu vào tiền tố của mọi bộ chấm kNN chỉ lấy tối đa **`max_prefix_groups = 50`** nhóm gần thời điểm $t$ nhất (khoảng cách $d_q(i) = 0$ tại nhóm cuối cùng). Nếu cùng một item lặp lại trong tiền tố, `query_weights()` giữ bản ghi có `(w DESC, d ASC)`.

1. **SKNN (Session-KNN nhị phân):**
   - Trọng số truy vấn đồng đều $w_q(i) = 1$ với mọi $i \in P_q \cap \mathcal{V}_{\text{fit}}$.
   - Độ tương đồng Cosine chuẩn hóa giữa truy vấn $q$ và phiên $s \in \mathcal{S}(q)$:
     $$\text{sim}_{\text{SKNN}}(q, s) = \frac{\sum_{i \in P_q \cap s} w_q(i)}{\|w_q\|_2 \sqrt{|s|}}$$
   - Chọn Top-$k$ phiên láng giềng $N_k(q)$ (phá hòa theo `(sim DESC, session_pos ASC)`), sau đó tổng hợp điểm ứng viên $j$:
     $$\text{score}_{\text{SKNN}}(q, j) = \sum_{s \in N_k(q),\; j \in s} \text{sim}_{\text{SKNN}}(q, s) \cdot w_b(j, s)$$

2. **STAN (Sequence and Time Aware Neighborhood — Garg et al., SIGIR 2019):**
   Bổ sung 3 hệ số suy giảm hàm mũ vào SKNN:
   - **Suy giảm vị trí trong tiền tố ($\lambda_1$):** $w_q(i) = \exp\!\big(-d_q(i) / \lambda_1\big)$ (item vừa xem ở nhóm cuối $d=0$ có trọng số $1$).
   - **Suy giảm độ mới của phiên láng giềng ($\lambda_2$):**
     $$\text{sim}_{\text{STAN}}(q, s) = \frac{\sum_{i \in P_q \cap s} w_q(i)}{\|w_q\|_2 \sqrt{|s|}} \cdot \exp\!\left(-\frac{\max(t_q - t_{\text{end}}(s), 0)}{\lambda_2}\right)$$
   - **Suy giảm khoảng cách trong phiên láng giềng ($\lambda_3$):** Xác định **vị trí neo khớp** $g_{\text{match}}(q, s)$ là vị trí nhóm `i_g` bên trong phiên $s$ của sản phẩm chia sẻ có khoảng cách tiền tố $d_q$ nhỏ nhất (gần cuối tiền tố nhất). Đóng góp của ứng viên $j \in s$ nhân thêm hệ số gần neo:
     $$\text{score}_{\text{STAN}}(q, j) = \sum_{s \in N_k(q),\; j \in s} \text{sim}_{\text{STAN}}(q, s) \cdot w_b(j, s) \cdot \exp\!\left(-\frac{\lvert g_s(j) - g_{\text{match}}(q, s)\rvert}{\lambda_3}\right)$$

3. **VSTAN (IDF-weighted STAN — mốc kNN chính):**
   Mở rộng STAN bằng cách nhân hệ số $f_{\text{idf}}(\cdot)$ vào **hai vị trí**:
   - **Trong tử số độ tương đồng:** $\text{dot}(q, s) = \sum_{i \in P_q \cap s} w_q(i) \cdot f_{\text{idf}}(i)$ (trùng khớp sản phẩm đặc thù có giá trị cao hơn trùng khớp sản phẩm đại trà).
   - **Trong điểm ứng viên:** $\text{score}_{\text{VSTAN}}(q, j) = \text{score}_{\text{STAN}}^{\text{idf}}(q, j) \cdot f_{\text{idf}}(j)$.

### 4.3. Lưới siêu tham số và kết quả chọn trên Validation (`reports/06_knn/metrics.json`)

- **Lưới tìm kiếm:** $k \in \{100, 200, 500\}$, `sample_size` $\in \{500, 1000, 2000\}$, $\lambda_1 \in \{0{,}5; 1; 2\}$, $\lambda_2 \in \{7, 30\}$ ngày, $\lambda_3 \in \{0{,}25; 0{,}5; 1\}$, $\lambda_{\text{idf}} \in \{0{,}25; 0{,}5; 1; 2\}$; suy luận theo lô `chunk = 2.000` query, xuất `width = 200` ứng viên.
- **Kết quả chọn:**
  - **SKNN:** $k = 200$, `sample_size = 500`, trọng số đều `(1, 1, 1)` → Val `NDCG@20 = 0,3085`.
  - **STAN:** kế thừa $k = 200$, `sample_size = 500`, thêm $\lambda_1 = 1$, $\lambda_2 = 30$ ngày, $\lambda_3 = 0{,}5$, trọng số đều `(1, 1, 1)` → Val `NDCG@20 = 0,3244`.
  - **VSTAN (chính):** kế thừa STAN, thêm $\lambda_{\text{idf}} = 2$, trọng số đều `(1, 1, 1)` → Val **`NDCG@20 = 0,3249`**. Thử gán trọng số hành vi cao hơn (`1:2:5`, `1:5:10`, `1:10:10`) đều làm điểm giảm xuống `0,3219–0,3237`. Hai tham số nằm ở biên lưới ($\lambda_2 = 30$ ngày, $\lambda_{\text{idf}} = 2$) chỉ chênh dưới `0,0005` so với điểm lân cận.

### 4.4. Sơ đồ kiến trúc và luồng tính điểm họ Session-KNN (SKNN / STAN / VSTAN)

```mermaid
flowchart TD
    subgraph FIT["Giai đoạn Fit (CSR Index trên phiên >= 2 item)"]
        F1["Sự kiện fit E_fit"] --> F2["Gom theo (session, item)\nw_b = max(weight), g_s = max(group_index)"]
        F2 --> F3["Kho phiên CSR\ns_items, s_w, s_g, session_end, |s|"]
        F2 --> F4["Chỉ mục đảo item -> phiên\nGiữ sample_size = 500 phiên gần nhất"]
        F3 --> F5["Tính IDF toàn cục\nf_idf(i) = max(ln(N/df), 1e-6)^lambda_idf"]
    end

    subgraph INF["Giai đoạn Suy luận (theo lô 2.000 query)"]
        Q["Tiền tố Pq (tối đa 50 nhóm gần nhất)"] --> QW["Vector hóa truy vấn w_q(i)\nSKNN: 1 | STAN/VSTAN: exp(-d_q / lambda1)"]
        QW --> EXP["Mở rộng qua chỉ mục đảo\nTìm tập phiên ứng viên S(q)"]
        F4 -.-> EXP
        EXP --> SIM["Tính tương đồng sim(q, s)\nCosine chuẩn hóa * [VSTAN: f_idf(i)]\n* [STAN/VSTAN: exp(-age / lambda2)]"]
        F5 -.-> SIM
        SIM --> TOPK["Chọn Top-k = 200 phiên láng giềng N_k(q)\n& Xác định vị trí neo g_match(q, s)"]
        TOPK --> AGG["Tổng hợp điểm ứng viên j in s\nsim(q,s) * w_b(j,s)\n* [STAN/VSTAN: exp(-|g_s(j) - g_match| / lambda3)]\n* [VSTAN: f_idf(j)]"]
        F3 -.-> AGG
        F5 -.-> AGG
        AGG --> RK["rank_long(): Top-200 (score DESC, item ASC)\n-> finalize_topk()"]
    end
```

---

## 5. Phương pháp 3 & 4: Mô hình chuỗi GRU4Rec gốc (`gru4rec_item`) và GRU4Rec đa hành vi (`gru4rec`) (`src/rr/models/gru.py`, NB07–NB08)

Hệ thống tự cài đặt GRU4Rec bằng PyTorch trên CPU theo đúng tập tính năng của bản chính thức `hidasib/GRU4Rec_PyTorch_Official` (Hidasi & Czapp, RecSys 2023; BPR-max của Hidasi & Karatzoglou, CIKM 2018), mở rộng để nhận đầu vào dạng **nhóm timestamp** và tách sạch nhánh hành vi. Lý do không dùng thư viện bên thứ ba là vì Hidasi & Czapp (2023) chứng minh các bản tái cài đặt phổ biến thường thiếu constrained embedding, có lỗi ngầm và giảm 18–91% hiệu năng trên RetailRocket.

### 5.1. Mã hóa dữ liệu nhóm (`GroupData`) và cơ chế cửa sổ trượt (D3)

- **Biểu diễn CSR hai kênh:** `GroupData` ánh xạ `itemid` sang chỉ số từ điển (`PAD_IDX = 0`, `UNK_IDX = 1`, item thật từ `2`). Mọi item ngoài vocabulary ở đầu vào bị ánh xạ về `PAD_IDX` và **loại khỏi danh sách item** của nhóm (`i_val`), trong khi danh sách hành vi phân biệt của nhóm (`b_val` $\subseteq \{0, 1, 2\}$) vẫn được giữ nguyên.
- **Cắt cửa sổ huấn luyện (D3):** Phiên có $< 2$ nhóm bị bỏ qua khi train. Phiên dài hơn `max_len = 51` nhóm được cắt thành các cửa sổ tối đa 51 nhóm **chồng nhau đúng 1 nhóm** (`start += 50`) để không làm mất bước chuyển tiếp ở biên cửa sổ. Trạng thái ẩn luôn khởi tạo $\mathbf{h}_0 = \mathbf{0}$ ở đầu mỗi cửa sổ/phiên.
- **Gom lô theo độ dài (`make_batches`):** Các cửa sổ được sắp theo chiều dài kèm nhiễu ngẫu nhiên để giảm tối đa phần đệm (padding) trong `pack_padded_sequence`, sau đó xáo trộn thứ tự các mini-batch mỗi epoch.

### 5.2. Kiến trúc mạng và phân tách hai biến thể

Tại bước $t$ của phiên, với tập item trong từ điển $I_t^{\text{in}}$ và tập hành vi phân biệt $B_t$:
- **GRU4Rec gốc (`gru4rec_item`, `use_behavior = False`):**
  $$\mathbf{x}_t = \frac{1}{|I_t^{\text{in}}|} \sum_{i \in I_t^{\text{in}}} \mathbf{E}_{\text{item}}[i]$$
- **GRU4Rec đa hành vi (`gru4rec`, `use_behavior = True`):**
  $$\mathbf{x}_t = \frac{1}{|I_t^{\text{in}}|} \sum_{i \in I_t^{\text{in}}} \mathbf{E}_{\text{item}}[i] + \frac{1}{|B_t|} \sum_{b \in B_t} \mathbf{E}_{\text{beh}}[b]$$
  Nhánh hành vi dùng `nn.EmbeddingBag(3, d, mode="mean")`. Nếu $I_t^{\text{in}} = \emptyset$ (nhóm chỉ có item OOV), vector item bằng $\mathbf{0}$ nhưng vector hành vi vẫn được truyền vào GRU.

**Các chi tiết cài đặt trọng yếu:**
1. **Chuẩn hóa thang khởi tạo:** Cả $\mathbf{E}_{\text{item}}$ và $\mathbf{E}_{\text{beh}}$ đều khởi tạo theo $\mathcal{N}(0, 0{,}05^2)$ (`bias = 0`), ngăn khởi tạo mặc định $\mathcal{N}(0, 1)$ của PyTorch khiến embedding hành vi lấn át embedding sản phẩm ở các epoch đầu (khóa bằng unit test `test_behavior_embedding_same_scale_as_items`).
2. **Constrained Embedding (`constrained = True`):** Dùng chung một ma trận trọng số đầu vào và đầu ra ($\mathbf{E}_{\text{out}} = \mathbf{E}_{\text{in}} \in \mathbb{R}^{|\mathcal{V}| \times h}$, chiều $d = h = 224$, lớp chiếu `proj = Identity()`), giảm một nửa bộ nhớ và tăng độ khái quát cho sản phẩm đuôi dài.
3. **Dropout hai tầng:** `dropout_embed = 0,5` ngay sau đầu vào $\mathbf{x}_t$ và `dropout = 0,05` sau đầu ra GRU $\mathbf{h}_t$.
4. **Bộ tối ưu kép (`optimizers_for`):** `SparseAdam(lr = 0,002)` cho các tham số gradient thưa (`item_in`, `bias`) kết hợp `Adam(lr = 0,002)` cho trọng số đặc (`gru`, `beh_in`).

### 5.3. Lấy mẫu âm dùng chung và đối chứng hai hàm mất mát (NB07)

Trong mỗi mini-batch gồm $B = 80$ cửa sổ, tập ứng viên $\mathcal{C}_{\text{batch}}$ là hợp duy nhất của mọi target dương trong batch và $n_{\text{neg}} = 2.048$ mẫu âm dùng chung rút theo phân phối độ phổ biến lũy thừa:
$$p(j) = \frac{\text{count}(j)^{\alpha}}{\sum_{u \in \mathcal{V}} \text{count}(u)^{\alpha}}, \qquad \alpha = 0{,}5$$
Nhờ khử trùng hợp nhất (`np.unique(pos ∪ neg)`), mẫu âm trùng ngẫu nhiên với target dương của một bước sẽ tự động được gán mặt nạ dương (`is_pos = True`), **không bao giờ bị phạt nhầm**. Với bước có nhiều sản phẩm đích ($|G| > 1$), trọng số chia đều $w_i = 1/|G|$.

1. **Sampled Softmax Cross-Entropy (hiệu chỉnh Log-Q):**
   $$\tilde{r}_j = r_j - \ln \max(p(j), 10^{-12}), \qquad \mathcal{L}_{\text{CE}} = -\frac{1}{|G|} \sum_{i \in G} \ln \frac{e^{\tilde{r}_i}}{\sum_{j \in \mathcal{C}_{\text{batch}}} e^{\tilde{r}_j}}$$
2. **BPR-max (Hidasi & Karatzoglou, CIKM 2018):**
   Điểm ứng viên đi qua kích hoạt phi tuyến $\hat{r}_j = \text{ELU}(r_j; \alpha_{\text{elu}} = 0{,}5)$. Trên tập mẫu âm $\mathcal{N} = \mathcal{C}_{\text{batch}} \setminus G$, tính trọng số softmax $s_j = \frac{e^{\hat{r}_j}}{\sum_{u \in \mathcal{N}} e^{\hat{r}_u}}$ (đặt $-\infty$ tại $i \in G$ để $s_i = 0$) và tối thiểu hóa:
   $$\mathcal{L}_{\text{BPR-max}} = \frac{1}{|G|} \sum_{i \in G} \left[ -\ln\!\left(\sum_{j \in \mathcal{N}} s_j \, \sigma(\hat{r}_i - \hat{r}_j) + 10^{-24}\right) + \lambda_{\text{bpreg}} \sum_{j \in \mathcal{N}} s_j \, \hat{r}_j^2 \right]$$

**Kết quả chọn hàm mất mát trên Validation (NB07, `max_epochs = 8`, `patience = 2`):**

| Cấu hình (`OFFICIAL`: $h=224, B=80, n_{\text{neg}}=2048$) | `gru4rec_item` (NDCG@20 Val) | `gru4rec` (NDCG@20 Val) |
| --- | :---: | :---: |
| **`bpr-max_official`** (`elu=0,5, bpreg=1,0`) | **0,3269** (epoch 2) | **0,3257** (epoch 2) |
| `cross-entropy_official` (Log-Q) | 0,2955 (epoch 3) | 0,2942 (epoch 4) |

Cả hai biến thể đều chọn **`bpr-max_official`** (vượt CE `+0,0314`) và dừng tối ưu tại **epoch 2**.

**Đối chiếu cấu hình dự án với paramfile RetailRocket chính thức (Hidasi & Czapp, 2023):**

| Thiết kế / Tham số | Dự án (`src/rr/models/gru.py`) | Paramfile chính thức (`hidasib/GRU4Rec_PyTorch_Official`) |
| --- | --- | --- |
| Đơn vị bước | Nhóm `(session_id, timestamp)` (mean embedding) | Từng sự kiện riêng lẻ |
| Nhánh hành vi | `gru4rec_item` (không) vs `gru4rec` (`EmbeddingBag`) | Không có (chỉ item) |
| Kiến trúc | 1 lớp GRU, `hidden = 224`, `constrained = True` | 1 lớp GRU, `layers = [224]`, `constrained_embedding = True` |
| Hàm mất mát | `bpr-max` (`elu = 0,5`, `bpreg = 1,0`) vs `CE` | `bpr-max` (`elu_param = 0,5`, `bpreg = 1,95`) |
| Lấy mẫu âm & Dropout | `n_neg = 2048, alpha = 0,5`; `drop_emb = 0,5, drop = 0,05` | `n_sample = 2048, alpha = 0,4`; `drop_emb = 0,5, drop = 0,05` |
| Bộ tối ưu & Cắt cửa sổ | `SparseAdam + Adam` (`lr = 0,002`, `batch = 80`), cửa sổ 51 chồng 1 | `Adagrad` (`lr = 0,05`, `momentum = 0,4`, `batch = 80`), không cắt |
| Dừng sớm / Epoch | Tối đa 8 epoch, `patience = 2` theo Val NDCG@20 → **2 epoch** | Cố định **10 epoch** |

### 5.4. Bốn chế độ suy luận (`query_states`) và kiểm định RQ2

Khi đánh giá, mạng **luôn chạy toàn bộ chiều dài tiền tố** (không cắt cửa sổ 51), sau đó `topn_items(..., n=200, chunk=256)` gán điểm $-\infty$ cho `PAD_IDX`, `UNK_IDX` và trích Top-200 đưa vào `finalize_topk()`. Bốn chế độ suy luận gồm:
1. **`sequential` (chính):** chạy mỗi phiên đúng một lần và đọc trạng thái tại bước `prefix_len_groups - 1`.
2. **`per_query` (kiểm chứng chống rò rỉ):** chạy độc lập từng tiền tố $1..t$, khẳng định cho ra kết quả trùng khớp hoàn toàn với `sequential`.
3. **`shuffled` (ablation RQ2):** giữ nguyên trọng số mô hình, hoán vị ngẫu nhiên toàn bộ $t$ nhóm của tiền tố.
4. **`shuffled_keep_last` (ablation RQ2):** giữ cố định nhóm cuối cùng $g_t$, chỉ hoán vị $t - 1$ nhóm đứng trước để tách riêng đóng góp của bước gần nhất khỏi thứ tự lịch sử xa hơn.

### 5.5. Sơ đồ kiến trúc mạng GRU4Rec gốc vs GRU4Rec đa hành vi

```mermaid
flowchart TD
    G["Nhóm timestamp g_t\nTập item I_t & Tập hành vi B_t"] --> I1["Ánh xạ Vocab (OOV -> PAD bị loại)\nMean E_item(I_t), N(0, 0.05^2)"]
    G --> B1["Nhánh tùy chọn (chỉ gru4rec)\nEmbeddingBag(3, 224, mean), N(0, 0.05^2)"]
    I1 --> ADD["Tổng hợp đầu vào x_t\ngru4rec_item: e_item\ngru4rec: e_item + e_beh"]
    B1 -.->|"use_behavior = True"| ADD
    ADD --> DE["Dropout_embed (p = 0,5)\npack_padded_sequence"]
    DE --> GRU["GRU 1 lớp (hidden = 224)\nh_t = GRU(x_t, h_{t-1}), reset h_0 = 0"]
    GRU --> DH["Dropout_hidden (p = 0,05)\nproj = Identity (Constrained)"]
    DH --> HEAD["Tích vô hướng Constrained Output\nr = h_t * E_in^T + bias\n(E_out dùng chung E_in)"]
    HEAD --> TR["Huấn luyện (Train)\nC_batch = unique(pos U 2048 neg)\nBPR-max (ELU 0,5, bpreg 1,0)\nSparseAdam + Adam (lr = 0,002)"]
    HEAD --> EV["Suy luận (Eval toàn phiên)\nMask PAD/UNK = -inf\nTop-200 (chunk 256) -> finalize_topk()"]
```

### 5.6. Sơ đồ quy trình huấn luyện cửa sổ chồng & 4 chế độ suy luận (NB07–NB08)

```mermaid
flowchart LR
    subgraph TRAIN["Huấn luyện theo cửa sổ (D3)"]
        S["Phiên dài N >= 2 nhóm"] --> W["Cắt cửa sổ max_len = 51 nhóm\nChồng nhau 1 nhóm (bước nhảy 50)"]
        W --> LB["Gom lô theo độ dài (batch = 80)\nXáo trộn thứ tự batch mỗi epoch"]
        LB --> ES["Dừng sớm theo Val NDCG@20\npatience = 2 -> chọn epoch 2"]
    end

    subgraph EVAL["4 chế độ suy luận query_states()"]
        M1["sequential\nChạy toàn phiên (không cắt)\nĐọc h tại bước t-1"]
        M2["per_query\nKiểm định không rò rỉ tương lai\n(khớp 100% sequential)"]
        M3["shuffled (RQ2)\nXáo trộn toàn bộ t nhóm prefix\n(giữ nguyên trọng số mô hình)"]
        M4["shuffled_keep_last (RQ2)\nGiữ nhóm cuối g_t, xáo trộn t-1 nhóm đầu"]
    end

    ES --> M1
    ES --> M2
    ES --> M3
    ES --> M4
```

---

## 6. Phương pháp 5: Tầng 2 — Reranker đa hành vi LightGBM & Đồ thị `CoCartGraph` (`src/rr/models/rerank.py`, NB09)

Tầng 2 được thiết kế theo nguyên tắc **cô lập hoàn toàn tín hiệu hành vi** để trả lời dứt khoát RQ1: hai nguồn ứng viên đầu vào đều không mang thông tin hành vi (`VSTAN` ép về trọng số đều `(1, 1, 1)` qua `uniform_source_config()`, và `GRU4Rec gốc` chỉ dùng item), nhờ đó chênh lệch giữa cấu hình `behavior_features` và `no_behavior` phản ánh thuần túy giá trị của các đặc trưng đa hành vi.

### 6.1. Sinh tập ứng viên hợp nhất (`candidate_table`)

Với mỗi truy vấn $q$ (xử lý theo lô `block = 5.000` query, ép kiểu `float32` để tối ưu RAM):
$$\mathcal{U}_q = \text{Top-100}_{\text{VSTAN}}(q) \;\cup\; \text{Top-100}_{\text{GRU4Rec gốc}}(q) \;\cup\; \{i \mid i \in P_q\}$$
Trên Validation, tập hợp nhất này có trung bình `148,8` ứng viên/query ở `next` (độ phủ target **`70,36%`** trên mức hợp lệ `77,08%`) và `159,3` ứng viên/query ở `strong` (độ phủ target **`90,40%`**).

### 6.2. Đồ thị đồng xuất hiện hành vi mạnh (`CoCartGraph`)

Chỉ trích xuất các sự kiện mạnh (`addtocart` và `transaction`) trong tập sự kiện fit để dựng ma trận nhị phân phiên–sản phẩm $\mathbf{X} \in \{0, 1\}^{N_{\text{strong\_sess}} \times N_{\text{strong\_items}}}$:
$$\mathbf{C} = \mathbf{X}^\top \mathbf{X}, \qquad C_{ii} = 0, \qquad W_{uv} = \ln(1 + C_{uv})$$
Với mỗi cặp `(truy vấn q, ứng viên j)`, `CoCartGraph.scores()` tính tổng trọng số cạnh từ các item trong tiền tố $P_q$ tới ứng viên $j$, tách riêng hai kênh:
- **`cocart_from_strong`:** tổng $\sum_{p \in P_q^{\text{cart/buy}}} \ln(1 + C_{p, j})$ xuất phát từ các item đã thêm giỏ/mua trong tiền tố.
- **`cocart_from_views`:** tổng $\sum_{p \in P_q^{\text{view}}} \ln(1 + C_{p, j})$ xuất phát từ các item chỉ mới xem trong tiền tố.

### 6.3. Bảng chi tiết toàn bộ 29 đặc trưng đầu vào (5 `base` + 24 đặc trưng theo 5 nhóm)

| Nhóm | Số lượng | Tên đặc trưng | Định nghĩa chính xác trong `src/rr/models/rerank.py` | Dùng ở `no_behavior` | Dùng ở `behavior_features` |
| --- | :---: | --- | --- | :---: | :---: |
| **`base`** | 5 | `vstan_rank`, `gru4rec_item_rank`, `vstan_score_gap`, `gru4rec_item_score_gap`, `n_lists` | Hạng $1..100$ (vắng mặt gán `101`); $\text{score\_gap} = s(q, j) - \max_u s(q, u)$ (bất biến khi dịch thang điểm sau refit; vắng gán `NaN`); `n_lists` $\in \{0, 1, 2\}$ là số nguồn liệt kê $j$ | Có | Có |
| **`repeat`** | 4 | `in_prefix`, `prefix_count`, `prefix_last_distance`, `in_last_group` | Cờ có trong tiền tố (`0/1`), tổng số lần xuất hiện, khoảng cách nhỏ nhất tới cuối tiền tố (vắng gán `MISSING_DISTANCE = 999`), cờ nằm ở nhóm cuối (`distance == 0`) | Có | Có |
| **`popularity`** | 1 | `pop_all` | $\ln(1 + N_{\text{all}}(j))$ trên tập fit (không phân biệt loại hành vi) | Có | Có |
| **`category`** | 1 | `same_category_as_last` | Tra cứu `categoryid` as-of tại $t$: `1` nếu ứng viên cùng danh mục với ít nhất 1 item ở nhóm cuối, `0` nếu khác, `NaN` nếu thiếu metadata | Có | Có |
| **`context`** | 2 | `prefix_len_groups`, `prefix_items` | Số nhóm timestamp của tiền tố và số sản phẩm phân biệt trong tiền tố | Có | Có |
| **`behavior`** *(tần suất & độ gần)* | 6 | `prefix_view`, `prefix_addtocart`, `prefix_transaction`, `last_cart_distance`, `last_buy_distance`, `carted_not_bought` | Số lần xem/thêm giỏ/mua item $j$ trong tiền tố; khoảng cách gần nhất từ lần thêm giỏ/mua (vắng gán `999`); cờ `1` nếu đã thêm giỏ nhưng chưa mua trong phiên | Không | **Có** |
| **`behavior`** *(ngữ cảnh giỏ & danh mục)* | 3 | `session_n_cart`, `session_n_buy`, `cart_same_category` | Tổng số lượt thêm giỏ và mua toàn tiền tố phiên; cờ `1/0/NaN` xem ứng viên có cùng danh mục as-of với item đã thêm giỏ hay không | Không | **Có** |
| **`behavior`** *(đồ thị `CoCartGraph`)* | 2 | `cocart_from_strong`, `cocart_from_views` | Tổng $\ln(1 + C_{p, j})$ trên đồ thị đồng thêm giỏ/mua từ nhóm item mạnh và từ nhóm item chỉ xem trong tiền tố | Không | **Có** |
| **`behavior`** *(thống kê toàn cục item)* | 5 | `pop_view`, `pop_addtocart`, `pop_transaction`, `item_cart_rate`, `item_buy_rate` | $\ln(1 + c_b(j))$ theo từng hành vi; tỷ lệ chuyển đổi làm mịn Bayes: $\frac{c_{\text{cart}}(j) + 1}{c_{\text{view}}(j) + 20}$ và $\frac{c_{\text{buy}}(j) + 1}{c_{\text{view}}(j) + 20}$ | Không | **Có** |

### 6.4. Luật mốc bài toán hướng mua (`cart_rule_lists`)

Để kiểm chứng xem mức tăng ở bài toán `strong` có chỉ là mẹo gợi ý lại món đã bỏ vào giỏ hay không, dự án cài đặt luật mốc tối giản `cart_rule_lists()`: chọn các sản phẩm thỏa `carted_not_bought == 1` trong tiền tố và xếp hạng theo `-distance` (món vừa thêm vào giỏ gần nhất xếp trên cùng), sau đó đi qua `finalize_topk()`.

### 6.5. Cơ chế học 2-fold Out-of-Fold (OOF) trên Validation và chuyển giao sang Test

- **Vì sao không train reranker trên `train`?** Tầng 1 (`VSTAN`, `GRU4Rec`) đã học trực tiếp trên `train` nên trên chính `train` xảy ra *in-sample memorization* (`VSTAN` tự khớp phiên mình trong kho phiên, `GRU4Rec` có điểm dương quá cao). Nếu học LightGBM trên `train`, cây quyết định sẽ dồn gần như toàn bộ trọng số vào điểm Tầng 1 và bỏ qua các đặc trưng hành vi, gây sai lệch phân phối nặng khi chạy trên dữ liệu mới.
- **Quy trình 2-fold OOF theo phiên (`session_folds`) trên Validation:**
  1. Toàn bộ truy vấn cùng một `session_id` được gán vào cùng một fold (2 fold, không rò rỉ giữa các bước cùng phiên).
  2. Lấy mẫu huấn luyện riêng cho từng tập nguồn (`keep_column`): chỉ giữ query có ít nhất 1 positive trong tập ứng viên, giữ **toàn bộ positive** và lấy mẫu đều tối đa **`neg_per_query = 60`** negative mỗi query.
  3. Để chấm fold $k$, booster chỉ học trên fold $1 - k$, tách riêng **`1/8` số phiên nội bộ của chính fold train** làm tập dừng sớm (`es`), **tuyệt đối không chạm fold $k$**. Khi suy luận (`predict_topk`), chấm **toàn bộ ứng viên** của fold $k$.
- **Siêu tham số LightGBM LambdaMART:** `objective = lambdarank`, `metric = ndcg`, `eval_at = [20]`, `lambdarank_truncation_level = 20`, `num_leaves = 63`, `min_data_in_leaf = 50`, `learning_rate = 0,05`, `feature_fraction = 0,9`, `bagging_fraction = 0,8`, `bagging_freq = 1`, `num_boost_round = 1.000`, `early_stopping = 50` → tạo **`4` booster** (`2` bài toán × `2` cấu hình).
- **Chuyển giao sang Test (NB10):** Booster cuối của mỗi bộ `(bài toán, cấu hình)` được huấn luyện lại trên **toàn bộ tập Validation** với số vòng lặp bằng trung bình số vòng tối ưu của hai fold OOF, rồi áp lên tập ứng viên do Tầng 1 (đã refit trên `train + validation`) sinh ra trên Test.

### 6.6. Sơ đồ sinh ứng viên, trích xuất đặc trưng và `CoCartGraph`

```mermaid
flowchart LR
    S1["VSTAN (trọng số đều 1,1,1)\nTop-100 + score_gap"] --> U["Hợp ứng viên U_q\n(trung bình ~149–159 item/query)"]
    S2["GRU4Rec gốc (item-only)\nTop-100 + score_gap"] --> U
    PR["Tiền tố phiên Pq\nItem + Hành vi + t"] --> U

    U --> B0["Nhóm base (5 ĐT)\nrank, score_gap, n_lists"]
    PR --> R0["Nhóm không hành vi (8 ĐT)\nrepeat (4) + pop_all (1)\n+ category as-of (1) + context (2)"]
    PR --> BH["Nhóm behavior (14 ĐT)\nđếm & khoảng cách view/cart/buy\ncarted_not_bought, cart_same_cat\npop_b, item_cart/buy_rate (làm mịn)"]
    FIT["Sự kiện mạnh tập fit\n(addtocart / transaction)"] --> CG["Đồ thị CoCartGraph\nW = log1p(X^T X), diag = 0"]
    CG --> CG2["2 ĐT đồ thị hành vi\ncocart_from_strong\ncocart_from_views"]

    B0 --> NB["Cấu hình no_behavior\n(13 đặc trưng)"]
    R0 --> NB
    NB --> BF["Cấu hình behavior_features\n(29 đặc trưng)"]
    BH --> BF
    CG2 --> BF
    NB --> LGB["LightGBM LambdaRank\n(ndcg@20)"]
    BF --> LGB
```

### 6.7. Sơ đồ học 2-fold Out-of-Fold (OOF) trên Validation và chuyển giao sang Test

```mermaid
flowchart TD
    VAL["Ứng viên out-of-sample trên Validation\n(từ Tầng 1 fit trên train)"] --> SPLIT["Chia 2 fold theo session_id\n(Fold 0 & Fold 1 không chồng phiên)"]

    SPLIT --> F0T["Huấn luyện trên Fold 0\n(Tách 1/8 phiên làm early_stopping\nLấy mọi pos + tối đa 60 neg/query)"]
    SPLIT --> F1T["Huấn luyện trên Fold 1\n(Tách 1/8 phiên làm early_stopping\nLấy mọi pos + tối đa 60 neg/query)"]

    F0T -->|"Chấm toàn bộ ứng viên"| P1["Dự đoán OOF trên Fold 1"]
    F1T -->|"Chấm toàn bộ ứng viên"| P0["Dự đoán OOF trên Fold 0"]
    P0 --> OOF["Ghép điểm OOF toàn bộ Validation\nĐánh giá & tính Feature Gain (NB09)"]
    P1 --> OOF

    F0T --> ITER["Tính số vòng lặp trung bình\nmean(best_iter_fold0, best_iter_fold1)"]
    F1T --> ITER
    ITER --> FULL["Huấn luyện Booster cuối trên 100% Validation\nLưu 4 tệp booster vào models/reranker/"]
    FULL --> TEST["Áp lên ứng viên Test từ Tầng 1 đã refit (train+val)\n-> finalize_topk() -> Báo cáo Test (NB10)"]
```

---

## 7. Quy trình Đóng băng, Diễn tập bắt buộc và Refit (Quyết định D2, Notebook `10`)

Để ngăn ngừa mọi sai sót ngầm hoặc thay đổi ngoài ý muốn trước khi chạy bước cuối trên Test, NB10 thực thi nghiêm ngặt quy trình 4 bước:

1. **Đóng băng cấu hình (`frozen.json`):** Ghi SHA-256 của `14` tệp nền tảng gồm `configs/protocol.json`, 5 báo cáo `05–09`, trọng số GRU4Rec (`model.pt`, `config.json` của 2 biến thể) và toàn bộ `4` booster reranker.
2. **Diễn tập bắt buộc (`RR_FINAL_SPLIT=validation`):** Chạy trọn vẹn end-to-end NB10 trên `validation` (fit trên `train`, chạy `1` epoch cho GRU để kiểm thử toàn bộ luồng dữ liệu, đóng băng `reports/10_final_rehearsal/frozen.json`; số diễn tập không dùng báo cáo).
3. **Khóa kiểm chứng trước Test (`RR_FINAL_SPLIT=test`):** NB10 **tự động từ chối chạy** nếu thiếu bản diễn tập, nếu `frozen.json` hiện tại lệch bất kỳ mã băm nào trong `14` tệp so với bản diễn tập, hoặc nếu `reports/10_final/metrics.json` đã tồn tại.
4. **Refit trên `train + validation` và chấm Test:** Giữ nguyên toàn bộ siêu tham số đã chốt; tính lại từ điển (`224.171` item), `known_at_trainval_ms`, Popularity, kho phiên VSTAN, đồ thị `CoCartGraph` và huấn luyện lại GRU4Rec (dùng đúng số epoch đã chọn ở NB08), sau đó áp `4` booster đã khóa và ghi báo cáo cuối cùng.

```mermaid
flowchart LR
    FRZ["Bước 1: Đóng băng 14 tệp SHA-256\nprotocol.json + reports 05-09\n+ model GRU + 4 booster"] --> REH["Bước 2: Diễn tập bắt buộc\nRR_FINAL_SPLIT = validation\n-> reports/10_final_rehearsal/"]
    REH --> GATE{"Bước 3: Cổng kiểm tra NB10\nfrozen.json khớp 14/14?\n10_final chưa tồn tại?"}
    GATE -- "Không" --> STOP["Dừng thực thi (Refuse)"]
    GATE -- "Khớp 100%" --> REFIT["Bước 4: Refit Tầng 1 trên train+val\nVocab 224.171 | Pop | VSTAN\nCoCartGraph | GRU (2 epoch)"]
    REFIT --> RUN["Áp 4 booster Reranker đã đóng băng\nChấm 92.468 query Test (post-hoc)\n-> reports/10_final/ & test_per_query.parquet"]
```

---

## 8. Lưu trữ mô hình và kiểm thử tự động (Quyết định D6)

| Đường dẫn | Nội dung | Notebook / Lệnh |
| --- | --- | --- |
| `src/rr/data/` | `io.py`, `samples.py`, `candidates.py` (lọc ứng viên & `finalize_topk`) | `04`–`10` |
| `src/rr/models/` | `baselines.py` (Pop, SKNN, STAN, VSTAN), `gru.py`, `rerank.py` | `05`–`10` |
| `src/rr/eval/` | `metrics.py`, `evaluation.py`, `pipeline.py`, `scoring.py` | `05`–`10` |
| `models/gru4rec_item/`, `models/gru4rec/` | Trọng số GRU4Rec (`model.pt`, `config.json`), fit trên `train` | `07` |
| `models/reranker/` | `4` tệp booster LightGBM (`2` bài toán × `2` cấu hình) | `09` |
| `tests/` | `65/65` kiểm thử đơn vị & chống rò rỉ (`pytest tests` PASS) | `python -B -m pytest tests` |

*(Tệp trọng số `model.pt` và booster không theo dõi trên Git; toàn bộ pipeline tái lập được từ 4 tệp CSV gốc.)*

---

## 9. Tài liệu tham khảo học thuật

1. **Burges, C. J. C. (2010).** *From RankNet to LambdaRank to LambdaMART: An Overview.* Microsoft Research Technical Report MSR-TR-2010-82.
2. **Hidasi, B., Karatzoglou, A., Baltrunas, L., & Tikk, D. (2016).** *Session-based Recommendations with Recurrent Neural Networks.* ICLR 2016.
3. **Jannach, D., Ludewig, M., & Lerche, L. (2017).** *Session-based item recommendation in e-commerce: on short-term intents, reminders, trends and discounts.* UMUAI, 27(3–5), 351–392.
4. **Ke, G., Meng, Q., Finley, T., Wang, T., Chen, W., Ma, W., Ye, Q., & Liu, T.-Y. (2017).** *LightGBM: A Highly Efficient Gradient Boosting Decision Tree.* NeurIPS 2017.
5. **Hidasi, B., & Karatzoglou, A. (2018).** *Recurrent Neural Networks with Top-k Gains for Session-based Recommendations.* ACM CIKM 2018.
6. **Ludewig, M., & Jannach, D. (2018).** *Evaluation of Session-based Recommendation Algorithms.* UMUAI, 28(4–5), 331–390.
7. **Garg, D., Gupta, P., Malhotra, P., Vig, L., & Shroff, G. (2019).** *Sequence and Time Aware Neighborhood for Session-based Recommendations: STAN.* ACM SIGIR 2019.
8. **Ren, P., Chen, Z., Li, J., Ren, Z., Ma, J., & de Rijke, M. (2019).** *RepeatNet: A Repeat Aware Neural Recommendation Machine for Session-based Recommendation.* AAAI 2019.
9. **Latifi, S., Mauro, N., & Jannach, D. (2021).** *Session-aware recommendation: A surprising quest for the state-of-the-art.* Information Sciences, 573, 291–315.
10. **Ludewig, M., Mauro, N., Latifi, S., & Jannach, D. (2021).** *Empirical analysis of session-based recommendation algorithms.* UMUAI, 31, 149–181.
11. **Bauer, J., & Jannach, D. (2023).** *Hybrid session-aware recommendation with feature-based models (HySAR).* UMUAI, 2023.
12. **Hidasi, B., & Czapp, Á. T. (2023).** *The Effect of Third Party Implementations on Reproducibility.* ACM RecSys 2023. https://doi.org/10.1145/3604915.3609487
13. **Qin, S., Lin, F., Xu, L., Deng, B., Li, S., & Yang, F. (2024).** *Multi-behavior Session-based Recommendation via Graph Reinforcement Learning (MB-GRL).* Proceedings of the 15th Asian Conference on Machine Learning (ACML 2023), PMLR 222:1119–1134.
14. **Shehzad, F., & Jannach, D. (2024).** *Performance comparison of session-based recommendation algorithms based on GNNs.* ECIR 2024 (`arXiv:2312.16695`).
