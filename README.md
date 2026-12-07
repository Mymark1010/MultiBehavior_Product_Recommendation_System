# Hệ thống Gợi ý Theo Phiên Đa Hành vi trên Dữ liệu RetailRocket (Project 3)

- **Sinh viên thực hiện:** Vũ Hải Minh — MSSV `20235166`
- **Kho lưu trữ:** `Mymark1010/MultiBehavior_Product_Recommendation_System`
- **Giao thức & Hạt giống tái lập:** Protocol `v1.5.0` (`configs/protocol.json`), đơn hạt giống cố định `seed = 2026`

Đồ án xây dựng đường ống gợi ý sản phẩm theo phiên hai tầng trên dữ liệu thương mại điện tử **RetailRocket** (`2.755.641` sự kiện sạch: `96,68%` `view`, `2,50%` `addtocart`, `0,81%` `transaction` trên `1.761.675` phiên 30 phút), áp dụng kiểm soát rò rỉ tương lai (*timestamp groups*, chia nguyên phiên 80/10/10, thuộc tính *as-of*, lọc `available = 0`, giữ nguyên truy vấn ngoài từ vựng trong mẫu số) và kiểm định đối chứng bằng Paired Bootstrap (`1.000` lần lặp).

---

## 1. Kết quả chính thức (Test `92.468` truy vấn — `seed = 2026`)

> **Lưu ý giao thức:** Một số quyết định thiết kế (lọc `available`, bộ đặc trưng Reranker) được hoàn thiện sau khi đã quan sát tập Test nên kết quả Test ở `reports/09_final/metrics.json` là **phân tích sau kiểm định (*post-hoc*)**. Nguồn số liệu chính thức nằm tại [reports/09_final/metrics.json](reports/09_final/metrics.json).

### Bài toán chính (`next` — `92.468` truy vấn)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Popularity (`pop_v1_c10_b10`) | 0,0139 | 0,0138 | 0,0041 | 0,0061 |
| VSTAN (`uniform`, CSR) | 0,4238 | 0,4235 | 0,2648 | 0,3013 |
| GRU4Rec gốc (`gru4rec_item`, BPR-max) | 0,4227 | 0,4224 | 0,2668 | 0,3024 |
| GRU4Rec đa hành vi (`gru4rec`, BPR-max) | 0,4208 | 0,4205 | 0,2663 | 0,3015 |
| LightGBM Reranker (`no_behavior`, 13 ĐT) | 0,4685 | 0,4683 | 0,2906 | 0,3314 |
| **LightGBM Reranker (`behavior_features`, 29 ĐT)** | **0,4687** | **0,4686** | **0,2933** | **0,3334** |

### Bài toán hướng mua (`strong` — `7.827` truy vấn `addtocart` / `transaction`)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Luật mốc: "món đang trong giỏ" | 0,2486 | 0,2463 | 0,2273 | 0,2306 |
| Mốc Tầng 1: GRU4Rec gốc | 0,7299 | 0,7271 | 0,6335 | 0,6544 |
| Mốc Tầng 1: VSTAN (`uniform`) | 0,7472 | 0,7442 | 0,6639 | 0,6820 |
| LightGBM Reranker (`no_behavior`, 13 ĐT) | 0,7827 | 0,7806 | 0,7000 | 0,7181 |
| **LightGBM Reranker (`behavior_features`, 29 ĐT)** | **0,7845** | **0,7828** | **0,7121** | **0,7275** |

- **RQ1 (Đa hành vi):** Cộng embedding hành vi vào đầu vào GRU4Rec làm giảm `NDCG@20` Test (`−0,0008 [−0,0016; −0,0001]` toàn bộ; `−0,0079` ở `strong`); trong khi bổ sung 16 đặc trưng hành vi tại Reranker Tầng 2 tăng dương vượt ngưỡng `mde_80` ở cả `next` (`+0,0021 [+0,0017; +0,0025]`), `strong` (`+0,0094 [+0,0079; +0,0110]`), lẫn nhóm chưa từng nằm trong giỏ `cart_targets_not_in_cart` (`+0,0022 [+0,0012; +0,0034]`).
- **RQ2 (Thứ tự chuỗi):** Xáo trộn toàn bộ tiền tố làm giảm `NDCG@20` GRU4Rec gốc `0,0211` trên Test, nhưng khi giữ nguyên nhóm tương tác cuối cùng mức chênh giảm xuống chỉ còn `0,0027` (~85–88% lợi ích thứ tự nằm ở nhóm cuối).

