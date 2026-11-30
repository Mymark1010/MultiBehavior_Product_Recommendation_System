# Kết quả trên validation (DIỄN TẬP, không dùng để báo cáo)

Protocol 1.5.0, phiên 30 phút, fit trên train. **Phân tích sau kiểm định**: test đã được đọc ở v1.3.x. Mẫu số gồm cả target ngoài vocabulary và hết hàng.

## Mô hình gốc (NDCG@20; GRU4Rec là trung bình ± độ lệch chuẩn qua seed)

| Mô hình | HR@20 | MRR@20 | NDCG@20 | không trùng nhóm cuối | target thêm giỏ/mua | target mới |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.0160 | 0.0036 | 0.0061 | 0.0044 | 0.0142 | 0.0035 |
| VSTAN | 0.4491 | 0.2879 | 0.3249 | 0.1747 | 0.6978 | 0.1272 |
| GRU4Rec gốc | 0.4204 ± 0.0002 | 0.2815 ± 0.0008 | 0.3133 ± 0.0006 | 0.1585 ± 0.0018 | 0.6576 ± 0.0046 | 0.1123 ± 0.0006 |
| GRU4Rec đa hành vi | 0.4168 ± 0.0010 | 0.2817 ± 0.0011 | 0.3126 ± 0.0011 | 0.1581 ± 0.0016 | 0.6560 ± 0.0062 | 0.1099 ± 0.0004 |

## Đa hành vi − gốc (paired bootstrap NDCG@20)

| Nhóm / seed | Δ | CI thấp | CI cao | MDE 80% |
| --- | --- | --- | --- | --- |
| all/seed 2026 | -0.0006 | -0.0014 | 0.0002 | 0.0011 |
| all/seed 2027 | -0.0013 | -0.0020 | -0.0006 | 0.0010 |
| all/seed 2028 | -0.0002 | -0.0009 | 0.0005 | 0.0010 |
| all/mean of seeds | -0.0007 | -0.0011 | -0.0003 | 0.0006 |
| other_queries/seed 2026 | -0.0003 | -0.0012 | 0.0006 | 0.0013 |
| other_queries/seed 2027 | -0.0006 | -0.0015 | 0.0004 | 0.0014 |
| other_queries/seed 2028 | -0.0003 | -0.0014 | 0.0006 | 0.0014 |
| other_queries/mean of seeds | -0.0004 | -0.0010 | 0.0001 | 0.0008 |
| strong_behavior_targets/seed 2026 | -0.0005 | -0.0034 | 0.0023 | 0.0041 |
| strong_behavior_targets/seed 2027 | -0.0039 | -0.0068 | -0.0010 | 0.0041 |
| strong_behavior_targets/seed 2028 | -0.0006 | -0.0034 | 0.0024 | 0.0040 |
| strong_behavior_targets/mean of seeds | -0.0016 | -0.0034 | 0.0002 | 0.0025 |
| new_targets/seed 2026 | -0.0030 | -0.0039 | -0.0021 | 0.0013 |
| new_targets/seed 2027 | -0.0021 | -0.0030 | -0.0012 | 0.0013 |
| new_targets/seed 2028 | -0.0020 | -0.0029 | -0.0011 | 0.0013 |
| new_targets/mean of seeds | -0.0024 | -0.0029 | -0.0019 | 0.0008 |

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

| Cấu hình | next | strong | strong_rest |
| --- | --- | --- | --- |
| no_behavior | 0.3553 ± 0.0004 | 0.7321 ± 0.0010 | 0.4898 ± 0.0019 |
| behavior_features | 0.3582 ± 0.0007 | 0.7439 ± 0.0018 | 0.5020 ± 0.0032 |
| full | 0.3583 ± 0.0002 | 0.7436 ± 0.0013 | 0.5011 ± 0.0016 |
| base: vstan | 0.3249 | 0.6978 | 0.4613 |
| base: gru4rec_item | 0.3129 | 0.6569 | 0.4317 |
| base: gru4rec | 0.3124 | 0.6565 | 0.4300 |
| rule: cart items | — | 0.2348 | 0.1664 |

## Đóng góp của hành vi trong reranker: CI > 0 ở mọi seed?

| Bài toán · so sánh · nhóm | Kết luận |
| --- | --- |
| next · behavior_features − no_behavior · all | có |
| next · behavior_features − no_behavior · cart_prefix | có |
| next · behavior_features − no_behavior · view_only_prefix | có |
| next · full − behavior_features · all | không |
| next · full − behavior_features · cart_prefix | không |
| next · full − behavior_features · view_only_prefix | không |
| next · full − no_behavior · all | có |
| next · full − no_behavior · cart_prefix | có |
| next · full − no_behavior · view_only_prefix | có |
| strong · behavior_features − no_behavior · all | có |
| strong · behavior_features − no_behavior · cart_prefix | có |
| strong · behavior_features − no_behavior · cart_targets_not_in_cart | có |
| strong · behavior_features − no_behavior · view_only_prefix | không |
| strong · full − behavior_features · all | không |
| strong · full − behavior_features · cart_prefix | không |
| strong · full − behavior_features · cart_targets_not_in_cart | không |
| strong · full − behavior_features · view_only_prefix | không |
| strong · full − no_behavior · all | có |
| strong · full − no_behavior · cart_prefix | có |
| strong · full − no_behavior · cart_targets_not_in_cart | có |
| strong · full − no_behavior · view_only_prefix | không |
| strong_rest · behavior_features − no_behavior · all | có |
| strong_rest · behavior_features − no_behavior · cart_prefix | có |
| strong_rest · behavior_features − no_behavior · cart_targets_not_in_cart | có |
| strong_rest · behavior_features − no_behavior · view_only_prefix | không |
| strong_rest · full − behavior_features · all | không |
| strong_rest · full − behavior_features · cart_prefix | không |
| strong_rest · full − behavior_features · cart_targets_not_in_cart | không |
| strong_rest · full − behavior_features · view_only_prefix | không |
| strong_rest · full − no_behavior · all | có |
| strong_rest · full − no_behavior · cart_prefix | có |
| strong_rest · full − no_behavior · cart_targets_not_in_cart | có |
| strong_rest · full − no_behavior · view_only_prefix | có |
