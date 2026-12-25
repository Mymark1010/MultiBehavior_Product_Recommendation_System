"""Streamlit version of the demo shop. Run from the project root: ``streamlit run demo/streamlit_app.py``.

Same engine as ``demo.server``; the rules of the boxes are in :mod:`demo.shop`. The engine is loaded once and shared by
all visitors; each visitor's session lives in ``st.session_state``.
"""
from __future__ import annotations

import sys
from html import escape
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:  # streamlit only adds the folder of this file
    sys.path.insert(0, str(ROOT))

from demo.reload import refresh

VERSION = refresh(st.cache_resource.clear)  # before the other demo modules: an update can leave old ones in memory

from demo.shop import (HISTORY_SIZE, MAX_STEPS, boxes, cart_items, prefix_state, rotate_photos, session_items,
                       visible_departments)
from demo.taxonomy import BEHAVIOR_LABEL, DISCLAIMER, STORE_NAME, STORE_TAGLINE

HOME_DEPT_ROWS = 6  # departments with a product row on the home page (all of them have a tile)

st.set_page_config(page_title=f"{STORE_NAME} · Mua sắm trực tuyến", page_icon="🛍️", layout="wide")
st.html("""<style>
.block-container { padding-top: 5rem; }
[class*="st-key-strip-"] { overflow-x: auto; padding-bottom: 8px; }
[class*="st-key-card-"] { position: relative; background: #fff; color: #1f1f1f; }
[class*="st-key-card-"] img { width: 100%; height: 150px; object-fit: cover; border-radius: 8px; }
[class*="st-key-card-"] button p { text-align: left; font-size: 13px; }
[class*="st-key-open-"] button { height: 42px; overflow: hidden; align-items: flex-start; }
/* The cards stay white in dark mode, so their text cannot follow the theme colour. */
[class*="st-key-open-"] button p { color: #1f1f1f; font-size: 13px; line-height: 1.45; display: -webkit-box;
  -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; white-space: normal; }
[class*="st-key-open-"] button:hover p { color: #b91c1c; }
[class*="st-key-add-"] button { background: #fff; color: #1f1f1f; border-color: #cbd5e1; }
.price { color: #d0011b; font-weight: 700; }
.muted { color: #6b7280; font-size: 12px; }
.why { color: #1d4ed8; font-size: 12px; line-height: 1.3; height: 32px; }
.flag { display: inline-block; font-size: 11px; font-weight: 700; color: #fff; background: #64748b; border-radius: 6px; padding: 1px 7px; }
.flag.cart { background: #c2410c; } .flag.buy { background: #15803d; }
</style>""")


@st.cache_resource(show_spinner="Đang nạp mô hình và dữ liệu (khoảng 30 giây ở lần đầu)…")
def load_demo(version: str):
    from demo.fetch import ensure_assets
    ensure_assets()  # does nothing on a machine that has the project data
    from demo.server import Demo
    demo = Demo()
    return demo, demo.home()


try:
    D, HOME = load_demo(VERSION)
except OSError as exc:  # missing file, or the bundle could not be downloaded
    st.error(f"Thiếu dữ liệu hoặc mô hình, hoặc không tải được gói dữ liệu: {exc}. Xem demo/README.md.")
    st.stop()

S = st.session_state
DEPTS = visible_departments(D.departments)
DEPT_IDS = {d["id"] for d in DEPTS}


def number(x) -> str:
    return f"{int(x):,}".replace(",", ".")


def vnd(x) -> str:
    return f"{number(x)}₫"


def photo_name(itemid: int):
    return S.photos.get(itemid) or D.photo_name(itemid)


def type_of(itemid: int):
    return D.catalog.at[itemid, "type_key"]


def photo(itemid: int):
    name = photo_name(itemid)
    path = D.photo_file(name) if name else None
    return str(path) if path else D.svg(itemid)


# ---------------------------------------------------------------- session and navigation
def go(kind: str, **params):
    S.page = {"kind": kind, **params}


def act(events: list) -> bool:
    """Append one timestamp group to the session; False when the session is full."""
    if len(S.groups) >= MAX_STEPS:
        S.toasts.append("⚠ Phiên đã quá dài, hãy bấm ↻ Phiên mới.")
        return False
    S.groups = S.groups + [events]
    return True


def open_item(itemid: int):
    go("product", id=itemid)
    act([(itemid, "view")])


