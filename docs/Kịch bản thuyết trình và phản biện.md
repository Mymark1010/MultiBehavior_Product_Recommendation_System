# Kịch bản thuyết trình 15 phút và câu hỏi phản biện dự kiến

Kịch bản bám theo 24 slide của `docs/Báo cáo hệ gợi ý.pptx`. Lời nói (các dòng `>`) trùng với ghi chú diễn giả trong deck. Mọi con số khớp `reports/09_final/metrics.json` (Test) và `reports/05..08/metrics.json` (Validation).

**Cách dùng tài liệu**

- Mỗi slide gồm sáu phần (slide kết quả 16–21 có thêm hai phần):
  - **Trên slide:** cần chỉ vào đâu.
  - **Lời nói:** đọc thành tiếng, khoảng 140–150 tiếng/phút.
  - **Chuyển ý:** câu nối sang slide sau, đã tính vào thời gian.
  - **Số cần nhớ:** con số phải nói đúng.
  - **Nếu bị hỏi ngay:** câu trả lời một dòng.
  - **▸ Phân tích biểu đồ** (slide 16–21): đọc biểu đồ theo ba bước *quan sát → giải thích → kết luận*, kèm số liệu lát cắt không có trên slide.
  - **▸ Câu hỏi bắt bẻ về biểu đồ:** những chỗ hội đồng hay hỏi vặn trên chính biểu đồ đó và câu trả lời ngắn.
  - **▸ Giải thích ký hiệu, công thức và luồng:** không đọc thành tiếng và không tính vào 15 phút. Phần này giải nghĩa từng ký hiệu, từng hạng tử của công thức, thứ tự các bước trên sơ đồ, cách đọc biểu đồ và cách ra mỗi con số. Người phụ trách slide cần đọc kỹ trước buổi tập để trả lời được mọi câu hỏi kiểu "ký hiệu này là gì" hay "số này tính thế nào".
- Cột "Mốc" là thời điểm cộng dồn khi kết thúc slide. Nếu chậm hơn mốc quá 30 giây:
  - rút gọn slide 4–6 (chỉ đọc con số in đậm);
  - rút gọn slide 21 (chỉ đọc mô hình tốt nhất của từng bài).
- Bài trình bày đi theo **hai bài toán**, không dùng "câu hỏi nghiên cứu":
  - **Bài toán 1 — sản phẩm tương tác kế tiếp (`next`)**
  - **Bài toán 2 — sản phẩm thêm giỏ / mua (`strong`)**

  Thí nghiệm "hành vi" (đưa hành vi vào Tầng 1 hay Tầng 2) được trình bày như phân tích bên trong từng bài toán.

**Chia người nói**

| Người nói | Slide | Phần |
| --- | --- | --- |
| Vũ Hải Minh | 1–3, 9–13, 22–24 | Mở đầu, phương pháp, triển khai và kết thúc |
| Đỗ Thị Thu Hà | 4–8 | Dữ liệu, hai bài toán, tiền xử lý |
| Lê Thành Vinh | 14–21 | Đánh giá, kết quả hai bài toán, đối chiếu công bố |

Khi chuyển người, người trước nói câu chuyển ý; người sau vào thẳng nội dung, không chào lại.

**Phân bổ thời gian**

| Phần | Slide | Thời lượng | Mốc kết thúc |
| --- | --- | ---: | ---: |
| Mở đầu | 1–3 | 1:25 | 1:25 |
| Dữ liệu & hai bài toán | 4–8 | 2:50 | 4:15 |
| Phương pháp | 9–13 | 3:40 | 7:55 |
| Thiết lập đánh giá & Validation | 14–16 | 1:40 | 9:35 |
| Bài toán 1 — next | 17–18 | 1:35 | 11:10 |
| Bài toán 2 — strong | 19 | 0:50 | 12:00 |
| Đối chiếu công bố (bài toán next) | 20–21 | 1:45 | 13:45 |
| Triển khai thực tế & kết thúc | 22–24 | 1:00 | 14:45 |
| Dự phòng | — | 0:15 | 15:00 |

---

## Phần A. Lời nói theo từng slide

### Mở đầu (0:00 – 1:25) — Vũ Hải Minh

**Slide 1 — Trang bìa** · 20 giây · Mốc 0:20

- *Trên slide:* tên đề tài, giảng viên hướng dẫn, ba thành viên.

> Kính chào cô và các bạn. Chúng em là Nhóm 7, gồm Vũ Hải Minh, Đỗ Thị Thu Hà và Lê Thành Vinh. Nhóm em xin trình bày đồ án môn Hệ gợi ý với đề tài "Hệ thống gợi ý sản phẩm theo phiên từ tương tác đa hành vi trên dữ liệu RetailRocket", dưới sự hướng dẫn của PGS. TS. Nguyễn Thị Kim Anh.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

Không có ký hiệu. Chỉ cần nói đúng tên đề tài: "gợi ý sản phẩm **theo phiên**" (session-based) và "**đa hành vi**" (xem, thêm giỏ, mua).

**Slide 2 — Phân công công việc** · 30 giây · Mốc 0:50

- *Trên slide:* bảng ba hàng; chỉ lần lượt cột "Nhiệm vụ" và cột tỷ trọng.

> Nhóm có ba thành viên. Em, Vũ Hải Minh, là nhóm trưởng, đóng góp 50%. Em phụ trách kiến trúc hai tầng, GRU4Rec cùng thí nghiệm hành vi, bộ xếp hạng lại LightGBM, chấm Test, khóa kết quả bằng mã băm, và viết báo cáo.
> Bạn Hà đóng góp 25%, phụ trách phân tích dữ liệu, pipeline tiền xử lý chống rò rỉ, Popularity và họ Session-KNN.
> Bạn Vinh đóng góp 25%, phụ trách khung đánh giá tại 20, phân tích theo lát cắt, 66 bài kiểm thử tự động và đối chiếu bốn công bố.

- *Số cần nhớ:* 50 / 25 / 25; 36/36 kiểm tra dữ liệu; 66/66 kiểm thử; 13/13 tệp SHA-256.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

- **36/36 kiểm tra dữ liệu:** các quy tắc tự động chạy trên dữ liệu đã xử lý. Ví dụ: không phiên nào nằm ở hai tập (`session_not_shared`); mỗi phiên thuộc đúng một visitor; phiên tách đúng ngưỡng 30 phút; mỗi nhóm mốc chỉ có một timestamp; thời gian các tập nối tiếp nhau chặt chẽ (`strict_time_order`). Danh sách đầy đủ có trong `notebooks/kiem_tra_ket_qua_xu_ly.ipynb`.
- **66/66 kiểm thử:** bài kiểm thử `pytest` cho mã nguồn `src/rr`, như cách chia tập, cách tạo truy vấn, công thức chỉ số và Reranker.
- **13/13 tệp SHA-256:** mỗi tệp kết quả hoặc mô hình có một mã băm SHA-256 ghi trong `reports/09_final/frozen.json`. Chỉ cần đổi 1 byte là mã băm khác hẳn. Vì vậy, nếu mã băm khớp thì tệp chắc chắn chưa bị sửa sau khi chốt.

**Slide 3 — Bài toán & mục tiêu** · 35 giây · Mốc 1:25

- *Trên slide:* ba cột Thực tế → Thách thức → Mục tiêu; chỉ vào ô "Mục tiêu đề tài" ở cuối.

> Trên sàn thương mại điện tử, danh mục rất lớn, nhưng phần lớn khách không đăng nhập và chỉ để lại vài tương tác. Vì vậy không thể dựa vào hồ sơ dài hạn của người dùng. Ý định của khách nằm trong chính chuỗi tương tác của phiên hiện tại, với ba loại tín hiệu: xem, thêm giỏ và mua.
> Mục tiêu của đề tài: từ phần phiên đã quan sát, gợi ý Top-20 sản phẩm cho hai bài toán. Bài toán một, sản phẩm khách sẽ tương tác ở bước kế tiếp. Bài toán hai, sản phẩm khách sẽ thêm giỏ hoặc mua.
> *Chuyển ý:* Sau đây bạn Hà sẽ trình bày dữ liệu và cách nhóm định nghĩa hai bài toán này.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

- **Luồng đọc slide:** Thực tế → Thách thức → Mục tiêu.
  - *Thực tế:* nhiều sản phẩm nhưng mỗi khách có ít lịch sử.
  - *Thách thức:* ý định của khách nằm trong chuỗi tương tác của phiên, và ba hành vi mang tín hiệu khác nhau.
  - *Mục tiêu:* đưa ra Top-20 cho hai bài toán.
- **Phiên (session):** chuỗi sự kiện liên tiếp của một visitor, không có khoảng nghỉ nào quá 30 phút.
- **Gợi ý theo phiên:** chỉ dùng phiên hiện tại, không dùng hồ sơ dài hạn của người dùng. Lý do là visitor ẩn danh và phần lớn chỉ có một phiên.
- **Top-20 (K = 20):** danh sách 20 sản phẩm xếp theo điểm giảm dần. Mọi chỉ số đều tính trên 20 vị trí này.

---

### Dữ liệu và hai bài toán (1:25 – 4:15) — Đỗ Thị Thu Hà

**Slide 4 — Tổng quan dữ liệu** · 25 giây · Mốc 1:50

- *Trên slide:* ba con số lớn; bảng ba nguồn dữ liệu.

> Dữ liệu là bộ RetailRocket công khai trên Kaggle, ghi log từ tháng 5 đến tháng 9 năm 2015, tức 139 ngày. Có 2,76 triệu sự kiện, 1,4 triệu visitor và 235 nghìn sản phẩm. Ngoài bảng sự kiện còn có 20 triệu dòng thuộc tính sản phẩm thay đổi theo thời gian và cây 1.669 danh mục. Visitor và sản phẩm đều ẩn danh, nên không có thông tin nội dung như tên hay mô tả.

- *Số cần nhớ:* 2.756.101 sự kiện; 1.407.580 visitor; 235.061 item; 20.275.902 dòng thuộc tính; 1.669 danh mục.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

- **Sự kiện (event):** một dòng `(timestamp, visitorid, event, itemid, transactionid)`. Cột `event` là `view`, `addtocart` hoặc `transaction`.
- **Visitor:** mã ẩn danh theo cookie, không phải tài khoản đăng nhập. Cùng một người có thể mang nhiều visitor.
- **Thuộc tính sản phẩm (`item_properties`):** dòng `(timestamp, itemid, property, value)`.
  - Giá trị đổi theo thời gian, nên phải đọc giá trị **as-of**, tức giá trị mới nhất trước thời điểm cần dùng.
  - Hầu hết thuộc tính đã bị băm, chỉ `categoryid` và `available` đọc được.
- **Cây danh mục (`category_tree`):** cặp `(categoryid, parentid)`, gồm 1.669 nút.

**Slide 5 — Mất cân bằng hành vi** · 25 giây · Mốc 2:15

- *Trên slide:* biểu đồ phân bố; hai số 96,68% và 0,81%.

> Tín hiệu rất lệch: 96,68% sự kiện là lượt xem, 2,50% là thêm giỏ và chỉ 0,81% là mua. Lưu ý đây là tỷ lệ sự kiện, không phải tỷ lệ chuyển đổi, và dữ liệu không có log hiển thị. Sự mất cân bằng này là lý do nhóm tách riêng bài toán thêm giỏ / mua và phải cẩn thận khi đưa hành vi vào mô hình.

- *Số cần nhớ:* 2.755.641 sự kiện sau bỏ trùng; 68.966 lượt thêm giỏ.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

- **Tỷ lệ hành vi b** = số sự kiện loại b / tổng số sự kiện sau khi bỏ trùng (2.755.641).
  - Thêm giỏ: 68.966 / 2.755.641 ≈ 2,50%.
  - Ba tỷ lệ 96,68% + 2,50% + 0,81% ≈ 100%.
- **Không phải tỷ lệ chuyển đổi.** Tỷ lệ chuyển đổi chia số lượt mua cho số lượt xem *của cùng sản phẩm* hoặc *của cùng phiên*, không chia cho tổng mọi sự kiện.
- **"Không có log hiển thị":** dữ liệu không ghi sản phẩm nào đã *được hiển thị* mà khách bỏ qua. Vì vậy mọi sản phẩm khách không tương tác đều chỉ là âm "ngầm", không phải âm chắc chắn.
- **Hệ quả cho thiết kế:** tín hiệu thêm giỏ / mua rất hiếm. Nếu trộn chung vào một mục tiêu, lượt xem sẽ lấn át. Đó là lý do tách thành bài toán `strong`.

**Slide 6 — Cold-start & độ thưa** · 25 giây · Mốc 2:40

- *Trên slide:* hai số 71,16% và 79,53%.

> 71,16% visitor chỉ có đúng một sự kiện, 79,53% chỉ tương tác với một sản phẩm, và độ thưa của ma trận visitor – sản phẩm khoảng 99,999%. Đa số khách không có lịch sử dài hạn, nên gợi ý theo phiên phù hợp hơn lọc cộng tác theo người dùng.

- *Số cần nhớ:* 99,99935% độ thưa; 65,8% item có tối đa 5 sự kiện.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

- **71,16%** = số visitor có đúng 1 sự kiện / tổng số visitor.
- **79,53%** = số visitor chỉ tương tác với đúng 1 sản phẩm phân biệt / tổng số visitor.
- **Độ thưa** = 1 − (số cặp visitor–sản phẩm khác nhau có tương tác) / (số visitor × số sản phẩm) ≈ 99,99935%. Nghĩa là gần như mọi ô của ma trận visitor × sản phẩm đều trống.
- **Cold-start:** visitor hoặc sản phẩm mới chưa có lịch sử. Lọc cộng tác theo người dùng cần một vector sở thích cho mỗi người, nên không dùng được khi người đó chỉ có 1 sự kiện. Mô hình theo phiên chỉ cần chuỗi tương tác hiện tại.

**Slide 7 — Đầu vào, đầu ra & hai bài toán** · 55 giây · Mốc 3:35

- *Trên slide:* chỉ từ trái sang phải: tiền tố phiên → "Ứng viên hợp lệ tại t" → Top-20; rồi chỉ hai thẻ "Bài toán 1" và "Bài toán 2" ở dưới.

> Slide này định nghĩa chính xác bài toán. Tại mỗi thời điểm t trong phiên, đầu vào là tiền tố P_q, gồm các bước g_1 đến g_t. Hệ thống chỉ được đọc dữ liệu đến t, và chỉ tra thuộc tính sản phẩm đã biết trước t. Các sự kiện có cùng dấu thời gian được gộp thành một bước, vì không biết sự kiện nào xảy ra trước. Đầu ra là Top-20 sản phẩm cho bước kế tiếp g_{t+1}.
> Từ cùng một đầu vào, nhóm giải hai bài toán. Bài toán một, next: đích là mọi sản phẩm khách tương tác ở bước kế tiếp, dù xem, thêm giỏ hay mua, tức đoán khách sẽ quan tâm gì tiếp theo. Bài toán hai, strong: chỉ xét các bước khách thêm giỏ hoặc mua, và đích là đúng các sản phẩm đó. Bài toán này gắn trực tiếp với chuyển đổi. Phần kết quả sẽ trình bày lần lượt từng bài toán.

- *Số cần nhớ:* next có 75.975 truy vấn Validation / 70.270 Test; strong có 7.488 / 6.314. Mỗi truy vấn strong cũng là một truy vấn next.
- *Nếu bị hỏi ngay:* "Strong có phải tập con của next không?" Đúng. Đó là các truy vấn mà bước kế tiếp có thêm giỏ hoặc mua, và đích chỉ gồm các sản phẩm đó.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Bảng ký hiệu**

| Ký hiệu | Ý nghĩa |
| --- | --- |
| *t* | Mốc thời gian của bước cuối cùng đã quan sát. Mọi dữ liệu mô hình dùng phải có timestamp ≤ t. |
| *g_t* | **Nhóm mốc** (bước) thứ t của phiên: tập các sự kiện (sản phẩm + hành vi) có **cùng timestamp** trong phiên. Sự kiện cùng mili-giây không biết cái nào trước, nên gộp thành một bước. |
| *g_1 … g_{t−1}* | Các bước trước đó, tức "đầu phiên hiện tại". |
| *P_q = (g_1, …, g_t)* | **Tiền tố** của truy vấn *q*, là đầu vào duy nhất của mô hình. Mỗi truy vấn *q* ứng với một cặp (phiên, vị trí t). |
| *g_{t+1}* | Bước kế tiếp thật sự, chỉ dùng để lấy đích; mô hình không được nhìn thấy. |
| *G_q* | **Tập đích.** Với next: mọi sản phẩm trong *g_{t+1}*. Với strong: chỉ sản phẩm được thêm giỏ hoặc mua trong *g_{t+1}*. Truy vấn strong chỉ tồn tại khi tập này khác rỗng. |
| *L_q* | Top-20 mà mô hình trả về cho truy vấn *q*. |

**Luồng ví dụ trên slide (minh họa, không phải số thật)**

- Đầu vào: *g_1* là xem item_101, *g_2* là thêm giỏ item_205, *g_t* là xem item_305. Ba bước này gộp thành *P_q*.
- Mô hình trả về Top-20. Ba dòng trên slide là ba kiểu ứng viên:
  - item_410: **giống** sản phẩm vừa xem. Đây là kiểu ứng viên Session-KNN / GRU4Rec tìm ra.
  - item_205: **lặp lại** sản phẩm đã thêm giỏ trong phiên. Đây là kiểu đích lặp; 42,61% đích Test next thuộc loại này.
  - item_611: một **ứng viên hợp lệ tại t** bất kỳ.

**"Ứng viên hợp lệ tại t"**

Một sản phẩm được phép xuất hiện trong danh sách khi thỏa cả hai điều kiện:

1. Nằm trong từ vựng của dữ liệu huấn luyện.
2. `known_at ≤ t`: sự kiện đầu tiên hoặc bản ghi thuộc tính đầu tiên của nó có trước t.

Quy tắc này áp dụng cho cả ứng viên của mô hình lẫn danh sách bù Popularity. Nhóm **không** lọc theo `available = 0`.

**Cách sinh truy vấn**

- Một phiên có n bước sinh n − 1 truy vấn next, ứng với t = 1, …, n − 1. Chỉ giữ phiên có từ 2 bước trở lên.
- Truy vấn strong là các truy vấn next mà *g_{t+1}* có thêm giỏ hoặc mua.

