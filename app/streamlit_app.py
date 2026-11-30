"""Demo: replay real validation sessions step by step.

    streamlit run app/streamlit_app.py

Needs the artifacts of notebooks 05-09 (reports/v1.5, models/v1.5). Every list goes through the same
candidate filter as the evaluation; the reranker of a session is the out-of-fold one that did not train on it.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pandas as pd
import streamlit as st

from rr.demo import Artifacts, Recommender, prefix_frame
from rr.display import blocks, reasons
from rr.evaluation import load_samples
from rr.io import MODELS_RUN, REPORTS_RUN
from rr.rerank import session_folds

MODEL_NAMES = {"rerank": "Reranker đa hành vi", "gru4rec": "GRU4Rec đa hành vi",
               "gru4rec_item": "GRU4Rec gốc", "knn": "Láng giềng theo phiên"}
EVENT_NAMES = {"view": "xem", "addtocart": "thêm giỏ", "transaction": "mua"}
COLORS = ["#4c78a8", "#f58518", "#54a24b", "#b279a2", "#e45756", "#72b7b2", "#9d755d", "#eeca3b", "#ff9da6"]
REQUIRED = [f"{REPORTS_RUN}/05_popularity.json", f"{REPORTS_RUN}/06_knn.json",
            f"{MODELS_RUN}/gru4rec/model.pt", f"{MODELS_RUN}/gru4rec_item/model.pt",
            f"{MODELS_RUN}/reranker/demo_fold0.txt", f"{MODELS_RUN}/reranker/demo_fold1.txt"]

st.set_page_config(page_title="Gợi ý theo phiên — RetailRocket", layout="wide")


@st.cache_resource(show_spinner="Đang nạp dữ liệu và mô hình…")
def load_context():
    data = Artifacts(ROOT)
    queries, _ = load_samples(ROOT, "validation")
    folds = pd.Series(session_folds(queries, 2, seed=data.protocol["seed"]), index=queries["session_id"].to_numpy())
    folds = folds[~folds.index.duplicated()]
    events = data.events[data.events["split"] == "validation"]
    events = events[events["session_id"].isin(folds.index)]
    groups = events.groupby("session_id")["group_index"].max()
    with_cart = set(events.loc[events["event"] == "addtocart", "session_id"])
    long_enough = groups[(groups >= 3) & (groups <= 30)].index
    sessions = sorted(long_enough, key=lambda s: (s not in with_cart, s))[:300]
    tree = pd.read_parquet(ROOT / "data/processed/category_tree.parquet")
    root_of = dict(zip(tree["categoryid"].astype(str), tree["root_categoryid"].astype(str)))
    return data, events, folds, sessions, with_cart, root_of


@st.cache_resource(show_spinner="Đang nạp mô hình…")
def load_recommender(kind: str) -> Recommender:
    return Recommender(ROOT, kind, artifacts=load_context()[0])


def chips(items, t, notes=None):
    """Product cards coloured by root category (the data has no names or images)."""
    data, *_, root_of = load_context()
    if not len(items):
        st.caption("— trống —")
        return
    cards = []
    for item, cat in zip(items, data.categories(items, t)):
        root = None if pd.isna(cat) else root_of.get(str(cat))
        color = "#888888" if root is None else COLORS[int(root) % len(COLORS)]
        note = (notes or {}).get(int(item), "")
        label = "chưa rõ danh mục" if pd.isna(cat) else f"danh mục {cat}"
        cards.append(f"<div style='display:inline-block;margin:3px;padding:6px 10px;border-radius:8px;"
                     f"border-left:6px solid {color};background:rgba(128,128,128,.12)'>"
                     f"<b>#{int(item)}</b> {note}<br><small>{label}</small></div>")
    st.markdown("".join(cards), unsafe_allow_html=True)


def recommend(kind, prefix, fold):
    rec = load_recommender(kind)
    top = rec.recommend(prefix, k=20, fold=fold)
    return rec, top


missing = [p for p in REQUIRED if not (ROOT / p).exists()]
if missing:
    st.error("Chưa có mô hình v1.5. Chạy `python scripts/run_pipeline.py` trước. Thiếu: " + ", ".join(missing))
    st.stop()

data, events, folds, sessions, with_cart, _ = load_context()
st.title("Gợi ý sản phẩm theo phiên")
st.caption("Phát lại phiên validation thật. Tỷ lệ trúng ở đây chỉ tính trên các bước đã phát, không phải kết quả đánh giá.")

with st.sidebar:
    kind = st.selectbox("Mô hình", list(MODEL_NAMES), format_func=MODEL_NAMES.get)
    session = st.selectbox("Phiên", sessions,
                           format_func=lambda s: f"{s} {'🛒' if s in with_cart else ''}")
session_events = events[events["session_id"] == session].sort_values(["group_index", "event_id"])
last_step = int(session_events["group_index"].max()) - 1

if st.session_state.get("session") != session:
    st.session_state.session, st.session_state.step = session, 1
previous, following, _ = st.columns([1, 1, 6])
if previous.button("◀ Bước trước") and st.session_state.step > 1:
    st.session_state.step -= 1
if following.button("Bước tiếp ▶") and st.session_state.step < last_step:
    st.session_state.step += 1
step = st.session_state.step

seen = session_events[session_events["group_index"] <= step]
upcoming = session_events[session_events["group_index"] == step + 1]
prefix = list(zip(seen["itemid"], seen["event"], seen["timestamp"]))
frame, t = prefix_frame(prefix)
fold = int(folds[session])

st.subheader(f"Khách đã làm (bước {step}/{last_step})")
st.write(" → ".join(f"{EVENT_NAMES[e]} #{i}" for i, e, _ in prefix[-12:]))

rec, top = recommend(kind, prefix, fold)
recommended = top["item_id"].tolist()
actual = list(dict.fromkeys(upcoming["itemid"]))
hit = bool(set(actual) & set(recommended))
history = st.session_state.setdefault("hits", {})
history[(kind, session, step)] = hit
played = [v for (k, *_), v in history.items() if k == kind]

left, middle, right = st.columns(3)
left.metric("Bước này", "trúng" if hit else "trượt")
middle.metric("Tỷ lệ trúng đã phát", f"{sum(played) / len(played):.0%}")
right.metric("Số bước đã phát", len(played))
st.markdown("**Khách thực sự làm tiếp:** " + ", ".join(
    f"{EVENT_NAMES[e]} #{i} {'✅' if i in recommended else '❌'}" for i, e in zip(upcoming["itemid"], upcoming["event"])))

rules = data.protocol["display"]
# the whole candidate ranking: with only the first 50, sold-out items and the category cap left fewer than
# 10 items in about half of the steps
shown = blocks(frame, t, rec.last_candidates, data.filter, data.builder.graph,
               lambda items: data.categories(items, t), rules["max_per_category"], rules["list_length"])
marks = {int(i): "✅" for i in actual}

st.subheader("Xem lại gần đây")
chips(shown["recently_viewed"], t, marks)
st.subheader("Có thể bạn thích")
chips(shown["discover"], t, marks)
if kind == "rerank" and rec.last_features is not None:
    with st.expander("Vì sao gợi ý những món này?"):
        st.table(pd.DataFrame([{"Sản phẩm": int(i), "Lý do": "; ".join(reasons(rec.last_features.loc[i]))}
                               for i in shown["discover"] if i in rec.last_features.index]))
if len(shown["bought_together"]):
    st.subheader("Thường mua kèm")
    chips(shown["bought_together"], t, marks)
st.caption(f"Đã ẩn {shown['hidden_sold_out']} món hết hàng.")

with st.expander("Top-20 của mô hình (danh sách được chấm điểm)"):
    st.dataframe(top, hide_index=True)

st.subheader("Thử đổi hành vi ở bước cuối")
current = seen[seen["group_index"] == step]["event"]
default = "addtocart" if (current == "view").all() else "view"
choice = st.radio("Nếu bước cuối là", ["view", "addtocart"], format_func=EVENT_NAMES.get,
                  index=["view", "addtocart"].index(default), horizontal=True)
changed = [(i, choice if ts == t else e, ts) for i, e, ts in prefix]
_, other = recommend(kind, changed, fold)
alternative = other["item_id"].tolist()
before, after = st.columns(2)
with before:
    st.markdown("**Như khách đã làm**")
    chips(recommended[:10], t, {i: "⬇ rời danh sách" for i in recommended[:10] if i not in alternative[:10]})
with after:
    st.markdown(f"**Nếu là “{EVENT_NAMES[choice]}”**")
    chips(alternative[:10], t, {i: "🆕" for i in alternative[:10] if i not in recommended[:10]})
if kind == "gru4rec_item":
    st.info("GRU4Rec gốc không nhận loại hành vi, nên hai danh sách giống nhau.")
elif kind == "knn" and len(set(data.knn_report["selected"][load_recommender("knn").family]["weights"].values())) == 1:
    st.info("Láng giềng theo phiên đã chọn trọng số hành vi đều trên validation, nên đổi hành vi không làm đổi danh sách.")
