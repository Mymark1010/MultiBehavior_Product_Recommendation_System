"""Shop rules of the Streamlit app (demo/shop.py)."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demo.shop import cart_items, prefix_state, rec_lists, visible_departments  # noqa: E402


def result(strong, following, popular, **extra):
    pack = lambda ids: [{"itemid": i} for i in ids]
    return {"lists": {"strong/behavior_features": pack(strong), "next/behavior_features": pack(following),
                      "popularity": pack(popular)}, **extra}


def test_cart_follows_time_order():
    groups = [[(1, "view")], [(1, "addtocart")], [(2, "addtocart")], [(1, "transaction")]]
    assert prefix_state(groups)[1] == {"cart": False, "buy": True}
    assert cart_items(groups) == [2]
    assert cart_items(groups + [[(1, "addtocart")]]) == [1, 2]


def test_boxes_hide_bought_items_and_do_not_overlap():
    groups = [[(1, "view")], [(2, "transaction")], [(3, "transaction")], [(3, "addtocart")]]
    strong, following = rec_lists(result([2, 3, 1, 4], [1, 4, 5, 6], [6, 7, 2]), groups)
    assert strong == [3, 1, 4]  # 2 bought; 3 bought then added again
    assert following == [5, 6, 7]  # not in the session, not in box 1, completed with Popularity


def test_empty_session_shows_popularity_only():
    assert rec_lists(result([], [], range(30), empty=True), []) == (list(range(20)), [])


def test_small_and_uncategorised_departments_are_hidden():
    depts = [{"id": 0, "n_items": 500}, {"id": 17, "n_items": 9000}, {"id": 3, "n_items": 99}]
    assert [d["id"] for d in visible_departments(depts)] == [0]