**Slide 8 — Tiền xử lý & chống rò rỉ** · 40 giây · Mốc 4:15

- *Trên slide:* năm thẻ đánh số 1–5 nối bằng mũi tên; dòng nguyên tắc "tại mốc t chỉ dùng thông tin có trước t".

> Tiền xử lý gồm năm bước, theo một nguyên tắc: tại mốc t chỉ dùng thông tin có trước t.
> - Một, làm sạch log: bỏ bản ghi trùng, chuẩn hóa thời gian.
> - Hai, tạo phiên mới khi khách nghỉ quá 30 phút; các sự kiện cùng lúc gộp thành một bước.
> - Ba, chia Train, Validation, Test theo thứ tự thời gian, mỗi phiên nằm trọn trong một tập.
> - Bốn, thuộc tính sản phẩm chỉ đọc giá trị đã biết trước t.
> - Năm, giữ sản phẩm xuất hiện từ 5 lần trên Train; mỗi bước trong phiên tạo một truy vấn.
>
> Sau năm bước, dữ liệu đã sẵn sàng cho mọi mô hình: 2,76 triệu sự kiện sạch; 1,76 triệu phiên có thứ tự bước rõ ràng; ba tập tách biệt theo thời gian để học, chọn mô hình và chấm Test riêng; thuộc tính đúng tại mốc t; và một từ vựng chung 78.110 sản phẩm, 0% OOV, nên mọi mô hình cạnh tranh trên cùng không gian sản phẩm. Toàn bộ qua 36/36 kiểm tra tự động.
> *Chuyển ý:* Với dữ liệu này, bạn Minh sẽ trình bày các mô hình.

- *Số cần nhớ:* chia 80/10/10 theo phiên; bỏ 47 phiên vắt qua ranh giới; gộp 2.143 nhóm đồng thời; 78.110 item trong từ vựng; 0% OOV.
- *Nếu bị hỏi ngay:* "Vì sao không lọc hàng hết (`available = 0`)?" Thuộc tính này chỉ được chụp khoảng một lần mỗi tuần. Lọc theo nó sẽ loại oan 17–19% đích hợp lệ.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Luồng năm bước (đúng thứ tự trên slide)**

1. **Làm sạch log:**
   - bỏ bản ghi trùng hoàn toàn: 2.756.101 → 2.755.641 sự kiện;
   - đổi timestamp mili-giây sang thời gian chuẩn;
   - sắp xếp theo visitor rồi theo thời gian.
2. **Tạo phiên:**
   - hai sự kiện liên tiếp của cùng visitor cách nhau quá 30 phút thì tách phiên mới;
   - trong phiên, các sự kiện cùng timestamp gộp thành một bước *g* (có 2.143 nhóm như vậy).
3. **Chia theo thời gian:**
   - sắp phiên theo thời điểm, chia 80% đầu cho Train, 10% tiếp cho Validation, 10% cuối cho Test;
   - mỗi phiên nằm trọn trong một tập;
   - bỏ 47 phiên vắt qua ranh giới thời gian giữa hai tập, để tập trước không chứa sự kiện xảy ra sau khi tập sau bắt đầu.
4. **Thuộc tính as-of:**
   - với truy vấn tại t, đọc `categoryid` bằng **giá trị cập nhật mới nhất có timestamp ≤ t**;
   - `known_at` của sản phẩm là lần đầu nó được biết.
5. **Từ vựng và truy vấn:**
   - giữ sản phẩm có ít nhất 5 sự kiện **trên Train**, được 78.110 sản phẩm;
   - lọc sự kiện của cả ba tập theo từ vựng này rồi dựng lại các bước, nên Validation và Test có 0% OOV;
   - mỗi phiên tạo truy vấn tại từng t như ở slide 7.

**Dữ liệu đảm bảo gì sau năm bước (nói ở câu cuối)**

| Đảm bảo | Số | Mô hình nào cần |
| --- | --- | --- |
| Sự kiện sạch, đúng thứ tự thời gian | 2.755.641 sự kiện | Mọi mô hình |
| Phiên có thứ tự bước *g_t* | 1.761.675 phiên | Session-KNN, GRU4Rec (đọc chuỗi) |
| Ba tập tách theo thời gian | 80/10/10, bỏ 47 phiên vắt ranh giới | Học (Train), chọn mô hình (Val), chấm một lần (Test) |
| Thuộc tính as-of | `categoryid` tra tại t | Đặc trưng danh mục ở Tầng 2 |
| Từ vựng chung | 78.110 sản phẩm, 0% OOV | Mọi mô hình chấm trên cùng không gian; mọi đích đều gợi ý được |

**Hai nguồn rò rỉ đã chặn**

- **Rò rỉ theo thời gian:** dùng sự kiện hoặc thuộc tính có sau t. Chặn bằng bước 3 và bước 4, cộng với điều kiện `known_at ≤ t`.
- **Rò rỉ thống kê:** tính từ vựng hoặc độ phổ biến trên cả Validation và Test. Chặn bằng cách chỉ học các thống kê này trên tập huấn luyện. Khi chấm Test, tập huấn luyện là Train + Val.

**OOV (out-of-vocabulary):** sản phẩm không có trong từ vựng. Ở đây 0% vì đã lọc ở bước 5.

**Từ dữ liệu đến phương pháp** (dùng khi bị hỏi "xử lý dữ liệu thế nào để ra được các phương pháp"; chi tiết ở `docs/Data.md` mục 5)

| Quan sát từ dữ liệu (slide) | Xử lý | Dẫn tới quyết định phương pháp |
| --- | --- | --- |
| 71,16% visitor chỉ có 1 sự kiện (slide 6) | Cắt phiên 30 phút, không dựng hồ sơ người dùng | Gợi ý **theo phiên**; không dùng lọc cộng tác theo người dùng hay phân rã ma trận |
| 2.143 nhóm sự kiện cùng mili-giây | Gộp thành một bước *g_t* | GRU4Rec đọc theo bước; STAN/VSTAN tính vị trí theo bước; không tạo thứ tự giả |
| Dữ liệu có thứ tự thời gian | Chia 80/10/10 theo thời gian | Train học Tầng 1; Validation chọn cấu hình **và học Tầng 2**; Test chấm một lần |
| 65,8% sản phẩm có ≤ 5 tương tác, độ thưa 99,999% | Từ vựng ≥ 5 lần trên Train (78.110) | Ma trận thưa CSR cho KNN, embedding cho GRU4Rec; đúng giao thức công bố nên so được |
| ~42% đích là món đã xem trong phiên | **Giữ** món lặp trong tiền tố | Thêm nguồn ứng viên "sản phẩm trong tiền tố" và nhóm đặc trưng lặp lại ở Tầng 2 |
| Mua 0,81%, thêm giỏ 2,50% (slide 5) | Giữ nhãn hành vi từng sự kiện | Tách bài toán **strong**; thử hai cách dùng hành vi: trong Tầng 1 hoặc thành đặc trưng Tầng 2 |
| Thuộc tính đổi theo tuần | Tra as-of tại *t* | Đặc trưng danh mục ở Tầng 2 không nhìn trước tương lai |

**Mỗi mô hình nhận dữ liệu dạng nào:**
- Popularity: số sự kiện mỗi sản phẩm trên tập fit, nhân trọng số 1:2:1.
- Session-KNN: ma trận thưa phiên × sản phẩm, chỉ mục ngược sản phẩm → phiên, thời điểm kết thúc phiên, vị trí bước.
- GRU4Rec: chuỗi bước *g_t* của mỗi phiên dưới dạng chỉ số từ vựng (cửa sổ 51 bước); bản đa hành vi thêm mã hành vi.
- Reranker: tập ứng viên hợp nhất + 29 đặc trưng tính từ tiền tố, danh mục as-of, CoCartGraph xây trên tập fit; nhãn từ *g_{t+1}*.

---

### Phương pháp (4:15 – 7:55) — Vũ Hải Minh

**Slide 9 — Tổng quan phương pháp** · 35 giây · Mốc 4:50

- *Trên slide:* bảng bảy hàng, ba cột Mô hình · Ý tưởng chính · Vai trò; đọc từ trên xuống. Nguồn của từng mô hình **không** ghi trên slide mà nói trong lời.

> Nhóm dùng bảy mô hình thuộc bốn họ.
> - Popularity là mốc chuẩn trong Ludewig và Jannach 2018; trọng số hành vi 1 : 2 : 1 là phần nhóm thêm. Nó là mốc tối thiểu và bù danh sách khi thiếu ứng viên.
> - Họ Session-KNN có ba bản: SKNN của Jannach và Ludewig 2017, STAN của Garg và cộng sự 2019, VSTAN của Ludewig và cộng sự 2021. VSTAN là nguồn ứng viên Tầng 1.
> - GRU4Rec gốc theo Hidasi và cộng sự 2016, hàm mất mát BPR-max của Hidasi và Karatzoglou 2018, cấu hình theo bản cài đặt chuẩn của Hidasi và Czapp 2023; phần nhóm thêm là gộp các sự kiện cùng lúc thành một bước. Đây là nguồn ứng viên thứ hai.
> - GRU4Rec cộng embedding hành vi là mở rộng của nhóm, dùng làm đối chứng đo tác động hành vi ở Tầng 1.
> - Tầng 2 là LightGBM LambdaRank; ý tưởng đẩy sản phẩm lặp tham khảo Latifi 2021; kiến trúc hai tầng, 29 đặc trưng và CoCartGraph là phần nhóm đề xuất.
>
> So với đề cương giữa kỳ, nhóm bỏ ItemKNN vì Session-KNN dùng ngữ cảnh cả phiên nên tổng quát hơn.

- *Nếu bị hỏi ngay:* "Phần nào là của nhóm?" Ba phần mở rộng: trọng số hành vi cho Popularity, GRU4Rec + embedding hành vi, và kiến trúc hai tầng với 29 đặc trưng, CoCartGraph.
- *Nếu bị hỏi ngay:* "Mỗi mô hình đóng góp bao nhiêu?" Phần lớn nhất là hợp ứng viên rồi xếp hạng lại: +0,0342 NDCG@20 ở next so với GRU4Rec, +0,0301 ở strong so với VSTAN; đặc trưng hành vi thêm +0,0026 và +0,0086. Bảng đầy đủ ở phần giải thích dưới và câu 15 Phần B.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Luồng tổng thể:** tiền tố → Tầng 1 (truy hồi, VSTAN + GRU4Rec gốc) → Tầng 2 (Reranker) → lọc & bù → Top-20. Popularity đứng ngoài, chỉ làm mốc và bù danh sách.

**Nguồn của từng mô hình (cột đã bỏ khỏi slide, nói trong lời)**

| Mô hình | Nguồn | Phần nhóm mở rộng | Vai trò |
| --- | --- | --- | --- |
| Popularity | Mốc chuẩn trong Ludewig & Jannach 2018 [1] | Trọng số `1:2:1` (xem : giỏ : mua) | Mốc tối thiểu. **Bù (fallback):** khi một mô hình trả về dưới 20 ứng viên hợp lệ, phần thiếu lấy từ Top Popularity hợp lệ (quét Top-2000). |
| SKNN | Jannach & Ludewig 2017 [5] | — | Bản cơ sở họ KNN (slide 10). |
| STAN | Garg et al. 2019 [6] | — | Bước trung gian. |
| VSTAN | Ludewig et al. 2021 [2] | — | Tầng 1, nguồn ứng viên thứ nhất (Top-100). |
| GRU4Rec gốc | Hidasi et al. 2016 [7]; BPR-max: Hidasi & Karatzoglou 2018 [8]; cấu hình: Hidasi & Czapp 2023 [3] | Gộp sự kiện đồng thời thành một bước *g_t* | Tầng 1, nguồn ứng viên thứ hai (Top-100) (slide 11). |
| GRU4Rec + emb hành vi | — | **Mở rộng đề xuất** toàn phần | Đối chứng đo tác động hành vi ở Tầng 1 (slide 12). |
| LightGBM Reranker | LightGBM [9]; ý tưởng đẩy item lặp từ Latifi 2021 [4] | Hai tầng, 29 đặc trưng, CoCartGraph | Tầng 2, chọn Top-20 cuối cùng (slide 13). |

- **Truy hồi (retrieval):** từ khoảng 78 nghìn sản phẩm, rút còn khoảng 150 ứng viên. Bước này nhanh nhưng thô.
- **Xếp hạng lại (reranking):** dùng nhiều đặc trưng để sắp lại khoảng 150 ứng viên đó. Bước này chậm hơn nhưng chính xác hơn.
**Mỗi thành phần đóng góp bao nhiêu (Test, NDCG@20; cộng dần từ trên xuống)**

| Thành phần | next | strong | Đóng góp | Làm được gì |
| --- | ---: | ---: | --- | --- |
| Popularity | 0,0054 | 0,0087 | Mốc tối thiểu | Gợi ý chung gần như vô dụng; chỉ để bù |
| Luật giỏ hàng | — | 0,2618 | Mốc luật | Nhắc món đã thêm giỏ chưa mua |
| VSTAN | 0,4360 | 0,7877 | +0,43 so với Popularity | Mạnh nhất ở strong và phiên dài; fallback 15,49% |
| GRU4Rec gốc | 0,4456 | 0,7445 | +0,0096 so với VSTAN (next) | Chấm mọi sản phẩm, fallback 0%; mạnh ở phiên ngắn |
| Hai tầng, 13 đặc trưng | 0,4798 | 0,8178 | **+0,0342** (next, so với GRU4Rec); **+0,0301** (strong, so với VSTAN) | Hợp ba nguồn và học cách xếp lại: phần đóng góp lớn nhất |
| + 16 đặc trưng hành vi | **0,4824** | **0,8264** | +0,0026; +0,0086 | Biết món đang trong giỏ, món hay mua kèm |
| Hành vi đưa vào Tầng 1 (đối chứng) | 0,4450 | 0,7377 | −0,0006; −0,0068 | Không giúp, nên hành vi chỉ dùng ở Tầng 2 |

- Chưa có thí nghiệm Tầng 2 với **một** nguồn ứng viên, nên không tách được đóng góp riêng của VSTAN hay GRU4Rec bên trong Tầng 2. Nếu bị hỏi, nói thẳng điều này.

- **Vì sao bỏ ItemKNN:** ItemKNN chỉ nhìn sản phẩm cuối. Session-KNN nhìn cả tiền tố, và khi trọng số vị trí của STAN dồn gần hết về bước cuối thì nó gần giống ItemKNN. Vì vậy Session-KNN bao trùm ItemKNN.

**Slide 10 — Session-KNN: SKNN → STAN → VSTAN** · 55 giây · Mốc 5:45

- *Trên slide:* công thức score chung ở trên cùng; rồi lần lượt ba cột SKNN → STAN → VSTAN, mỗi cột chỉ vào công thức của cột đó.

> Ba mô hình có chung một khung. Tìm k phiên Train giống tiền tố nhất, gọi là láng giềng. Điểm của một sản phẩm bằng tổng độ giống của các phiên láng giềng có chứa nó. Mỗi bước phát triển chỉ thêm một loại trọng số vào khung này.
> SKNN là bản cơ sở. Độ giống là cosine giữa tập sản phẩm của tiền tố và của phiên cũ. Mọi sản phẩm, mọi phiên đều nặng như nhau, nên sản phẩm đầu phiên nặng như sản phẩm vừa xem, và phiên bốn tháng trước nặng như phiên hôm qua.
> STAN thêm ba trọng số suy giảm theo thời gian:
> - sản phẩm càng gần bước cuối càng nặng;
> - phiên láng giềng càng mới càng nặng;
> - trong phiên láng giềng, sản phẩm càng gần điểm khớp càng được ưu tiên.
>
> VSTAN giữ ba trọng số đó và thêm IDF. Sản phẩm xuất hiện trong quá nhiều phiên mang ít thông tin, nên bị giảm trọng số, cả khi tính độ giống lẫn khi cộng điểm. VSTAN là nguồn ứng viên Session-KNN của Tầng 1.

- *Số cần nhớ (chỉ nói nếu được hỏi):* k = 200; xét 500 phiên gần nhất; λ₁ = 1, λ₂ = 30 ngày, λ₃ = 0,25; λ_IDF = 1.
- *Nếu bị hỏi ngay:* "VSTAN có dùng trọng số hành vi không?" Có thử 1:2:5 và 1:5:10, nhưng điểm Validation giảm nhẹ, nên chốt trọng số đều.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Bảng ký hiệu**

| Ký hiệu | Ý nghĩa | Giá trị chọn |
| --- | --- | --- |
| *j* | Sản phẩm ứng viên đang được chấm điểm | |
| *P_q* | Tiền tố của truy vấn *q*. Chỉ xét 50 bước gần nhất; các bước cũ hơn có trọng số gần 0. | |
| *s* | Một phiên đã lưu trong dữ liệu huấn luyện. Chỉ lưu phiên có ít nhất 2 sản phẩm khác nhau. | |
| *N_k(P_q)* | *k* phiên có sim lớn nhất, gọi là các **láng giềng** | k = 200 |
| *sim(P_q, s)* | Độ giống giữa tiền tố và phiên *s* | |
| *1[j ∈ s]* | Hàm chỉ thị: bằng 1 nếu phiên *s* chứa *j*, bằng 0 nếu không | |
| *I(P_q), I(s)* | Tập sản phẩm phân biệt của tiền tố và của phiên. *\|·\|* là số phần tử. | |
| *d_i* | Khoảng cách tính bằng số bước từ lần xuất hiện **gần nhất** của *i* đến bước cuối *g_t*. Sản phẩm ở *g_t* có d = 0. | |
| *w(i)* | Trọng số của *i* trong tiền tố | λ₁ = 1 |
| *t_q* | Thời điểm truy vấn, tức timestamp của *g_t* | |
| *t_s* | Thời điểm **kết thúc** phiên *s* | λ₂ = 30 ngày |
| *m* | **Điểm khớp:** sản phẩm chung giữa *P_q* và *s* có *d* nhỏ nhất, tức gần bước cuối nhất | |
| *p_s(j), p_s(m)* | Vị trí (chỉ số bước) của *j* và *m* bên trong phiên *s* | λ₃ = 0,25 |
| *N* | Số phiên đã lưu | |
| *df(i)* | Số phiên chứa *i* | |
| *idf(i) = log N/df(i)* | log tự nhiên. Sản phẩm càng hiếm thì idf càng lớn. Có số mũ λ_IDF. | λ_IDF = 1 |

