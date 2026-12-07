# Kết quả trên validation (DIỄN TẬP, không dùng để báo cáo)

Phiên 30 phút, fit trên train. **Phân tích sau kiểm định**: tập test đã được xem trong quá trình phát triển. Mẫu số gồm cả target ngoài vocabulary và hết hàng.

## Mô hình gốc (NDCG@20)

| Mô hình | HR@20 | MRR@20 | NDCG@20 | không trùng nhóm cuối | target thêm giỏ/mua | target mới |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.0160 | 0.0036 | 0.0061 | 0.0044 | 0.0142 | 0.0035 |
| VSTAN | 0.4491 | 0.2879 | 0.3249 | 0.1747 | 0.6978 | 0.1272 |
| GRU4Rec gốc | 0.4205 | 0.2811 | 0.3129 | 0.1584 | 0.6569 | 0.1129 |
| GRU4Rec đa hành vi | 0.4170 | 0.2814 | 0.3124 | 0.1581 | 0.6565 | 0.1099 |

## Đa hành vi − gốc (paired bootstrap NDCG@20)

| Nhóm | Δ | CI thấp | CI cao | MDE 80% |
| --- | --- | --- | --- | --- |
| all | -0.0006 | -0.0014 | 0.0002 | 0.0011 |
| other_queries | -0.0003 | -0.0012 | 0.0006 | 0.0013 |
| strong_behavior_targets | -0.0005 | -0.0034 | 0.0023 | 0.0041 |
| new_targets | -0.0030 | -0.0039 | -0.0021 | 0.0013 |

## Thứ tự trong phiên (đúng thứ tự − xáo trộn)

| So sánh | Δ | CI thấp | CI cao |
| --- | --- | --- | --- |
| gru4rec_item: ordered − shuffled (all) | 0.0208 | 0.0197 | 0.0219 |
| gru4rec_item: ordered − shuffled (other_queries) | 0.0030 | 0.0021 | 0.0040 |
| gru4rec_item: ordered − shuffled_keep_last (all) | 0.0034 | 0.0028 | 0.0039 |
| gru4rec_item: ordered − shuffled_keep_last (other_queries) | 0.0041 | 0.0035 | 0.0048 |
| gru4rec: ordered − shuffled (all) | 0.0199 | 0.0189 | 0.0210 |
| gru4rec: ordered − shuffled (other_queries) | 0.0038 | 0.0029 | 0.0047 |
| gru4rec: ordered − shuffled_keep_last (all) | 0.0038 | 0.0032 | 0.0043 |
| gru4rec: ordered − shuffled_keep_last (other_queries) | 0.0041 | 0.0034 | 0.0048 |

## Reranker (NDCG@20)

| Cấu hình | next | strong |
| --- | --- | --- |
| no_behavior | 0.3541 | 0.7322 |
| behavior_features | 0.3589 | 0.7468 |
| base: vstan | 0.3249 | 0.6978 |
| base: gru4rec_item | 0.3129 | 0.6569 |
| rule: cart items | — | 0.2348 |

## Đóng góp của hành vi trong reranker: CI 95% > 0?

| Bài toán · so sánh · nhóm | Kết luận |
| --- | --- |
| next · behavior_features − no_behavior · all | có |
| strong · behavior_features − no_behavior · all | có |
| strong · behavior_features − no_behavior · cart_targets_not_in_cart | có |
