# Demo: hệ gợi ý theo phiên trên một sàn thương mại điện tử giả lập

Demo chạy cục bộ, chỉ dùng thư viện chuẩn Python cùng các gói đồ án đã có (pandas, torch, lightgbm, Pillow). Giao diện là một cửa hàng trực tuyến giả lập: trang chủ, danh mục, tìm kiếm, trang sản phẩm, giỏ hàng và thanh toán.

## Nghiệp vụ trên giao diện

| Thao tác của người dùng | Sự kiện ghi vào phiên |
| --- | --- |
| Mở trang sản phẩm | *Xem* (`view`) |
| **Thêm vào giỏ hàng**, hoặc nút *+ Giỏ* trên thẻ sản phẩm | *Thêm giỏ* (`addtocart`) |
| **Mua ngay** trên trang sản phẩm | *Mua* (`transaction`) một món |
| **Thanh toán** trong giỏ | *Mua* mọi món đang trong giỏ, cùng một nhóm dấu thời gian |

- **Trạng thái giỏ** đọc tuần tự theo thời gian: thêm giỏ thì món vào giỏ; mua thì món rời giỏ và được gắn nhãn *Đã mua*; thêm giỏ lại sau khi mua thì món lại vào giỏ.
- **Đồng hồ giả lập:** phiên bắt đầu ngay sau mốc cuối của dữ liệu, mỗi thao tác cách nhau 1 phút (cùng phiên, dưới ngưỡng 30 phút). Nút **↻ Phiên mới** đẩy đồng hồ thêm 35 phút để tách phiên. Lịch sử 15 phiên gần nhất được lưu ở trình duyệt và mở lại được trong ngăn *Lịch sử phiên*.

Sau mỗi thao tác, hai ô gợi ý được tính lại. Thứ tự trong mỗi ô do mô hình quyết định; giao diện chỉ áp dụng các quy tắc hiển thị của thiết kế triển khai:

| Ô | Mô hình | Quy tắc hiển thị |
| --- | --- | --- |
| Ô 1 *Có thể bạn sẽ mua* | Reranker **strong** (có đặc trưng hành vi) | Bỏ món đã mua mà chưa thêm giỏ lại; món đang trong giỏ giữ nguyên, có nhãn *Trong giỏ* |
| Ô 2 *Có thể bạn cũng thích* | Reranker **next** (có đặc trưng hành vi) | Bỏ món đã có trong phiên và món đã nằm ở Ô 1; thiếu thì bù bằng Popularity |

Phiên chưa có tương tác thì chỉ hiện một ô *Sản phẩm nổi bật* (Popularity). Chế độ cửa hàng không có đáp án nên không chấm điểm.

Máy chủ vẫn giữ API phát lại phiên Test (`/api/session`, `/api/replay`: cắt phiên ở bước *t*, chấm NDCG@20 bước kế tiếp cho mọi mô hình), nhưng giao diện hiện tại không có tab phát lại.

## Tuân thủ thiết lập của đồ án

| Thành phần | Demo dùng |
| --- | --- |
| Dữ liệu | `events_filtered` (phiên 30 phút, nhóm dấu thời gian, từ vựng 78.110 sản phẩm) |
| Tầng 1 | VSTAN (cấu hình chọn ở notebook 06, trọng số đều) và GRU4Rec gốc, refit trên Train + Validation như notebook 09 (seed 2026, 3 epoch) |
| Ứng viên | Top-100 VSTAN ∪ Top-100 GRU4Rec ∪ sản phẩm trong tiền tố |
| Tầng 2 | 4 mô hình LightGBM **đóng băng** trong `models/reranker/` (next / strong × có / không hành vi), chỉ đọc |
| Lọc và bù | `finalize_topk`: lọc tại *t*, bù bằng Popularity của Train + Val |

Mã demo chỉ gọi lại hàm trong `src/rr` và không sửa tệp nào của đồ án. Mọi đầu ra nằm trong `demo/artifacts/`. Số liệu chính thức vẫn là `reports/09_final`.

## Nhãn giả lập