**Luồng chấm một truy vấn (VSTAN; SKNN và STAN là trường hợp riêng)**

1. **Vector tiền tố:** mỗi sản phẩm phân biệt *i* trong *P_q* nhận một trọng số.
   - SKNN: w(i) = 1.
   - STAN và VSTAN: w(i) = e^(−d_i/λ₁).
   - Sản phẩm lặp nhiều lần thì lấy *d* nhỏ nhất.
2. **Gom láng giềng tiềm năng:** với mỗi *i*, lấy 500 phiên **gần đây nhất** (theo thời điểm kết thúc) có chứa *i*, rồi hợp tất cả lại.
3. **Tính độ giống:** sim = Σ_{i chung} w(i) · idf(i)^λ_IDF / (‖w‖ · √|I(s)|), với ‖w‖ = √(Σ w(i)²).
   - SKNN có w = 1 và không có idf, nên ‖w‖ = √|I(P_q)|. Công thức trở thành đúng công thức cosine trên slide.
   - STAN và VSTAN nhân thêm e^(−(t_q − t_s)/λ₂).
4. **Chọn láng giềng:** giữ k = 200 phiên có sim lớn nhất, đó là *N_k(P_q)*.
5. **Cộng điểm:** với mỗi *s* ∈ *N_k* và mỗi *j* ∈ *s*, cộng thêm vào score(j) lượng: sim(P_q, s) × [STAN] e^(−|p_s(j) − p_s(m)|/λ₃) × [VSTAN] idf(j)^λ_IDF.
   - Hạng tử *1[j ∈ s]* trên slide đã nằm sẵn trong phép lặp "mọi *j* ∈ *s*".
   - Trong mã nguồn, hạng tử này là trọng số hành vi *w_b(j, s)*. Với cấu hình đều đã chọn, *w_b(j, s)* = 1, nên trùng với công thức trên slide.
6. **Lọc và cắt danh sách:** lọc ứng viên hợp lệ tại t, sắp theo điểm giảm dần.
   - Lấy Top-100 làm nguồn cho Tầng 2, hoặc Top-20 khi đánh giá riêng VSTAN.
   - Nếu thiếu thì bù bằng Popularity.
   - Sản phẩm đã có trong tiền tố **không bị loại**, nên vẫn có thể được gợi ý lại.

**Ví dụ số (đọc nếu được hỏi "công thức chạy thế nào")**

- **Tiền tố:** *A* ở *g_1*, *B* ở *g_2*, *C* ở *g_3* (bước cuối), nên d = 2, 1, 0. Phiên láng giềng *s* = (B, C, D, E) ở các vị trí 1, 2, 3, 4, kết thúc 3 ngày trước *t_q*.
- **SKNN:** có 2 sản phẩm chung, nên sim = 2 / √(3 · 4) = **0,577**. Mỗi sản phẩm B, C, D, E của *s* đều được cộng 0,577.
- **STAN:**
  - w = (e⁻², e⁻¹, e⁰) = (0,135; 0,368; 1), nên ‖w‖ = 1,074.
  - sim = (0,368 + 1) / (1,074 · √4) = 0,637. Nhân hệ số thời gian e^(−3/30) = 0,905, được **0,576**.
  - Điểm khớp *m* = C (d = 0), vị trí 2.
  - C cách m 0 bước nên nhận hệ số e⁰ = 1, được cộng 0,576.
  - D cách 1 bước nên nhận hệ số e^(−1/0,25) = e⁻⁴ = 0,018, được cộng 0,0105.
  - E cách 2 bước nên nhận hệ số e⁻⁸ ≈ 0,0003, gần như không được cộng gì.
- **VSTAN:** nhân thêm idf.
  - Sản phẩm có mặt trong 1% số phiên có idf = ln 100 ≈ 4,6.
  - Sản phẩm có mặt trong 50% số phiên có idf = ln 2 ≈ 0,69.
  - Vậy sản phẩm phổ biến bị giảm khoảng 6,7 lần so với sản phẩm hiếm. IDF áp dụng **hai lần**: một lần trong sim (cho sản phẩm chung) và một lần khi cộng điểm (cho *j*).

**Đọc các tham số đã chọn**

- **λ₁ = 1:** bước trước cuối còn 0,37 trọng số, cách 2 bước còn 0,14, cách 5 bước còn 0,007. Ý định gần như chỉ do vài bước cuối quyết định.
- **λ₂ = 30 ngày:** phiên cũ 7 ngày còn 0,79, cũ 30 ngày còn 0,37, cũ 90 ngày còn 0,05.
- **λ₃ = 0,25:** rất nhỏ. Điểm dồn vào chính sản phẩm khớp, tức sản phẩm lặp, và các sản phẩm sát cạnh nó. Điều này phù hợp với dữ liệu có nhiều đích lặp.
- **Cách chọn:** dùng lưới trên Validation, gồm λ₁ ∈ {0,5; 1; 2}, λ₂ ∈ {7; 30 ngày}, λ₃ ∈ {0,25; 0,5; 1}, λ_IDF ∈ {0,25; 0,5; 1; 2}. λ₂ và λ₃ nằm ở biên của lưới; nếu được hỏi thì thừa nhận đây là điểm có thể mở rộng lưới.

**Slide 11 — GRU4Rec gốc (BPR-max)** · 30 giây · Mốc 6:15

- *Trên slide:* dòng năm khối 01 → 05; khung "Hàm mất mát: BPR-max" ở dưới (công thức bên trái, ba ghi chú bên phải).

> GRU4Rec gốc chỉ đọc sản phẩm. Ở mỗi bước g_t, đầu vào là trung bình embedding các sản phẩm trong nhóm. Một lớp GRU 224 chiều cập nhật trạng thái ẩn h_t, tóm tắt "khách đang tìm gì". Điểm của mỗi sản phẩm là tích vô hướng giữa h_t và vector sản phẩm. Bảng embedding này dùng chung cho đầu vào và đầu ra. Vì chấm toàn bộ danh mục nên GRU4Rec không bao giờ thiếu ứng viên.
> Mô hình học bằng hàm mất mát BPR-max: mỗi bước so đích với 2.048 mẫu âm lấy theo độ phổ biến, và mẫu âm nào đang được chấm điểm cao, tức dễ nhầm với đích, thì bị phạt nặng hơn.

- *Số cần nhớ:* h = 224; batch 80; 2.048 mẫu âm; dropout embedding 0,5; lr 0,002; 3 epoch; seed 2026.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Bảng ký hiệu**

| Ký hiệu | Ý nghĩa |
| --- | --- |
| *g_t* | Nhóm mốc thứ t. Bản gốc chỉ đọc **sản phẩm** trong nhóm, bỏ qua loại hành vi. |
| *E* ∈ ℝ^(78.112 × 224) | Bảng embedding: mỗi hàng là một vector 224 chiều. Có 78.110 sản phẩm, cộng hai hàng đặc biệt PAD và UNK. |
| *e_v* (= *E_v*) | Vector của sản phẩm *v*, được học cùng toàn mạng (**end-to-end**). |
| *x_t* | Đầu vào ở bước t: trung bình *e_i* với *i* ∈ *g_t* (công thức ở slide 12). |
| *h_t* ∈ ℝ^224 | Trạng thái ẩn sau bước t, là bản tóm tắt "khách đang tìm gì". |
| *h_0 = 0* | Đầu mỗi phiên, trạng thái được đặt lại bằng 0, nên không mang thông tin từ phiên khác. |
| *GRU(x_t, h_{t−1})* | Một lớp GRU, xem công thức chi tiết ngay dưới bảng. |
| *r̂_v = h_t · e_v + b_v* | Điểm của sản phẩm *v*: tích vô hướng giữa *h_t* và *e_v*, cộng bias *b_v* riêng của sản phẩm. Cả hai vector cùng nằm trong ℝ^224, nên tích vô hướng tính được. |
| **Weight tying / constrained embedding** | Dùng **cùng** bảng *E* ở đầu vào (khối 02) và đầu ra (khối 04), không có ma trận chiếu riêng. Ít tham số hơn, và sản phẩm hay đi cùng nhau sẽ có vector gần nhau. |

**Công thức GRU** (cổng cập nhật *z_t*, cổng đặt lại *r_t*, theo PyTorch):

- z_t = σ(W_z x_t + U_z h_{t−1})
- r_t = σ(W_r x_t + U_r h_{t−1})
- h̃_t = tanh(W x_t + r_t ⊙ (U h_{t−1}))
- h_t = (1 − z_t) ⊙ h̃_t + z_t ⊙ h_{t−1}

Cổng *z_t* quyết định giữ bao nhiêu trí nhớ cũ, cổng *r_t* quyết định quên bao nhiêu khi tạo nội dung mới.

**Luồng 01 → 05 khi suy luận (gợi ý cho một truy vấn)**

1. **01 – Đầu vào:** đọc *g_1 → … → g_t*, bắt đầu từ *h_0 = 0*. Khi suy luận luôn đọc **toàn bộ** tiền tố.
2. **02 – Bảng E:** mỗi bước, tra vector các sản phẩm trong *g_t* rồi lấy trung bình, được *x_t*.
3. **03 – GRU:** cập nhật *h_t = GRU(x_t, h_{t−1})*.
4. **04 – Chấm điểm:** tính *r̂_v* cho **mọi** sản phẩm *v* bằng phép nhân *h_t* với *E*ᵀ cộng *b*. PAD và UNK bị đặt điểm −∞.
5. **05 – Đầu ra:** lọc sản phẩm hợp lệ tại t, lấy Top-100 cho Tầng 2 (hoặc Top-20 khi đánh giá riêng), để dự đoán *g_{t+1}*. Vì chấm cả danh mục nên GRU4Rec có 0% fallback.

**Luồng khi huấn luyện**

- **Dữ liệu vào:**
  - phiên Train được cắt thành cửa sổ dài tối đa 51 bước, hai cửa sổ liền nhau chồng 1 bước;
  - mỗi batch gồm 80 cửa sổ;
  - tại mỗi bước t, đích là các sản phẩm của *g_{t+1}*, mỗi đích nhận nhãn 1/|G|.
- **Tập ứng viên của hàm mất mát:**
  - gồm đích của cả batch (mẫu âm "trong batch") cộng **2.048 mẫu âm dùng chung**;
  - mẫu âm được rút với xác suất q_j ∝ pop(j)^0,5, nên sản phẩm phổ biến bị rút nhiều hơn, nhưng đã được làm dịu bởi số mũ 0,5;
  - mẫu âm trùng với đích thì được coi là đích.
- **Thiết lập học:**
  - dropout 0,5 trên embedding đầu vào và 0,05 ở đầu ra;
  - Adam, lr 0,002;
  - 3 epoch, dừng sớm theo NDCG@20 trên Validation, seed 2026.

**Hàm mất mát BPR-max**

- *σ(x) = 1/(1 + e^(−x))*. *σ(r̂_i − r̂_j)* là "xác suất" đích *i* được xếp trên mẫu âm *j*.
- ***s_j*** = softmax điểm của các **mẫu âm**: s_j = e^(r̂_j) / Σ_k e^(r̂_k), lấy trên mẫu âm.
  - Mẫu âm có điểm cao, tức dễ bị nhầm với đích, có *s_j* lớn, nên hàm mất mát tập trung vào nó.
  - Ví dụ hai mẫu âm có điểm 1,5 và −1 thì s = (0,92; 0,08): gần như toàn bộ hàm mất mát đến từ mẫu âm khó.
- **λ Σ s_j r̂_j²**, với λ = `bpreg` = 1,0: điều chuẩn kéo điểm của các mẫu âm khó về 0, tránh điểm bị phình lớn.
- Theo cài đặt chuẩn, điểm được đưa qua ELU(0,5) trước khi tính hàm mất mát.
- **Vì sao BPR-max:** với 78 nghìn sản phẩm, đa số mẫu âm rất dễ phân biệt. BPR-max dồn tín hiệu học vào số ít mẫu âm khó, đúng cách tác giả GRU4Rec khuyến nghị (Hidasi & Karatzoglou 2018; Hidasi & Czapp 2023).
- **Kết quả:** trên Validation, GRU4Rec gốc với BPR-max đạt NDCG@20 0,4574, cao nhất Tầng 1 (slide 16).

**Slide 12 — GRU4Rec gốc → GRU4Rec đa hành vi** · 40 giây · Mốc 6:55

- *Trên slide:* sơ đồ gốc bên trái; hai dòng luồng bên phải (gru4rec_item ở trên, gru4rec ở dưới); dòng "Hai mô hình giống hệt nhau, chỉ khác vector đầu vào" ở trên.

> Để đo tác động của hành vi khi đưa thẳng vào Tầng 1, nhóm mở rộng GRU4Rec thành bản đa hành vi. Bản gốc, gru4rec_item, lấy trung bình embedding sản phẩm làm đầu vào x_t. Bản đa hành vi, gru4rec, cộng thêm trung bình embedding các loại hành vi có trong bước đó, lấy từ một bảng B nhỏ gồm ba vector cho xem, thêm giỏ và mua, tức chỉ thêm 672 tham số.
> Ngoài điểm này, hai mô hình giống hệt nhau: cùng BPR-max, 224 chiều, 2.048 mẫu âm, 3 epoch, cùng seed. Đầu ra vẫn chấm sản phẩm bằng bảng E dùng chung. Vì vậy chênh lệch giữa hai mô hình đo đúng tác động của hành vi ở Tầng 1.

- *Nếu bị hỏi ngay:* "Sao bản đa hành vi không cộng hành vi vào từng sản phẩm?" Hành vi được cộng ở mức bước để giữ bảng E dùng chung cho đầu ra; bản gốc và bản đa hành vi vẫn chấm điểm trên cùng không gian sản phẩm.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Bảng ký hiệu**

| Ký hiệu | Ý nghĩa |
| --- | --- |
| *\|g_t\|* | Số sản phẩm trong nhóm mốc *g_t*. |
| *Σ_{i∈g_t} E_i / \|g_t\|* | Trung bình embedding sản phẩm của bước, giống hệt bản gốc. |
| *B_t* | Tập các loại hành vi **phân biệt** có trong *g_t*, gồm một hoặc nhiều trong {view, addtocart, transaction}. Nên \|B_t\| ∈ {1, 2, 3}. |
| *B_b* | Vector 224 chiều của hành vi *b*. Bảng *B* ∈ ℝ^(3×224) có 3 × 224 = **672 tham số**. |
| *E ⊕ B* | "Cộng hai trung bình": trung bình sản phẩm cộng trung bình hành vi, cho ra một vector 224 chiều. |
| *h_tᵀE_v + b_v* | Đầu ra như bản gốc: hai bản cùng chấm sản phẩm bằng bảng *E*. |

**Ví dụ**

- Giả sử *g_t* = {xem A, thêm giỏ C}.
- Bản gốc: x_t = (E_A + E_C) / 2.
- Bản đa hành vi: x_t = (E_A + E_C) / 2 + (B_view + B_addtocart) / 2.
- Hành vi được cộng **ở mức bước**, không gắn riêng vào từng sản phẩm.

**Hai dòng luồng bên phải**

- Dòng trên: Item → Bảng E → GRU → Chấm điểm → Top-100.
- Dòng dưới: giống hệt dòng trên, chỉ khác khối đầu vào: "Item + hành vi" và "E ⊕ B".
- **Thiết kế có kiểm soát:** mọi thứ khác giữ cố định, gồm BPR-max, h = 224, 2.048 mẫu âm, 3 epoch, seed 2026, cùng lưới tinh chỉnh. Vì vậy chênh lệch giữa hai bản là tác động của riêng hành vi ở Tầng 1.

**Sơ đồ bên trái (Hidasi và cộng sự, 2016)**

- Luồng của sơ đồ: input 1-of-N → Embedding → các lớp GRU → Feedforward → điểm cho mọi item.
- Bản của nhóm có 1 lớp GRU và **không có** lớp feedforward riêng, vì chấm điểm bằng chính bảng *E* (constrained embedding).

**Slide 13 — Tầng 2: Reranker LightGBM** · 60 giây · Mốc 7:55

- *Trên slide:* đi từ trái sang phải: ba nguồn ứng viên → sáu nhóm đặc trưng → LambdaRank → Top-20; rồi hai thẻ ở dưới.

> Tầng 2 nhận ứng viên từ ba nguồn của Tầng 1: Top-100 của VSTAN, Top-100 của GRU4Rec gốc, và các sản phẩm đã có trong tiền tố, trung bình khoảng 150 ứng viên mỗi truy vấn. Mỗi cặp truy vấn – ứng viên được mô tả bằng sáu nhóm đặc trưng:
> - điểm và hạng ở Tầng 1;
> - mức lặp lại trong phiên;
> - danh mục;
> - ngữ cảnh phiên;
> - độ phổ biến;
> - nhóm hành vi gồm số lần xem, thêm giỏ, mua và đồ thị đồng thêm giỏ CoCartGraph.
>
> LightGBM LambdaRank chấm điểm từng ứng viên. Khi học, cặp nào xếp sai thứ tự bị phạt theo mức NDCG@20 giảm đi, nên mô hình tối ưu trực tiếp chỉ số chính. Mỗi bài toán next và strong có một mô hình riêng.
> Để đo tác động của hành vi ở Tầng 2, có hai cấu hình: no_behavior gồm 13 đặc trưng không có hành vi, và behavior_features thêm 16 đặc trưng hành vi, tổng 29. Hai nguồn Tầng 1 không dùng hành vi, nên chênh lệch chỉ do đặc trưng.
> Để tránh rò rỉ, Tầng 1 học trên Train; Reranker học trên Validation, chia 2 fold theo phiên. Khi chấm Test, Tầng 1 học lại trên Train cộng Validation.
> *Chuyển ý:* Phần đánh giá và kết quả do bạn Vinh trình bày.

- *Số cần nhớ:* 148,1 ứng viên / truy vấn ở next, 156,8 ở strong. Độ phủ đích trong tập ứng viên là 78,46% ở next và 92,69% ở strong, đây là trần của HR@20.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Luồng một truy vấn (trái sang phải)**

1. **Ứng viên:** C_q = Top-100 VSTAN ∪ Top-100 GRU4Rec gốc ∪ các sản phẩm trong *P_q*.
   - Sản phẩm trùng giữa các nguồn được gộp lại.
   - |C_q| trung bình là 148,1 ở next và 156,8 ở strong.
   - **Độ phủ** = tỷ lệ truy vấn có ít nhất một đích nằm trong C_q: 78,46% ở next, 92,69% ở strong. Reranker chỉ sắp lại C_q, nên HR@20 không thể vượt độ phủ.
