# Gợi ý sản phẩm theo phiên từ tương tác đa hành vi (RetailRocket)

Khi khách hàng duyệt sàn thương mại điện tử, hệ thống quan sát chuỗi tương tác trong phiên hiện tại (**xem**, **thêm giỏ**, **mua**) và gợi ý **Top-20 sản phẩm có khả năng được tương tác ở bước kế tiếp**.

Câu hỏi trọng tâm: **thông tin loại hành vi giúp được bao nhiêu?** Đo ở hai chỗ — mô hình chuỗi (GRU4Rec gốc so với GRU4Rec đa hành vi) và bước xếp hạng lại (có / không đặc trưng hành vi). Giao thức chống rò rỉ: [`configs/protocol.json`](configs/protocol.json) (`v1.5.0`).

> **Kết quả `v1.5.0` (Test, NDCG@20):** VSTAN 0,3013 · GRU4Rec gốc 0,3026 · GRU4Rec đa hành vi 0,3007 · reranker LightGBM 0,3344.
>
> - Đưa hành vi vào GRU4Rec **không giúp ích**.
> - Đặc trưng hành vi trong reranker giúp nhỏ nhưng ổn định qua seed: +0,0016 ở `next`, +0,009 ở bài toán hướng mua. Phần tăng ở bài toán hướng mua chủ yếu là nhận ra món đã có trong giỏ.
>
> Chi tiết ở [`docs/Đánh giá.md`](<docs/Đánh giá.md>); kết quả `v1.3.2` (bộ lọc ứng viên khác) ở [`docs/Đánh giá (v1.3.2).md`](<docs/Đánh giá (v1.3.2).md>).

```text
Ví dụ một phiên:   xem A  →  xem B  →  thêm giỏ B
Tại đây hệ thống gợi ý 20 sản phẩm cho bước tiếp theo, chấm chính bằng NDCG@20.
```

## Thành phần

| Thành phần | Nội dung |
| --- | --- |
| Mốc đối chứng | Popularity; láng giềng theo phiên SKNN → STAN → VSTAN (lưới mở rộng) |
| Mô hình chuỗi | GRU4Rec gốc (chỉ sản phẩm) và GRU4Rec đa hành vi, mỗi biến thể tune riêng trên cùng lưới 4 cấu hình, 3 seed |
| Xếp hạng lại (tầng 2) | LightGBM `lambdarank` trên ứng viên VSTAN (trọng số đều) + GRU4Rec, ablation `no_behavior` / `behavior_features` / `full` |
| Bài toán | Tương tác kế tiếp (`next`, chính) và hai bài toán hướng mua (`strong`, `strong_rest`) |
| Demo | Ba khối "Xem lại gần đây", "Có thể bạn thích", "Thường mua kèm"; ẩn hàng hết; lý do gợi ý; thử đổi hành vi bước cuối |

**Vai trò 3 tập dữ liệu (`train / validation / test`):** mô hình tầng 1 (Popularity, VSTAN, GRU4Rec) học trên `train` và chọn cấu hình trên `validation`; LightGBM tầng 2 học **2-fold out-of-fold theo phiên trên `validation`** (không học trên `train` để tránh rò rỉ điểm in-sample từ tầng 1); `test` khóa kín đến bước cuối (NB10, tầng 1 refit trên `train + validation`, reranker fit trên toàn bộ `validation`).

Thay đổi so với `v1.3.2`: chỉ giữ ngưỡng phiên 30 phút; bật lại luật không gợi ý hàng hết cho cả đánh giá và demo; thêm reranker, nhiều seed, ablation xáo trộn thứ tự, tách query có target trùng nhóm cuối. **Test đã được đọc trước những thay đổi này**, nên kết quả Test mới là phân tích sau kiểm định (*post-hoc*).

## Tài liệu (`docs/`)

| Tài liệu | Nội dung |
| --- | --- |
| [`docs/Data.md`](docs/Data.md) | Bộ dữ liệu, tiền xử lý, ngưỡng phiên 30', chia tập theo thời gian, đặc tả Input–Output, bộ lọc ứng viên |
| [`docs/Phương pháp.md`](<docs/Phương pháp.md>) | Công thức và cài đặt: Popularity, SKNN/STAN/VSTAN, GRU4Rec, LightGBM reranker, demo, quy trình đóng băng |
| [`docs/Đánh giá.md`](<docs/Đánh giá.md>) | Kết quả `v1.5.0` (Validation, Test), cách đánh giá, kiểm định thống kê, giới hạn |
| [`docs/Đánh giá (v1.3.2).md`](<docs/Đánh giá (v1.3.2).md>) | Bản lưu kết quả `v1.3.2` (không lọc `available`, có 30'/60') và đối chiếu công bố |