---

## 2. Yêu cầu hệ thống & cài đặt môi trường

- **Hệ điều hành:** Windows / Linux / macOS
- **Python:** `3.14` (đã kiểm thử toàn bộ trên `3.14.5`)
- **Phần cứng khuyến nghị:** CPU tối thiểu 4 nhân, RAM `>= 16 GB`, dung lượng trống `~5 GB` cho dữ liệu thô, parquet trung gian và trọng số PyTorch. Không yêu cầu GPU.

### Danh sách các gói phần mềm cố định (`requirements.txt`)

| Gói | Phiên bản | Vai trò |
| --- | --- | --- |
| `pandas` | `3.0.3` | Xử lý bảng sự kiện, lịch sử thuộc tính và mẫu truy vấn |
| `pyarrow` | `25.0.1` | Đọc/ghi định dạng Parquet có kiểm định dtype & hash |
| `numpy` | `2.5.5` | Tính toán chỉ số mảng và xếp hạng vector |
| `scipy` | `1.18.1` | Ma trận thưa CSR cho họ mô hình Session-KNN |
| `torch` | `2.15.0` | Huấn luyện & suy luận GRU4Rec (`2.15.0+cpu`, BPR-max / CE) |
| `lightgbm` | `4.7.0` | Huấn luyện & suy luận Reranker LambdaRank 29 đặc trưng |
| `narwhals` | `2.29.0` | Phụ thuộc trung gian tương thích hệ sinh thái DataFrame |
| `pytest` | `9.2.0` | Chạy `65/65` kiểm thử đơn vị và chống rò rỉ dữ liệu |
| `ipykernel` / `jupyter` / `nbstripout` | `7.4.0` / `1.1.1` / `0.9.2` | Thực thi và làm sạch đầu ra notebook |

