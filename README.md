# Hệ thống Gợi ý Theo Phiên Đa Hành vi trên Dữ liệu RetailRocket (Project 3)

- **Sinh viên thực hiện:** Vũ Hải Minh — MSSV `20235166`
- **Kho lưu trữ:** `Mymark1010/MultiBehavior_Product_Recommendation_System`
- **Giao thức tái lập:** `configs/protocol.json` (`v1.5.0`, đơn hạt giống `seed = 2026`, khóa `13/13` tệp bằng SHA-256 tại `reports/09_final/frozen.json`)

Đồ án xây dựng đường ống gợi ý sản phẩm theo phiên hai tầng trên dữ liệu **RetailRocket** (`2.755.641` sự kiện sạch: `96,68%` `view`, `2,50%` `addtocart`, `0,81%` `transaction` trên `1.761.675` phiên 30 phút), áp dụng kiểm soát rò rỉ nghiêm ngặt (nhóm dấu thời gian, chia nguyên phiên `80/10/10`, thuộc tính *as-of*, lọc `available = 0`, giữ nguyên truy vấn OOV trong mẫu số) và kiểm định đối chứng bằng Paired Bootstrap (`1.000` lần lặp).

---

## 1. Kết quả chính thức (Test `92.468` truy vấn — `seed = 2026`)

> **Lưu ý giao thức:** Một số quyết định thiết kế (lọc `available`, bộ đặc trưng Reranker) được chốt sau khi quan sát tập Test nên kết quả trong [reports/09_final/metrics.json](reports/09_final/metrics.json) là **phân tích sau kiểm định (*post-hoc*)**.

### Bài toán `next` (`92.468` truy vấn)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Popularity (`pop_v1_c10_b10`) | 0,0139 | 0,0138 | 0,0041 | 0,0061 |
| VSTAN (`uniform`, CSR) | 0,4238 | 0,4235 | 0,2648 | 0,3013 |
| GRU4Rec gốc (`gru4rec_item`, BPR-max) | 0,4227 | 0,4224 | 0,2668 | 0,3024 |
| GRU4Rec đa hành vi (`gru4rec`, BPR-max) | 0,4208 | 0,4205 | 0,2663 | 0,3015 |
| LightGBM Reranker (`no_behavior`, 13 ĐT) | 0,4685 | 0,4683 | 0,2906 | 0,3314 |
| **LightGBM Reranker (`behavior_features`, 29 ĐT)** | **0,4687** | **0,4686** | **0,2933** | **0,3334** |

### Bài toán `strong` (`7.827` truy vấn `addtocart` / `transaction`)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: | ---: |
| Luật mốc "món đang trong giỏ" | 0,2486 | 0,2463 | 0,2273 | 0,2306 |
| Mốc Tầng 1: GRU4Rec gốc | 0,7299 | 0,7271 | 0,6335 | 0,6544 |
| Mốc Tầng 1: VSTAN (`uniform`) | 0,7472 | 0,7442 | 0,6639 | 0,6820 |
| LightGBM Reranker (`no_behavior`, 13 ĐT) | 0,7827 | 0,7806 | 0,7000 | 0,7181 |
| **LightGBM Reranker (`behavior_features`, 29 ĐT)** | **0,7845** | **0,7828** | **0,7121** | **0,7275** |

- **RQ1 (Đa hành vi):** Cộng embedding hành vi vào GRU4Rec Tầng 1 làm giảm `NDCG@20` Test (`−0,0008 [−0,0016; −0,0001]` toàn bộ; `−0,0079` ở `strong`); bổ sung 16 đặc trưng hành vi ở Reranker Tầng 2 tăng dương vượt ngưỡng `mde_80` ở cả `next` (`+0,0021 [+0,0017; +0,0025]`), `strong` (`+0,0094 [+0,0079; +0,0110]`) và `cart_targets_not_in_cart` (`+0,0022 [+0,0012; +0,0034]`).
- **RQ2 (Thứ tự chuỗi):** Xáo trộn toàn bộ tiền tố giảm `0,0211` `NDCG@20`, nhưng giữ nguyên nhóm cuối chỉ còn chênh `0,0027` (`~85–88%` lợi ích thứ tự nằm ở nhóm tương tác cuối).

---

## 2. Cài đặt môi trường & Dữ liệu gốc