2. **Đặc trưng** của từng cặp (q, j), chia theo nhóm trên slide:

| Nhóm | Số | Đặc trưng | Cấu hình |
| --- | ---: | --- | --- |
| Điểm & hạng Tầng 1 | 5 | `vstan_rank`, `vstan_score_gap`, `gru_rank`, `gru_score_gap`, `n_lists` | cả hai |
| Lặp lại trong phiên | 4 | `in_prefix`, `prefix_count`, `prefix_last_distance`, `in_last_group` | cả hai |
| Độ phổ biến | 1 | `pop_all` | cả hai |
| Danh mục | 1 | `same_category_as_last`: cùng danh mục (as-of t) với bước cuối | cả hai |
| Ngữ cảnh phiên | 2 | `prefix_len_groups`, `prefix_items` | cả hai |
| **Hành vi** | 16 | Số lần xem / thêm giỏ / mua của *j* trong tiền tố; khoảng cách tới lần thêm giỏ hoặc mua gần nhất; `carted_not_bought`; tổng số thêm giỏ và mua của phiên; cùng danh mục với sản phẩm trong giỏ; hai điểm CoCartGraph; phổ biến theo từng hành vi; tỷ lệ thêm giỏ và tỷ lệ mua của sản phẩm | chỉ `behavior_features` |

   Tổng cộng `no_behavior` có 5 nhóm, 13 đặc trưng; `behavior_features` có thêm nhóm hành vi, 13 + 16 = 29 đặc trưng.

   - **rank:** hạng của *j* trong danh sách của nguồn; nếu không có trong danh sách thì bằng 101.
   - **score_gap** = điểm của *j* trừ điểm cao nhất của nguồn đó trong truy vấn, nên luôn ≤ 0. Đặc trưng này không phụ thuộc thang điểm. Khi Tầng 1 học lại trên Train + Val để chấm Test, thang điểm thay đổi nhưng `score_gap` vẫn cùng ý nghĩa.
   - **n_lists:** số nguồn có liệt kê *j*.
   - **CoCartGraph:** đồ thị sản phẩm – sản phẩm. Trọng số cạnh (a, b) = log(1 + số phiên mà a và b cùng được thêm giỏ hoặc mua), chỉ xây trên dữ liệu huấn luyện. Điểm của *j* là tổng trọng số cạnh từ các sản phẩm trong tiền tố tới *j*: một điểm tính từ sản phẩm đã thêm giỏ hoặc mua, một điểm tính từ sản phẩm đã xem.
3. **LightGBM LambdaRank:** chấm f(x_qj), là tổng đầu ra của các cây.
   - **Nhãn:** y = 1 nếu *j* ∈ *G_q*, ngược lại y = 0.
   - Với mỗi cặp (i, j) trong cùng truy vấn mà y_i > y_j, gradient có dạng λ_ij = −σ / (1 + e^(σ(f_i − f_j))) · |ΔNDCG@20_ij|.
     - *ΔNDCG@20_ij* là mức NDCG@20 thay đổi nếu đổi chỗ *i* và *j* trong danh sách hiện tại.
     - Cặp xếp sai ở gần đầu danh sách bị phạt mạnh. Cặp nằm ngoài Top-20 gần như không bị phạt.
     - Đây là ý "cặp xếp sai thứ tự bị phạt theo mức giảm NDCG@20" trên slide.
4. **Top-20:** sắp C_q theo f giảm dần và lấy 20 sản phẩm đầu. Next và strong có hai mô hình riêng.

**Huấn luyện không rò rỉ (thẻ dưới bên phải)**

1. Tầng 1 học trên **Train**, rồi sinh ứng viên và đặc trưng cho các truy vấn **Validation**. Reranker không bao giờ học trên truy vấn mà Tầng 1 đã thấy; nếu học vậy, điểm Tầng 1 sẽ "đẹp giả" và Reranker tin quá mức.
2. Chỉ giữ truy vấn có ít nhất một đích trong C_q. Mỗi truy vấn giữ mọi mẫu dương và lấy 60 mẫu âm để học (giới hạn bộ nhớ). Khi chấm thì chấm **mọi** ứng viên.
3. **2-fold OOF theo phiên:**
   - chia phiên Validation thành hai phần A và B;
   - học trên A (dừng sớm trên 1/8 số phiên của A), chấm B; rồi đổi vai;
   - như vậy mọi truy vấn Validation có điểm "ngoài fold", dùng để chọn cấu hình: NDCG@20 OOF đạt 0,4952 ở next và 0,8370 ở strong.
4. **Mô hình cuối:** học trên 100% Validation, với số cây bằng trung bình hai vòng lặp tốt nhất của hai fold.
5. **Test:** Tầng 1 học lại trên Train + Val, sinh ứng viên và đặc trưng cho Test, chấm bằng mô hình cuối, lấy Top-20.

**Hai cấu hình (thẻ dưới bên trái):** dùng cùng nguồn ứng viên. VSTAN dùng trọng số hành vi đều, GRU4Rec là bản chỉ đọc sản phẩm, nên ứng viên không chứa tín hiệu hành vi. Hai cấu hình chỉ khác nhóm đặc trưng hành vi, nên chênh lệch giữa chúng là tác động của đặc trưng hành vi.

---

### Thiết lập đánh giá và Validation (7:55 – 9:35) — Lê Thành Vinh

**Slide 14 — Bộ chỉ số đánh giá** · 35 giây · Mốc 8:30

- *Trên slide:* ba thẻ chỉ số HR, MRR, NDCG (công thức + một dòng giải thích); bảng "Điểm một truy vấn nhận được theo hạng của đích" ở dưới; ô "MRR ≤ NDCG ≤ HR" bên phải bảng.

> Mọi mô hình được chấm bằng ba chỉ số tại K = 20, tính trên từng truy vấn rồi lấy trung bình.
> - HR@20 hỏi có ít nhất một đích lọt Top-20 không.
> - MRR@20 là nghịch đảo hạng của đích trúng đầu tiên, trượt thì bằng 0.
> - NDCG@20 là chỉ số chính: đích ở hạng r được 1 chia log₂(r + 1), rồi chia cho điểm khi xếp hoàn hảo để về khoảng 0 đến 1.
>
> Bảng dưới cho thấy cùng một đích được bao nhiêu điểm theo hạng: HR không phân biệt hạng, MRR giảm rất nhanh, NDCG giảm chậm hơn nhưng vẫn thưởng hạng cao. Vì vậy luôn có MRR ≤ NDCG ≤ HR, và nhóm dùng NDCG@20 để chọn mô hình và làm mục tiêu cho LambdaRank.
>
> Bài toán next có 75.975 truy vấn Validation và 70.270 Test; strong có 7.488 và 6.314. Mọi mô hình được chấm trên cùng tập truy vấn, nên chênh lệch NDCG@20 phản ánh trực tiếp khác biệt giữa các mô hình.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Bảng ký hiệu**

| Ký hiệu | Ý nghĩa |
| --- | --- |
| *L_q* | Danh sách Top-20 của mô hình cho truy vấn *q*. *L_{q,r}* là sản phẩm ở hạng *r*, với r = 1…20. |
| *G_q* | Tập đích của truy vấn (slide 7). 99,8% truy vấn Test có \|G_q\| = 1. |
| *1[·]* | Hàm chỉ thị: bằng 1 nếu mệnh đề đúng, 0 nếu sai. |
| *\|L_q ∩ G_q\|* | Số đích nằm trong Top-20. |
| *rank_q* | Hạng của đích **trúng đầu tiên** trong *L_q*. Nếu không trúng thì MRR = 0. |
| *DCG* | Tổng điểm của các vị trí trúng, mỗi vị trí *r* được 1/log₂(r + 1). |
| *IDCG* | DCG của danh sách hoàn hảo, tức mọi đích đứng đầu: Σ_{r=1}^{min(\|G_q\|, 20)} 1/log₂(r + 1). Khi \|G_q\| = 1 thì IDCG = 1, nên NDCG = 1/log₂(rank + 1). |

**Lấy trung bình:** chỉ số cuối = (1/|Q|) · Σ_q chỉ số(q), với |Q| = 70.270 (next) hoặc 6.314 (strong) trên Test. Mỗi truy vấn có trọng số như nhau.

**Ví dụ (không có trên slide, dùng nếu được hỏi)** — một đích, nằm ở hạng 3: HR = 1, MRR = 1/3 ≈ 0,333, NDCG = 1/log₂4 = 0,5.

**Vì sao bỏ Recall@20 khỏi slide:** Recall = |L_q ∩ G_q| / |G_q|, tức tỷ lệ đích tìm thấy. Vì 99,8% truy vấn Test chỉ có một đích nên Recall gần như trùng HR (next: 0,6641 so với 0,6643). Số Recall vẫn có trong `metrics.json` và Phần C.

**Ví dụ có hai đích** (dùng khi bị hỏi Recall khác HR thế nào): G_q = {a, b}, *a* ở hạng 3, *b* ngoài Top-20.

- HR = 1.
- Recall = 1/2.
- MRR = 1/3.
- DCG = 0,5, IDCG = 1 + 1/log₂3 = 1,631, nên NDCG = 0,307.

**So sánh mức thưởng theo hạng** (bảng dưới của slide, làm tròn 2 chữ số)

| Hạng r | 1 | 2 | 3 | 5 | 10 | 20 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| MRR = 1/r | 1 | 0,5 | 0,333 | 0,2 | 0,1 | 0,05 |
| NDCG = 1/log₂(r+1) | 1 | 0,631 | 0,5 | 0,387 | 0,289 | 0,228 |

- NDCG giảm chậm hơn MRR.
- Với một đích, luôn có **MRR ≤ NDCG ≤ HR**. Vì vậy trên mọi biểu đồ, cột NDCG nằm giữa cột MRR và cột HR.

**Mẫu số và cách so sánh** (nói miệng, không có trên slide)

- **Mẫu số:** next có 75.975 truy vấn Validation và 70.270 Test; strong có 7.488 và 6.314.
- **Cách so sánh:** mọi mô hình chấm trên cùng tập truy vấn.
  - Chênh lệch tuyệt đối (ví dụ +0,0026) là hiệu hai giá trị trung bình.
  - Phần trăm (ví dụ +10,6%) là chênh lệch tương đối: (0,4824 − 0,4360) / 0,4360.

**Ba quy tắc đọc mọi biểu đồ kết quả phía sau** (dùng khi bị hỏi "biểu đồ này nói gì")

1. **Tỷ số MRR/HR cho biết đích trúng thường đứng ở đâu.** Reranker next: 0,4283 / 0,6643 ≈ 0,64, tức trong các truy vấn trúng, nghịch đảo hạng trung bình khoảng 0,64, nên đích thường ở hạng 1–2. Ở strong, HR 0,8882 và NDCG 0,8264 rất sát nhau: đích trúng gần như luôn đứng đầu.
2. **Khi HR gần như không đổi mà MRR tăng, mô hình không tìm thêm được đích mà xếp đích lên cao hơn.** Đây là cách đọc chung cho SKNN → STAN (slide 16) và cho đặc trưng hành vi (slide 18–19).
3. **Một số trung bình có thể gộp hai nhóm truy vấn rất khác nhau.** Bài toán next gồm 42,6% truy vấn có đích lặp (29.921, NDCG 0,9081) và 57,4% có đích mới (40.369, NDCG 0,1668): 0,426 × 0,9081 + 0,574 × 0,1668 ≈ 0,4825, khớp 0,4824. Vì vậy mọi kết luận đều kèm phân rã theo lát cắt.

**Slide 15 — Pipeline hai tầng** · 20 giây · Mốc 8:50

- *Trên slide:* dòng "Ngoại tuyến" ở trên (Dữ liệu gốc → Tiền xử lý → Dữ liệu sạch → Huấn luyện → Refit); đường nét đứt "Mô hình đã nạp vào Tầng 1 và Tầng 2"; dòng "Khi gợi ý" ở dưới (Tiền tố → Tầng 1 → Tầng 2 → Lọc & bù → Top-20).

> Đây là toàn cảnh hệ thống. Ngoại tuyến: 4 tệp CSV gốc qua tiền xử lý tạo 21 tệp Parquet; Tầng 1 học trên Train, Tầng 2 học trên Validation theo out-of-fold; trước khi chấm Test, Tầng 1 được học lại trên Train cộng Validation rồi khóa bằng SHA-256. Khi gợi ý tại mốc t: Tầng 1 truy hồi khoảng 150 ứng viên, Tầng 2 xếp hạng lại bằng 29 đặc trưng, cuối cùng lọc sản phẩm hợp lệ tại t và bù Popularity nếu thiếu, ra Top-20 cho cả hai bài toán.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Dòng "Ngoại tuyến" (chạy một lần, trái → phải)**

1. **4 CSV gốc:** `events`, `item_properties_part1`, `item_properties_part2`, `category_tree`.
2. **Pipeline:**
   - làm sạch, tạo phiên, chia 80/10/10, as-of, từ vựng (năm bước ở slide 8);
   - kiểm bằng 36 quy tắc dữ liệu.
3. **21 tệp Parquet:** sự kiện đã chia tập, truy vấn, đích, từ vựng, bảng thuộc tính as-of. Mọi notebook sau đọc từ đây, nên không ai xử lý lại dữ liệu theo cách khác.
4. **Huấn luyện:**
   - Tầng 1 (VSTAN, GRU4Rec) học trên Train, chọn cấu hình theo NDCG@20 Validation;
   - Tầng 2 học trên truy vấn Validation, 2-fold OOF theo phiên (ứng viên do Tầng 1 học trên Train sinh ra).
5. **Refit:** học lại Tầng 1 trên Train + Val cho Test; Tầng 2 giữ nguyên.

   **Đóng băng:** 13 tệp được ghi mã băm SHA-256 vào `frozen.json`, gồm:
   - 1 tệp giao thức `protocol.json`;
   - 4 báo cáo chọn mô hình của notebook 05–08;
   - 4 mô hình Reranker (2 bài toán × 2 cấu hình);
   - 4 tệp GRU4Rec (2 bản × mô hình + cấu hình).

   Notebook 09 kiểm tra mã băm ba lần:
   - trước khi chạy: mã băm phải khớp với lúc notebook 08 lưu;
   - trước khi chấm Test: mã băm phải khớp với lần **diễn tập bắt buộc** trên Validation;
   - sau khi chấm: mã băm phải giữ nguyên.

   Nếu đã có kết quả Test, notebook từ chối chạy lại, nên Test chỉ được chấm **một lần**.

**Dòng "Khi gợi ý" (cho mỗi truy vấn)**

1. **Tiền tố P_q:** nhận chuỗi *g_1 … g_t* đã quan sát đến *t*.
2. **Tầng 1:** VSTAN Top-100 ∪ GRU4Rec gốc Top-100 ∪ sản phẩm trong tiền tố, khoảng 150 ứng viên.
3. **Tầng 2:** LightGBM LambdaRank với 29 đặc trưng tra tại t, mỗi bài toán một mô hình.
4. **Lọc & bù (`finalize_topk`):** chỉ giữ sản phẩm thuộc từ vựng và có `known_at ≤ t`; nếu còn dưới 20 thì bù bằng Top Popularity hợp lệ.
5. **Top-20:** một danh sách cho next và một danh sách cho strong.

**Vì sao lọc ở cuối, không ở đầu:** trong mã nguồn, bước lọc và bù chạy sau khi xếp hạng (`finalize_topk`), áp dụng chung cho mọi mô hình (Popularity, VSTAN, GRU4Rec, Reranker). Nhờ vậy mọi danh sách được chấm đều đủ 20 sản phẩm hợp lệ, và so sánh giữa các mô hình là công bằng.

**Đường nét đứt "Mô hình đã nạp vào Tầng 1 và Tầng 2":** khi gợi ý, cả hai tầng chỉ nạp **đúng** phiên bản đã refit và đóng băng, không phải bản đang thử nghiệm.

**Slide 16 — Validation: chọn mô hình** · 45 giây · Mốc 9:35

- *Trên slide:* biểu đồ thanh ngang NDCG@20 Validation (8 cấu hình, thanh đậm là cấu hình được chọn); hai số lớn 0,4574 và 0,4496; dòng chú thích dưới cùng.

> Đây là bước chọn mô hình Tầng 1 trên 75.975 truy vấn Validation. Đọc từ dưới lên: Popularity chỉ đạt 0,0057, nên bài toán thực sự cần ngữ cảnh phiên.
> Họ KNN tăng từ SKNN 0,4292 lên STAN 0,4493 và VSTAN 0,4496, nhờ trọng số thời gian đẩy đích lên hạng cao hơn. GRU4Rec gốc với BPR-max cao nhất, 0,4574.
> Hai cặp thanh gần như bằng nhau là thí nghiệm hành vi ở Tầng 1: VSTAN có trọng số hành vi 0,4493, GRU4Rec đa hành vi 0,4571, không vượt bản gốc. Vì vậy nhóm chọn GRU4Rec gốc và VSTAN làm hai nguồn ứng viên. Cấu hình chốt trên Validation; Test chỉ chấm một lần.
> *Chuyển ý:* Bây giờ là kết quả Test, bắt đầu với bài toán một.

- *Số cần nhớ:* Reranker trên Validation (OOF) đạt 0,4952 ở next và 0,8370 ở strong.
- *Nếu bị hỏi ngay:* "GRU4Rec cao nhất, sao không dùng một mình nó?" VSTAN mạnh hơn ở phiên dài và ở bài toán strong (Test: 0,7877 so với 0,7445), nên hai nguồn bù nhau.

**▸ Phân tích biểu đồ** *(không đọc)*

