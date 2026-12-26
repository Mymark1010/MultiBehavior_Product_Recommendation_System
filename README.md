# Hệ thống Gợi ý Theo Phiên Đa Hành vi trên Dữ liệu RetailRocket

- **Kho lưu trữ:** `Mymark1010/MultiBehavior_Product_Recommendation_System`
- **Giao thức tái lập:** `configs/protocol.json` và phần bổ sung `configs/reranker_mo_rong.json` (đơn hạt giống `seed = 2026`, khóa tệp bằng SHA-256 tại `reports/09_final/frozen.json` và `reports/11_test_reranker_mo_rong/frozen.json`)

Đồ án xây dựng đường ống gợi ý sản phẩm theo phiên hai tầng trên dữ liệu **RetailRocket** (`2.755.641` sự kiện sạch: `96,68%` `view`, `2,50%` `addtocart`, `0,81%` `transaction` trên `1.761.675` phiên 30 phút):

- **Tầng 1 (truy hồi):** hợp ứng viên từ VSTAN, GRU4Rec gốc, GRU4Rec đa hành vi, đồ thị đồng xem và các phiên trước của cùng người dùng (mỗi nguồn tối đa 100), cộng các sản phẩm đã có trong phiên.
- **Tầng 2 (xếp hạng lại):** LightGBM LambdaRank với `42` đặc trưng (cấu hình cuối `full_signals`; bản nền `behavior_features` có `29`).

Dữ liệu được kiểm soát rò rỉ nghiêm ngặt: gộp nhóm dấu thời gian, chia nguyên phiên `80/10/10` theo thời gian, tra thuộc tính *as-of*. Để đối chiếu trực tiếp với văn liệu chuẩn, nhóm lọc bỏ item hiếm (`< 5` lần trên Train, còn `78.110` sản phẩm), loại OOV (`0%`) và tắt lọc `available = 0`.

Kết quả được trình bày theo **hai bài toán**:
- **Bài toán 1 — sản phẩm tương tác kế tiếp (`next`)**
- **Bài toán 2 — sản phẩm thêm giỏ / mua (`strong`)**

