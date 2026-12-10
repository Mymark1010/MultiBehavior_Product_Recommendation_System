# Kết quả trên test theo hai bài toán

Phiên 30 phút, Tầng 1 fit trên train + validation. **Phân tích hậu nghiệm (post-hoc)**: tập test đã được xem trong quá trình phát triển. Giao thức v2.0.0: lọc item hiếm (< 5 trên train), loại OOV (0% OOV) và tắt lọc available (use_availability = false).

Hai bài toán: **Bài toán 1 — sản phẩm tương tác kế tiếp (`next`)** và **Bài toán 2 — sản phẩm thêm giỏ / mua (`strong`)**. Mọi mô hình của một bài toán được chấm trên cùng tập truy vấn; chênh lệch được báo cáo bằng hiệu NDCG@20.

> Tệp này được sửa tay từ bản do `09_thuc_nghiem_cuoi_test.ipynb` sinh ra; số liệu lấy từ `reports/09_final/metrics.json`. Chạy lại notebook sẽ ghi đè bằng định dạng cũ.

## Bài toán 1 — next (70.270 truy vấn)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 | Δ NDCG@20 so với VSTAN |
| --- | --- | --- | --- | --- | --- |
| Popularity | 0.0132 | 0.0132 | 0.0033 | 0.0054 | -0.4306 |
| VSTAN | 0.6046 | 0.6043 | 0.3853 | 0.4360 | — |
| GRU4Rec gốc | 0.6199 | 0.6196 | 0.3941 | 0.4456 | +0.0096 |
| GRU4Rec đa hành vi | 0.6191 | 0.6189 | 0.3935 | 0.4450 | +0.0090 |
| Reranker no_behavior | 0.6628 | 0.6627 | 0.4253 | 0.4798 | +0.0438 |
| **Reranker behavior_features** | 0.6643 | 0.6641 | 0.4283 | 0.4824 | +0.0464 |

Fallback: VSTAN 15.49% truy vấn (2.33% bù hoàn toàn); GRU4Rec gốc 0.00%.

### Lát cắt (NDCG@20)

| Mô hình | không trùng nhóm cuối | đích lặp | đích mới | đích thêm giỏ/mua | 1 nhóm | 2–4 nhóm | 5–9 nhóm | 10+ nhóm |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.0040 | 0.0087 | 0.0030 | 0.0087 | 0.0057 | 0.0058 | 0.0044 | 0.0039 |
| VSTAN | 0.2105 | 0.8361 | 0.1394 | 0.7877 | 0.4819 | 0.4480 | 0.3772 | 0.2815 |
| GRU4Rec gốc | 0.2298 | 0.8375 | 0.1551 | 0.7445 | 0.5042 | 0.4552 | 0.3658 | 0.2720 |
| GRU4Rec đa hành vi | 0.2323 | 0.8358 | 0.1552 | 0.7377 | 0.5044 | 0.4538 | 0.3646 | 0.2713 |
| Reranker no_behavior | 0.2585 | 0.9042 | 0.1652 | 0.7865 | 0.5300 | 0.4947 | 0.4087 | 0.3131 |
| Reranker behavior_features | 0.2619 | 0.9081 | 0.1668 | 0.7988 | 0.5304 | 0.4986 | 0.4145 | 0.3163 |

### Thứ tự tương tác (chỉ đổi thứ tự tiền tố khi suy luận)

| Mô hình | Chế độ | NDCG@20 (all) | Δ so với đúng thứ tự | NDCG@20 (không trùng nhóm cuối) | Δ |
| --- | --- | --- | --- | --- | --- |
| GRU4Rec gốc | ordered | 0.4456 | — | 0.2298 | — |
| GRU4Rec gốc | shuffled_keep_last | 0.4437 | -0.0019 | 0.2273 | -0.0026 |
| GRU4Rec gốc | shuffled | 0.4200 | -0.0256 | 0.2204 | -0.0094 |
| GRU4Rec đa hành vi | ordered | 0.4450 | — | 0.2323 | — |
| GRU4Rec đa hành vi | shuffled_keep_last | 0.4431 | -0.0019 | 0.2301 | -0.0022 |
| GRU4Rec đa hành vi | shuffled | 0.4203 | -0.0247 | 0.2216 | -0.0108 |

Giữ nguyên nhóm cuối lấy lại 92.6% lợi ích của thứ tự (GRU4Rec gốc).

### Tín hiệu hành vi (chỉ khác ở hành vi)

| So sánh | Nhóm | NDCG@20 | Δ |
| --- | --- | --- | --- |
| Tầng 1: GRU4Rec gốc → đa hành vi | all | 0.4456 → 0.4450 | -0.0006 |
| Tầng 1: GRU4Rec gốc → đa hành vi | không trùng nhóm cuối | 0.2298 → 0.2323 | +0.0025 |
| Tầng 1: GRU4Rec gốc → đa hành vi | đích mới | 0.1551 → 0.1552 | +0.0001 |
| Tầng 2: Reranker no_behavior → behavior_features | all | 0.4798 → 0.4824 | +0.0026 |

## Bài toán 2 — strong (6.314 truy vấn)

| Mô hình | HR@20 | Recall@20 | MRR@20 | NDCG@20 | Δ NDCG@20 so với VSTAN |
| --- | --- | --- | --- | --- | --- |
| Popularity | 0.0209 | 0.0205 | 0.0055 | 0.0087 | -0.7790 |
| Luật món trong giỏ | 0.2797 | 0.2778 | 0.2583 | 0.2618 | -0.5259 |
| GRU4Rec gốc | 0.8480 | 0.8448 | 0.7154 | 0.7445 | -0.0431 |
| GRU4Rec đa hành vi | 0.8476 | 0.8447 | 0.7063 | 0.7377 | -0.0500 |
| VSTAN | 0.8649 | 0.8627 | 0.7649 | 0.7877 | — |
| Reranker no_behavior | 0.8871 | 0.8857 | 0.7979 | 0.8178 | +0.0301 |
| **Reranker behavior_features** | 0.8882 | 0.8871 | 0.8091 | 0.8264 | +0.0388 |

### Tín hiệu hành vi theo lát cắt (NDCG@20)

| Nhóm | Số truy vấn | no_behavior | behavior_features | Δ |
| --- | --- | --- | --- | --- |
| all | 6.314 | 0.8178 | 0.8264 | +0.0086 |
| tiền tố 1 nhóm | 2.041 | 0.8660 | 0.8656 | -0.0004 |
| tiền tố 2-4 nhóm | 2.245 | 0.8380 | 0.8429 | +0.0049 |
| tiền tố 5-9 nhóm | 990 | 0.7688 | 0.7879 | +0.0192 |
| tiền tố 10+ nhóm | 1.038 | 0.7261 | 0.7507 | +0.0245 |
| đích lặp | 5.296 | 0.9541 | 0.9634 | +0.0092 |
| đích mới | 1.038 | 0.1134 | 0.1205 | +0.0071 |
| đích chưa có trong giỏ | 4.664 | — | — | +0.0015 |
| *Tầng 1: GRU4Rec gốc → đa hành vi* | 6.314 | 0.7445 | 0.7377 | -0.0068 |

Bài toán strong không có mốc công bố tương ứng; đối chiếu với các công bố chỉ áp dụng cho bài toán next (xem `docs/Đánh giá.md`, mục 5).
