"""Shop rules of the Streamlit app (demo/shop.py) and the engine output they read."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from demo.engine import count_unavailable  # noqa: E402
from demo.shop import (BOX_SIZE, FROM_MODEL, SAME_CATEGORY, SEEN, TRENDING, boxes, cart_items, pick,  # noqa: E402
                       prefix_state, rotate_photos, session_items, visible_departments)
from rr.data.candidates import CandidateFilter  # noqa: E402


def result(strong, following, fallback=(), same_category=()):
    pack = lambda ids: [{"itemid": i, "fallback": i in fallback} for i in ids]
    return {"pool": {"strong": pack(strong), "next": pack(following)}, "same_category": list(same_category)}


def test_cart_follows_time_order():
    groups = [[(1, "view")], [(1, "addtocart")], [(2, "addtocart")], [(1, "transaction")]]
    assert prefix_state(groups)[1] == {"cart": False, "buy": True}
    assert cart_items(groups) == [2]
    assert cart_items(groups + [[(1, "addtocart")]]) == [1, 2]


def test_boxes_leave_out_open_item_cart_and_bought_items():
    groups = [[(1, "view")], [(2, "transaction")], [(3, "addtocart")], [(4, "view")]]
    out = boxes(result([2, 3, 4, 1, 5], [1, 4, 5, 6, 3]), groups, current=4)
    assert [i for i, _ in out["strong"]] == [1, 5]  # 2 bought, 3 in the cart, 4 open
    assert [i for i, _ in out["next"]] == [6]  # nothing of the session, nothing of the first box


def test_viewed_then_carted_item_is_in_no_box():
    out = boxes(result([1, *range(10, 40)], [1, *range(20, 80)]), [[(1, "view")], [(1, "addtocart")]], current=1)
    ids = [[i for i, _ in items] for items in out.values()]
    assert 1 not in sum(ids, []) and len(set(sum(ids, []))) == len(sum(ids, []))  # and no item is in two boxes
    assert len(ids[0]) == len(ids[1]) == BOX_SIZE == 20  # filtered before the cut: the boxes stay full


def test_pick_keeps_the_order_and_has_no_limit_per_type():
    assert pick(range(30), {0}) == list(range(1, 21))
    assert pick([3, 1, 2], {1}) == [3, 2]


def test_each_card_has_the_reason_of_its_real_source():
    r = result([10, 11, 12, 13, 14], [20, 21], fallback=[14, 21], same_category=[10, 11, 12])
    out = boxes(r, [[(11, "view")], [(1, "addtocart")]])
    assert out["strong"] == [(10, SAME_CATEGORY), (11, SEEN), (12, SAME_CATEGORY), (13, FROM_MODEL), (14, TRENDING)]
    assert out["next"] == [(20, FROM_MODEL), (21, TRENDING)]


def test_empty_session_shows_popularity_only():
    r = {"empty": True, "pool": {"popularity": [{"itemid": i, "fallback": True} for i in range(30)]}}
    assert boxes(r, []) == {"popularity": [(i, TRENDING) for i in range(BOX_SIZE)]}


def test_session_box_lists_cart_then_latest_views():
    groups = [[(1, "view")], [(2, "addtocart")], [(3, "view")], [(4, "view")]]
    assert session_items(groups, current=4) == [2, 3, 1]
    assert session_items(groups, current=2) == [2, 4, 3, 1]  # the open item stays when it is in the cart


def test_neighbours_do_not_share_a_photo():
    photos = {1: "a", 2: "a", 3: "b", 4: "c"}
    assert rotate_photos([1, 2, 3, 4], photos.get, lambda i: ["a", "b", "c"]) == {2: "b", 3: "c", 4: "a"}
    assert rotate_photos([5, 6], lambda i: None, None) == {}  # generated cards have no photo to rotate


def test_small_and_uncategorised_departments_are_hidden():
    depts = [{"id": 0, "n_items": 500}, {"id": 17, "n_items": 9000}, {"id": 3, "n_items": 99}]
    assert [d["id"] for d in visible_departments(depts)] == [0]


def item_filter(use_availability=False):
    """Items 1..5 known from time 0; item 3 becomes unavailable at time 10."""
    return CandidateFilter([1, 2, 3, 4, 5], [0] * 5, [3], [10], [0], use_availability)


def test_unavailable_items_are_counted_only_when_the_rule_is_on():
    assert count_unavailable(item_filter(True), [1, 3], 20) == 1
    assert count_unavailable(item_filter(True), [1, 3], 5) == 0  # not yet unavailable
    assert count_unavailable(item_filter(False), [1, 3], 20) == 0