1. **Quan sát:** biểu đồ có ba bậc tách bạch: Popularity (~0,005) rất xa họ KNN (0,429–0,450), và GRU4Rec (0,457) cao nhất. Khoảng cách giữa các bậc lớn hơn nhiều so với khoảng cách bên trong một bậc.
2. **Giải thích:**
   - *Popularity gần 0:* 78 nghìn sản phẩm đuôi dài, và khoảng 42% đích là món khách đã xem trong phiên. Một danh sách chung cho mọi người không khớp được phiên nào.
   - *SKNN → STAN (+0,0201):* MRR tăng từ 0,374 lên 0,400, còn HR đứng yên ở khoảng 0,613. Trọng số thời gian không tìm thêm được đích mà xếp đích lên cao hơn (quy tắc 2 ở slide 14).
   - *GRU4Rec hơn VSTAN (+0,0078):* GRU4Rec học chuỗi và chấm toàn bộ danh mục, mạnh ở phiên ngắn. Trên Test, phiên 1 bước đạt 0,5042, VSTAN 0,4819.
   - *Hai cặp thanh hành vi:* chỉ lệch −0,0003 ở cả VSTAN lẫn GRU4Rec, tức là ngang nhau. Đưa hành vi vào Tầng 1 không thêm thông tin.
3. **Kết luận cho thiết kế:** chọn hai nguồn khác bản chất (láng giềng gần và mạng hồi quy) thay vì một nguồn tốt nhất, và để dành hành vi cho Tầng 2.

**Thứ bậc giữ nguyên từ Validation sang Test** (dùng khi bị hỏi chọn mô hình có bị "khớp" Validation không):

| Mô hình | Validation | Test | Giảm |
| --- | ---: | ---: | ---: |
| GRU4Rec gốc | 0,4574 | 0,4456 | −0,0118 |
| VSTAN | 0,4496 | 0,4360 | −0,0136 |
| Reranker behavior_features | 0,4952 | 0,4824 | −0,0128 |

Mọi mô hình giảm cùng một mức khoảng 0,012–0,014 khi sang Test (giai đoạn sau, có nhiều sản phẩm và hành vi mới), và thứ bậc không đổi. Vì vậy việc chọn trên Validation đã khái quát sang Test.

**▸ Câu hỏi bắt bẻ về biểu đồ** *(không đọc)*

- *"VSTAN hơn STAN có 0,0003, sao vẫn gọi VSTAN cao nhất họ KNN?"* Đúng là gần như bằng nhau, nhóm không coi đó là khác biệt. VSTAN được chọn vì có IDF giảm ảnh hưởng sản phẩm "hot" và vì là mốc mạnh nhất của Ludewig 2021 (câu 16 Phần B).
- *"Hành vi ở Tầng 1 giảm 0,0003, vậy hành vi có hại?"* Không kết luận là có hại; mức này là ngang nhau. Kết luận chỉ là "không tăng".
- *"Popularity hai cấu hình khác nhau thế nào?"* Đều xếp theo số lượt toàn cục; bản `v1_c2_b1` cho giỏ trọng số 2. Cả hai chỉ là mốc dưới và lớp bù.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Đọc biểu đồ**

- **Trục và màu:**
  - mỗi thanh là NDCG@20 của một cấu hình trên 75.975 truy vấn Validation next;
  - thanh **đậm** là cấu hình được chọn: GRU4Rec gốc (BPR-max) và VSTAN đều;
  - thanh nhạt là các cấu hình so sánh.
- **Popularity:** "uniform" là mọi hành vi có trọng số 1, đạt 0,0047. `v1_c2_b1` là xem 1, giỏ 2, mua 1, đạt 0,0057.
- **VSTAN (trọng số hành vi):** khi cộng điểm, một sản phẩm của phiên láng giềng được nhân thêm trọng số theo hành vi mạnh nhất của nó trong phiên đó (xem : giỏ : mua = 1:2:5 hoặc 1:5:10). Đây chính là *w_b(j, s)* thay cho *1[j ∈ s]*. Cấu hình tốt nhất trong số này đạt 0,4493, thấp hơn VSTAN đều (0,4496).
- **Hai số lớn bên phải:**
  - 0,4574 là GRU4Rec gốc (BPR-max), cao nhất Tầng 1; hơn VSTAN 0,4574 − 0,4496 = +0,0078;
  - 0,4496 là VSTAN, tăng +0,0204 so với SKNN (0,4292).
- **Reranker không có trên biểu đồ này.** Số OOF của Reranker (0,4952 / 0,8370) ở mục "Số cần nhớ".

---

### Kết quả bài toán 1 — sản phẩm tương tác kế tiếp (9:35 – 11:10) — Lê Thành Vinh

**Slide 17 — Bài toán next trên Test** · 45 giây · Mốc 10:20

- *Trên slide:* tiêu đề và biểu đồ cột: 6 mô hình, mỗi mô hình ba cột NDCG@20 (đậm), HR@20 (vừa), MRR@20 (nhạt).

> Đây là bài toán next trên 70.270 truy vấn Test; Tầng 1 đã học lại trên Train cộng Validation. Mỗi mô hình có ba cột: NDCG, HR và MRR.
> Đọc từ trái sang: Popularity gần bằng 0. VSTAN đạt NDCG@20 0,4360, GRU4Rec gốc 0,4456; bản đa hành vi gần như trùng bản gốc. Hai cụm cuối là Reranker: hợp hai nguồn và xếp hạng lại đạt 0,4798, thêm đặc trưng hành vi đạt 0,4824, hơn VSTAN 10,6%.
> Cả ba chỉ số cùng tăng. HR lên 0,6643, tức hai phần ba truy vấn có đích trong Top-20; MRR tăng mạnh nhất, 11,2%, nghĩa là Reranker chủ yếu đẩy đích lên hạng cao hơn.

- *Số cần nhớ:* GRU4Rec đa hành vi đạt 0,4450. Reranker no_behavior đạt 0,4798. Tách phần tăng 0,0464 so với VSTAN:
  - hợp nguồn và xếp hạng lại: +0,0438;
  - đặc trưng hành vi: +0,0026.
- *Nếu bị hỏi ngay:* "Vì sao cần cả hai nguồn?" GRU4Rec mạnh hơn ở phiên ngắn: 1 bước 0,5042 so với 0,4819. VSTAN mạnh hơn ở phiên dài: 10+ bước 0,2815 so với 0,2720. VSTAN thiếu ứng viên ở 15,49% truy vấn, GRU4Rec 0%.

**▸ Phân tích biểu đồ** *(không đọc)*

1. **Quan sát:**
   - Thứ bậc giống hệt nhau ở cả ba chỉ số, nên kết luận không phụ thuộc vào việc chọn chỉ số nào.
   - Bước nhảy lớn nhất là từ Tầng 1 lên Reranker: +0,0342 so với GRU4Rec gốc. Giữa hai Reranker chỉ +0,0026.
   - Ở mọi mô hình, cột NDCG nằm giữa MRR và HR (slide 14).
2. **Giải thích bằng lát cắt** (NDCG@20 Test, không có trên slide):

   | Lát cắt | Số truy vấn | VSTAN | GRU4Rec gốc | Reranker |
   | --- | ---: | ---: | ---: | ---: |
   | 1 bước | 30.076 | 0,4819 | **0,5042** | 0,5304 |
   | 2–4 bước | 24.061 | 0,4480 | **0,4552** | 0,4986 |
   | 5–9 bước | 8.591 | **0,3772** | 0,3658 | 0,4145 |
   | 10+ bước | 7.542 | **0,2815** | 0,2720 | 0,3163 |
   | Đích lặp (đã có trong tiền tố) | 29.921 | 0,8361 | 0,8375 | 0,9081 |
   | Đích mới | 40.369 | 0,1394 | 0,1551 | 0,1668 |
   | Đích là bước cuối | 21.897 | 0,9342 | 0,9223 | 0,9695 |
   | Đích khác bước cuối | 48.373 | 0,2105 | 0,2298 | 0,2619 |

   - **Reranker cao nhất ở mọi lát cắt,** nên mức tăng không đến từ một nhóm nhỏ truy vấn.
   - **Hai nguồn bù nhau:** GRU4Rec thắng phiên ngắn (≤ 4 bước), VSTAN thắng phiên dài (≥ 5 bước), và Reranker vượt cả hai ở mọi độ dài. Đây là bằng chứng trực tiếp cho thiết kế hai nguồn.
   - **Phần tăng lớn nhất nằm ở đích lặp:** 0,8361 → 0,9081 (+0,0720), HR đích lặp đạt 0,9947. Đặc trưng lặp lại giúp xếp đúng món đã xem lên đầu.
   - **Đích mới cũng tăng:** 0,1394 → 0,1668, tức +19,7% tương đối; đích khác bước cuối tăng +24,4% (0,2105 → 0,2619). Reranker không chỉ "nhắc lại".
   - **Điểm giảm dần theo độ dài phiên ở mọi mô hình:** phiên dài là khách duyệt nhiều món, đích phân tán hơn và ít trùng bước cuối, nên khó đoán hơn.
3. **Kết luận:** phần lớn lợi ích của hai tầng đến từ việc kết hợp hai nguồn và xếp đúng món đã xem lên đầu. Điểm yếu còn lại là đích mới (0,1668).

**Trần của HR@20:** đích chỉ nằm trong tập ứng viên ở 78,46% truy vấn. HR 0,6643 đã đạt khoảng 85% trần này (0,6643 / 0,7846).

**▸ Câu hỏi bắt bẻ về biểu đồ** *(không đọc)*

- *"Reranker hơn chỉ vì đích lặp dễ?"* Không chỉ vậy: đích mới tăng +19,7% và đích khác bước cuối tăng +24,4% so với VSTAN. Đích lặp tăng nhiều nhất về trị tuyệt đối, nhóm nói rõ điều đó.
- *"Popularity thấp bất thường, có cài sai không?"* Không. Popularity là danh sách chung cho mọi phiên trên 78 nghìn sản phẩm, HR chỉ 1,3%. Nó là mốc dưới để chứng tỏ cần ngữ cảnh phiên, và là lớp bù khi thiếu ứng viên.
- *"Chênh 0,0026 giữa hai Reranker nhìn trên biểu đồ gần như không thấy?"* Đúng, nên slide 18 phóng to riêng phần này và kiểm tra trên sáu lát cắt.
- *"Có tính độ tin cậy của chênh lệch không?"* Mỗi số là trung bình trên 70.270 truy vấn. Chênh Reranker − VSTAN (+0,0464) lớn và đúng chiều ở mọi lát cắt. Với mức nhỏ +0,0026, nhóm chỉ kết luận dựa trên việc nó lặp lại ở Validation (+0,0025), ở Test và ở cả sáu lát cắt.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Cách tính các con số**

- +10,6% = (0,4824 − 0,4360) / 0,4360.
- +11,2% MRR = (0,4283 − 0,3853) / 0,3853.
- Hơn GRU4Rec gốc: 0,4824 − 0,4456 = +0,0368.
- Tách phần tăng +0,0464 so với VSTAN:
  - hợp nguồn + xếp hạng lại không hành vi: 0,4798 − 0,4360 = +0,0438;
  - thêm đặc trưng hành vi: 0,4824 − 0,4798 = +0,0026.
- HR@20 = 0,6643 nghĩa là 66,43% truy vấn có đích trong Top-20, khoảng 2/3.

**Fallback 15,49%:** tỷ lệ truy vấn mà VSTAN trả về dưới 20 ứng viên hợp lệ, phải lấp phần thiếu bằng Popularity. Điều này xảy ra khi sản phẩm trong tiền tố hiếm gặp, nên có ít phiên láng giềng. GRU4Rec chấm mọi sản phẩm nên có 0%.

**Luồng Test:** Tầng 1 học lại trên Train + Val, rồi sinh ứng viên Test, rồi Reranker (đã học trên Validation) chấm, rồi lấy Top-20.

**Slide 18 — Next: vai trò của tín hiệu hành vi** · 50 giây · Mốc 11:10

- *Trên slide:* biểu đồ điểm bên trái (hai dòng Tầng 1 ở trên, hai dòng Tầng 2 ở dưới); thẻ "Hành vi đặt ở đâu"; thẻ sáu lát cắt ở dưới.

> Slide này trả lời: tín hiệu hành vi nên đặt ở đâu. Mỗi lần chỉ thay một yếu tố, chấm trên cùng 70.270 truy vấn. Trục hoành chỉ từ 0,40 đến 0,48, nên xin đọc theo con số.
> Ở Tầng 1, đưa hành vi thẳng vào GRU4Rec gần như không đổi: −0,0006.
> Ở Tầng 2, tách hành vi thành 16 đặc trưng và đồ thị CoCartGraph thì tăng 0,0026, từ 0,4798 lên 0,4824.
> Mức tăng nhỏ nhưng có mặt ở cả sáu lát cắt. Gần bằng 0 ở phiên một bước, vì chưa có tín hiệu giỏ hay mua, và rõ nhất ở phiên 5 đến 9 bước. Kết luận: hành vi có ích khi được tách thành đặc trưng rõ nghĩa.
> *Chuyển ý:* Hiệu ứng hành vi này rõ hơn nhiều ở bài toán hai.

- *Số cần nhớ:*
  - Mức tăng ở Tầng 2 theo độ dài phiên: +0,0004 (1 bước) / +0,0039 (2–4) / +0,0057 (5–9) / +0,0032 (≥ 10).
  - Đích lặp 0,9042 → 0,9081 (+0,0039); đích mới 0,1652 → 0,1668 (+0,0016).
  - Đích là thêm giỏ / mua (6.314 truy vấn trong next): 0,7865 → 0,7988, **+0,0123**, gấp gần 5 lần mức chung.

**▸ Phân tích biểu đồ** *(không đọc)*

1. **Quan sát:** hai chấm Tầng 1 gần như trùng nhau; ở Tầng 2, chấm "có hành vi" dịch sang phải. Sáu ô lát cắt đều dương.
2. **Giải thích:**
   - **Hành vi chủ yếu sắp lại thứ tự:** HR 0,6628 → 0,6643 (+0,0015), MRR 0,4253 → 0,4283 (+0,0030). MRR tăng gấp đôi HR, đúng quy tắc 2 ở slide 14.
   - **Lợi ích xuất hiện đúng nơi có tín hiệu hành vi:**

     | Lát cắt | Số truy vấn | Không hành vi → có hành vi | Chênh lệch |
     | --- | ---: | --- | ---: |
     | Phiên 1 bước | 30.076 | 0,5300 → 0,5304 | +0,0004 |
     | Phiên 2–4 bước | 24.061 | 0,4947 → 0,4986 | +0,0039 |
     | Phiên 5–9 bước | 8.591 | 0,4087 → 0,4145 | +0,0057 |
     | Phiên 10+ bước | 7.542 | 0,3131 → 0,3163 | +0,0032 |
     | Đích là thêm giỏ / mua | 6.314 | 0,7865 → 0,7988 | +0,0123 |
     | Đích chỉ là lượt xem | 63.956 | 0,4495 → 0,4511 | +0,0016 |

     Phiên một bước gần như chưa có giỏ hay mua nên không có gì để khai thác (+0,0004). Khi đích chính là món được thêm giỏ hoặc mua, mức tăng lên +0,0123. Đây là kiểu "đối chứng tự nhiên": tăng ở chỗ có hành vi, gần như không đổi ở chỗ không có.
   - **Tầng 1 bù trừ:** với đích khác bước cuối (48.373 truy vấn), GRU4Rec đa hành vi tăng nhẹ 0,2298 → 0,2323, nhưng mất phần tương ứng ở các truy vấn còn lại, nên tổng chỉ −0,0006.
3. **Kết luận:** cùng một thông tin hành vi, đặt ở Tầng 2 dưới dạng đặc trưng rõ nghĩa ("đã thêm giỏ chưa mua", "hay được mua kèm") thì mô hình dùng được; đặt ở Tầng 1 dưới dạng vector cộng vào đầu vào thì không.

**▸ Câu hỏi bắt bẻ về biểu đồ** *(không đọc)*

- *"Trục cắt từ 0,40, có phóng đại không?"* Có, đó là chủ ý để thấy được chênh lệch nhỏ. Nhóm luôn đọc con số kèm theo: −0,0006 và +0,0026.
- *"+0,0026 có ý nghĩa thực tế không?"* Mức tổng nhỏ, nhóm nói rõ. Nhưng nó lặp lại ở Validation (+0,0025), Test và cả sáu lát cắt, và lên +0,0123 ở đúng các truy vấn có đích là thêm giỏ / mua, tức chỗ có giá trị kinh doanh.
- *"Tăng có phải chỉ vì Reranker có thêm đặc trưng (13 → 29), không phải vì hành vi?"* Nếu chỉ do thêm chiều đặc trưng thì mức tăng sẽ trải đều. Thực tế nó gần 0 ở phiên một bước và lớn nhất ở đích thêm giỏ / mua, tức gắn với nơi có tín hiệu hành vi.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Đọc biểu đồ**

- Đây là biểu đồ điểm (dot plot). Trục hoành là NDCG@20 Test, **chỉ từ 0,40 đến 0,48**, nên khoảng cách trông lớn hơn thực tế. Khi nói phải đọc con số, không nói theo độ dài trên hình.
- Đường kẻ ngang chia hai tầng. Số trong ngoặc là chênh lệch so với dòng tham chiếu:
  - **Tầng 1:** tham chiếu là "GRU4Rec gốc" (0,4456 → 0,4450, −0,0006).
  - **Tầng 2:** tham chiếu là "Reranker không hành vi" (0,4798 → 0,4824, +0,0026).

**Thẻ sáu lát cắt:** cùng hai cấu hình Tầng 2, chấm riêng trên từng nhóm truy vấn. Bốn ô đầu chia theo độ dài tiền tố (số bước *g*); hai ô sau chia theo đích lặp (đích đã có trong tiền tố) hay đích mới. Mọi ô đều dương.

**Câu kết dựa trên slide 11–13:** ở Tầng 1, hành vi chỉ là một vector cộng thêm ở mức bước, nên mô hình khó khai thác. Ở Tầng 2, hành vi được tách thành đặc trưng có nghĩa cho từng cặp (truy vấn, ứng viên), ví dụ "ứng viên này đã được thêm giỏ chưa".

---

### Kết quả bài toán 2 — thêm giỏ / mua (11:10 – 12:00) — Lê Thành Vinh

**Slide 19 — Bài toán strong trên Test** · 50 giây · Mốc 12:00

- *Trên slide:* panel A (trái) năm mô hình; panel B (phải) theo độ dài tiền tố, cột nhạt `no_behavior`, cột đậm `behavior_features`; hai số lớn 0,8264 và +0,0086; dòng chú thích dưới.

