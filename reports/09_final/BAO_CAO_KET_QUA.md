# Kết quả trên test

Phiên 30 phút, fit trên train + validation. **Phân tích sau kiểm định**: tập test đã được xem trong quá trình phát triển. Mẫu số gồm cả target ngoài vocabulary và hết hàng.

## Mô hình gốc (NDCG@20)

| Mô hình | HR@20 | MRR@20 | NDCG@20 | không trùng nhóm cuối | target thêm giỏ/mua | target mới |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.0139 | 0.0041 | 0.0061 | 0.0051 | 0.0133 | 0.0040 |
| VSTAN | 0.4238 | 0.2648 | 0.3013 | 0.1694 | 0.6820 | 0.1256 |
| GRU4Rec gốc | 0.4227 | 0.2668 | 0.3024 | 0.1705 | 0.6544 | 0.1312 |
| GRU4Rec đa hành vi | 0.4208 | 0.2663 | 0.3015 | 0.1726 | 0.6465 | 0.1302 |

## Đa hành vi − gốc (paired bootstrap NDCG@20)

| Nhóm | Δ | CI thấp | CI cao | MDE 80% |
| --- | --- | --- | --- | --- |
| all | -0.0008 | -0.0016 | -0.0001 | 0.0010 |
| other_queries | 0.0021 | 0.0012 | 0.0029 | 0.0012 |
| strong_behavior_targets | -0.0079 | -0.0107 | -0.0048 | 0.0041 |
| new_targets | -0.0010 | -0.0018 | -0.0001 | 0.0012 |

## Thứ tự trong phiên (đúng thứ tự − xáo trộn)

| So sánh | Δ | CI thấp | CI cao |
| --- | --- | --- | --- |
| gru4rec_item: ordered − shuffled (all) | 0.0211 | 0.0200 | 0.0221 |
| gru4rec_item: ordered − shuffled (other_queries) | 0.0029 | 0.0020 | 0.0039 |
| gru4rec_item: ordered − shuffled_keep_last (all) | 0.0027 | 0.0022 | 0.0032 |
| gru4rec_item: ordered − shuffled_keep_last (other_queries) | 0.0035 | 0.0029 | 0.0040 |
| gru4rec: ordered − shuffled (all) | 0.0199 | 0.0189 | 0.0209 |
| gru4rec: ordered − shuffled (other_queries) | 0.0045 | 0.0035 | 0.0055 |
| gru4rec: ordered − shuffled_keep_last (all) | 0.0029 | 0.0024 | 0.0034 |
| gru4rec: ordered − shuffled_keep_last (other_queries) | 0.0034 | 0.0027 | 0.0040 |

## Reranker (NDCG@20)

| Cấu hình | next | strong |
| --- | --- | --- |
| no_behavior | 0.3314 | 0.7181 |
| behavior_features | 0.3334 | 0.7275 |
| base: vstan | 0.3013 | 0.6820 |
| base: gru4rec_item | 0.3024 | 0.6544 |
| rule: cart items | — | 0.2306 |

## Đóng góp của hành vi trong reranker: CI 95% > 0?

| Bài toán · so sánh · nhóm | Kết luận |
| --- | --- |
| next · behavior_features − no_behavior · all | có |
| strong · behavior_features − no_behavior · all | có |
| strong · behavior_features − no_behavior · cart_targets_not_in_cart | có |
