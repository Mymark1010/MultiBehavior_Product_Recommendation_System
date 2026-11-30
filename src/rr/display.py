"""Display rules of the demo (protocol -> display). They never change the evaluated Top-20.

Three blocks: ``recently_viewed`` (no model), ``discover`` (model ranking without items of the session,
at most a few items per category) and ``bought_together`` (co-cart graph of the items in the cart).
Every block goes through the same candidate filter as the evaluation, so sold-out items never show up.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def eligible_only(items, t: int, flt):
    """(items that pass the candidate filter at t, order kept; number hidden because they are sold out)."""
    items = np.asarray(items, dtype=np.int64)
    items = items[items != -1]
    if not len(items):
        return items, 0
    keep = flt.eligible(items, np.full(len(items), t))
    sold_out = int((flt.availability(items, np.full(len(items), t))[~keep] == 0).sum())
    return items[keep], sold_out


def cap_by_category(items, categories, max_per_category: int, k: int) -> np.ndarray:
    """First k items with at most ``max_per_category`` per category (unknown categories are not limited).

    categories: aligned with items (None / NaN / <NA> = unknown).
    """
    used, out = {}, []
    for item, cat in zip(items, categories):
        if len(out) == k:
            break
        if not pd.isna(cat):
            if used.get(cat, 0) >= max_per_category:
                continue
            used[cat] = used.get(cat, 0) + 1
        out.append(item)
    return np.asarray(out, dtype=np.int64)


def session_items(prefix: pd.DataFrame) -> np.ndarray:
    """Distinct items of a prefix table, most recent first."""
    order = prefix.sort_values(["distance", "itemid"])
    return order["itemid"].drop_duplicates().to_numpy(dtype=np.int64)


def cart_items(prefix: pd.DataFrame) -> np.ndarray:
    """Items added to cart and not bought, most recently added first."""
    event = prefix["event"].astype(str)
    bought = set(prefix.loc[event == "transaction", "itemid"])
    cart = prefix[event == "addtocart"].sort_values(["distance", "itemid"])["itemid"].drop_duplicates()
    return np.asarray([i for i in cart if i not in bought], dtype=np.int64)


def blocks(prefix: pd.DataFrame, t: int, ranked_items, flt, graph, categories_of, max_per_category: int = 3,
           k: int = 10) -> dict:
    """The three display blocks.

    ranked_items: model ranking for the query, best first (longer than k), *before* the candidate filter so
    that sold-out items can be counted.
    categories_of(items) -> category per item as of t. graph: :class:`rr.rerank.CoCartGraph`.
    """
    seen = session_items(prefix)
    recent, _ = eligible_only(seen, t, flt)
    ranked = np.asarray(ranked_items, dtype=np.int64)
    fresh, _ = eligible_only(ranked[~np.isin(ranked, seen)], t, flt)
    discover = cap_by_category(fresh, categories_of(fresh), max_per_category, k)
    cart = cart_items(prefix)
    neighbours = graph.neighbors(cart, n=50)[0] if len(cart) else np.empty(0, dtype=np.int64)
    neighbours = neighbours[~np.isin(neighbours, seen)]
    together, _ = eligible_only(neighbours, t, flt)
    # every item any block considered, each sold-out one counted once
    _, hidden = eligible_only(np.unique(np.concatenate([seen, ranked, neighbours])), t, flt)
    return {"recently_viewed": recent[:k], "discover": discover, "bought_together": together[:k],
            "hidden_sold_out": hidden}


def reasons(row) -> list[str]:
    """Plain-language reasons for one recommended item, from its reranker features (mapping or Series)."""
    get = lambda name: row[name] if name in row and not pd.isna(row[name]) else 0
    out = []
    if get("carted_not_bought"):
        out.append("Bạn đã thêm giỏ nhưng chưa mua")
    elif get("in_last_group"):
        out.append("Bạn vừa xem")
    elif get("in_prefix"):
        out.append("Bạn đã xem trong phiên này")
    if get("cocart_from_strong") > 0:
        out.append("Hay được thêm giỏ/mua cùng món trong giỏ của bạn")
    elif get("cocart_from_views") > 0:
        out.append("Hay được thêm giỏ/mua cùng món bạn đã xem")
    if get("cart_same_category") == 1:
        out.append("Cùng danh mục với món trong giỏ")
    elif get("same_category_as_last") == 1:
        out.append("Cùng danh mục với món vừa xem")
    if get("vstan_rank") and get("vstan_rank") <= 20:
        out.append("Phiên của người khác giống bạn có món này")
    return out or ["Mô hình chuỗi dự đoán bạn có thể xem tiếp"]