> Bài toán hai gồm 6.314 truy vấn Test mà bước kế tiếp là thêm giỏ hoặc mua.
> Panel trái: luật "gợi ý lại món trong giỏ" chỉ đạt 0,2618; GRU4Rec gốc 0,7445; VSTAN 0,7877, ở bài toán này VSTAN vượt GRU4Rec; Reranker đạt 0,8264, cao nhất.
> Panel phải chia theo độ dài phiên. Phiên càng dài, điểm càng giảm, nhưng khoảng cách giữa cột đậm và cột nhạt càng mở rộng: gần 0 ở phiên một nhóm, +0,0192 ở 5 đến 9 nhóm và +0,0245 ở từ 10 nhóm. Phiên dài có nhiều tín hiệu xem, giỏ, mua để khai thác. Tổng cộng đặc trưng hành vi tăng 0,0086, gấp hơn ba lần ở next; còn đưa hành vi vào Tầng 1 lại giảm 0,0068.
> *Chuyển ý:* Tiếp theo, nhóm đặt kết quả bài toán next cạnh các công bố trên RetailRocket.

- *Số cần nhớ:*
  - Đích lặp (đã có trong tiền tố) đạt 0,9634; đích mới đạt 0,1205 (no_behavior 0,1134).
  - Đích chưa có trong giỏ: +0,0015, nên lợi ích không chỉ là nhắc lại giỏ hàng.
  - Strong là bài toán duy nhất VSTAN hơn GRU4Rec (0,7877 so với 0,7445).

**▸ Phân tích biểu đồ** *(không đọc)*

1. **Quan sát:**
   - Panel A có ba bậc: luật giỏ hàng (0,26) rất xa Tầng 1 (0,74–0,79), và Reranker cao nhất (0,82–0,83).
   - Panel B có hai xu hướng ngược nhau: điểm giảm theo độ dài phiên, còn mức tăng do hành vi lớn dần theo độ dài phiên.
2. **Giải thích:**
   - **Luật giỏ hàng thấp** vì chỉ đúng khi đích đang nằm trong giỏ. Ở phiên một nhóm chưa có giỏ nên luật chỉ đạt 0,0770; với đích mới đạt 0,0017.
   - **VSTAN vượt GRU4Rec** vì 84% đích strong là món đã xem trong phiên: VSTAN chấm đích lặp 0,9203, GRU4Rec 0,8675. GRU4Rec nén cả phiên vào một vector nên kém dần ở phiên dài (10+ nhóm: 0,6197 so với 0,6576 của VSTAN).
   - **Tầng 2 có giá trị nhất ở phiên dài** (Reranker so với VSTAN):

     | Độ dài tiền tố | Số truy vấn | Luật giỏ | VSTAN | Reranker | Reranker − VSTAN |
     | --- | ---: | ---: | ---: | ---: | ---: |
     | 1 nhóm | 2.041 | 0,0770 | 0,8560 | 0,8656 | +0,0096 |
     | 2–4 nhóm | 2.245 | 0,3671 | 0,8127 | 0,8429 | +0,0302 |
     | 5–9 nhóm | 990 | 0,3320 | 0,7265 | 0,7879 | +0,0614 |
     | 10+ nhóm | 1.038 | 0,3306 | 0,6576 | 0,7507 | +0,0931 |

     Phiên dài có nhiều món đã xem cạnh tranh nhau; câu hỏi khó là món *nào* sẽ được thêm giỏ. Đó đúng là việc của các đặc trưng hành vi và lặp lại ("xem mấy lần", "đã thêm giỏ chưa", "hay được mua kèm").
   - **Hành vi sắp đúng thứ tự giữa các món đã xem:** HR gần như không đổi (0,8871 → 0,8882), MRR tăng 0,7979 → 0,8091 (+0,0112). Đích lặp 0,9541 → 0,9634; đích mới 0,1134 → 0,1205.
3. **Kết luận:** ở bài toán gắn với chuyển đổi, hành vi là tín hiệu có giá trị, với điều kiện đặt ở Tầng 2. Điểm yếu là đích mới (0,1205).

**▸ Câu hỏi bắt bẻ về biểu đồ** *(không đọc)*

- *"0,8264 cao vì đa số đích là món đã xem?"* Đúng phần lớn, nhóm nói thẳng: đích lặp 0,9634, đích mới 0,1205 (câu 21 Phần B). Nhưng bài toán không tầm thường: luật giỏ hàng chỉ 0,2618.
- *"Phiên một nhóm giảm −0,0004, hành vi có hại?"* Không; mức này là ngang nhau. Phiên một nhóm gần như chỉ có lượt xem nên không có tín hiệu để khai thác.
- *"Trục panel B bắt đầu từ 0,65?"* Để thấy chênh lệch giữa hai cột; đọc theo con số trên cột.
- *"Chỉ 990 và 1.038 truy vấn ở phiên dài, có ít quá không?"* Ít hơn các nhóm khác, nhưng mức tăng tăng đều qua bốn nhóm (−0,0004 → +0,0049 → +0,0192 → +0,0245), không phải một điểm nhảy riêng lẻ.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Panel A (trái):** NDCG@20 của năm mô hình trên 6.314 truy vấn strong.

- **Luật giỏ hàng:** gợi ý các sản phẩm **đã thêm giỏ nhưng chưa mua** trong tiền tố, sản phẩm thêm giỏ gần nhất xếp trước.
  - Luật chỉ đúng khi đích là sản phẩm đang nằm trong giỏ.
  - Phần lớn truy vấn không như vậy (4.664 truy vấn có đích chưa có trong giỏ), nên chỉ đạt 0,2618.

**Panel B (phải):** chia truy vấn strong theo độ dài tiền tố, tính bằng số nhóm (bước). Cột nhạt là `no_behavior`, cột đậm là `behavior_features`. Trục tung bắt đầu từ 0,65.

| Độ dài tiền tố | Số truy vấn | no_behavior → behavior_features | Chênh lệch |
| --- | ---: | --- | ---: |
| 1 nhóm | 2.041 | 0,8660 → 0,8656 | −0,0004 |
| 2–4 nhóm | 2.245 | 0,8380 → 0,8429 | +0,0049 |
| 5–9 nhóm | 990 | 0,7688 → 0,7879 | +0,0192 |
| 10+ nhóm | 1.038 | 0,7261 → 0,7507 | +0,0245 |

Chênh lệch được tính từ số chưa làm tròn, nên có thể lệch ±0,0001 so với phép trừ hai số đã làm tròn.

**Định nghĩa các lát cắt**

- **"Đích chưa có trong giỏ":** truy vấn mà không đích nào thuộc giỏ hiện tại (đã thêm giỏ và chưa mua trong tiền tố). Mức tăng +0,0015 trên lát này cho thấy đặc trưng hành vi không chỉ giúp "nhắc lại giỏ".
- **Đích lặp:** đích đã xuất hiện trong tiền tố, n = 5.296, NDCG 0,9634. **Đích mới:** đích chưa xuất hiện, n = 1.038, NDCG 0,1205. Hai lát cộng lại hơi lớn hơn 6.314 vì truy vấn có nhiều đích có thể thuộc cả hai lát.

**Các số còn lại**

- **−0,0068** là GRU4Rec đa hành vi trừ GRU4Rec gốc trên **toàn bộ** 6.314 truy vấn strong: 0,7377 − 0,7445.
- **+0,0086** = 0,8264 − 0,8178, gấp khoảng 3,3 lần +0,0026 của bài toán next.

---

### Đối chiếu công bố — chỉ bài toán next (12:00 – 13:45) — Lê Thành Vinh

**Slide 20 — Đối chiếu (1/2): phương pháp của các bài báo** · 45 giây · Mốc 12:45

- *Trên slide:* bảng bốn hàng ƯT1–ƯT4, bốn cột: Công bố · Phương pháp nghiên cứu · Mô hình chạy trên RetailRocket · Kết luận chính của bài; dòng chú thích nghiêng dưới bảng.

> Để đặt kết quả vào bối cảnh, nhóm chọn bốn công bố đều thực nghiệm trên RetailRocket.
> - Ludewig và cộng sự 2021 so sánh quy mô lớn họ láng giềng gần theo phiên với mạng nơ-ron, và kết luận STAN, VSTAN ngang hoặc vượt mạng nơ-ron.
> - Hidasi và Czapp 2023 kiểm tra các bản cài đặt lại GRU4Rec, cho thấy chúng thấp hơn bản chính thức dùng BPR-max và 2.048 mẫu âm.
> - Latifi và cộng sự 2021 dùng thêm các phiên trước của người dùng qua ba cơ chế Extend, Boost, Remind gắn vào KNN.
> - Ludewig và Jannach 2018 là bài đánh giá gốc, nơi KNN đơn giản thắng GRU4Rec bản đầu.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Mỗi bài liên quan gì tới đồ án**

| Công bố | Phương pháp | Liên quan tới đồ án |
| --- | --- | --- |
| Ludewig et al. (2021), UMUAI 31 | So sánh thực nghiệm SKNN, STAN, VSTAN với các mạng nơ-ron trên nhiều bộ dữ liệu | Nguồn của VSTAN ở Tầng 1 và mốc đối chiếu chính |
| Hidasi & Czapp (2023), RecSys | So GRU4Rec chính thức (BPR-max, 2.048 mẫu âm, constrained embedding) với các bản cài đặt lại | Cấu hình GRU4Rec của đồ án theo đúng bản chính thức |
| Latifi et al. (2021), Information Sciences 573 | KNN theo phiên + Extend, Boost, Remind (EBR) dùng lịch sử nhiều phiên | Ý tưởng "nhắc lại sản phẩm đã gặp", đồ án thay bằng đặc trưng lặp lại ở Tầng 2 |
| Ludewig & Jannach (2018), UMUAI 28 | Đánh giá luật kết hợp, chuỗi Markov, KNN theo phiên (S-SKNN) và GRU4Rec | Công thức gốc của Session-KNN |

**Thuật ngữ**

- **VSTAN_EBR (Latifi):** VSTAN cộng ba cơ chế dùng lịch sử người dùng: Extend (nối phiên trước vào phiên hiện tại), Boost (tăng điểm sản phẩm đã gặp), Remind (nhắc lại sản phẩm cũ).
- **S-SKNN:** SKNN có trọng số theo vị trí (sequential SKNN).
- **Bản cài đặt bên thứ ba:** GRU4Rec do người khác viết lại trong các thư viện, thường thiếu BPR-max hoặc lấy mẫu âm bổ sung.

**▸ Câu hỏi bắt bẻ về slide** *(không đọc)*

- *"Vì sao chọn bốn bài này?"* Cả bốn đều thực nghiệm trên RetailRocket, cùng phiên 30 phút, cùng lọc sản phẩm dưới 5 lượt, cùng đo tại 20, và bao trùm đúng các thuật toán đồ án dùng (KNN, GRU4Rec, xếp hạng lại món lặp).
- *"Vì sao không đối chiếu bài toán strong?"* Bốn bài chỉ đo dự đoán sản phẩm kế tiếp (câu 24 Phần B).

**Slide 21 — Đối chiếu (2/2): kết quả trên RetailRocket** · 60 giây · Mốc 13:45

- *Trên slide:* biểu đồ thanh ngang bên trái (màu nhạt là số công bố, màu đậm là đồ án trên Test); bốn thẻ bên phải, mỗi thẻ là kết quả HR@20 / MRR@20 của một bài và mô hình tốt nhất ở góc phải.

> Đây là kết quả các bài báo công bố trên RetailRocket, tính bằng HR@20 và MRR@20.
> - Ludewig 2021: STAN cao nhất, HR 0,594, MRR 0,364; VSTAN gần như bằng; GRU4Rec thấp nhất, 0,567.
> - Hidasi và Czapp: GRU4Rec chính thức đạt 0,519 HR, bản cài đặt lại chỉ 0,464.
> - Latifi: VSTAN_EBR cao nhất trong các công bố, 0,706 HR và 0,443 MRR.
> - Ludewig và Jannach 2018: S-SKNN 0,591, GRU4Rec bản đầu 0,480.
>
> Trên cùng biểu đồ, Reranker của nhóm đạt HR 0,664 và MRR 0,428. Ba điều công bố cho thấy cũng xuất hiện ở đồ án: STAN, VSTAN xếp hạng tốt hơn SKNN; nhắc lại sản phẩm đã gặp làm tăng điểm; và GRU4Rec cài đặt chuẩn rất cạnh tranh.
> *Chuyển ý:* Bạn Minh xin trình bày cách đưa hệ thống vào thực tế và tổng kết.

- *Số cần nhớ:* mô hình tốt nhất từng bài: STAN 0,5938 / 0,3638 · GRU4Rec chính thức 0,5187 / 0,2131 · VSTAN_EBR 0,7062 / 0,4432 · S-SKNN 0,591 / 0,345. Đồ án: Reranker 0,6643 / 0,4283, GRU4Rec gốc 0,6199 / 0,3941, VSTAN 0,6046 / 0,3853.

**▸ Phân tích biểu đồ** *(không đọc)*

1. **Quan sát:** các dòng sắp theo HR giảm dần. Trong các công bố, VSTAN_EBR (0,7062) cao hẳn; STAN (0,5938) và S-SKNN (0,591) gần nhau; GRU4Rec của Hidasi (0,5187) thấp nhất. Ba thanh đậm của đồ án nằm giữa VSTAN_EBR và nhóm mốc Ludewig.
2. **Quy luật bên trong từng bài:**
   - **Ludewig 2021:** KNN trên GRU4Rec (0,5938 so với 0,5669 HR). STAN/VSTAN hơn SKNN chủ yếu ở MRR (0,3638 so với 0,3370), HR chỉ hơn 0,015: trọng số thời gian chủ yếu xếp lại thứ tự.
   - **Hidasi & Czapp:** bản chính thức hơn bản cài đặt lại +11,8% HR (0,5187 / 0,4639) và +20,2% MRR (0,2131 / 0,1773).
   - **Latifi:** EBR thêm +0,0317 HR (+4,7%) nhưng chỉ +0,0035 MRR (+0,8%) so với VSTAN của chính bài đó.
   - **Ludewig & Jannach:** S-SKNN nhỉnh hơn S-KNN (0,591 so với 0,583); GRU4Rec bản đầu thấp nhất (0,480).
3. **Ba quy luật lặp lại ở đồ án:**

   | Quy luật trong công bố | Ở đồ án |
   | --- | --- |
   | STAN/VSTAN xếp hạng tốt hơn SKNN (MRR) | Validation: MRR 0,4001 / 0,4007 so với 0,3740, HR ngang ≈ 0,613 |
   | Nhắc lại sản phẩm đã gặp tăng điểm (EBR: +4,7% HR, +0,8% MRR) | Reranker so với VSTAN: +9,9% HR, +11,2% MRR |
   | GRU4Rec cài đặt chuẩn mạnh hơn bản cài đặt lại | GRU4Rec gốc 0,6199 HR, vượt VSTAN 0,6046 |

**▸ Câu hỏi bắt bẻ về biểu đồ** *(không đọc; slide không nêu khác biệt thiết lập, chỉ dùng các ý này khi bị hỏi)*

- *"Đặt số của đồ án cạnh số công bố có công bằng không?"* Chỉ để tham khảo vị trí. Các bài cùng bộ lọc dữ liệu (phiên 30 phút, bỏ sản phẩm dưới 5 lượt, đo tại 20) nhưng khác cách chia tập: các bài dùng lát Test 2 ngày hoặc 7 ngày, đồ án Test 15,4 ngày. Vì vậy nhóm so quy luật, không so trị tuyệt đối (câu 23 Phần B).
- *"Vì sao VSTAN của đồ án cao hơn Ludewig 2021?"* Chỉ hơn 0,0114 HR (1,9%), gần như ngang, cho thấy tiền xử lý tương đương; phần dư có thể do tập Train lớn hơn (80% phiên).
- *"Vì sao thấp hơn Latifi?"* Latifi dùng lịch sử nhiều phiên và chỉ giữ người dùng có từ 3 phiên; ngay VSTAN của bài đó đã cao hơn VSTAN của đồ án 0,0699 HR (câu 25 Phần B).
- *"GRU4Rec của đồ án hơn Hidasi gần 0,1 HR, vậy tốt hơn tác giả?"* Không. Bài đó gộp lượt lặp, đồ án giữ lượt lặp (42,61% đích Test là món đã xem), nên bài toán dễ hơn (câu 27 Phần B).
- *"GRU4Rec của đồ án vượt VSTAN, ngược Ludewig?"* Do bản cài đặt chuẩn theo Hidasi & Czapp (câu 26 Phần B).

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Đọc biểu đồ**

- Mỗi dòng là một mô hình, gồm hai thanh: HR@20 ở trên và MRR@20 ở dưới.
- **Màu đậm** là đồ án, đo trên Test next. **Màu nhạt** là số in trong bài báo.
- Thẻ bên phải ghi "HR@20 / MRR@20" của mọi mô hình bài đó công bố trên RetailRocket; góc phải là mô hình tốt nhất của bài.

**Phép tính dùng khi bị hỏi**

| Phép so | Phép tính |
| --- | --- |
| Reranker so với STAN (Ludewig 2021) | 0,6643 − 0,5938 = +0,0705 HR; 0,4283 − 0,3638 = +0,0645 MRR |
| Reranker so với S-SKNN (Ludewig & Jannach 2018) | 0,6643 − 0,591 = +0,0733 HR; 0,4283 − 0,345 = +0,0833 MRR |
| Reranker so với VSTAN_EBR (Latifi 2021) | 0,6643 − 0,7062 = −0,0419 HR; 0,4283 − 0,4432 = −0,0149 MRR |
| Mức tăng do xếp hạng lại | Đồ án: 0,6643 / 0,6046 = +9,9% HR; 0,4283 / 0,3853 = +11,2% MRR. Latifi: 0,7062 / 0,6745 = +4,7%; 0,4432 / 0,4397 = +0,8% |
| GRU4Rec chính thức so với bản cài đặt lại | 0,5187 / 0,4639 = +11,8% HR; 0,2131 / 0,1773 = +20,2% MRR |

---

### Triển khai thực tế & kết thúc (13:45 – 14:45) — Vũ Hải Minh

**Slide 22 — Kịch bản triển khai thực tế** · 40 giây · Mốc 14:25

- *Trên slide:* đọc từ trái sang phải: Phiên của khách → Lõi dùng chung (Tầng 1 + đặc trưng) → hai Reranker → hai ô gợi ý "Tiếp tục mua / Sản phẩm tương tự" và "Có thể bạn cũng thích"; ô "Khách mới" ở góc dưới trái; hai dải dưới cùng.

