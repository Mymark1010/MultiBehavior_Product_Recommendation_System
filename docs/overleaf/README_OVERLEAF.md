# Hướng dẫn biên dịch báo cáo LaTeX trên Overleaf

Toàn bộ tệp trong thư mục `docs/overleaf/` đã đóng gói tự chứa chuẩn **XeLaTeX + Biber** để biên dịch trực tiếp báo cáo tiếng Việt trên Overleaf.

## Các bước biên dịch (3 bước)

1. Nén toàn bộ nội dung bên trong `docs/overleaf/` (`main.tex`, `facts.tex`, `refs.bib`, `chapters/`, `figures/`) thành một tệp `.zip` và tải lên Overleaf qua **New Project → Upload Project**.
2. Trong **Menu → Settings** trên Overleaf, chọn:
   - **Compiler:** `XeLaTeX`
   - **TeX Live version:** `2024` (hoặc bản mới nhất)
   - **Main document:** `main.tex`
3. Mở `chapters/00_cover.tex`, điền họ tên giảng viên hướng dẫn vào vị trí `[Điền họ tên giảng viên hướng dẫn]`, sau đó nhấn **Recompile** để xuất tệp PDF.