RetailRocket đã ẩn danh: không có tên, ảnh hay giá. Demo gán nhãn cố định như sau:
- danh mục gốc được gán ngành hàng hư cấu, theo số sản phẩm giảm dần; sản phẩm không có danh mục vào ngành "Hàng tổng hợp";
- danh mục lá được gán loại sản phẩm, xoay vòng theo số sản phẩm giảm dần trong ngành;
- tên sản phẩm có dạng "Loại + mô tả trung tính – Mẫu itemid", ví dụ "Tai nghe cao cấp – Mẫu 297765";
- ảnh là ảnh chụp thật từ Wikimedia Commons, bổ sung một ít ảnh sản phẩm từ Open Food Facts và Open Beauty Facts, đều theo giấy phép tự do (CC0, phạm vi công cộng, CC BY, CC BY-SA). Đã tải 1.060 ảnh cho 125 loại; 37 ảnh bị loại khi hiển thị vì không khớp loại sản phẩm hoặc không phù hợp (danh sách và lý do trong `demo/prepare/image_exclude.json`), còn 1.023 ảnh, mỗi loại từ 3 đến 24 ảnh. Trong cùng một loại, các sản phẩm lần lượt nhận các ảnh khác nhau theo thứ hạng phổ biến (cột `photo_rank` của catalog), nên sản phẩm đứng cạnh nhau hầu như không trùng ảnh. Ảnh chỉ minh họa loại hàng. Trang sản phẩm ghi tác giả, giấy phép và nguồn của ảnh; liên kết **Nguồn ảnh & giấy phép** ở chân trang liệt kê toàn bộ. Nếu chưa tải ảnh, giao diện dùng thẻ SVG sinh tự động;
- giá là giá minh họa, cố định theo itemid trong khoảng giá của loại hàng; mô hình không dùng giá;
- lượt bán, lượt thêm giỏ và lượt quan tâm là số liệu thật trên Train + Val.

Thanh điều hướng, ô danh mục và các hàng theo ngành ở trang chủ chỉ hiện 17 ngành chính (từ 259 sản phẩm trở lên). "Hàng tổng hợp" và 5 ngành dưới 100 sản phẩm không có trang riêng, nhưng sản phẩm của chúng vẫn hiện trong gợi ý, tìm kiếm và trang sản phẩm, vì đó là kết quả thật của mô hình.

Chân trang luôn hiện dòng công khai: *"Dữ liệu RetailRocket đã ẩn danh. Tên, ảnh, giá và ngành hàng là nhãn giả lập gán cố định theo categoryid (ảnh minh họa từ kho ảnh Creative Commons); hành vi, lượt bán và gợi ý là thật."*

## Cách chạy

Chạy từ thư mục gốc của dự án, sau khi đã có `data/processed` (notebook 01–04) và `models/reranker` (notebook 08):

```bash
python -m demo.prepare.catalog            # catalog giả lập (vài giây)
python -m demo.prepare.images             # tải 1.060 ảnh minh họa đã chọn (demo/prepare/image_selection.json); cần Internet, khoảng 1–2 giờ vì Wikimedia giới hạn tốc độ
                                          # (--candidates, --more: tìm ảnh ứng viên và vẽ bảng ảnh để chọn lại; không cần khi chỉ chạy demo)
python -m demo.prepare.refit_and_verify   # refit Tầng 1 + đối chiếu toàn bộ Test (khoảng 30–60 phút CPU, chạy một lần)
python -m demo.prepare.sessions           # chọn khoảng 40 phiên Test cho API phát lại
python -m demo.prepare.check_engine       # kiểm tra suy luận từng truy vấn = kết quả chạy lô
python -m demo.prepare.replay             # phiên Validation cho trang phát lại của bản Streamlit (cần khoảng 3 GB RAM trống)
python -m demo.server                     # mở http://localhost:8765
```

Máy chủ cần khoảng 10–30 giây để khởi động (nạp dữ liệu, dựng VSTAN và đặc trưng). Mỗi lần gợi ý mất khoảng 0,3–0,5 giây. Trên Windows, nếu ghi log ra tệp thì đặt `PYTHONIOENCODING=utf-8` để in được tiếng Việt.

Có thể mở thẳng một trang bằng tham số URL:
- `http://localhost:8765/?item=ITEMID`: trang sản phẩm (tính là một lượt *Xem*);
- `http://localhost:8765/?dept=ID&page=0`: một ngành hàng;
- `http://localhost:8765/?q=tai nghe`: tìm kiếm (nhập số để tìm theo mã sản phẩm);
- thêm `&open=cart` hoặc `&open=session` để mở sẵn giỏ hàng hoặc lịch sử phiên.