> Nếu đưa vào thực tế, nhóm đề xuất một lõi hai tầng dùng chung cho cả hai bài toán. Sự kiện xem, thêm giỏ, mua được ghi nhận theo thời gian thực; Tầng 1 truy hồi khoảng 150 ứng viên và tính 29 đặc trưng một lần. Từ cùng tập ứng viên, hai Reranker cho ra hai ô.
> - Ô 1 "Tiếp tục mua, sản phẩm tương tự" dùng Reranker strong, đưa lên đầu những món khách sắp thêm giỏ hoặc mua, gồm món đã xem và món tương tự. Ô này đặt ở giỏ hàng, trang chủ khi khách quay lại hoặc email nhắc giỏ.
> - Ô 2 "Có thể bạn cũng thích" dùng Reranker next nhưng bỏ món đã xem, để gợi ý bán kèm và thay thế trên trang sản phẩm.
>
> Khách mới chưa có tương tác thì dùng Popularity. Trước khi hiển thị phải lọc tồn kho và bỏ trùng giữa hai ô; hiệu quả kinh doanh phải kiểm chứng bằng A/B test.

- *Số cần nhớ (không có trên slide, nói khi được hỏi):* Ô 1 dựa trên Reranker strong, NDCG@20 0,8264, món đã xem 0,9634, món mới 0,1205. Ô 2 dựa trên lát "đích mới" của next, 0,1668: đây là hướng cải thiện chính.
- *Nếu bị hỏi ngay:* "Vậy có tăng doanh thu không?" Chưa khẳng định được. Ô 1 chủ yếu nhắc lại món khách đã định mua, giúp giảm bỏ giỏ; doanh thu tăng thêm nằm ở Ô 2, và phải đo bằng A/B test (xem câu 30 Phần B).

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

**Vì sao dùng chung một lõi:** hai bài toán có cùng đầu vào (tiền tố) và cùng Tầng 1 (slide 13, 19). Chỉ Tầng 2 khác nhãn: strong học với nhãn "thêm giỏ / mua", next học với nhãn "mọi bước kế tiếp". Tầng 1 và 29 đặc trưng chỉ tính một lần, sau đó hai Reranker LightGBM chấm cùng khoảng 150 ứng viên. Hai mô hình cây chấm 150 dòng là rất nhẹ.

**Mỗi ô dựa trên số nào**

| Ô | Mô hình | Số liệu (không có trên slide) | Nguồn |
| --- | --- | --- | --- |
| Ô 1 · Tiếp tục mua / Sản phẩm tương tự | Reranker strong (behavior_features) | NDCG@20 0,8264; món đã xem 0,9634; món mới 0,1205 | Slide 19, Phần C3 |
| Ô 2 · Có thể bạn cũng thích | Reranker next, bỏ món đã có trong tiền tố | Món mới 0,1668 (lát "đích mới" của next) | `reports/09_final` |

- **Vì sao Ô 1 có cả "sản phẩm tương tự":** 84% đích strong là món đã xem, 16% còn lại (1.038 / 6.314) là món mới. Ứng viên từ VSTAN và GRU4Rec là những món giống các món trong phiên, nên Reranker strong xếp được cả món tương tự bên cạnh món đã xem.
- **Ô 1 khác "luật món trong giỏ":** luật chỉ gợi ý món đã thêm giỏ chưa mua (0,2618). Khoảng 74% lượt thêm giỏ là món **chưa** ở trong giỏ, tức món khách mới xem; Reranker strong bắt được cả những món này.
- **Ô 2 bỏ món đã xem:** để không trùng Ô 1 và để thật sự gợi ý món mới. Lát "đích mới" đo đúng năng lực này. Đây là chỗ yếu nhất hiện nay và là nơi tạo thêm doanh thu.
- **Khách mới (cold-start):** chưa có tiền tố nên không có Tầng 1. Dùng Popularity hoặc xu hướng; hiện Popularity rất yếu (NDCG 0,005), nên đây cũng là điểm cần cải thiện.

**Hai dải dưới**

- **Trước khi hiển thị:**
  - lọc tồn kho thời gian thực, vì đồ án tắt lọc `available` do dữ liệu chỉ chụp khoảng một lần mỗi tuần, còn hệ thống thật phải có tồn kho chính xác;
  - bỏ trùng giữa hai ô;
  - thiếu thì bù Popularity (giống `finalize_topk`).
- **Vòng cải tiến:** log sự kiện mới → huấn luyện lại định kỳ (Tầng 1 trên dữ liệu mới, Tầng 2 trên khoảng thời gian gần nhất) → A/B test với chỉ số kinh doanh: tỷ lệ thêm giỏ, tỷ lệ chuyển đổi, doanh thu mỗi phiên.

**Slide 23 — Tài liệu tham khảo** · 5 giây · Mốc 14:30

> Đây là chín tài liệu tham khảo: bốn công bố đối chiếu và năm công bố gốc của các thuật toán.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

Chín tài liệu gồm hai loại:

- **4 công bố đối chiếu** (slide 20–21): [1] Ludewig & Jannach 2018, [2] Ludewig 2021, [3] Hidasi & Czapp 2023, [4] Latifi 2021.
- **5 công bố gốc của thuật toán:** [5] SKNN (Jannach & Ludewig 2017), [6] STAN (Garg 2019), [7] GRU4Rec (Hidasi 2016), [8] BPR-max (Hidasi & Karatzoglou 2018), [9] LightGBM (Ke 2017).

Nếu bị hỏi một thuật toán lấy từ đâu, chỉ đúng dòng tương ứng trên slide.

**Slide 24 — Cảm ơn** · 15 giây · Mốc 14:45

> Tóm lại, kiến trúc hai tầng cho kết quả tốt nhất ở cả hai bài toán: 0,4824 ở next và 0,8264 ở strong; món khách đã xem là tín hiệu mạnh nhất, và hành vi có ích khi làm đặc trưng ở Tầng 2. Nhóm em xin cảm ơn cô và các bạn đã lắng nghe, và mong nhận được góp ý.

**▸ Giải thích ký hiệu, công thức và luồng** *(không đọc; để người nói nắm chắc và trả lời câu hỏi)*

Deck không còn slide kết luận riêng, nên câu tóm tắt được nói ngay trước lời cảm ơn. Sau đó cả nhóm đứng lại chờ câu hỏi. Người trả lời chính theo phần phụ trách: dữ liệu – Hà, phương pháp – Minh, đánh giá và đối chiếu – Vinh.

**Ba điều rút ra, mỗi điều gắn với một con số** (dùng khi hội đồng hỏi "kết luận chính là gì")

| Điều rút ra | Con số | Cách ra | Slide |
| --- | --- | --- | --- |
| Hai tầng tốt nhất ở cả hai bài toán | 0,4824 / 0,8264 | Next hơn VSTAN 10,6% = (0,4824 − 0,4360) / 0,4360 | 17, 19 |
| Món đã xem là tín hiệu mạnh nhất | 84% | 5.296 / 6.314 truy vấn strong có đích lặp ≈ 83,9%; nhóm `repeat` chiếm 85,2% Feature Gain của Reranker strong; đích lặp đạt 0,9634 | 13, 19 |
| Hành vi có ích khi làm đặc trưng Tầng 2 | +0,0086 / +0,0026 | strong 0,8264 − 0,8178; next 0,4824 − 0,4798. Đưa vào Tầng 1: next −0,0006, strong −0,0068 | 18, 19 |

**Hạn chế → hướng phát triển** (dùng khi được hỏi; chi tiết ở câu 31 Phần B)

| Hạn chế | Bằng chứng | Hướng phát triển |
| --- | --- | --- |
| Chỉ dùng phiên hiện tại | Latifi 2021 dùng lịch sử nhiều phiên, VSTAN của họ đã cao hơn 0,0699 HR (câu 25 Phần B) | Thêm lịch sử nhiều phiên của visitor (Extend, Boost, Remind) |
| Sản phẩm mới còn yếu | Đích mới 0,1205 ở strong, 0,1668 ở next; đích lặp 0,9634 | Đặc trưng nội dung, danh mục cho sản phẩm mới |
| Đánh giá ngoại tuyến, một bộ dữ liệu | Chỉ có RetailRocket, chấm Test một lần | Kiểm chứng trên dữ liệu thương mại điện tử khác, thử A/B trực tuyến |

---

## Phần B. Câu hỏi phản biện dự kiến và gợi ý trả lời

Nguyên tắc trả lời:

- Nói thẳng con số.
- Điều gì là hạn chế thì nhận là hạn chế và nêu hướng khắc phục.
- Không khẳng định vượt quá dữ liệu.
- Câu hỏi thuộc phần nào thì người phụ trách phần đó trả lời trước:
  - Hà: B1;
  - Minh: B2 và B5;
  - Vinh: B3 và B4.

### B1. Dữ liệu và chống rò rỉ

**1. Vì sao chọn ngưỡng phiên 30 phút?**
RetailRocket không có mã phiên, nên nhóm phải tự cắt. 30 phút là ngưỡng chuẩn trong cả bốn công bố đối chiếu. Dùng chung ngưỡng thì mới so được kết quả.

**2. Lọc sản phẩm dưới 5 lượt có làm bài toán dễ đi không?**
Có, phần nào: các sản phẩm hiếm, khó đoán nhất đã bị bỏ. Nhóm làm vậy vì cả bốn công bố đều lọc như thế; nếu không lọc thì không so được. Từ vựng chỉ xây trên Train, nên không có thông tin từ Validation hay Test lọt vào. Báo cáo ghi rõ đây là hạn chế: chưa đánh giá riêng sản phẩm mới (cold-start).

**3. "Rò rỉ thời gian" cụ thể là gì?**
Là khi mô hình vô tình dùng thông tin từ tương lai. Có bốn nguồn rò rỉ, mỗi nguồn có một cách xử lý:

| Nguồn rò rỉ | Cách đồ án xử lý |
| --- | --- |
| Một phiên bị cắt đôi, nửa ở Train nửa ở Test | Giữ nguyên phiên, loại 47 phiên vắt qua ranh giới |
| Sự kiện cùng timestamp bị xếp tùy ý, tạo thứ tự giả | Gộp thành một nhóm (2.143 nhóm) |
| Thuộc tính sản phẩm cập nhật sau thời điểm gợi ý | Tra cứu as-of |
| Từ vựng hay thống kê tính trên cả Test | Chỉ dùng Train |

Có 36 quy tắc kiểm tra tự động cho các điểm này.

**4. Vì sao tắt lọc sản phẩm hết hàng (`available = 0`)?**
Thuộc tính `available` chỉ được chụp khoảng một lần mỗi tuần. Lọc theo nó sẽ loại oan 17,26% đích hợp lệ trên Validation và 18,96% trên Test, dù khách thật sự đã xem các sản phẩm đó. Tắt lọc thì 100% truy vấn có đích hợp lệ. Các công bố đối chiếu cũng không lọc theo `available`.

**5. Vì sao chia theo thời gian 80/10/10 mà không chia ngẫu nhiên?**
Chia ngẫu nhiên cho phép mô hình học từ hành vi tương lai để đoán quá khứ, nên điểm sẽ cao giả. Chia theo thời gian mô phỏng đúng tình huống triển khai: học trên quá khứ, gợi ý cho tương lai.

**6. Vì sao tách thành hai bài toán next và strong?**
Hai bài toán trả lời hai nhu cầu khác nhau. Next đo khả năng đoán khách quan tâm gì tiếp theo, và cũng là bài toán duy nhất các công bố đo. Strong gắn với chuyển đổi. Vì thêm giỏ và mua chỉ chiếm 3,3% sự kiện, nếu gộp chung thì tín hiệu này bị lượt xem lấn át. Tách riêng thì đo được mô hình đoán sản phẩm sắp được thêm giỏ hoặc mua tốt đến đâu.

**7. Dữ liệu đã được xử lý thế nào để đi tới các phương pháp?**
Mỗi đặc điểm dữ liệu dẫn tới một quyết định:
- 71% visitor chỉ có 1 sự kiện → cắt phiên 30 phút → gợi ý theo phiên, đầu vào chỉ là tiền tố phiên.
- Sự kiện cùng mili-giây → gộp thành một bước → GRU4Rec và STAN/VSTAN làm việc trên các bước, không có thứ tự giả.
- Đuôi dài, độ thưa 99,999% → từ vựng ≥ 5 lần trên Train → ma trận thưa cho KNN, embedding cho GRU4Rec.
- ~42% đích là món đã xem → giữ món lặp → thêm nguồn ứng viên từ tiền tố và đặc trưng lặp lại ở Tầng 2.
- Mua chỉ 0,81% → giữ nhãn hành vi → tách bài toán strong và dùng hành vi làm đặc trưng Tầng 2.
- Chia theo thời gian → Train học Tầng 1, Validation học Tầng 2, Test chấm một lần.

Bảng đầy đủ ở ghi chú slide 8 và `docs/Data.md` mục 5.

### B2. Phương pháp

**8. Vì sao không dùng mô hình mới hơn như SASRec, BERT4Rec hay SR-GNN?**
Có ba lý do:
- Ludewig 2021 cho thấy trên RetailRocket, mô hình láng giềng đơn giản thường ngang hoặc hơn nhiều mô hình nơ-ron.
- Hidasi & Czapp 2023 cho thấy GRU4Rec cài đặt đúng vẫn rất cạnh tranh.
- Đồ án cần mô hình kiểm soát được để đo tác động của hành vi.

Mô hình Transformer là hướng mở rộng.

**9. Vì sao bỏ ItemKNN so với đề cương giữa kỳ?**
ItemKNN chỉ nhìn sản phẩm cuối cùng. Session-KNN dùng cả phiên và đã có trọng số vị trí, nên bao quát được ý tưởng của ItemKNN. VSTAN còn đặt trọng số cao cho bước cuối, nên vẫn giữ được thế mạnh của ItemKNN.

**10. Vì sao GRU4Rec dùng BPR-max?**
Với 78 nghìn sản phẩm, đa số mẫu âm rất dễ phân biệt. BPR-max đánh trọng số theo softmax điểm của mẫu âm, nên dồn tín hiệu học vào những sản phẩm đang bị chấm nhầm cao. Đây là hàm mất mát tác giả GRU4Rec khuyến nghị cho bản cài đặt chuẩn (Hidasi & Karatzoglou 2018; Hidasi & Czapp 2023). Với BPR-max, GRU4Rec gốc đạt NDCG@20 0,4574 trên Validation, cao nhất Tầng 1.

**11. GRU4Rec chỉ chạy 3 epoch, có bị học chưa đủ không?**
Không. Số epoch được chọn theo NDCG@20 trên Validation: huấn luyện có dừng sớm (patience 2) và lưu checkpoint tốt nhất, cấu hình chốt là 3 epoch. Mỗi epoch đã duyệt toàn bộ chuỗi Train với 2.048 mẫu âm mỗi bước.

**12. Vì sao hành vi không giúp ở Tầng 1 mà lại giúp ở Tầng 2?**
- **Ở Tầng 1,** hành vi chỉ là một vector cộng vào đầu vào. Thêm giỏ và mua quá hiếm (3,3% sự kiện), nên mô hình khó học được ý nghĩa của vector này và bị thêm nhiễu.
- **Ở Tầng 2,** hành vi được tách thành đặc trưng rõ nghĩa: "đã thêm giỏ nhưng chưa mua", "số lần xem", "hay được mua kèm". LightGBM chỉ dùng chúng khi có ích.
- **Phân rã theo độ dài phiên cũng khớp:** độ lợi lớn nhất ở phiên dài (+0,0245 ở strong, phiên từ 10 bước), nơi có nhiều tín hiệu hành vi.

**13. Vì sao không huấn luyện Reranker trên Train?**
Tầng 1 đã học trên Train, nên điểm của nó trên Train "đẹp" hơn thực tế; Reranker học trên đó sẽ tin điểm Tầng 1 quá mức. Validation là dữ liệu Tầng 1 chưa thấy, giống điều kiện Test. Cơ chế 2-fold OOF đảm bảo mỗi truy vấn Validation được chấm bởi một mô hình chưa học nó.

**14. Đặc trưng nào quan trọng nhất?**
- **Ở next:** điểm và hạng từ Tầng 1 chiếm 77,0% gain, nhóm lặp lại 13,7%.
- **Ở strong:** nhóm lặp lại chiếm 85,2%, vì khách sắp thêm giỏ hoặc mua thường quay lại đúng sản phẩm đã xem.

**15. Mỗi phương pháp đóng góp bao nhiêu vào kết quả cuối?**
Cộng dần trên Test (NDCG@20, next / strong):
- VSTAN 0,4360 / 0,7877 và GRU4Rec 0,4456 / 0,7445 là hai nguồn ứng viên.
- Hợp nguồn và xếp hạng lại bằng 13 đặc trưng: 0,4798 / 0,8178, tức **+0,0342** so với GRU4Rec ở next và **+0,0301** so với VSTAN ở strong. Đây là phần đóng góp lớn nhất.
- Thêm 16 đặc trưng hành vi: 0,4824 / 0,8264, thêm +0,0026 / +0,0086.
- Popularity (0,0054 / 0,0087) chỉ là mốc và lớp bù.

Chưa có thí nghiệm Tầng 2 chỉ dùng một nguồn ứng viên, nên chưa tách được phần riêng của từng nguồn bên trong Tầng 2.

**16. VSTAN chỉ hơn STAN 0,0003 trên Validation, sao lại chọn VSTAN?**
Chênh lệch đó rất nhỏ, nhóm không coi là VSTAN tốt hơn rõ rệt. Chọn VSTAN vì: (1) điểm Validation cao nhất họ KNN; (2) IDF giảm ảnh hưởng của sản phẩm "hot" ai cũng xem, hợp với đuôi dài của RetailRocket; (3) VSTAN là mốc KNN mạnh nhất trong Ludewig 2021, nên dùng nó thì so được với công bố.

**17. Vì sao Tầng 2 dùng LightGBM LambdaRank mà không cộng điểm đơn giản hay dùng bộ phân loại?**
- **So với cộng điểm cố định cho món lặp (BOOST/REMIND của Latifi):** LambdaRank tự học *khi nào* và *bao nhiêu* nên đẩy món lặp, kết hợp 28 đặc trưng khác. Ở strong mô hình dựa 85,2% vào nhóm lặp, ở next chỉ 13,7%: một hệ số cố định không làm được cả hai.
- **So với phân loại từng sản phẩm độc lập:** LambdaRank so từng cặp ứng viên trong cùng truy vấn và tối ưu trực tiếp NDCG@20, đúng chỉ số chính.
- **So với mạng nơ-ron xếp hạng:** đặc trưng dạng bảng, khác thang đo; cây quyết định học nhanh trên ~76 nghìn truy vấn Validation và đọc được Feature Gain.
- Các phương án khác chỉ đối chiếu qua văn liệu, chưa chạy trong đồ án.