- **Yêu cầu:** Python `3.14` (`3.14.5`), CPU `>= 4` nhân, RAM `>= 16 GB`, dung lượng trống `~5 GB` (không yêu cầu GPU).
- **Gói chính (`requirements.txt`):** `pandas==3.0.3`, `pyarrow==25.0.1`, `numpy==2.5.5`, `scipy==1.18.1`, `torch==2.15.0`, `lightgbm==4.7.0`, `pytest==9.2.0`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip install --no-build-isolation --no-deps -e .
.\.venv\Scripts\python.exe -B -m pytest tests -p no:cacheprovider   # 65 passed
```

Đặt 4 tệp CSV gốc RetailRocket (Kaggle) vào `data/raw/` (không chỉnh sửa):

| Tệp trong `data/raw/` | Kích thước (bytes) | SHA-256 gốc |
| --- | ---: | --- |
| `events.csv` | `94.237.913` | `3745aa83238b1e6d44d8fda209807899f420084398f94ddf745f3cbcfecbf9e7` |
| `item_properties_part1.csv` | `484.315.749` | `30aad5aeca58b2dc27dcc73e1708565f5818e45adb3eb57401f91e87355b0b81` |
| `item_properties_part2.csv` | `408.929.907` | `d5e7d1a91dc40f522aeb596b267e6c87d8aed689a7192d12369cfb165eb987e5` |
| `category_tree.csv` | `14.454` | `94e865eb0a3d48cbbfe3b79079018dd92509315c88f5fd8d00d0b4b5af434f5b` |

---

## 3. Đường ống thực nghiệm (`notebooks/01..09`)

| Bước | Notebook | Nhiệm vụ chính |
| :---: | --- | --- |
| 1 | `01_kiem_tra_va_lam_sach_events.ipynb` | Kiểm tra schema, loại `460` dòng trùng → `2.755.641` sự kiện sạch |
| 2 | `02_tao_phien_nhom_timestamp_va_chia_tap.ipynb` | Cắt phiên 30', gộp nhóm timestamp, chia nguyên phiên `80/10/10` |
| 3 | `kiem_tra_ket_qua_xu_ly.ipynb` | Kiểm định tự động `36/36` quy tắc sạch & chống rò rỉ |
| 4 | `03_lich_su_thuoc_tinh_va_catalog.ipynb` | Nén `2.291.853` cập nhật *as-of* (`available`, `categoryid`) & cây `1.669` nút |
| 5 | `04_vocabulary_va_bo_mau.ipynb` | Dựng từ vựng `212.915` item, mẫu truy vấn `next`/`strong` & độ phủ |
| 6 | `05_danh_gia_va_popularity.ipynb` | Popularity trọng số hành vi & danh sách dự phòng Top-2000 |
| 7 | `06_sessionknn.ipynb` | Lưới SKNN → STAN → VSTAN bằng ma trận thưa CSR |
| 8 | `07_gru4rec.ipynb` | GRU4Rec chính thức (`BPR-max` vs `CE`), đối chứng RQ1 & ablation RQ2 |
| 9 | `08_reranker_da_hanh_vi.ipynb` | 29 đặc trưng + `CoCartGraph`, huấn luyện LightGBM `2-fold OOF` |
| 10 | `09_thuc_nghiem_cuoi_test.ipynb` | Refit `train + validation`, khóa `13/13` SHA-256 & chấm Test cuối |

---

## 4. Cấu trúc thư mục & Tài liệu dự án

```text
Project/
├── configs/protocol.json              # Giao thức thực nghiệm v1.5.0 (khóa SHA-256)
├── docs/
│   ├── Data.md                        # Dữ liệu, EDA & quy trình tiền xử lý chống rò rỉ
│   ├── Phương pháp.md                 # Cơ sở lý thuyết & kiến trúc mô hình hai tầng
│   ├── Đánh giá.md                    # Thực nghiệm, kiểm định RQ1/RQ2 & đối chiếu 5 công bố (4 nhóm ưu tiên)
│   ├── BAO_CAO_CUOI_KY_PROJECT3_HUST.pptx
│   └── overleaf/                      # Báo cáo LaTeX 7 chương hoàn chỉnh (XeLaTeX + Biber)
├── notebooks/                         # 10 notebook sạch (đã gỡ output)
├── reports/                           # Kết quả JSON chính thức (01..09) & frozen.json
├── src/rr/                            # Gói Python cài đặt được: data/, models/, eval/
└── tests/                             # 65 kiểm thử đơn vị & bất biến chống rò rỉ
```

- Chi tiết dữ liệu & chống rò rỉ: [docs/Data.md](docs/Data.md)
- Chi tiết thuật toán & kiến trúc 2 tầng: [docs/Phương pháp.md](docs/Phương%20pháp.md)
- Chi tiết thực nghiệm & đối chiếu công bố: [docs/Đánh giá.md](docs/Đánh%20giá.md)
- Báo cáo LaTeX (Overleaf): [docs/overleaf/main.tex](docs/overleaf/main.tex) và [docs/overleaf/README_OVERLEAF.md](docs/overleaf/README_OVERLEAF.md)