def add_to_cart(itemid: int):
    if act([(itemid, "addtocart")]):
        S.toasts.append(f"✓ Đã thêm {D.item(itemid)['name']} vào giỏ hàng")


def buy(ids: list):
    if ids and act([(i, "transaction") for i in ids]):
        S.order = ids


def new_session():
    if S.groups:
        S.history = [{"no": S.session_no, "groups": S.groups}, *S.history][:HISTORY_SIZE]
    S.session_no = max([S.session_no, *(h["no"] for h in S.history)]) + 1
    S.groups = []
    go("home")
    S.toasts.append(f"✓ Đang ở Phiên #{S.session_no}, gợi ý bắt đầu mới.")


def restore_session(index: int):
    S.groups, S.session_no = S.history[index]["groups"], S.history[index]["no"]


def reset_all():
    S.groups, S.history, S.session_no = [], [], 1
    go("home")


def search():
    if S.search_text.strip():
        go("search", q=S.search_text.strip())


def recommend() -> dict:
    """Engine output for the session; the last one is kept, so that a click elsewhere computes nothing."""
    key = (S.session_no, S.groups)
    if S.get("rec", (None,))[0] != key:
        with st.spinner("Đang cập nhật gợi ý…"):
            S.rec = key, D.live(S.groups, session_no=S.session_no)
    return S.rec[1]


if "groups" not in S:
    S.groups, S.history, S.session_no, S.toasts, S.order = [], [], 1, [], None
    S.photos = {}
    go("home")
    q = st.query_params  # links: ?item=ID (counts as a view), ?dept=ID, ?q=text
    if q.get("item", "").isdigit() and int(q["item"]) in D.catalog.index:
        open_item(int(q["item"]))
    elif q.get("dept", "").isdigit() and int(q["dept"]) in DEPT_IDS:
        go("dept", id=int(q["dept"]), page=0)
    elif q.get("q", "").strip():
        go("search", q=q["q"].strip())

STATE = prefix_state(S.groups)


# ---------------------------------------------------------------- components
def flag(itemid: int) -> str:
    s = STATE.get(itemid)
    if not s:
        return ""
    cls, label = ("cart", "Trong giỏ") if s["cart"] else ("buy", "Đã mua") if s["buy"] else ("", "Đã xem")
    return f'<span class="flag {cls}">{label}</span>'


def card(itemid: int, zone: str, why: str | None = None):
    it = D.item(itemid)
    with st.container(border=True, key=f"card-{zone}-{itemid}", width=190, gap="xsmall"):
        st.image(photo(itemid), width="stretch")
        st.button(it["name"], key=f"open-{zone}-{itemid}", type="tertiary", on_click=open_item, args=(itemid,))
        sold = f"Đã bán {number(it['n_buy'])}" if it["n_buy"] else f"{number(it['n_events'])} lượt quan tâm"
        note = f'<div style="height:24px">{flag(itemid)}</div>' if why is None else f'<div class="why">{escape(why)}</div>'
        st.html(f'<div class="price">{vnd(it["price"])}</div>{note}<div class="muted">{sold}</div>')
        st.button("+ Giỏ", key=f"add-{zone}-{itemid}", on_click=add_to_cart, args=(itemid,), width="stretch")


def spread_photos(ids: list):
    """Neighbours of one type that would share a photo get another photo of the type, for the rest of the visit."""
    S.photos.update(rotate_photos(ids, photo_name, lambda i: D.photos_of[type_of(i)]))


def cards(ids, zone: str, wrap: bool = False, why: dict | None = None):
    """A row of cards; ``wrap`` makes it a grid."""
    ids = [int(i) for i in ids]
    spread_photos(ids)
    with st.container(horizontal=True, wrap=wrap, key=f"{'grid' if wrap else 'strip'}-{zone}"):
        for i in ids:
            card(i, zone, why and why[i])


BOX_TEXT = {
    "popularity": ("🔥 Sản phẩm nổi bật", "Phiên chưa có tương tác: xếp theo độ phổ biến."),
    "strong": ("🛍️ Có thể bạn sẽ mua", "Sản phẩm bạn có khả năng thêm giỏ hoặc mua."),
    "next": ("✨ Có thể bạn cũng thích", "Sản phẩm khác bạn có thể xem tiếp."),
}
LABEL_NOTE = "Tên/ảnh minh họa theo danh mục; mô hình chỉ thấy mã sản phẩm, mã danh mục và hành vi."


