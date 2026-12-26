import numpy as np
import pandas as pd
import pytest

from rr.models.rerank import SIGNAL_GROUPS, candidate_table, model_inputs, training_frame
from rr.models.signals import EXTENDED, CoViewGraph, SignalBuilder, session_pace, visitor_history

DAY = 86_400_000


def toy():
    # visitor 1: session 1 (day 0), session 2 (day 2, evaluated), session 3 (day 3); visitor 2: session 4
    events = pd.DataFrame({
        "session_id": [1, 1, 2, 2, 2, 3, 4], "visitorid": [1, 1, 1, 1, 1, 1, 2],
        "group_index": [1, 2, 1, 2, 3, 1, 1], "itemid": [5, 6, 7, 8, 5, 9, 6],
        "event": ["view", "addtocart", "view", "view", "view", "view", "view"],
        "timestamp": [0, 1000, 2 * DAY, 2 * DAY + 4000, 2 * DAY + 9000, 3 * DAY, 2 * DAY]})
    queries = pd.DataFrame({"query_id": [20, 21, 40], "session_id": [2, 2, 4], "visitorid": [1, 1, 2],
                            "prefix_len_groups": [1, 2, 1], "query_time_ms": [2 * DAY, 2 * DAY + 4000, 2 * DAY]})
    return events, queries


def test_visitor_history_uses_only_earlier_sessions():
    events, queries = toy()
    (items, scores), table = visitor_history(queries, events, [5, 6, 7, 8, 9], width=3)
    assert items.tolist() == [[6, 5, -1], [6, 5, -1], [-1, -1, -1]]  # most recent first; not 7, 8 (current) or 9 (later)
    assert set(table["session_id"]) == {2} and (table["hist_days"] > 0).all()
    row = table.set_index("itemid").loc[6]
    assert row["hist_cart"] == 1 and row["hist_buy"] == 0 and row["hist_days"] == pytest.approx(2 - 1000 / DAY)
    assert np.isnan(scores[2]).all()


def test_visitor_history_ignores_unknown_items():
    events, queries = toy()
    (items, _), _ = visitor_history(queries, events, [5], width=3)
    assert items[0].tolist() == [5, -1, -1]


def test_coview_graph_weights_and_ranking():
    fit = pd.DataFrame({"session_id": [1, 1, 1, 2, 2], "group_index": [1, 2, 3, 1, 2], "itemid": [5, 6, 7, 5, 6]})
    g = CoViewGraph(fit)
    raw = np.array([[0, 2, 0.5], [1, 0, 1], [0.25, 0.5, 0]])  # rows/cols 5, 6, 7: forward 1/lag, backward half
    want = raw / np.sqrt(np.maximum(raw.sum(1, keepdims=True), 1))
    assert g.matrix.toarray() == pytest.approx(want)
    prefix = pd.DataFrame({"query_id": [1, 1, 2], "itemid": [5, 6, 99], "distance": [1, 0, 0]})
    items, scores = g.recommend(prefix, np.array([1, 2]), width=3)
    assert scores[0, 0] == pytest.approx(max(0.6 * want[0] + want[1]))
    assert set(items[0]) == {5, 6, 7} and items[1].tolist() == [-1, -1, -1]


def test_session_pace():
    events, queries = toy()
    p = session_pace(queries, events).set_index("query_id")
    assert np.isnan(p.loc[20, "gap_prev_s"]) and p.loc[20, "session_age_s"] == 0
    assert p.loc[21, "gap_prev_s"] == 4 and p.loc[21, "session_age_s"] == 4


def test_signal_builder_and_configurations():
    events, queries = toy()
    fit = events[events["session_id"] == 1]
    history = pd.DataFrame({"itemid": [5, 5, 6, 5], "timestamp": [0, 0, 0, 2 * DAY + 5000],
                            "property": ["categoryid", "available", "available", "available"],
                            "value": ["1", "1", "0", "0"]})
    lists, table = visitor_history(queries, events, [5, 6, 7, 8])
    prefix = pd.DataFrame({"query_id": [20, 21, 21, 40], "itemid": [7, 7, 8, 6], "event": "view", "distance": [0, 1, 0, 0]})
    one = (np.array([[8], [5], [5]]), np.array([[1.0], [1.0], [1.0]]))
    sources = {"vstan": one, "gru4rec_item": one, "gru4rec": one, "coview": one, "visitor": lists}
    builder = SignalBuilder(fit, history, table, session_pace(queries, events))
    f = builder.build(candidate_table(queries["query_id"].to_numpy(), sources, prefix, 100), queries, prefix)
    x = f.set_index(["query_id", "itemid"])
    assert x.loc[(21, 6), "hist_cart"] == 1 and x.loc[(21, 8), "hist_count"] == 0
    assert x.loc[(21, 5), "available_now"] == 1          # the change to 0 happens after t
    assert x.loc[(20, 6), "available_now"] == 0 and np.isnan(x.loc[(20, 8), "available_now"])
    f.attrs["top_n"] = 100
    rows, session = model_inputs(f, EXTENDED["session_signals"], 100)
    _, full = model_inputs(f, EXTENDED["full_signals"], 100)
    assert not [c for c in session if c.startswith(("hist_", "visitor"))]      # current session only
    assert (21, 6) not in set(map(tuple, f.loc[rows, ["query_id", "itemid"]].to_numpy()))
    assert set(SIGNAL_GROUPS["visitor"] + SIGNAL_GROUPS["stock_pace"]) <= set(full) and len(full) > len(session)


def test_training_frame_samples_for_given_ablations_only():
    events, queries = toy()
    one = (np.array([[8], [5], [5]]), np.array([[1.0], [1.0], [1.0]]))
    prefix = pd.DataFrame({"query_id": [20, 21, 40], "itemid": [7, 8, 6], "distance": 0})
    table = candidate_table(queries["query_id"].to_numpy(), {"vstan": one}, prefix, 100)
    table["in_prefix"] = table["itemid"].isin([7, 6]).astype(int)
    table.attrs["top_n"] = 100
    targets = pd.DataFrame({"query_id": [20, 21], "itemid": [8, 5]})
    frame, cover = training_frame([(np.arange(3), table)], queries, targets, [0, 1, 0],
                                  ablations={"only": {"sources": ["vstan"], "groups": []}})
    assert list(cover) == ["only"] and set(frame.loc[frame["y"] == 1, "itemid"]) == {8, 5}
