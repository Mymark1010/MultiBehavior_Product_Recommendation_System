# Kết quả Test của Reranker mở rộng

**Phân tích hậu nghiệm (post-hoc):** Test đã được xem ở notebook 09 trước khi có cấu hình này. Cấu hình được chọn trên Validation (`reports/10_reranker_mo_rong/`), khóa bằng SHA-256 (`frozen.json`) rồi chấm Test một lần. Mô hình Tầng 1 fit trên Train + Validation và trùng kết quả notebook 09.

| Bài toán | Cấu hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 | NDCG@20 đích lặp | NDCG@20 đích mới |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `next` (70.270) | `behavior_features` (29 ĐT) | 0,6643 | 0,6641 | 0,4283 | 0,4824 | 0,9081 | 0,1668 |
| `next` | `session_signals` (36 ĐT) | 0,6871 | 0,6870 | 0,4368 | 0,4943 | 0,9092 | 0,1867 |
| `next` | **`full_signals` (42 ĐT)** | **0,6963** | **0,6961** | **0,4425** | **0,5009** | 0,9083 | **0,1988** |
| `strong` (6.314) | `behavior_features` (29 ĐT) | 0,8882 | 0,8871 | 0,8091 | 0,8264 | 0,9634 | 0,1205 |
| `strong` | `session_signals` (36 ĐT) | 0,8945 | 0,8936 | 0,8117 | 0,8300 | 0,9643 | 0,1374 |
| `strong` | **`full_signals` (42 ĐT)** | **0,9034** | **0,9023** | **0,8158** | **0,8353** | 0,9647 | **0,1680** |

`session_signals` chỉ dùng phiên hiện tại; `full_signals` thêm các phiên trước của cùng người dùng. Số liệu lấy từ `metrics.json` cùng thư mục.