def recommendation_boxes(current: int | None = None):
    recent = session_items(S.groups, current)
    if recent:
        st.subheader("🕒 Trong giỏ / Bạn vừa xem")
        cards(recent, "recent")
    result = recommend()
    for name, items in boxes(result, S.groups, current).items():
        if items:
            title, text = BOX_TEXT[name]
            st.subheader(title)
            st.caption(f"{text}  \n{LABEL_NOTE}")
            cards([i for i, _ in items], name, why=dict(items))
            if name != "popularity" and result["n_unavailable"]:
                st.caption(f"Đã ẩn {result['n_unavailable']} sản phẩm hết hàng")


@st.dialog("🛒 Giỏ hàng")
def cart_dialog():
    ids = cart_items(S.groups)
    if not ids:
        st.write("Giỏ hàng trống.")
        return
    for i in ids:
        it = D.item(i)
        left, right = st.columns([1, 4], wrap=False)
        left.image(photo(i), width=64)
        right.html(f'{escape(it["name"])}<br><span class="price">{vnd(it["price"])}</span>')
    st.markdown(f"**Tổng ({len(ids)} sản phẩm): {vnd(sum(D.item(i)['price'] for i in ids))}**")
    if st.button("Thanh toán", type="primary", width="stretch", key="checkout"):
        buy(ids)
        st.rerun()


@st.dialog("🎉 Đặt hàng thành công")
def order_dialog(ids: list):
    for i in ids:
        st.write(f"• {D.item(i)['name']}")
    st.markdown(f"{len(ids)} sản phẩm · tổng thanh toán **{vnd(sum(D.item(i)['price'] for i in ids))}**")
    st.caption("Đơn hàng giả lập. Danh sách gợi ý đã được cập nhật theo đơn hàng của bạn.")
    if st.button("Tiếp tục mua sắm", type="primary", key="order-close"):
        st.rerun()


@st.dialog("Nguồn ảnh & giấy phép", width="large")
def credits_dialog():
    st.caption(DISCLAIMER)
    rows = "".join(f'<div><b>{escape(p["file"])}</b> · <a href="{escape(p["landing"])}" target="_blank" rel="noopener">'
                   f'{escape(p["title"] or "")}</a> · {escape(p["creator"] or "")} · {escape(p["license"] or "")}</div>'
                   for p in D.credits["photos"])
    with st.container(height=420):
        st.html(f'<div style="font-size:12px">{rows}</div>')


# ---------------------------------------------------------------- pages
def home_page():
    recommendation_boxes()
    st.subheader("Danh mục ngành hàng")
    with st.container(horizontal=True):
        for d in DEPTS:
            st.button(f"{d['emoji']} {d['name']} ({number(d['n_items'])})", key=f"tile-{d['id']}", on_click=go,
                      args=("dept",), kwargs={"id": d["id"], "page": 0})
    if S.groups:  # an empty session already shows this list on top
        st.subheader("🔥 Sản phẩm bán chạy")
        cards(HOME["bestsellers"], "best")
    for r in [r for r in HOME["rows"] if r["dept"]["id"] in DEPT_IDS][:HOME_DEPT_ROWS]:
        st.subheader(f"{r['dept']['emoji']} {r['dept']['name']}")
        cards(r["items"], f"row{r['dept']['id']}")


def dept_page(dept: int, page: int):
    data = D.department(dept, page)
    d = data["dept"]
    st.subheader(f"{d['emoji']} {d['name']}")
    st.caption(f"{number(d['n_items'])} sản phẩm · {d['n_leaf_categories']} nhóm danh mục")
    cards(data["ids"], "dept", wrap=True)
    left, mid, right = st.columns(3)
    left.button("‹ Trước", key="prev", disabled=page == 0, on_click=go, args=("dept",),
                kwargs={"id": dept, "page": page - 1})
    mid.write(f"Trang {page + 1} / {data['pages']}")
    right.button("Sau ›", key="following", disabled=page + 1 >= data["pages"], on_click=go, args=("dept",),
                 kwargs={"id": dept, "page": page + 1})


