"""Shop rules of the Streamlit app (demo/shop.py) and the engine output they read."""
from __future__ import annotations

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from demo.engine import Engine, count_unavailable  # noqa: E402
from demo.shop import (BOX_SIZE, FROM_MODEL, MAX_PER_TYPE, SAME_CATEGORY, SEEN, TRENDING, WITH_CART, boxes,  # noqa: E402
                       cart_items, compare, pick, prefix_state, replay_step, rotate_photos, session_items, swap_last,
                       visible_departments)
from rr.data.candidates import CandidateFilter  # noqa: E402
from rr.models.rerank import CoCartGraph  # noqa: E402

REPLAY = ROOT / "demo/artifacts/replay.json"
own_type = lambda i: i  # every item is its own product type: the cap never applies


def result(strong, following, fallback=(), cocart=(), same_category=()):
    pack = lambda ids: [{"itemid": i, "fallback": i in fallback} for i in ids]
    return {"pool": {"strong": pack(strong), "next": pack(following)}, "cocart": list(cocart),
            "same_category": list(same_category)}


def test_cart_follows_time_order():
    groups = [[(1, "view")], [(1, "addtocart")], [(2, "addtocart")], [(1, "transaction")]]
    assert prefix_state(groups)[1] == {"cart": False, "buy": True}
    assert cart_items(groups) == [2]
    assert cart_items(groups + [[(1, "addtocart")]]) == [1, 2]


def test_boxes_leave_out_open_item_cart_and_bought_items():
    groups = [[(1, "view")], [(2, "transaction")], [(3, "addtocart")], [(4, "view")]]
    out = boxes(result([2, 3, 4, 1, 5], [1, 4, 5, 6, 3]), groups, own_type, current=4)
    assert [i for i, _ in out["strong"]] == [1, 5]  # 2 bought, 3 in the cart, 4 open
    assert [i for i, _ in out["next"]] == [6]  # nothing of the session, nothing of the first box


def test_viewed_then_carted_item_is_in_no_box():
    out = boxes(result([1, *range(10, 40)], [1, *range(20, 60)], cocart=[1, 10, 70]), [[(1, "view")], [(1, "addtocart")]],
                own_type, current=1)
    ids = [[i for i, _ in items] for items in out.values()]
    assert 1 not in sum(ids, []) and len(set(sum(ids, []))) == len(sum(ids, []))  # and no item is in two boxes
    assert len(ids[0]) == len(ids[2]) == BOX_SIZE  # filtered before the cut: the boxes stay full


def test_at_most_three_items_of_a_type_and_order_is_kept():
    ranked = list(range(30))
    kind = lambda i: "mouse" if i < 12 else i
    picked = pick(ranked, {0}, kind)
    assert picked == [1, 2, 3, 12, 13, 14, 15, 16, 17, 18]
    assert sum(kind(i) == "mouse" for i in picked) == MAX_PER_TYPE


def test_cocart_box_needs_a_cart():
    r = result([5], [6], cocart=[])
    assert boxes(r, [[(1, "view")]], own_type)["cocart"] == []
    r = result([5], [6], cocart=[7])
    assert boxes(r, [[(1, "addtocart")]], own_type)["cocart"] == [(7, WITH_CART)]


def test_each_card_has_the_reason_of_its_real_source():
    r = result([10, 11, 12, 13, 14], [20, 21], fallback=[14, 21], cocart=[10, 14], same_category=[10, 11, 12])
    out = boxes(r, [[(11, "view")], [(1, "addtocart")]], own_type)
    assert out["strong"] == [(10, WITH_CART), (11, SEEN), (12, SAME_CATEGORY), (13, FROM_MODEL), (14, TRENDING)]
    assert out["next"] == [(20, FROM_MODEL), (21, TRENDING)]


def test_empty_session_shows_popularity_only():
    r = {"empty": True, "pool": {"popularity": [{"itemid": i, "fallback": True} for i in range(30)]}}
    assert boxes(r, [], own_type) == {"popularity": [(i, TRENDING) for i in range(BOX_SIZE)]}


def test_session_box_lists_cart_then_latest_views():
    groups = [[(1, "view")], [(2, "addtocart")], [(3, "view")], [(4, "view")]]
    assert session_items(groups, current=4) == [2, 3, 1]
    assert session_items(groups, current=2) == [2, 4, 3, 1]  # the open item stays when it is in the cart


def test_swap_changes_only_a_copy_of_the_last_step():
    groups = [[(1, "view")], [(2, "view")]]
    assert swap_last(groups) == [[(1, "view")], [(2, "addtocart")]] and groups[-1] == [(2, "view")]
    assert swap_last(swap_last(groups)) == groups
    assert swap_last([[(1, "transaction")]]) is None and swap_last([]) is None


def test_compare_marks_every_change():
    left, right = compare([1, 2, 3, 4], [2, 9, 3, 1], size=3)
    assert left == [(1, "▼ rời Top"), (2, ""), (3, "")]
    assert right == [(2, "▲ 1"), (9, "▲ mới"), (3, "")]
    assert compare([1, 2, 3], [2, 3, 1])[1] == [(2, "▲ 1"), (3, "▲ 1"), (1, "▼ 2")]


def test_replay_step_counts_hits_at_10_and_20():
    ranked = list(range(100, 120))
    assert replay_step(ranked, [(109, "view")]) == {"ranks": {109: 10}, "hit10": True, "hit20": True}
    assert replay_step(ranked, [(110, "view"), (5, "view")]) == {"ranks": {110: 11, 5: None}, "hit10": False, "hit20": True}
    assert replay_step(ranked, [(5, "view")]) == {"ranks": {5: None}, "hit10": False, "hit20": False}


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


def test_cocart_ranks_items_by_shared_sessions():
    pairs = [(1, 2)] * 3 + [(1, 3), (4, 5)]
    events = pd.DataFrame([(s, i, "addtocart") for s, pair in enumerate(pairs) for i in pair],
                          columns=["session_id", "itemid", "event"])
    engine = SimpleNamespace(builder=SimpleNamespace(graph=CoCartGraph(events)), flt=item_filter())
    assert Engine.cocart(engine, [1], 20) == [2, 3]
    assert Engine.cocart(engine, [1, 2], 20) == [3]  # the cart itself is left out
    assert Engine.cocart(engine, [99], 20) == [] and Engine.cocart(engine, [], 20) == []


@pytest.mark.skipif(not REPLAY.exists(), reason="chưa chạy demo.prepare.replay")
def test_replay_sessions_are_complete_validation_sessions():
    replay = json.loads(REPLAY.read_text(encoding="utf-8"))
    assert replay["split"] == "validation"
    assert np.isclose(replay["all_queries"]["ndcg@20"], replay["all_queries"]["ndcg@20_reported"], atol=1e-9)
    for s in replay["sessions"]:
        assert len(s["lists"]) == len(s["groups"]) - 1 >= 3
        assert all(len(set(x)) == 20 for x in s["lists"])
        assert s["cart"] == any(e == "addtocart" for g in s["groups"] for _, e in g)