Slide `docs/BAO_CAO_TIEN_DO_PROJECT3_HUST_27_11_v3.pptx` mô tả bản `v1.3.2`, cần cập nhật sau khi có số mới.

## Cấu trúc thư mục

```text
├── configs/protocol.json    Giao thức thực nghiệm (v1.5.0)
├── data/                    CSV gốc (không lên git) và Parquet đã xử lý
├── notebooks/               Pipeline 01 → 11
├── src/rr/                  Mã dùng chung: xử lý, metric, lọc ứng viên, kNN, GRU4Rec, reranker, demo
├── app/streamlit_app.py     Demo tương tác
├── scripts/run_pipeline.py  Chạy notebook theo thứ tự
├── tests/                   Kiểm thử tự động (pytest)
├── models/v1.5/             Mô hình của bản hiện tại (thư mục khác trong models/ là bản v1.3.2)
└── reports/v1.5/            Kết quả của bản hiện tại (thư mục khác trong reports/ là bản cũ, giữ nguyên)
```

## Pipeline (`notebooks/`)

| Giai đoạn | Notebook | Nhiệm vụ |
| --- | --- | --- |
| Dữ liệu | [01](notebooks/01_kiem_tra_va_lam_sach_events.ipynb), [02](notebooks/02_tao_phien_nhom_timestamp_va_chia_tap.ipynb), [Kiểm tra](notebooks/kiem_tra_ket_qua_xu_ly.ipynb), [03](notebooks/03_lich_su_thuoc_tinh_va_catalog.ipynb), [04](notebooks/04_vocabulary_va_bo_mau.ipynb) | Làm sạch, cắt phiên, chia tập, thuộc tính as-of, tạo mẫu `prefix → target` |
| Validation | [05](notebooks/05_danh_gia_va_popularity.ipynb), [06](notebooks/06_sessionknn.ipynb), [07](notebooks/07_gru4rec.ipynb), [08](notebooks/08_gru_nhieu_seed.ipynb), [09](notebooks/09_reranker_da_hanh_vi.ipynb) | Popularity, Session-KNN, tune GRU4Rec, nhiều seed + ablation, reranker |
| Test & demo | [10](notebooks/10_thuc_nghiem_cuoi_test.ipynb), [11](notebooks/11_demo.ipynb) | Diễn tập rồi chấm Test; kiểm tra demo khớp đánh giá |

## Cài đặt và chạy

**Yêu cầu:** Python 3.14, chạy trên CPU (không cần GPU), nên có 16 GB RAM và vài GB ổ đĩa trống.

```bash
git clone https://github.com/Mymark1010/MultiBehavior_Product_Recommendation_System.git
cd MultiBehavior_Product_Recommendation_System
python -m venv .venv
# Windows: .venv\Scripts\activate    |    macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
nbstripout --install                 # tránh commit output notebook
python -m pytest tests               # kiểm thử tự động (75/75 PASS)
```

**Dữ liệu gốc:** tải [Kaggle `retailrocket/ecommerce-dataset`](https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset) vào `data/raw/` (`events.csv`, `item_properties_part1.csv`, `item_properties_part2.csv`, `category_tree.csv`; mã SHA-256 trong [`docs/Data.md`](docs/Data.md)). Máy mới chạy notebook `01 → 04` trước.

**Huấn luyện và đánh giá** (nhiều giờ trên CPU; nên cắm điện và tắt chế độ ngủ; theo dõi tiến độ trong `reports/v1.5/progress.log`):

```bash
python scripts/run_pipeline.py --check     # chỉ kiểm tra môi trường, dữ liệu, ổ đĩa, RAM
python scripts/run_pipeline.py --list      # liệt kê danh sách các bước sẽ chạy
python scripts/run_pipeline.py             # validation: 05 → 09, rồi 11
python scripts/run_pipeline.py --test      # diễn tập trên validation, rồi chấm Test
python scripts/run_pipeline.py --from 08   # chạy tiếp từ một bước
```

**Demo** (sau khi đã chạy 05 → 09):

```bash
streamlit run app/streamlit_app.py
```