### Cài đặt nhanh

Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
```

Linux / macOS:
```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
.venv/bin/pip install --no-build-isolation --no-deps -e .
```

---

## 3. Tải dữ liệu RetailRocket (Kaggle) & kiểm định mã băm SHA-256

Tải bộ dữ liệu công khai **Retailrocket Recommender System Dataset** trên Kaggle về thư mục `data/raw/` gồm 4 tệp CSV gốc dưới đây (lưu trữ nguyên bản, không chỉnh sửa):

| Tệp trong `data/raw/` | Kích thước (bytes) | SHA-256 gốc đã xác minh |
| --- | ---: | --- |
| `events.csv` | `94.237.913` | `3745aa83238b1e6d44d8fda209807899f420084398f94ddf745f3cbcfecbf9e7` |
| `item_properties_part1.csv` | `484.315.749` | `30aad5aeca58b2dc27dcc73e1708565f5818e45adb3eb57401f91e87355b0b81` |
| `item_properties_part2.csv` | `408.929.907` | `d5e7d1a91dc40f522aeb596b267e6c87d8aed689a7192d12369cfb165eb987e5` |
| `category_tree.csv` | `14.454` | `94e865eb0a3d48cbbfe3b79079018dd92509315c88f5fd8d00d0b4b5af434f5b` |

---

## 4. Hướng dẫn chạy kiểm thử và tái tạo đường ống thực nghiệm

### Chạy bộ kiểm thử đơn vị (khuyến nghị chạy đầu tiên)

```powershell
.\.venv\Scripts\python.exe -B -m pytest tests -p no:cacheprovider
```
Kết quả chuẩn: `65 passed` (kiểm tra bất biến *as-of*, nhóm timestamp, ranh giới chia tập, `CandidateFilter`, hàm mất mát GRU4Rec, đặc trưng Reranker và thang đo `@20`).

### Thứ tự chạy các notebook (nếu tái tạo từ `data/raw/`)

> **Cảnh báo:** Bộ kết quả đóng băng trong `reports/09_final/` đã cố định `13` mã băm SHA-256 tại `reports/09_final/frozen.json`. Chỉ chạy lại các notebook bên dưới khi muốn tự tái tạo từ dữ liệu thô.

| Bước | Notebook | Nhiệm vụ chính | Thời gian ước lượng (CPU) |
| :---: | --- | --- | --- |
| 1 | `01_kiem_tra_va_lam_sach_events.ipynb` | Kiểm tra schema, loại 460 dòng trùng | ~1 phút |
| 2 | `02_tao_phien_nhom_timestamp_va_chia_tap.ipynb` | Cắt phiên 30', nhóm timestamp, chia 80/10/10 nguyên phiên | ~2 phút |
| 3 | `kiem_tra_ket_qua_xu_ly.ipynb` | Kiểm định `36/36` quy tắc sạch & ranh giới | ~1 phút |
| 4 | `03_lich_su_thuoc_tinh_va_catalog.ipynb` | Dựng lịch sử *as-of* và cây danh mục `1.669` nút | ~5 phút |
| 5 | `04_vocabulary_va_bo_mau.ipynb` | Tạo từ vựng `212.915` item, mẫu truy vấn & độ phủ | ~4 phút |
| 6 | `05_danh_gia_va_popularity.ipynb` | Lưới Popularity trọng số hành vi & Top-2000 fallback | ~2 phút |
| 7 | `06_sessionknn.ipynb` | Tìm lưới SKNN / STAN / VSTAN bằng ma trận CSR | ~35–45 phút |
| 8 | `07_gru4rec.ipynb` | Tinh chỉnh BPR-max vs CE, đối chứng đa hành vi và ablation thứ tự | ~110–130 phút |
| 9 | `08_reranker_da_hanh_vi.ipynb` | Dựng 29 đặc trưng, huấn luyện LightGBM 2-fold OOF (`next`, `strong`) | ~15 phút |
| 10 | `09_thuc_nghiem_cuoi_test.ipynb` | Refit `train + validation`, đóng băng & chấm điểm Test cuối | ~30–40 phút |

---

## 5. Cấu trúc thư mục dự án

```text
Project/
├── configs/
│   └── protocol.json                  # Đặc tả giao thức thực nghiệm v1.5.0 (khóa SHA-256)
├── docs/
│   ├── Data.md                        # Thiết kế dữ liệu, chống rò rỉ và bộ lọc ứng viên
│   ├── Phương pháp.md                 # Kiến trúc hai tầng, 29 đặc trưng & siêu tham số
│   ├── Đánh giá.md                    # Kết quả chi tiết, đối chiếu công bố & giới hạn
│   ├── BAO_CAO_TIEN_DO_06_12_VuHaiMinh.docx
│   ├── BAO_CAO_CUOI_KY_PROJECT3_HUST.pptx
│   └── overleaf/                      # Mã nguồn LaTeX hoàn chỉnh (XeLaTeX + Biber)
│       ├── main.tex
│       ├── README_OVERLEAF.md
│       ├── facts.tex / refs.bib
│       ├── chapters/
│       └── figures/
├── notebooks/                         # 10 notebook sạch (đã gỡ output), đánh số 01..09
├── reports/                           # Kết quả JSON đóng băng (01..09 & 09_final_rehearsal)
├── src/rr/                            # Thư viện Python cài đặt được: data/, models/, eval/
├── tests/                             # 65 kiểm thử đơn vị & bất biến chống rò rỉ
├── pyproject.toml
├── requirements.txt
└── README.md
```

---

## 6. Tài liệu chi tiết & Ghi chú bản quyền

- Chi tiết kỹ thuật dữ liệu: [docs/Data.md](docs/Data.md)
- Chi tiết thuật toán & đặc trưng: [docs/Phương pháp.md](docs/Phương%20pháp.md)
- Kết quả thực nghiệm & đối chiếu công bố: [docs/Đánh giá.md](docs/Đánh%20giá.md)
- Báo cáo LaTeX hoàn chỉnh sẵn sàng biên dịch trên Overleaf: [docs/overleaf/main.tex](docs/overleaf/main.tex) và [docs/overleaf/README_OVERLEAF.md](docs/overleaf/README_OVERLEAF.md)

Dự án được thực hiện phục vụ học phần **Đồ án 3 (Project 3)** tại Đại học Bách khoa Hà Nội. Bộ dữ liệu gốc RetailRocket thuộc quyền sở hữu của RetailRocket trên Kaggle theo điều khoản nghiên cứu học thuật phi thương mại.