def search_page(text: str):
    ids = D.search(text)["ids"]
    st.html(f"<h3>Kết quả cho “{escape(text)}” · {len(ids)} sản phẩm</h3>")
    if ids:
        cards(ids, "search", wrap=True)
    else:
        st.write("Không tìm thấy sản phẩm phù hợp. Hãy thử “tai nghe”, “váy”, “sofa” hoặc nhập mã sản phẩm.")


def product_page(itemid: int):
    it = D.item(itemid)
    left, right = st.columns([2, 3], gap="large")
    left.image(photo(itemid), width=420)
    c = D.credit_of.get(photo_name(itemid))
    left.html('<div class="muted">' + (
        f'Ảnh minh họa: <a href="{escape(c["landing"])}" target="_blank" rel="noopener">{escape(c["title"] or "")}</a> · '
        f'{escape(c["creator"] or "")} · {escape(c["license"] or "")} · {escape(c["source"] or "")}'
        if c else "Ảnh minh họa tạo tự động.") + "</div>")
    with right:
        st.caption(f"{it['dept_name']} › {it['type']}")
        st.subheader(it["name"])
        st.write(f"Đã bán **{number(it['n_buy'])}** · **{number(it['n_cart'])}** lượt thêm giỏ · "
                 f"**{number(it['n_events'])}** lượt quan tâm")
        st.html(f'<div class="price" style="font-size:28px">{vnd(it["price"])}</div>')
        with st.container(horizontal=True):
            st.button("🛒 Thêm vào giỏ hàng", key="product-add", on_click=add_to_cart, args=(itemid,))
            st.button("Mua ngay", key="product-buy", type="primary", on_click=buy, args=([itemid],))
        s = STATE.get(itemid, {})
        if s.get("cart"):
            st.info("Sản phẩm đang nằm trong giỏ hàng của bạn.", icon="🛒")
        elif s.get("buy"):
            st.success("Bạn đã mua sản phẩm này trong phiên hiện tại.", icon="✅")
    recommendation_boxes(itemid)


# ---------------------------------------------------------------- layout
with st.sidebar:
    st.subheader(f"🕒 Phiên #{S.session_no} · {len(S.groups)} tương tác")
    st.button("↻ Phiên mới", key="new-session", on_click=new_session, width="stretch", type="primary",
              help="Giả lập nghỉ hơn 30 phút để tách phiên")
    if not S.groups:
        st.caption("Chưa có tương tác nào trong phiên này.")
    for n, group in enumerate(S.groups, 1):
        for i, e in group:
            st.markdown(f"{n}. **{BEHAVIOR_LABEL[e]}** · {D.item(i)['name']}")
    if S.history:
        st.divider()
        st.caption("Các phiên trước")
        for k, h in enumerate(S.history):
            st.button(f"Mở lại phiên #{h['no']} · {len(h['groups'])} bước", key=f"restore-{k}", on_click=restore_session,
                      args=(k,), width="stretch")
    if S.groups or S.history:
        st.button("🗑 Xóa toàn bộ lịch sử phiên", key="reset", on_click=reset_all, width="stretch")

brand, box, cart = st.columns([3, 6, 2], vertical_alignment="center")
brand.button(f"🛍️ {STORE_NAME}", key="brand", type="tertiary", on_click=go, args=("home",), help="Về trang chủ")
box.text_input("Tìm kiếm", key="search_text", on_change=search, label_visibility="collapsed",
               placeholder="Tìm tai nghe, váy, nồi cơm điện… hoặc nhập mã sản phẩm")
open_cart = cart.button(f"🛒 Giỏ hàng ({len(cart_items(S.groups))})", key="cart", width="stretch")

page = S.page
if page["kind"] == "product":
    product_page(page["id"])
elif page["kind"] == "dept":
    dept_page(page["id"], page["page"])
elif page["kind"] == "search":
    search_page(page["q"])
else:
    home_page()

st.divider()
st.caption(f"**{STORE_TAGLINE}**  \n{DISCLAIMER}  \nDữ liệu: [Retailrocket recommender system dataset]"
           "(https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset), đã lọc và xử lý lại, giấy phép "
           "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/); chỉ dùng phi thương mại.")
open_credits = st.button("Nguồn ảnh & giấy phép", key="credits", type="tertiary")

for text in S.toasts:
    st.toast(text)
S.toasts = []
if S.order:
    ids, S.order = S.order, None
    order_dialog(ids)
elif open_cart:
    cart_dialog()
elif open_credits:
    credits_dialog()
