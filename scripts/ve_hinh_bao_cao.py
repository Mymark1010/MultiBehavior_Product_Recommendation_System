"""Vẽ các hình của báo cáo từ reports/*/metrics.json (không cần dữ liệu gốc).

Chạy: python scripts/ve_hinh_bao_cao.py  ->  reports/figures/hinh_*.png
Hình 4.5 cần dữ liệu Parquet (không có trên GitHub) nên không vẽ ở đây.
Cần thêm gói matplotlib (không nằm trong requirements.txt của phần mô hình).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "reports/figures"
NAVY, MID, LIGHT, RED = "#003569", "#5F86AC", "#B9CBDD", "#C00000"
INK, MUTED, GRID = "#1F2A36", "#5B6876", "#DDE3E9"
INSTALLED = {f.name for f in font_manager.fontManager.ttflist}
FONTS = [f for f in ("Arial", "Liberation Sans", "DejaVu Sans") if f in INSTALLED]
plt.rcParams.update({"font.family": FONTS, "font.size": 9.5, "text.color": INK,
                     "axes.labelcolor": MUTED, "xtick.color": INK, "ytick.color": MUTED, "axes.edgecolor": GRID,
                     "axes.spines.top": False, "axes.spines.right": False, "savefig.dpi": 220,
                     "savefig.bbox": "tight", "savefig.facecolor": "white"})


def load(name: str) -> dict:
    return json.loads((ROOT / f"reports/{name}/metrics.json").read_text(encoding="utf-8"))


def vn(value: float, digits: int = 4, sign: bool = False) -> str:
    text = f"{abs(value):.{digits}f}".replace(".", ",")
    return ("+" if value > 0 else "−" if value < 0 else "") + text if sign else text


def save(fig, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name)
    plt.close(fig)
    print("đã vẽ", name)


def columns(labels, values, highlight, name, ylabel, muted=()):
    fig, ax = plt.subplots(figsize=(7.1, 3.35))
    colors = [NAVY if i in highlight else LIGHT if i in muted else MID for i in range(len(values))]
    ax.bar(range(len(values)), values, width=0.62, color=colors, zorder=2)
    top = max(values)
    for i, v in enumerate(values):
        ax.text(i, v + top * 0.015, vn(v), ha="center", va="bottom", fontsize=9,
                fontweight="bold" if i in highlight else "normal")
    ax.set_xticks(range(len(labels)), labels, fontsize=8.3)
    ax.tick_params(length=0)
    ax.set_ylabel(ylabel)
    ax.set_ylim(0, top * 1.12)
    ax.yaxis.set_major_formatter(lambda v, _: vn(v, 1))
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.spines["left"].set_visible(False)
    save(fig, name)


def hinh_1_1():
    r = load("01_events_clean")
    counts, total = r["clean_event_counts"], r["clean_rows"]
    rows = [("Xem", counts["view"]), ("Thêm giỏ", counts["addtocart"]), ("Mua", counts["transaction"])]
    fig, ax = plt.subplots(figsize=(7.1, 2.0))
    for y, (name, n) in enumerate(rows):
        share = 100 * n / total
        ax.barh(y, share, height=0.5, color=NAVY if y == 0 else MID, zorder=2)
        ax.text(share + 1, y, f"{vn(share, 2)}%  ({format(n, ',').replace(',', '.')} sự kiện)", va="center", fontsize=9.5)
    ax.set_yticks(range(3), [n for n, _ in rows], color=INK)
    ax.invert_yaxis()
    ax.set_xlim(0, 128)
    ax.set_xticks(range(0, 101, 20))
    ax.tick_params(length=0)
    ax.set_xlabel(f"Tỷ lệ trong {format(total, ',').replace(',', '.')} sự kiện sau làm sạch (%)")
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.spines["bottom"].set_visible(False)
    ax.spines["left"].set_visible(False)
    save(fig, "hinh_1_1_hanh_vi.png")


def hinh_3_1():
    fig, ax = plt.subplots(figsize=(7.3, 4.75))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 65)
    ax.axis("off")

    def box(x, y, w, h, title, body="", fill="white", ink=INK, edge=MID, size=8.6):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=1.1", facecolor=fill,
                                    edgecolor=edge, linewidth=1.0, zorder=2))
        if body:
            lines = body.count("\n") + 1
            gap = 2.45
            top = y + h / 2 + (lines * gap) / 2
            ax.text(x + w / 2, top, title, ha="center", va="center", fontsize=size, fontweight="bold", color=ink, zorder=3)
            ax.text(x + w / 2, top - gap * (lines + 1) / 2 - 0.25, body, ha="center", va="center", fontsize=7.4,
                    color=ink, zorder=3, linespacing=1.25)
        else:
            ax.text(x + w / 2, y + h / 2, title, ha="center", va="center", fontsize=size, color=ink, zorder=3)

    def arrow(x1, y1, x2, y2, style="-", color=MUTED):
        ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=9, linewidth=1.1,
                                     linestyle=style, color=color, shrinkA=0, shrinkB=0, zorder=1))

    ax.text(0, 63.2, "NGOẠI TUYẾN: CHUẨN BỊ VÀ HUẤN LUYỆN", fontsize=8.4, fontweight="bold", color=NAVY)
    steps = [("Dữ liệu gốc", "4 tệp CSV\nRetailRocket"), ("Tiền xử lý", "phiên 30 phút,\nchia 80/10/10"),
             ("Học Tầng 1", "trên Train"), ("Học Tầng 2", "trên Validation,\n2 fold OOF"),
             ("Học lại Tầng 1", "trên Train +\nValidation")]
    w, gap = 17.2, 3.5
    for i, (t, b) in enumerate(steps):
        x = i * (w + gap)
        box(x, 50.5, w, 10.3, t, b, fill="#F1F5F9")
        if i:
            arrow(x - gap + 0.3, 55.6, x - 0.3, 55.6)
    ax.text(0, 45.2, "KHI GỢI Ý TẠI MỐC t", fontsize=8.4, fontweight="bold", color=NAVY)

    box(0, 19.5, 14.5, 10, "Tiền tố phiên", "các bước đã\nquan sát đến t", fill="#F1F5F9")
    ax.add_patch(FancyBboxPatch((18.5, 3.2), 27, 40, boxstyle="round,pad=0,rounding_size=1.1", facecolor="#F7F9FB",
                                edgecolor=MID, linewidth=1.0, zorder=0.5))
    ax.text(32, 40.9, "TẦNG 1: TRUY HỒI", ha="center", va="center", fontsize=8.0, fontweight="bold", color=NAVY)
    sources = [("VSTAN", False), ("GRU4Rec gốc", False), ("Sản phẩm trong tiền tố", False),
               ("GRU4Rec đa hành vi", True), ("Đồ thị đồng xem", True),
               ("Các phiên trước của khách", True)]
    for i, (name, new) in enumerate(sources):
        y = 33.6 - i * 5.55
        box(20, y, 24, 4.5, name, fill="#E3ECF5" if new else "white", size=7.9)
    box(49.5, 17.5, 15.2, 14, "Hợp lại", "khoảng 216\nứng viên mỗi\ntruy vấn", fill="white")
    box(68.5, 17.5, 14.5, 14, "TẦNG 2", "42 đặc trưng,\nLightGBM\nLambdaRank", fill=NAVY, ink="white", edge=NAVY)
    box(87, 27.3, 13, 9.2, "Lọc và bù", "hợp lệ tại t, bù\nPopularity")
    box(87, 12.5, 13, 9.2, "Top-20", "next và strong", fill="#F1F5F9")
    arrow(14.8, 24.5, 18.2, 24.5)
    arrow(45.8, 24.5, 49.2, 24.5)
    arrow(64.8, 24.5, 68.2, 24.5)
    arrow(83.3, 24.5, 86.7, 30.5)
    arrow(93.5, 27.0, 93.5, 22.0)
    ax.plot([91.4, 91.4, 75.8], [50.2, 47.6, 47.6], color=MUTED, linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
    ax.plot([75.8, 32], [47.6, 47.6], color=MUTED, linewidth=1.0, linestyle=(0, (4, 3)), zorder=1)
    arrow(32, 47.6, 32, 43.5)
    arrow(75.8, 47.6, 75.8, 31.8)
    ax.text(54, 48.5, "mô hình đã học", ha="center", va="bottom", fontsize=7.4, color=MUTED)
    ax.add_patch(FancyBboxPatch((49.5, 5.0), 3, 2.6, boxstyle="round,pad=0,rounding_size=0.5", facecolor="#E3ECF5",
                                edgecolor=MID, linewidth=0.8))
    ax.text(53.6, 6.3, "nguồn chỉ có ở bản cuối", va="center", fontsize=7.6, color=MUTED)
    save(fig, "hinh_3_1_kien_truc.png")


def results():
    r9, r11 = load("09_final"), load("11_test_reranker_mo_rong")
    return r9, r11, (lambda rep, part="all": rep[part]["ndcg@20"])


def hinh_4_1():
    r9, r11, n = results()
    a, b, c = r9["results"], r9["reranker"]["next"]["reports"], r11["reranker"]["next"]["reports"]
    values = [n(a["popularity"]), n(a["vstan"]), n(a["gru4rec_item"]), n(a["gru4rec"]), n(b["no_behavior"]),
              n(b["behavior_features"]), n(c["session_signals"]), n(c["full_signals"])]
    labels = ["Popularity", "VSTAN", "GRU4Rec\ngốc", "GRU4Rec\nđa hành vi", "Hai tầng\n13 ĐT",
              "Hai tầng\n29 ĐT", "Hai tầng\n36 ĐT", "Hai tầng\n42 ĐT"]
    columns(labels, values, {7}, "hinh_4_1_next.png", "NDCG@20, bài toán next")


def hinh_4_2():
    r9, r11, n = results()
    a, b, c = r9["results"], r9["reranker"]["strong"]["reports"], r11["reranker"]["strong"]["reports"]
    values = [n(a["popularity"], "strong_behavior_targets"), n(b["rule: cart items"]), n(b["base: gru4rec_item"]),
              n(b["base: vstan"]), n(b["no_behavior"]), n(b["behavior_features"]), n(c["session_signals"]),
              n(c["full_signals"])]
    labels = ["Popularity", "Luật món\ntrong giỏ", "GRU4Rec\ngốc", "VSTAN", "Hai tầng\n13 ĐT",
              "Hai tầng\n29 ĐT", "Hai tầng\n36 ĐT", "Hai tầng\n42 ĐT"]
    columns(labels, values, {7}, "hinh_4_2_strong.png", "NDCG@20, bài toán strong")


def hinh_4_3():
    r9 = load("09_final")
    t1, t2 = r9["behavior_vs_item_only"], r9["reranker_contribution"]
    rows = [("Tầng 1, next", t1["all"]), ("Tầng 1, strong", t1["strong_behavior_targets"]), ("Tầng 2, next", t2[0]),
            ("Tầng 2, strong", t2[1]), ("Tầng 2, strong,\nđích chưa có trong giỏ", t2[2])]
    fig, ax = plt.subplots(figsize=(7.1, 2.75))
    ax.axvline(0, color=MUTED, linewidth=1.1, zorder=1)
    for y, (_, r) in enumerate(rows):
        color = RED if r["mean_diff"] < 0 else NAVY
        ax.scatter([r["mean_diff"]], [y], s=52, color=color, edgecolor="white", linewidth=1.5, zorder=3)
        ax.text(0.0118, y, vn(r["mean_diff"], 4, True), va="center", fontsize=8.8)
    ax.set_yticks(range(len(rows)), [r[0] for r in rows], color=INK)
    ax.set_ylim(4.55, -0.45)
    ax.set_xlim(-0.0115, 0.0148)
    ax.set_xticks([-0.01, -0.005, 0, 0.005, 0.01])
    ax.xaxis.set_major_formatter(lambda v, _: vn(v, 3, True) if v else "0")
    ax.tick_params(length=0)
    ax.set_xlabel("Thay đổi NDCG@20 khi thêm tín hiệu hành vi (Test)", x=0.437)
    ax.grid(axis="x", color=GRID, linewidth=0.8, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_visible(False)
    save(fig, "hinh_4_3_vi_tri_hanh_vi.png")


def hinh_4_4():
    r9, r11, n = results()
    b, c = r9["reranker"]["strong"]["reports"], r11["reranker"]["strong"]["reports"]
    reps = [b["base: gru4rec_item"], b["base: vstan"], b["no_behavior"], b["behavior_features"], c["session_signals"],
            c["full_signals"]]
    labels = ["GRU4Rec\ngốc", "VSTAN", "Hai tầng\n13 ĐT", "Hai tầng\n29 ĐT", "Hai tầng\n36 ĐT",
              "Hai tầng\n42 ĐT"]
    fig, ax = plt.subplots(figsize=(7.1, 3.3))
    for k, (part, color, name) in enumerate([("repeat_targets", NAVY, "Đích đã có trong phiên"),
                                             ("new_targets", LIGHT, "Đích mới")]):
        values = [n(r, part) for r in reps]
        xs = [i + (k - 0.5) * 0.36 for i in range(len(reps))]
        ax.bar(xs, values, width=0.34, color=color, label=name, zorder=2)
        for x, v in zip(xs, values):
            ax.text(x if k == 0 else x - 0.15, v + 0.012, vn(v), ha="center" if k == 0 else "left", va="bottom", fontsize=8)
    ax.set_xticks(range(len(labels)), labels, fontsize=8.5)
    ax.tick_params(length=0)
    ax.set_ylim(0, 1.17)
    ax.set_yticks([0, 0.2, 0.4, 0.6, 0.8, 1.0])
    ax.yaxis.set_major_formatter(lambda v, _: vn(v, 1))
    ax.set_ylabel("NDCG@20, bài toán strong")
    ax.grid(axis="y", color=GRID, linewidth=0.8, zorder=0)
    ax.spines["left"].set_visible(False)
    ax.legend(loc="upper left", ncols=2, frameon=False, fontsize=8.8, bbox_to_anchor=(0, 1.04))
    save(fig, "hinh_4_4_dich_lap_moi.png")


if __name__ == "__main__":
    for draw in (hinh_1_1, hinh_3_1, hinh_4_1, hinh_4_2, hinh_4_3, hinh_4_4):
        draw()
