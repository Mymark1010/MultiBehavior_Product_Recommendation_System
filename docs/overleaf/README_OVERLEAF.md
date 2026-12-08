# Biên dịch Báo cáo LaTeX trên Overleaf

1. Nén thư mục `docs/overleaf/` thành tệp `.zip` và tải lên Overleaf (*Upload Project*).
2. Trong **Menu → Settings**, chọn **Compiler = XeLaTeX** (bắt buộc để hỗ trợ tiếng Việt qua `fontspec` + `polyglossia`) và **Main document = `main.tex`**.
3. Điền họ tên giảng viên hướng dẫn trong `chapters/00_cover.tex` (nếu cần), rồi bấm **Recompile**.

## Cấu trúc 7 chương

- `chapters/00_cover.tex`: Trang bìa và Lời nói đầu
- `chapters/01_gioi_thieu.tex`: Chương 1 — Giới thiệu
- `chapters/02_co_so_ly_thuyet.tex`: Chương 2 — Cơ sở lý thuyết và các mô hình liên quan
- `chapters/03_phan_tich_du_lieu.tex`: Chương 3 — Phân tích dữ liệu và tiền xử lý
- `chapters/04_xay_dung_mo_hinh.tex`: Chương 4 — Xây dựng và triển khai mô hình
- `chapters/05_thuc_nghiem_danh_gia.tex`: Chương 5 — Thực nghiệm và đánh giá kết quả
- `chapters/06_he_thong_kiem_thu.tex`: Chương 6 — Đóng gói hệ thống, kiểm thử và khó khăn – cách giải quyết
- `chapters/07_ket_luan.tex`: Chương 7 — Kết luận và hướng phát triển
- `refs.bib`: 5 công bố benchmark đối chiếu trên RetailRocket (4 mức ưu tiên)
- `facts.tex`: Toàn bộ hằng số thực nghiệm đồng bộ từ `reports/01..09/metrics.json`