## Bản Streamlit

```bash
streamlit run demo/streamlit_app.py       # mở http://localhost:8501
```

Bản này dùng cùng bộ máy suy luận và cùng tệp dữ liệu với `demo.server`, nhưng có quy tắc hiển thị riêng (`demo/shop.py`) và thêm phần so sánh, phát lại phiên. Mô hình nạp một lần và dùng chung cho mọi người xem, còn phiên của từng người được giữ riêng và mất khi tải lại trang. Trang chủ chỉ hiện hàng sản phẩm của 6 ngành đầu; các ngành còn lại mở từ *Danh mục ngành hàng*. Tham số URL hỗ trợ: `?item=`, `?dept=` và `?q=`.

### Quy tắc hiển thị của bản Streamlit

Mô hình quyết định thứ tự; các quy tắc dưới đây chỉ bỏ bớt, giới hạn và giải thích. Chúng áp dụng trên toàn bộ danh sách đã xếp hạng rồi mới cắt còn 10 món, nên mỗi khối vẫn đủ số món.

| Khối | Nguồn | Bỏ ra |
| --- | --- | --- |
| *Trong giỏ / Bạn vừa xem* | Lịch sử phiên, không dùng mô hình | Món đang mở (trừ khi nó ở trong giỏ) |
| *Có thể bạn sẽ mua* | Reranker **strong** | Món đang mở, món trong giỏ, món đã mua |
| *Thường được thêm giỏ cùng* | Đồ thị `CoCartGraph` tính từ các món trong giỏ; ẩn khi giỏ trống hoặc không có cặp nào | Món của phiên và món ở khối trên |
| *Có thể bạn cũng thích* | Reranker **next**, thiếu thì bù Popularity | Món của phiên và món ở hai khối trên |

- **Giới hạn đa dạng:** tối đa 3 món cùng loại sản phẩm trong một khối (`MAX_PER_TYPE`). Mỗi danh mục lá chỉ có một loại, nên cũng không quá 3 món cùng danh mục lá.
- **Lý do trên thẻ:** *Đang thịnh hành* (món bù bằng Popularity), *Hay được thêm giỏ cùng món trong giỏ*, *Bạn đã xem trong phiên này*, *Cùng loại với món bạn vừa xem*, còn lại là *Nhiều người xem tiếp sau món này*. Lấy lý do đúng đầu tiên theo thứ tự này.
- **Hàng hết:** giao thức v2.0.0 tắt bộ lọc `available`, nên không món nào bị ẩn và dòng *Đã ẩn N sản phẩm hết hàng* không xuất hiện. Dòng này chỉ có khi `use_availability` được bật.
- **Đổi bước cuối** (thanh bên): so Top-20 của mô hình với hành vi thật và hành vi đổi lại (Xem ↔ Thêm giỏ) của bước cuối. Hai cột có cùng tập ứng viên nên khác biệt chỉ đến từ đặc trưng hành vi. Phiên thật không bị sửa.

### Phát lại phiên thật

Trang này phát 180 phiên **Validation** có 4–12 bước (120 phiên có thêm giỏ, 60 phiên chỉ xem), rút ngẫu nhiên với seed 2026 trước khi xem điểm. Mô hình của cửa hàng đã học cả Validation nên không dùng được ở đây. `demo.prepare.replay` dựng lại thiết lập chấm chéo của notebook 08 (Tầng 1 chỉ học Train, mỗi phiên do Reranker chưa thấy phiên đó xếp hạng), chỉ ghi `demo/artifacts/replay.json` khi khớp số cây và NDCG@20 trong `reports/08_reranker`, và không đọc Test.

### Trước buổi trình diễn

App trên Streamlit Cloud ngủ khi lâu không có người mở. Hãy mở link trước khoảng 10 phút, bấm nút đánh thức nếu có, chờ trang chủ hiện ra rồi thử một lượt xem và thêm giỏ. Mô hình, dữ liệu và đồ thị chỉ nạp một lần (`st.cache_resource`). Phương án dự phòng là chạy trên máy bằng lệnh ở trên, không cần mạng.

### Đưa lên Streamlit Community Cloud

Máy chủ không có `data/processed` và `models/`, nên ở lần mở đầu app tải một gói zip (khoảng 220 MB) từ GitHub Releases, kiểm tra SHA-256 rồi giải nén vào `demo/artifacts/`. Trên máy đã có dữ liệu dự án, app không tải gì.

