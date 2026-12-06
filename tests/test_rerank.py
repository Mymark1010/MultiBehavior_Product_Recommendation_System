import numpy as np
import pandas as pd
import pytest

from rr.models.rerank import (ABLATIONS, FEATURE_GROUPS, CoCartGraph, FeatureBuilder, candidate_table, feature_group_of,
                       label, model_inputs, ranked_lists, session_folds)


def toy():
    queries = pd.DataFrame({"query_id": [10, 11], "session_id": [1, 2], "prefix_len_groups": [2, 1],
                            "query_time_ms": [100, 100]})
    # query 10: item 5 viewed, then item 6 added to cart (last group); query 11: item 7 viewed
    prefix = pd.DataFrame({"query_id": [10, 10, 11], "itemid": [5, 6, 7], "event": ["view", "addtocart", "view"],
                           "distance": [1, 0, 0]})
    sources = {"vstan": (np.array([[8, 5, -1], [9, -1, -1]]), np.array([[0.9, 0.5, np.nan], [0.3, np.nan, np.nan]])),
               "gru4rec_item": (np.array([[5, 9, 8], [7, 8, -1]]), np.array([[2.0, 1.0, 0.5], [3.0, 1.0, np.nan]])),
               "gru4rec": (np.array([[12, 5, 8], [7, 8, -1]]), np.array([[2.5, 1.0, 0.5], [3.0, 1.0, np.nan]]))}
    # fitting sessions: 6 and 8 carted together twice, 6 and 9 once; 5 only viewed
    fit = pd.DataFrame({"session_id": [100, 100, 101, 101, 102, 102, 103],
                        "itemid": [6, 8, 6, 8, 6, 9, 5],
                        "event": ["addtocart", "transaction", "addtocart", "addtocart", "addtocart", "addtocart", "view"]})
    history = pd.DataFrame({"itemid": [5, 6, 8, 9], "timestamp": [0, 0, 0, 500], "property": "categoryid",
                            "value": ["1", "1", "2", "1"]})
    return queries, prefix, sources, fit, history


def test_candidate_table_ranks_and_score_gap():
    queries, prefix, sources, *_ = toy()
    t = candidate_table(queries["query_id"].to_numpy(), sources, prefix, top_n=3)
    q10 = t[t["query_id"] == 10].set_index("itemid")
    assert sorted(q10.index) == [5, 6, 8, 9, 12]            # union of sources + prefix item 6
    assert q10.loc[5, "vstan_rank"] == 2 and q10.loc[5, "gru4rec_item_rank"] == 1
    assert q10.loc[6, "vstan_rank"] == 4                    # missing -> top_n + 1
    assert q10.loc[8, "vstan_score_gap"] == 0.0             # best of its list
    assert q10.loc[5, "vstan_score_gap"] == pytest.approx(-0.4)
    assert np.isnan(q10.loc[6, "vstan_score_gap"])


def test_cocart_graph_counts_strong_events_only():
    *_, fit, _ = toy()
    g = CoCartGraph(fit)
    s = g.scores(src_rows=[0], src_items=[6], n_rows=1, pair_rows=[0, 0, 0, 0], pair_items=[8, 9, 6, 5])
    assert s.tolist() == pytest.approx([np.log1p(2), np.log1p(1), 0.0, 0.0])  # no self pair, 5 never carted
    empty = CoCartGraph(fit[fit["event"] == "view"])
    assert empty.scores([0], [6], 1, [0], [8]).tolist() == [0.0]


def test_behavior_features():
    queries, prefix, sources, fit, history = toy()
    t = candidate_table(queries["query_id"].to_numpy(), sources, prefix, top_n=3)
    f = FeatureBuilder(fit, history).build(t, queries, prefix).set_index(["query_id", "itemid"])
    assert f.loc[(10, 6), "prefix_addtocart"] == 1 and f.loc[(10, 6), "carted_not_bought"] == 1
    assert f.loc[(10, 6), "last_cart_distance"] == 0 and f.loc[(10, 5), "last_cart_distance"] == 999
    assert f.loc[(10, 5), "prefix_last_distance"] == 1 and f.loc[(10, 8), "in_prefix"] == 0
    assert f.loc[(10, 8), "session_n_cart"] == 1 and f.loc[(11, 7), "session_n_cart"] == 0
    assert f.loc[(10, 8), "cocart_from_strong"] == pytest.approx(np.log1p(2))   # 8 co-carted with carted 6
    assert f.loc[(11, 8), "cocart_from_strong"] == 0.0
    assert f.loc[(10, 5), "same_category_as_last"] == 1      # cat 1 == cat of item 6 (last group)
    assert f.loc[(10, 8), "cart_same_category"] == 0         # cat 2 vs carted cat 1
    assert np.isnan(f.loc[(10, 9), "same_category_as_last"])  # category of 9 only known after t
    assert np.isnan(f.loc[(11, 8), "cart_same_category"])     # query 11 has no cart
    assert f.loc[(10, 6), "pop_addtocart"] == pytest.approx(np.log1p(3))
    assert set(c for cols in FEATURE_GROUPS.values() for c in cols) <= set(f.columns)


def test_model_inputs_switch_behavior_off_everywhere():
    queries, prefix, sources, fit, history = toy()
    t = FeatureBuilder(fit, history).build(candidate_table(queries["query_id"].to_numpy(), sources, prefix, top_n=3),
                                           queries, prefix)
    rows_nb, x_nb = model_inputs(t, ABLATIONS["no_behavior"])
    # a configuration that also takes the multi-behavior GRU4Rec as a source (not one of the ablations)
    with_gru = {"sources": ["vstan", "gru4rec_item", "gru4rec"], "groups": ABLATIONS["behavior_features"]["groups"]}
    rows_full, x_full = model_inputs(t, with_gru)
    # item 12 is listed only by the multi-behavior GRU4Rec: no candidate without behavior information
    assert 12 not in t.loc[rows_nb, "itemid"].tolist() and 12 in t.loc[rows_full, "itemid"].tolist()
    assert not set(FEATURE_GROUPS["behavior"]) & set(x_nb.columns)
    assert not any(c.startswith("gru4rec_") for c in x_nb.columns if not c.startswith("gru4rec_item"))
    assert set(FEATURE_GROUPS["behavior"]) <= set(x_full.columns) and "gru4rec_rank" in x_full.columns
    assert feature_group_of("cocart_from_strong") == "behavior" and feature_group_of("vstan_rank") == "base"
    with pytest.raises(ValueError):
        model_inputs(t, {"sources": ["sknn"], "groups": []})


def test_labels_ranking_and_folds():
    queries, prefix, sources, *_ = toy()
    t = candidate_table(queries["query_id"].to_numpy(), sources, prefix, top_n=3)
    y = label(t, pd.DataFrame({"query_id": [10, 11], "itemid": [8, 123]}))
    assert y.sum() == 1 and t.loc[y == 1, "itemid"].tolist() == [8]
    items, _ = ranked_lists(t["query_id"], t["itemid"], -t["itemid"].to_numpy(dtype=float), [11, 10], width=3)
    assert items[1].tolist() == [5, 6, 8] and items[0].tolist()[:2] == [7, 8]
    f = session_folds(pd.DataFrame({"session_id": [1, 1, 2, 3, 3, 3]}), 2, seed=0)
    assert f[0] == f[1] and f[3] == f[4] == f[5]