### B3. Kết quả

**18. Mức tăng +0,0026 của đặc trưng hành vi ở next có quá nhỏ không? Có đáng tin không?**
- **Về độ lớn:** nhỏ, và nhóm nói rõ điều đó.
- **Về độ ổn định:** mức tăng xuất hiện nhất quán ở mọi nơi nhóm đo:

  | Nơi đo | NDCG@20 không hành vi → có hành vi | Mức tăng |
  | --- | --- | ---: |
  | Validation | 0,4927 → 0,4952 | +0,0025 |
  | Test | 0,4798 → 0,4824 | +0,0026 |
  | Bốn nhóm độ dài phiên trên Test | | +0,0004 / +0,0039 / +0,0057 / +0,0032 |
  | Đích lặp | | +0,0039 |
  | Đích mới | | +0,0016 |

- **Ở bài toán strong, mức tăng lớn hơn hẳn:** +0,0086 trên Test, +0,0101 trên Validation.
- **Phần lớn mức tăng so với VSTAN** (0,4360 → 0,4824) đến từ hợp nguồn và xếp hạng lại (+0,0438); hành vi chỉ cộng thêm phần còn lại.

**19. Vì sao GRU4Rec hơn VSTAN ở next nhưng kém VSTAN ở strong?**
- **Next:** GRU4Rec mạnh ở phiên ngắn và không bao giờ thiếu ứng viên.
- **Strong:** đa số đích là sản phẩm khách đã xem trong phiên. VSTAN đặt trọng số cao cho sản phẩm gần bước cuối, nên xếp các sản phẩm lặp này rất tốt: đích lặp ở strong được VSTAN chấm 0,9203, GRU4Rec 0,8675. Trạng thái ẩn của GRU4Rec nén cả phiên vào một vector nên kém hơn ở phiên dài: phiên 2–4 bước VSTAN 0,8127, GRU4Rec 0,7283.
- **Đây là lý do kết hợp cả hai nguồn** ở Tầng 2.

**20. Kết quả Test có bị điều chỉnh sau khi xem Test không?**
Báo cáo ghi trung thực: quy trình lọc dữ liệu và bộ đặc trưng Reranker được hoàn thiện sau khi đã quan sát Test trong quá trình phát triển, nên kết quả Test được ghi là phân tích hậu nghiệm (post-hoc). Siêu tham số các mô hình đều chọn trên Validation, Test được chấm một lần với cấu hình cuối và khóa bằng SHA-256. Để khẳng định chắc hơn, cần kiểm chứng trên một bộ dữ liệu khác.

**21. NDCG@20 ở strong 0,8264 cao bất thường, vì sao?**
Ở bài toán này, sản phẩm khách thêm giỏ hoặc mua thường là sản phẩm đã xem trong phiên. Đích lặp đạt 0,9634, còn đích mới chỉ 0,1205. Con số cao chủ yếu phản ánh các đích lặp; gợi ý sản phẩm mới ở strong là điểm yếu đã ghi trong hạn chế. Bài toán vẫn không tầm thường: luật "gợi ý sản phẩm trong giỏ" chỉ đạt 0,2618, Popularity 0,0087.

**22. HR@20 0,6643 thì còn khoảng một phần ba truy vấn trượt; trần cải thiện ở đâu?**
Đích chỉ nằm trong tập ứng viên ở 78,46% truy vấn next. Phần còn lại Tầng 2 không thể gợi ý đúng, nên 78,46% là trần của HR@20 với tập ứng viên hiện tại. Có hai hướng:
- tăng độ phủ ở Tầng 1, ví dụ thêm nguồn ứng viên theo danh mục;
- xếp hạng tốt hơn trong tập đã có, vì 0,6643 còn cách trần khoảng 0,12.

### B4. Đối chiếu công bố

**23. So với công bố không cùng cách chia tập thì so có ý nghĩa gì?**
Nhóm không so trị tuyệt đối mà kiểm tra hai điều:
1. Mô hình đơn giản VSTAN có tái hiện được con số công bố không? Có: chỉ chênh 1,9% HR với Ludewig 2021, nên thiết lập tương đương.
2. Các quy luật của công bố có lặp lại không? Có: hai quy luật lặp lại (STAN/VSTAN hơn SKNN ở MRR; xếp hạng lại tăng điểm so với VSTAN). Điểm khác duy nhất là GRU4Rec vượt VSTAN, do bản cài đặt chuẩn.

Chi tiết từng độ lệch ở mục 5 của `docs/Đánh giá.md`.

**24. Vì sao không đối chiếu bài toán strong?**
Bốn công bố chỉ đo dự đoán sản phẩm kế tiếp, không có bài toán chỉ xét bước thêm giỏ / mua. Vì vậy strong chỉ so nội bộ: luật giỏ hàng, Popularity, hai mô hình Tầng 1 và hai cấu hình Reranker.

**25. Vì sao đồ án thấp hơn Latifi 2021?**
Latifi chỉ giữ người dùng có từ 3 phiên và dùng lịch sử các phiên trước. Đồ án chỉ có phiên hiện tại, trong khi 71% visitor chỉ có 1 sự kiện. Ngay cùng thuật toán VSTAN, bản của Latifi đã cao hơn 0,0699 HR, nên khoảng cách nằm ở dữ liệu đầu vào. Tầng xếp hạng lại của đồ án đã thu hẹp khoảng 40% khoảng cách HR và 73% khoảng cách MRR.

**26. Vì sao GRU4Rec của đồ án lại hơn VSTAN, ngược với Ludewig?**
Vì chất lượng cài đặt. Hidasi & Czapp 2023 chỉ ra các bản GRU4Rec bên thứ ba thường thiếu một số thành phần của bản gốc, như BPR-max hay lấy mẫu âm bổ sung, và cho điểm thấp hơn rõ rệt. Đồ án cài theo khuyến nghị của tác giả gốc. VSTAN chỉ chênh 1,9% so với Ludewig, còn GRU4Rec chênh 9,3%, nên phần chênh thêm đến từ cài đặt chứ không đến từ dữ liệu.

**27. Điểm của đồ án cao hơn Hidasi & Czapp gần 0,1 HR, vậy mô hình tốt hơn tác giả?**
Không. Hidasi & Czapp gộp các lượt lặp, còn đồ án giữ lượt lặp (42,61% đích Test là sản phẩm đã có trong phiên), nên bài toán của đồ án dễ hơn. Điều so được là chiều của kết luận: bản cài đặt chuẩn mạnh hơn bản bên thứ ba (0,5187 > 0,4639 HR trong bài), và ở đồ án GRU4Rec chuẩn vượt VSTAN.

### B5. Hệ thống, đóng góp và hướng phát triển

**28. Phần nào nhóm tự làm, phần nào dùng lại? Hệ thống chạy thế nào?**

| Loại | Nội dung |
| --- | --- |
| Dùng lại | Dữ liệu RetailRocket trên Kaggle (dùng nguyên bản); các thuật toán từ công bố gốc SKNN, STAN, VSTAN, GRU4Rec (nhóm tự cài lại, GRU4Rec có tham chiếu mã chính thức của tác giả); thư viện LightGBM, PyTorch, pandas |
| Nhóm tự viết | Toàn bộ gói `src/rr`: pipeline chống rò rỉ, bộ lọc ứng viên, KNN trên ma trận CSR, GRU4Rec gốc và đa hành vi, 29 đặc trưng và CoCartGraph, khung đánh giá theo lát cắt; cùng 10 notebook và 66 kiểm thử |

Cách chạy:
1. Cài thư viện từ `requirements.txt`.
2. Đặt 4 tệp CSV gốc vào `data/raw/`.
3. Chạy tuần tự các notebook NB01 → NB09.

Mỗi bước kiểm tra mã băm đầu vào; nếu dữ liệu bước trước thay đổi thì bước sau dừng lại. Hướng dẫn chi tiết nằm trong `README.md`.

**29. Hệ thống có dùng thực tế được không, độ trễ bao nhiêu?**
Hiện là hệ thống thử nghiệm ngoại tuyến; nhóm chưa đo độ trễ trực tuyến và chưa chạy A/B. Về thiết kế, Tầng 1 dùng ma trận thưa và tích vô hướng nên nhanh; Tầng 2 chỉ chấm khoảng 150 ứng viên mỗi truy vấn. Đây là kiến trúc truy hồi – xếp hạng thường dùng trong thực tế. Cách ghép thành sản phẩm ở slide 22: một lõi Tầng 1 dùng chung, hai Reranker cho hai ô "Tiếp tục mua" và "Có thể bạn cũng thích".

**30. Đứng ở góc độ khách hàng và cửa hàng, hệ thống có giúp được không, có tăng doanh thu không?**
- **Với khách:** giúp tốt việc nhắc lại đúng món khách đang cân nhắc. 84% lượt thêm giỏ là món đã xem trong phiên, và mô hình xếp chúng gần như luôn ở đầu (NDCG 0,96). Phần gợi ý món mới còn yếu (0,12 ở strong, 0,17 ở next); khách mới chưa tương tác chỉ có Popularity.
- **Với cửa hàng:** chưa khẳng định được doanh thu. Đoán đúng món khách đằng nào cũng mua không tạo thêm đơn; doanh thu tăng thêm nằm ở bán kèm và thay thế (Ô 2). RetailRocket không có giá rõ ràng và đồ án chưa chạy trực tuyến.
- **Cách kiểm chứng:** A/B test, so tỷ lệ thêm giỏ, chuyển đổi, doanh thu mỗi phiên và giá trị đơn trung bình giữa nhóm có và không có hệ thống; kèm lọc tồn kho thời gian thực vì đồ án đã tắt lọc `available`.

**31. Nếu có thêm thời gian, nhóm sẽ làm gì trước?**
Theo thứ tự ưu tiên:
1. Đặc trưng lịch sử nhiều phiên của visitor, để thu hẹp khoảng cách với Latifi.
2. Đặc trưng nội dung và danh mục cho sản phẩm mới ở bài toán strong (hiện 0,1205).
3. Thêm nguồn ứng viên để nâng trần độ phủ 78,46%.
4. Thử trên một bộ dữ liệu đa hành vi khác để kiểm chứng ngoài phân tích hậu nghiệm.

**32. Vì sao tỷ lệ đóng góp là 50/25/25?**
Tỷ lệ phản ánh khối lượng công việc trong bảng phân công:
- nhóm trưởng làm kiến trúc, hai mô hình chính, chấm Test, báo cáo và slide;
- hai thành viên còn lại mỗi người phụ trách trọn một mảng: một người làm dữ liệu và KNN, một người làm đánh giá, kiểm thử và đối chiếu.

Cả nhóm thống nhất tỷ lệ này.

---

## Phần C. Bảng số liệu tra nhanh

Nguồn: `reports/09_final/metrics.json` (Test) và `reports/05..08/metrics.json` (Validation). Chữ đậm là hệ thống cuối.

### C1. Bài toán 1 — next, Test (70.270 truy vấn)

| Mô hình | HR@20 | MRR@20 | NDCG@20 | Δ NDCG so với VSTAN |
| --- | ---: | ---: | ---: | ---: |
| Popularity | 0,0132 | 0,0033 | 0,0054 | −0,4306 |
| VSTAN | 0,6046 | 0,3853 | 0,4360 | — |
| GRU4Rec gốc | 0,6199 | 0,3941 | 0,4456 | +0,0096 |
| GRU4Rec đa hành vi | 0,6191 | 0,3935 | 0,4450 | +0,0090 |
| Reranker no_behavior (13 ĐT) | 0,6628 | 0,4253 | 0,4798 | +0,0438 |
| **Reranker behavior_features (29 ĐT)** | **0,6643** | **0,4283** | **0,4824** | **+0,0464 (+10,6%)** |

Fallback trên Test: VSTAN 15,49% truy vấn (2,33% bù toàn bộ); GRU4Rec 0%.

Theo lát cắt (NDCG@20 Test):

| Lát cắt | Số truy vấn | VSTAN | GRU4Rec gốc | Reranker no_behavior | Reranker behavior_features |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 bước | 30.076 | 0,4819 | 0,5042 | 0,5300 | 0,5304 |
| 2–4 bước | 24.061 | 0,4480 | 0,4552 | 0,4947 | 0,4986 |
| 5–9 bước | 8.591 | 0,3772 | 0,3658 | 0,4087 | 0,4145 |
| 10+ bước | 7.542 | 0,2815 | 0,2720 | 0,3131 | 0,3163 |
| Đích lặp | 29.921 | 0,8361 | 0,8375 | 0,9042 | 0,9081 |
| Đích mới | 40.369 | 0,1394 | 0,1551 | 0,1652 | 0,1668 |
| Đích là thêm giỏ / mua | 6.314 | 0,7877 | 0,7445 | 0,7865 | 0,7988 |

### C2. Bài toán 1 — thí nghiệm hành vi, Test (NDCG@20)

| Thí nghiệm | So sánh | NDCG@20 | Chênh lệch |
| --- | --- | --- | ---: |
| Hành vi ở Tầng 1 | GRU4Rec gốc → đa hành vi | 0,4456 → 0,4450 | −0,0006 |
| Hành vi ở Tầng 1, đích khác bước cuối (48.373) | GRU4Rec gốc → đa hành vi | 0,2298 → 0,2323 | +0,0025 |
| Hành vi ở Tầng 2 | Reranker no_behavior → behavior_features | 0,4798 → 0,4824 | +0,0026 |

### C3. Bài toán 2 — strong, Test (6.314 truy vấn)

| Mô hình | HR@20 | MRR@20 | NDCG@20 |
| --- | ---: | ---: | ---: |
| Popularity | 0,0209 | 0,0055 | 0,0087 |
| Luật "gợi ý lại món trong giỏ" | 0,2797 | 0,2583 | 0,2618 |
| GRU4Rec gốc | 0,8480 | 0,7154 | 0,7445 |
| GRU4Rec đa hành vi | 0,8476 | 0,7063 | 0,7377 |
| VSTAN | 0,8649 | 0,7649 | 0,7877 |
| Reranker no_behavior | 0,8871 | 0,7979 | 0,8178 |
| **Reranker behavior_features** | **0,8882** | **0,8091** | **0,8264** |

Đặc trưng hành vi theo lát cắt (NDCG@20, no_behavior → behavior_features):

| Lát cắt | Số truy vấn | NDCG@20 | Chênh lệch |
| --- | ---: | --- | ---: |
| Phiên 1 bước | 2.041 | 0,8660 → 0,8656 | −0,0004 |
| Phiên 2–4 bước | 2.245 | 0,8380 → 0,8429 | +0,0049 |
| Phiên 5–9 bước | 990 | 0,7688 → 0,7879 | +0,0192 |
| Phiên 10+ bước | 1.038 | 0,7261 → 0,7507 | +0,0245 |
| Đích chưa có trong giỏ | 4.664 | | +0,0015 |
| Đích mới (chưa có trong tiền tố) | 1.038 | 0,1134 → 0,1205 | +0,0071 |

Luật giỏ hàng và VSTAN theo độ dài tiền tố (strong, NDCG@20): 1 nhóm 0,0770 / 0,8560 · 2–4 nhóm 0,3671 / 0,8127 · 5–9 nhóm 0,3320 / 0,7265 · 10+ nhóm 0,3306 / 0,6576.

### C4. Validation (chọn mô hình)

| Mô hình | next NDCG@20 | strong NDCG@20 |
| --- | ---: | ---: |
| Popularity (`1:2:1`) | 0,0057 | — |
| SKNN / STAN / VSTAN | 0,4292 / 0,4493 / 0,4496 | VSTAN 0,7999 |
| GRU4Rec gốc (BPR-max) | 0,4574 | 0,7643 |
| GRU4Rec đa hành vi (BPR-max) | 0,4571 | — |
| Reranker no_behavior / behavior_features (OOF) | 0,4927 / 0,4952 | 0,8269 / 0,8370 |

### C5. Đối chiếu công bố — bài toán next (HR@20 / MRR@20)

Đồ án đo trên Test. Công bố lấy số trong bài; khác cách chia tập nên trị tuyệt đối chỉ để tham khảo (chỉ nói khi bị hỏi).

| Mô hình | Đồ án | Ludewig 2021 | Ludewig & Jannach 2018 | Hidasi & Czapp 2023 | Latifi 2021 |
| --- | --- | --- | --- | --- | --- |
| SKNN | Val 0,6136 / 0,3740 | 0,5788 / 0,3370 | S-KNN 0,583 / 0,337 | — | — |
| STAN | Val 0,6130 / 0,4001 | 0,5938 / 0,3638 | — | — | 0,6747 / 0,4411 |
| VSTAN | 0,6046 / 0,3853 | 0,5932 / 0,3636 | — | — | 0,6745 / 0,4397 |
| GRU4Rec | 0,6199 / 0,3941 (BPR-max) | 0,5669 / 0,3237 | 0,480 / 0,243 | 0,5187 / 0,2131 (chính thức); 0,4639 / 0,1773 (bên thứ ba) | 0,6172 / 0,4196 |
| Tốt nhất | **Reranker 0,6643 / 0,4283** | STAN 0,5938 / 0,3638 | S-SKNN 0,591 / 0,345 | BPR-max 0,5187 / 0,2131 | VSTAN_EBR 0,7062 / 0,4432 |

Quy luật tái hiện:

| Quy luật | Công bố | Đồ án | Kết luận |
| --- | --- | --- | --- |
| STAN/VSTAN xếp hạng tốt hơn SKNN | Ludewig 2021: MRR 0,3638 / 0,3636 so với 0,3370 | Val: MRR 0,4001 / 0,4007 so với 0,3740; HR ngang | Khớp ở MRR |
| Xếp hạng lại tăng điểm so với VSTAN | Latifi: HR +4,7%, MRR +0,8% | Test: HR +9,9%, MRR +11,2% | Khớp, tăng mạnh hơn |
| GRU4Rec so với VSTAN | Ludewig: GRU4Rec thấp hơn | Test: GRU4Rec 0,6199 > VSTAN 0,6046 HR | Khác, do bản cài đặt chuẩn |