**Mục lục:** [1. Kết quả](#1-kết-quả-chính-thức-test-70270-truy-vấn--seed--2026) · [2. Yêu cầu hệ thống](#2-yêu-cầu-hệ-thống) · [3. Gói phần mềm](#3-các-gói-phần-mềm-sử-dụng) · [4. Cài đặt](#4-cài-đặt) · [5. Dữ liệu gốc](#5-chuẩn-bị-dữ-liệu-gốc) · [6. Chạy chương trình](#6-chạy-chương-trình) · [7. Kiểm thử](#7-kiểm-thử) · [8. Cấu trúc thư mục](#8-cấu-trúc-thư-mục--tài-liệu)

---

## 1. Kết quả chính thức (Test `70.270` truy vấn — `seed = 2026`)

> **Lưu ý giao thức:** Giao thức (bỏ item `< 5` trên Train, loại OOV, tắt lọc `available`) cùng một số quyết định thiết kế (bộ đặc trưng Reranker) được chốt sau khi quan sát tập Test, nên kết quả trong [reports/09_final/metrics.json](reports/09_final/metrics.json) và [reports/11_test_reranker_mo_rong/metrics.json](reports/11_test_reranker_mo_rong/metrics.json) là **phân tích hậu nghiệm (*post-hoc*)**.

### Bài toán 1 — sản phẩm tương tác kế tiếp (`next`, `70.270` truy vấn)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Popularity (`pop_v1_c2_b1`) | 0,0132 | 0,0132 | 0,0033 | 0,0054 |
| VSTAN (`uniform`, CSR) | 0,6046 | 0,6043 | 0,3853 | 0,4360 |
| GRU4Rec gốc (`gru4rec_item`, BPR-max) | 0,6199 | 0,6196 | 0,3941 | 0,4456 |
| GRU4Rec đa hành vi (`gru4rec`, BPR-max) | 0,6191 | 0,6189 | 0,3935 | 0,4450 |
| LightGBM Reranker (`no_behavior`, 13 ĐT) | 0,6628 | 0,6627 | 0,4253 | 0,4798 |
| LightGBM Reranker (`behavior_features`, 29 ĐT) | 0,6643 | 0,6641 | 0,4283 | 0,4824 |
| Reranker mở rộng (`session_signals`, 36 ĐT, chỉ phiên hiện tại) | 0,6871 | 0,6870 | 0,4368 | 0,4943 |
| **Reranker mở rộng (`full_signals`, 42 ĐT, thêm phiên trước)** | **0,6963** | **0,6961** | **0,4425** | **0,5009** |

### Bài toán 2 — thêm giỏ / mua (`strong`, `6.314` truy vấn `addtocart` / `transaction`)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Luật mốc "món đang trong giỏ" | 0,2797 | 0,2778 | 0,2583 | 0,2618 |
| Mốc Tầng 1: GRU4Rec gốc | 0,8480 | 0,8448 | 0,7154 | 0,7445 |
| Mốc Tầng 1: VSTAN (`uniform`) | 0,8649 | 0,8627 | 0,7649 | 0,7877 |
| LightGBM Reranker (`no_behavior`, 13 ĐT) | 0,8871 | 0,8857 | 0,7979 | 0,8178 |
| LightGBM Reranker (`behavior_features`, 29 ĐT) | 0,8882 | 0,8871 | 0,8091 | 0,8264 |
| Reranker mở rộng (`session_signals`, 36 ĐT, chỉ phiên hiện tại) | 0,8945 | 0,8936 | 0,8117 | 0,8300 |
| **Reranker mở rộng (`full_signals`, 42 ĐT, thêm phiên trước)** | **0,9034** | **0,9023** | **0,8158** | **0,8353** |

### Tín hiệu hành vi đặt ở đâu (NDCG@20 Test, mỗi lần chỉ thay đổi một yếu tố)

| Bài toán | So sánh | NDCG@20 | Chênh lệch |
| --- | --- | --- | ---: |
| `next` | Tầng 1: GRU4Rec gốc → đa hành vi | 0,4456 → 0,4450 | −0,0006 |
| `next` | Tầng 2: Reranker `no_behavior` → `behavior_features` | 0,4798 → 0,4824 | +0,0026 |
| `strong` | Tầng 1: GRU4Rec gốc → đa hành vi | 0,7445 → 0,7377 | −0,0068 |
| `strong` | Tầng 2: Reranker `no_behavior` → `behavior_features` | 0,8178 → 0,8264 | +0,0086 |

- **Hành vi:** đưa thẳng vào Tầng 1 thì điểm chung không tăng (chỉ nhóm có đích khác bước cuối tăng nhẹ `+0,0025` ở `next`). Tách thành đặc trưng ở Tầng 2 thì tăng ở cả hai bài toán, mạnh nhất ở `strong` với phiên dài (`10+` bước: `+0,0245`). Với đích chưa có trong giỏ, mức tăng rất nhỏ (`+0,0015`).
- **Tín hiệu mở rộng (cấu hình cuối):** so với bản 29 đặc trưng, `NDCG@20` tăng `+0,0185` ở `next` và `+0,0089` ở `strong`. Phần tăng nằm chủ yếu ở món chưa có trong phiên (`next`: `0,1668 → 0,1988`; `strong`: `0,1205 → 0,1680`).
- **Món đã xem là tín hiệu mạnh nhất:** khoảng `84%` đích `strong` là sản phẩm đã có trong phiên; nhóm đặc trưng lặp lại chiếm `85,2%` Feature Gain của Reranker `strong` 29 đặc trưng (`82,2%` ở bản cuối).
- **Đối chiếu công bố** (chỉ áp dụng cho bài toán `next`): xem mục 5 của [docs/Đánh giá.md](docs/Đánh%20giá.md).

---

## 2. Yêu cầu hệ thống

| Thành phần | Yêu cầu | Ghi chú |
| --- | --- | --- |
| Hệ điều hành | Windows 10/11, macOS hoặc Linux 64-bit | Đã chạy toàn bộ trên Windows 11 |
| Python | **3.14** (đã kiểm tra với `3.14.5`) | `pyproject.toml` khai báo `requires-python = ">=3.14"` |
| CPU / RAM | `>= 4` nhân, RAM `>= 16 GB` | Không cần GPU; PyTorch dùng bản CPU |
| Ổ đĩa | Trống `~5 GB` | Gồm ~`1 GB` CSV gốc, các tệp Parquet trung gian, trọng số mô hình |
| Git | Bất kỳ bản mới | Để tải mã nguồn |

---

## 3. Các gói phần mềm sử dụng

### 3.1. Gói Python (`requirements.txt`, phiên bản cố định)

| Gói | Phiên bản | Dùng để |
| --- | --- | --- |
| `pandas` | `3.0.3` | Đọc, làm sạch, biến đổi bảng sự kiện và kết quả |
| `pyarrow` | `25.0.1` | Đọc / ghi các tệp Parquet trong `data/processed/` |
| `numpy` | `2.5.5` | Tính toán mảng, chỉ số đánh giá |
| `scipy` | `1.18.1` | Ma trận thưa CSR cho Session-KNN (SKNN, STAN, VSTAN) |
| `torch` | `2.15.0` (bản CPU) | Cài đặt và huấn luyện GRU4Rec (BPR-max) |
| `lightgbm` | `4.7.0` | Bộ xếp hạng lại LambdaRank ở Tầng 2 |
| `narwhals` | `2.29.0` | Lớp tương thích DataFrame mà pandas / pyarrow cần |
| `jupyter` | `1.1.1` | Chạy các notebook (JupyterLab, nbconvert) |
| `ipykernel` | `7.4.0` | Kernel Python cho Jupyter |
| `nbstripout` | `0.9.2` | Xóa output notebook trước khi commit |
| `pytest` | `9.2.0` | Chạy `72` kiểm thử đơn vị trong `tests/` |

Ngoài ra, gói nội bộ **`rr`** (thư mục `src/rr/`) được cài ở chế độ *editable*. Gói này gồm các mô-đun:
- `rr.data`: đọc / ghi, bộ lọc ứng viên, tạo mẫu `prefix → target`;
- `rr.models`: Popularity, Session-KNN, GRU4Rec, Reranker;
- `rr.eval`: chỉ số @20, đánh giá theo lát cắt, pipeline.

### 3.2. Phần mềm khác

| Phần mềm | Dùng để |
| --- | --- |
| VS Code / JupyterLab | Soạn thảo, chạy notebook tương tác (không bắt buộc) |

---

## 4. Cài đặt

### 4.1. Tải mã nguồn

```bash
git clone https://github.com/Mymark1010/MultiBehavior_Product_Recommendation_System.git
cd MultiBehavior_Product_Recommendation_System
```

### 4.2. Tạo môi trường ảo và cài gói

**Windows (PowerShell):**

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu   # PyTorch bản CPU
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .                              # cài gói rr (src/rr)
```

**macOS / Linux (bash):**

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install --no-build-isolation --no-deps -e .
```

Hai lưu ý:
- Cài `torch` từ chỉ mục CPU trước để tránh tải bản CUDA nặng. Nếu bỏ qua bước này, `pip install -r requirements.txt` vẫn cài được `torch==2.15.0` từ PyPI.
- Lệnh `-e .` dùng `pyproject.toml` (setuptools) để cài gói `rr`. Sau bước này notebook và kiểm thử đều `import rr` được. Các notebook cũng tự thêm `src/` vào `sys.path` nên vẫn chạy được nếu bỏ bước này.

### 4.3. (Tùy chọn) Đăng ký kernel và bộ lọc notebook

```powershell
.\.venv\Scripts\python.exe -m ipykernel install --user --name rr-retailrocket --display-name "Python 3.14 (rr)"
.\.venv\Scripts\nbstripout.exe --install        # tự xóa output notebook khi commit (repo đã cấu hình .gitattributes)
```

### 4.4. Kiểm tra cài đặt

```powershell
.\.venv\Scripts\python.exe -c "import rr, torch, lightgbm, scipy, pandas; print('torch', torch.__version__, '| lightgbm', lightgbm.__version__)"
.\.venv\Scripts\python.exe -B -m pytest tests -p no:cacheprovider      # kỳ vọng: 72 passed
```

---

## 5. Chuẩn bị dữ liệu gốc

1. Tải bộ **Retailrocket recommender system dataset** trên Kaggle: <https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset>.
2. Giải nén và đặt đúng 4 tệp CSV vào `data/raw/`. Không đổi tên, không chỉnh sửa nội dung.
3. Kiểm tra mã băm để chắc chắn dữ liệu đúng bản gốc:

| Tệp trong `data/raw/` | Kích thước (bytes) | SHA-256 gốc |
| --- | ---: | --- |
| `events.csv` | `94.237.913` | `3745aa83238b1e6d44d8fda209807899f420084398f94ddf745f3cbcfecbf9e7` |
| `item_properties_part1.csv` | `484.315.749` | `30aad5aeca58b2dc27dcc73e1708565f5818e45adb3eb57401f91e87355b0b81` |
| `item_properties_part2.csv` | `408.929.907` | `d5e7d1a91dc40f522aeb596b267e6c87d8aed689a7192d12369cfb165eb987e5` |
| `category_tree.csv` | `14.454` | `94e865eb0a3d48cbbfe3b79079018dd92509315c88f5fd8d00d0b4b5af434f5b` |

```powershell
Get-FileHash data\raw\*.csv -Algorithm SHA256 | Format-Table Hash, Path    # Windows
```

```bash
sha256sum data/raw/*.csv                                                    # macOS: shasum -a 256 data/raw/*.csv
```

Dữ liệu trung gian (`data/processed/`) và trọng số mô hình (`models/**/*.pt`, `models/reranker*/*.txt`) **không** nằm trong kho vì quá lớn. Chúng được tạo lại khi chạy các notebook ở mục 6.

---

## 6. Chạy chương trình

### 6.1. Thứ tự notebook và đầu vào / đầu ra

Chạy **đúng thứ tự** dưới đây. Mỗi notebook đọc kết quả của bước trước và ghi mã băm của các tệp đầu vào vào `metrics.json` của bước đó; từ notebook 05 trở đi, nếu tệp đầu vào bị thay đổi trong lúc chạy thì notebook dừng với thông báo lỗi. Tham số dùng chung (ngưỡng phiên `30` phút, tỷ lệ chia, siêu tham số, `seed = 2026`) đọc từ `configs/protocol.json`.

| Bước | Notebook (`notebooks/`) | Việc thực hiện | Đầu ra chính |
| :---: | --- | --- | --- |
| 1 | `01_kiem_tra_va_lam_sach_events.ipynb` | Kiểm tra schema, loại `460` dòng trùng → `2.755.641` sự kiện sạch | `data/processed/events_clean.parquet`, `reports/01_events_clean/` |
| 2 | `02_tao_phien_nhom_timestamp_va_chia_tap.ipynb` | Cắt phiên 30', gộp nhóm timestamp, chia nguyên phiên `80/10/10` | `events_sessionized.parquet`, `sessions.parquet`, `timestamp_groups.parquet`, `splits/`, `reports/02_session_split/` |
| 3 | `kiem_tra_ket_qua_xu_ly.ipynb` | Kiểm định tự động `36/36` quy tắc làm sạch và chống rò rỉ | `reports/02_data_validation/` |
| 4 | `03_lich_su_thuoc_tinh_va_catalog.ipynb` | Nén `2.291.853` cập nhật *as-of* (`available`, `categoryid`), cây `1.669` danh mục | `item_property_history.parquet`, `item_catalog.parquet`, `category_tree.parquet`, `reports/03_metadata/` |
| 5 | `04_vocabulary_va_bo_mau.ipynb` | Lọc item `< 5` trên Train (`78.110` item), bỏ OOV, dựng truy vấn `next` / `strong` | `item_vocab.parquet`, `events_filtered.parquet`, `samples/`, `reports/04_samples/` |
| 6 | `05_danh_gia_va_popularity.ipynb` | Popularity trọng số hành vi, danh sách dự phòng Top-2000 | `reports/05_popularity/` |
| 7 | `06_sessionknn.ipynb` | Lưới SKNN → STAN → VSTAN trên ma trận thưa CSR | `reports/06_knn/` |
| 8 | `07_gru4rec.ipynb` | GRU4Rec BPR-max (bản gốc và bản đa hành vi), dừng sớm theo NDCG@20 Validation | `models/gru4rec_item/`, `models/gru4rec/`, `reports/07_gru4rec/` |
| 9 | `08_reranker_da_hanh_vi.ipynb` | 29 đặc trưng + `CoCartGraph`, LightGBM LambdaRank `2-fold OOF` cho `next` và `strong` | `models/reranker/*.txt`, `reports/08_reranker/` |
| 10 | `09_thuc_nghiem_cuoi_test.ipynb` | Học lại Tầng 1 trên `train + validation`, khóa `13/13` tệp SHA-256, chấm Test một lần | `reports/09_final/metrics.json`, `frozen.json`, `BAO_CAO_KET_QUA.md` |
| 11 | `10_reranker_mo_rong.ipynb` | Thêm đồ thị đồng xem, phiên trước của người dùng, GRU4Rec đa hành vi, tồn kho và nhịp phiên; chọn cấu hình trên Validation | `models/reranker_mo_rong/*.txt`, `reports/10_reranker_mo_rong/` |
| 12 | `11_test_reranker_mo_rong.ipynb` | Khóa `21` tệp, dựng lại Tầng 1 và kiểm tra trùng notebook 09, chấm Test một lần cho Reranker mở rộng | `reports/11_test_reranker_mo_rong/` |

Mọi đường dẫn `data/processed/...` ở trên là tương đối so với thư mục gốc dự án. Notebook tự tìm thư mục gốc bằng cách đi ngược lên tới thư mục chứa `src/rr`, nên có thể mở notebook từ bất kỳ thư mục con nào.

### 6.2. Cách 1 — chạy tương tác bằng JupyterLab

```powershell
.\.venv\Scripts\jupyter.exe lab
```

Mở lần lượt các notebook theo bảng 6.1, chọn kernel của `.venv` (hoặc `Python 3.14 (rr)` nếu đã đăng ký ở mục 4.3), rồi chọn **Run → Run All Cells**.

### 6.3. Cách 2 — chạy toàn bộ bằng dòng lệnh

**Windows (PowerShell):**

```powershell
$nbs = "01_kiem_tra_va_lam_sach_events", "02_tao_phien_nhom_timestamp_va_chia_tap", "kiem_tra_ket_qua_xu_ly",
       "03_lich_su_thuoc_tinh_va_catalog", "04_vocabulary_va_bo_mau", "05_danh_gia_va_popularity",
       "06_sessionknn", "07_gru4rec", "08_reranker_da_hanh_vi", "09_thuc_nghiem_cuoi_test",
       "10_reranker_mo_rong", "11_test_reranker_mo_rong"
foreach ($nb in $nbs) {
    .\.venv\Scripts\jupyter.exe nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 "notebooks\$nb.ipynb"
    if (-not $?) { Write-Host "Dừng ở $nb"; break }
}
```

**macOS / Linux (bash):**

```bash
for nb in 01_kiem_tra_va_lam_sach_events 02_tao_phien_nhom_timestamp_va_chia_tap kiem_tra_ket_qua_xu_ly \
          03_lich_su_thuoc_tinh_va_catalog 04_vocabulary_va_bo_mau 05_danh_gia_va_popularity \
          06_sessionknn 07_gru4rec 08_reranker_da_hanh_vi 09_thuc_nghiem_cuoi_test \
          10_reranker_mo_rong 11_test_reranker_mo_rong; do
  .venv/bin/jupyter nbconvert --to notebook --execute --inplace --ExecutePreprocessor.timeout=-1 "notebooks/$nb.ipynb" || { echo "Dừng ở $nb"; break; }
done
```

Một số điểm cần biết khi chạy:
- `--inplace` ghi output vào chính notebook. Nếu đã cài `nbstripout` (mục 4.3), output tự bị xóa khi commit.
- **Thời gian:** bước nặng nhất là notebook `07_gru4rec.ipynb`. Trên CPU, mỗi epoch GRU4Rec mất khoảng `4–8` phút (theo `train_seconds` trong `reports/07_gru4rec/metrics.json`), và notebook huấn luyện hai biến thể với dừng sớm.
- **Chạy thử bước cuối trên Validation:** đặt biến môi trường `RR_FINAL_SPLIT=validation` trước khi chạy `09_thuc_nghiem_cuoi_test.ipynb`. Khi đó kết quả ghi vào `reports/09_final_rehearsal/` và không động đến tập Test. Mặc định là `test`.

  ```powershell
  $env:RR_FINAL_SPLIT = "validation"      # PowerShell; bash: export RR_FINAL_SPLIT=validation
  ```
- **Kết quả chính thức đã được khóa:** `reports/09_final/` được chấm với cấu hình khóa bằng SHA-256 (`frozen.json`). Nếu đã có `reports/09_final/metrics.json`, notebook 09 ở chế độ `test` tự dừng để không ghi đè; nếu chưa có, notebook yêu cầu bản diễn tập ở chế độ `validation` với đúng cấu hình đó. Để kiểm tra quy trình, dùng chế độ `validation` ở trên.
- **Reranker mở rộng:** notebook 10 mất khoảng `18` phút và notebook 11 khoảng `8` phút trên CPU. Notebook 11 cần hai GRU4Rec học lại trên Train + Validation ở `models/refit/`; nếu chưa có, notebook tự học lại (thêm khoảng `20` phút). Nếu đã có `reports/11_test_reranker_mo_rong/metrics.json`, notebook 11 tự dừng.
- Không sửa `configs/protocol.json`: mã băm của tệp này được ghim trong `reports/09_final/frozen.json`.

### 6.4. Xem kết quả

| Tệp | Nội dung |
| --- | --- |
| `reports/0X_*/metrics.json` | Số liệu của từng bước (EDA, chia tập, Validation của từng mô hình) |
| `reports/11_test_reranker_mo_rong/metrics.json` | Kết quả Test của cấu hình cuối `full_signals` và bản đối chứng `session_signals` |
| `reports/09_final/metrics.json` | Kết quả Test của mô hình Tầng 1 và Reranker 29 đặc trưng, các lát cắt, phiên bản thư viện |
| `reports/09_final/BAO_CAO_KET_QUA.md` | Bảng tóm tắt kết quả Test dạng Markdown |
| `reports/09_final/frozen.json` | Mã băm SHA-256 của `13` tệp cấu hình / mô hình dùng để chấm Test |

---

## 7. Kiểm thử

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests -p no:cacheprovider          # 72 passed
.\.venv\Scripts\python.exe -B -m pytest tests/test_metrics.py -v           # chạy riêng một nhóm
```

Phần lõi `rr` có `72` ca trong `tests/`:

| Tệp | Nội dung |
| --- | --- |
| `test_io.py` | Mã băm nội dung, ghi Parquet / JSON, đường dẫn báo cáo |
| `test_samples.py` | Tạo truy vấn và đích, tiền tố không chứa nhóm đích, từ vựng và lọc OOV |
| `test_candidates.py` | Ứng viên hợp lệ tại mốc `t`, tra *as-of*, khử trùng và bù Popularity |
| `test_metrics.py`, `test_scoring.py` | HR / Recall / MRR / NDCG @20 và chấm điểm các mô hình |
| `test_models.py` | Popularity, SKNN / STAN / VSTAN (tính tay so với mã) |
| `test_gru.py` | GRU4Rec: dữ liệu theo nhóm, cửa sổ gối đầu, trạng thái ẩn độc lập giữa phiên, hàm mất mát giảm khi học |
| `test_rerank.py` | Bảng ứng viên, `score_gap`, CoCartGraph, đặc trưng hành vi và cấu hình `no_behavior` |
| `test_signals.py` | Đồ thị đồng xem, lịch sử phiên trước (chỉ dùng sự kiện trước phiên hiện tại), nhịp phiên, tồn kho *as-of* |
| `test_tasks_rerank.py` | Hai bài toán: luật giỏ hàng, `carted_not_bought`, lát cắt đánh giá |

Không cần dữ liệu thật để chạy kiểm thử.

---

## 8. Cấu trúc thư mục & tài liệu

```text
Project/
├── configs/                           # protocol.json (khóa SHA-256) và reranker_mo_rong.json
├── data/
│   ├── raw/                           # 4 tệp CSV gốc RetailRocket (tự tải, không có trong kho)
│   └── processed/                     # Parquet trung gian do notebook 01–09 tạo ra
├── docs/
│   ├── Data.md                        # Dữ liệu, EDA, tiền xử lý chống rò rỉ, từ dữ liệu đến phương pháp
│   ├── Phương pháp.md                 # Cơ sở lý thuyết, kiến trúc hai tầng, lý do lựa chọn
│   └── Đánh giá.md                    # Kết quả theo 2 bài toán next/strong & đối chiếu 4 công bố
├── models/                            # Trọng số GRU4Rec (.pt) và booster LightGBM (.txt) do notebook 07–08, 10–11 tạo
├── notebooks/                         # 12 notebook (đã gỡ output)
├── reports/                           # Kết quả JSON chính thức (01..11) & frozen.json
├── src/rr/                            # Gói Python: data/, models/, eval/
├── tests/                             # 72 kiểm thử đơn vị
├── pyproject.toml                     # Khai báo gói rr và cấu hình pytest
└── requirements.txt                   # Danh sách gói Python cố định phiên bản
```

- Chi tiết dữ liệu & chống rò rỉ: [docs/Data.md](docs/Data.md)
- Chi tiết thuật toán & kiến trúc 2 tầng: [docs/Phương pháp.md](docs/Phương%20pháp.md)
- Chi tiết thực nghiệm & đối chiếu công bố: [docs/Đánh giá.md](docs/Đánh%20giá.md)
