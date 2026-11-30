# Kết quả trên test

Protocol 1.5.0, phiên 30 phút, fit trên train + validation. **Phân tích sau kiểm định**: test đã được đọc ở v1.3.x. Mẫu số gồm cả target ngoài vocabulary và hết hàng.

## Mô hình gốc (NDCG@20; GRU4Rec là trung bình ± độ lệch chuẩn qua seed)

| Mô hình | HR@20 | MRR@20 | NDCG@20 | không trùng nhóm cuối | target thêm giỏ/mua | target mới |
| --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.0139 | 0.0041 | 0.0061 | 0.0051 | 0.0133 | 0.0040 |
| VSTAN | 0.4238 | 0.2648 | 0.3013 | 0.1694 | 0.6820 | 0.1256 |
| GRU4Rec gốc | 0.4232 ± 0.0005 | 0.2669 ± 0.0009 | 0.3026 ± 0.0007 | 0.1718 ± 0.0011 | 0.6516 ± 0.0047 | 0.1311 ± 0.0002 |
| GRU4Rec đa hành vi | 0.4202 ± 0.0006 | 0.2654 ± 0.0007 | 0.3007 ± 0.0007 | 0.1728 ± 0.0004 | 0.6431 ± 0.0034 | 0.1292 ± 0.0009 |

## Đa hành vi − gốc (paired bootstrap NDCG@20)

| Nhóm / seed | Δ | CI thấp | CI cao | MDE 80% |
| --- | --- | --- | --- | --- |
| all/seed 2026 | -0.0008 | -0.0016 | -0.0001 | 0.0010 |
| all/seed 2027 | -0.0015 | -0.0022 | -0.0008 | 0.0010 |
| all/seed 2028 | -0.0032 | -0.0039 | -0.0025 | 0.0010 |
| all/mean of seeds | -0.0018 | -0.0023 | -0.0014 | 0.0006 |
| other_queries/seed 2026 | 0.0021 | 0.0012 | 0.0029 | 0.0012 |
| other_queries/seed 2027 | 0.0005 | -0.0004 | 0.0015 | 0.0013 |
| other_queries/seed 2028 | 0.0003 | -0.0005 | 0.0011 | 0.0012 |
| other_queries/mean of seeds | 0.0010 | 0.0005 | 0.0015 | 0.0008 |
| strong_behavior_targets/seed 2026 | -0.0079 | -0.0107 | -0.0048 | 0.0041 |
| strong_behavior_targets/seed 2027 | -0.0064 | -0.0094 | -0.0036 | 0.0041 |
| strong_behavior_targets/seed 2028 | -0.0112 | -0.0142 | -0.0082 | 0.0043 |
| strong_behavior_targets/mean of seeds | -0.0085 | -0.0102 | -0.0067 | 0.0026 |
| new_targets/seed 2026 | -0.0010 | -0.0018 | -0.0001 | 0.0012 |
| new_targets/seed 2027 | -0.0020 | -0.0027 | -0.0011 | 0.0012 |
| new_targets/seed 2028 | -0.0027 | -0.0036 | -0.0019 | 0.0012 |
| new_targets/mean of seeds | -0.0019 | -0.0024 | -0.0014 | 0.0007 |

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

| Cấu hình | next | strong | strong_rest |
| --- | --- | --- | --- |
| no_behavior | 0.3319 ± 0.0001 | 0.7184 ± 0.0002 | 0.4681 ± 0.0002 |
| behavior_features | 0.3336 ± 0.0001 | 0.7271 ± 0.0002 | 0.4738 ± 0.0002 |
| full | 0.3344 ± 0.0001 | 0.7273 ± 0.0004 | 0.4741 ± 0.0003 |
| base: vstan | 0.3013 | 0.6820 | 0.4394 |
| base: gru4rec_item | 0.3024 | 0.6544 | 0.4189 |
| base: gru4rec | 0.3015 | 0.6465 | 0.4168 |
| rule: cart items | — | 0.2306 | 0.1622 |

## Đóng góp của hành vi trong reranker: CI > 0 ở mọi seed?

| Bài toán · so sánh · nhóm | Kết luận |
| --- | --- |
| next · behavior_features − no_behavior · all | có |
| next · behavior_features − no_behavior · cart_prefix | có |
| next · behavior_features − no_behavior · view_only_prefix | có |
| next · full − behavior_features · all | có |
| next · full − behavior_features · cart_prefix | không |
| next · full − behavior_features · view_only_prefix | có |
| next · full − no_behavior · all | có |
| next · full − no_behavior · cart_prefix | có |
| next · full − no_behavior · view_only_prefix | có |
| strong · behavior_features − no_behavior · all | có |
| strong · behavior_features − no_behavior · cart_prefix | có |
| strong · behavior_features − no_behavior · cart_targets_not_in_cart | không |
| strong · behavior_features − no_behavior · view_only_prefix | không |
| strong · full − behavior_features · all | không |
| strong · full − behavior_features · cart_prefix | không |
| strong · full − behavior_features · cart_targets_not_in_cart | không |
| strong · full − behavior_features · view_only_prefix | không |
| strong · full − no_behavior · all | có |
| strong · full − no_behavior · cart_prefix | có |
| strong · full − no_behavior · cart_targets_not_in_cart | không |
| strong · full − no_behavior · view_only_prefix | không |
| strong_rest · behavior_features − no_behavior · all | có |
| strong_rest · behavior_features − no_behavior · cart_prefix | có |
| strong_rest · behavior_features − no_behavior · cart_targets_not_in_cart | không |
| strong_rest · behavior_features − no_behavior · view_only_prefix | có |
| strong_rest · full − behavior_features · all | không |
| strong_rest · full − behavior_features · cart_prefix | không |
| strong_rest · full − behavior_features · cart_targets_not_in_cart | không |
| strong_rest · full − behavior_features · view_only_prefix | không |
| strong_rest · full − no_behavior · all | có |
| strong_rest · full − no_behavior · cart_prefix | có |
| strong_rest · full − no_behavior · cart_targets_not_in_cart | không |
| strong_rest · full − no_behavior · view_only_prefix | có |