1. Tạo gói: `python -m demo.prepare.bundle`. Lệnh ghi `demo/artifacts/demo_assets.zip` (không commit) và `demo/assets.json` (cần commit). Thêm `--dry-run` để chỉ kiểm tra và đo dung lượng.
2. Tạo GitHub Release với thẻ `demo-assets-v1` và tải `demo_assets.zip` lên đó. Mỗi lần tạo lại gói phải tải lại đúng tệp mới, vì mã SHA-256 thay đổi.
3. Commit và push, gồm cả `demo/requirements.txt` và `packages.txt`.
4. Trên Streamlit Cloud: chọn tệp chính `demo/streamlit_app.py`; trong *Advanced settings* chọn **Python 3.14** (không đổi được sau khi triển khai).

**Giấy phép.** RetailRocket dùng giấy phép [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/): được chia lại nếu ghi nguồn, nêu thay đổi, không dùng thương mại và giữ nguyên giấy phép này. Gói zip kèm `bundle/LICENSE.md` ghi các điều đó, và đã bỏ mã khách cùng mã giao dịch. Ảnh theo giấy phép riêng của từng ảnh (`demo/artifacts/images/credits.json`).

## Kiểm chứng

- `demo/artifacts/verification.json`: so NDCG@20 từng truy vấn Test của Popularity, VSTAN và hai GRU4Rec với `data/processed/results/test_per_query.parquet`, và NDCG của 4 Reranker cùng luật giỏ hàng với `reports/09_final/metrics.json`.
- `demo/artifacts/engine_check.json`: so danh sách của bộ máy suy luận từng truy vấn (dùng trong giao diện) với danh sách chạy lô.
- `tests/test_demo.py` (8 kiểm thử): công thức NDCG khớp `rr.eval.metrics`, cách dựng tiền tố, độ nhất quán của catalog, mọi loại sản phẩm đều có ảnh với giấy phép tự do, danh sách ảnh loại chỉ gồm ảnh đã tải và mỗi loại vẫn còn ảnh sau khi loại, demo chỉ ghi vào `demo/artifacts`.
- `tests/test_shop.py` (16 kiểm thử): giỏ hàng, các khối gợi ý và lý do trên thẻ, giới hạn 3 món cùng loại, đổi bước cuối, phát lại phiên, xoay ảnh. `tests/test_fetch.py` (2 kiểm thử): tải và kiểm tra gói dữ liệu. `tests/test_reload.py` (1 kiểm thử): nạp lại code khi app đang chạy được cập nhật.

## Kịch bản trình diễn khoảng 5 phút

### Bản Streamlit

1. Trang chủ ở phiên trống: chỉ có *Sản phẩm nổi bật*, mọi thẻ ghi *Đang thịnh hành*.
2. Tìm "chuột", mở một sản phẩm: các khối gợi ý hiện ra, mỗi thẻ có một lý do.
3. Bấm **Thêm vào giỏ hàng**: món đó chuyển lên *Trong giỏ / Bạn vừa xem* và không còn trong các khối gợi ý; *Thường được thêm giỏ cùng* hiện nếu món đó có cặp.
4. Bấm **Đổi bước cuối** ở thanh bên: hai cột cho thấy thứ hạng thay đổi (▲/▼) chỉ vì hành vi khác.
5. Bấm **Phát lại phiên thật**: đoán từng bước của một phiên Validation, rồi đối chiếu với món khách thực sự chọn và HR@10/HR@20 cộng dồn.

### Bản web cục bộ (`demo.server`)

1. Trang chủ ở phiên trống: chỉ có *Sản phẩm nổi bật* (Popularity), chưa cá nhân hóa.
2. Vào một ngành, xem 2–3 sản phẩm cùng loại: Ô 1 thường xếp các món vừa xem lên đầu (đích lặp), Ô 2 gợi ý món mới cùng loại và không trùng Ô 1.
3. Thêm một món vào giỏ: món đó lên đầu Ô 1 với nhãn *Trong giỏ*.
4. Mở giỏ và **Thanh toán**: món rời giỏ, có nhãn *Đã mua*, và rời Ô 1.
5. Bấm **↻ Phiên mới**: phiên trống trở lại, gợi ý quay về Popularity. Mở *Lịch sử phiên* để mở lại phiên cũ.
