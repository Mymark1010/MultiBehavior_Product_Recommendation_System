"""Pieces added in protocol v1.5: purchase-intent targets, query flags, exclusion, order ablation,
display rules and the block-wise reranker."""
import numpy as np
import pandas as pd
import pytest

from rr.candidates import CandidateFilter, finalize_topk, item_sets
from rr.display import blocks, cap_by_category, cart_items, reasons
from rr.metrics import evaluate, paired_bootstrap
from rr.rerank import (ABLATIONS, CoCartGraph, FeatureBuilder, candidate_rows, cart_rule_lists, iter_features,
                       keep_column, predict_topk, ranked_lists, session_folds, train_booster, training_frame,
                       uniform_source_config)
from rr.samples import carted_not_bought, flag_same_as_last, rest_of_session_targets


def events():
    # session 1: view 5 | view 5 again | cart 6 | view 7 | buy 6        session 2: view 8 | view 9
    rows = [(1, 1, 5, "view"), (1, 2, 5, "view"), (1, 3, 6, "addtocart"), (1, 4, 7, "view"), (1, 5, 6, "transaction"),
            (2, 1, 8, "view"), (2, 2, 9, "view")]
    return pd.DataFrame(rows, columns=["session_id", "group_index", "itemid", "event"])


def queries():
    return pd.DataFrame({"query_id": [0, 1, 2], "session_id": [1, 1, 2], "prefix_len_groups": [1, 3, 1]})


def test_flag_same_as_last():
    targets = pd.DataFrame({"query_id": [0, 1, 2], "itemid": [5, 7, 9]})
    assert flag_same_as_last(queries(), targets, events()).tolist() == [True, False, False]


def test_rest_of_session_targets():
    t = rest_of_session_targets(queries(), events())
    assert t[["query_id", "itemid"]].values.tolist() == [[0, 6], [1, 6]]  # session 2 has no cart/purchase
    assert t["target_is_repeat"].tolist() == [False, True] and t["has_strong_behavior"].all()


def test_carted_not_bought_and_rule_lists():
    prefix = pd.DataFrame({"query_id": [0, 0, 0, 0], "itemid": [1, 2, 3, 3],
                           "event": ["addtocart", "addtocart", "addtocart", "transaction"], "distance": [2, 0, 1, 0]})
    carted = carted_not_bought(prefix)
    assert carted["itemid"].tolist() == [2, 1]  # most recently added first, bought item 3 left out
    items, _ = cart_rule_lists(carted, [0, 1], width=3)
    assert items.tolist() == [[2, 1, -1], [-1, -1, -1]]
    assert cart_items(prefix).tolist() == [2, 1]


def test_exclude_applies_to_model_and_fallback():
    flt = CandidateFilter([1, 2, 3, 4], [0, 0, 0, 0], [], [], [])
    seen = item_sets(pd.DataFrame({"query_id": [7, 7, 8], "itemid": [1, 3, 2]}), [7, 8])
    assert sorted(seen[0].tolist()) == [1, 3] and seen[1].tolist() == [2, -1]
    topk, _, is_fb = finalize_topk(np.array([[1, 2], [2, 3]]), np.array([10, 10]), flt, [3, 4, 1], k=3, exclude=seen)
    assert topk.tolist() == [[2, 4, -1], [3, 4, 1]]
    assert is_fb.tolist() == [[False, True, False], [False, True, True]]


def test_evaluate_splits_same_as_last_group():
    q = pd.DataFrame({"query_id": [0, 1], "prefix_len_groups": [1, 1], "target_equals_last_group": [True, False]})
    t = pd.DataFrame({"query_id": [0, 1], "itemid": [5, 6], "target_is_repeat": [True, False]})
    report, _ = evaluate(np.array([[5] + [-1] * 19, [9] + [-1] * 19]), q, t)
    assert report["same_as_last_group"]["ndcg@20"] == 1.0 and report["other_queries"]["ndcg@20"] == 0.0


def test_paired_bootstrap_reports_detectable_difference():
    rng = np.random.default_rng(0)
    a = rng.random(500)
    r = paired_bootstrap(a + rng.normal(0, 0.1, 500), a, 200, 0)
    assert r["n"] == 500 and 0.005 < r["mde_80"] < 0.03  # about 2.8 * 0.1 / sqrt(500)


def test_shuffled_states_keep_inputs_and_change_order():
    torch = pytest.importorskip("torch")
    from rr.gru import GRU4Rec, GroupData, query_states
    from rr.samples import build_vocab

    ev = pd.DataFrame({"session_id": 1, "group_index": np.arange(1, 9), "itemid": np.arange(1, 9), "event": "view"})
    vocab = build_vocab(ev)
    torch.manual_seed(0)
    model = GRU4Rec(int(vocab["item_idx"].max()) + 1, hidden=8, constrained=True)
    data = GroupData(ev, vocab)
    q = pd.DataFrame({"session_id": [1, 1], "prefix_len_groups": [1, 7]})
    ordered = query_states(model, data, q)
    for mode in ["shuffled", "shuffled_keep_last"]:
        shuffled = query_states(model, data, q, mode=mode, seed=1)
        torch.testing.assert_close(shuffled[0], ordered[0])  # one group: nothing to shuffle
        assert not torch.allclose(shuffled[1], ordered[1])


def test_cap_by_category_and_reasons():
    assert cap_by_category([1, 2, 3, 4, 5], ["a", "a", "a", None, "b"], 2, 4).tolist() == [1, 2, 4, 5]
    assert reasons({"carted_not_bought": 1, "cocart_from_strong": 0.5})[:2] == [
        "Bạn đã thêm giỏ nhưng chưa mua", "Hay được thêm giỏ/mua cùng món trong giỏ của bạn"]
    assert reasons({"vstan_rank": 101}) == ["Mô hình chuỗi dự đoán bạn có thể xem tiếp"]


def test_blocks_hide_sold_out_and_seen_items():
    # item 3 is sold out from t=50; items 6 and 8 are carted together in the fitting data
    flt = CandidateFilter([1, 3, 6, 8, 9], [0] * 5, [3], [50], [0], use_availability=True)
    fit = pd.DataFrame({"session_id": [1, 1], "itemid": [6, 8], "event": ["addtocart", "addtocart"]})
    prefix = pd.DataFrame({"itemid": [1, 6], "event": ["view", "addtocart"], "distance": [1, 0]})
    out = blocks(prefix, 100, [6, 3, 9, 1], flt, CoCartGraph(fit), lambda items: [None] * len(items))
    assert out["recently_viewed"].tolist() == [6, 1]
    assert out["discover"].tolist() == [9]  # 6 and 1 already seen, 3 sold out
    assert out["bought_together"].tolist() == [8]
    assert out["hidden_sold_out"] == 1


def test_blocks_count_sold_out_neighbours_once():
    # 8 and 3 are carted with 6; both sold out. 3 is also ranked: counted once, 8 only via the cart block
    flt = CandidateFilter([3, 6, 8], [0] * 3, [3, 8], [50, 50], [0, 0], use_availability=True)
    fit = pd.DataFrame({"session_id": [1, 1, 1], "itemid": [6, 8, 3], "event": ["addtocart"] * 3})
    prefix = pd.DataFrame({"itemid": [6], "event": ["addtocart"], "distance": [0]})
    out = blocks(prefix, 100, [3], flt, CoCartGraph(fit), lambda items: [None] * len(items))
    assert out["bought_together"].tolist() == [] and out["hidden_sold_out"] == 2


def test_negatives_and_usable_queries_are_chosen_per_source_set():
    q, prefix, targets, lists, fit, history = toy_reranker_data()
    # query 0: the only positive is listed by the multi-behavior GRU alone
    lists["vstan"][0][0] = np.arange(1, 11)
    lists["gru4rec_item"][0][0] = np.arange(1, 11)
    lists["gru4rec"][0][0] = np.arange(10, 20)
    prefix.loc[prefix["query_id"] == 0, "itemid"] = 1
    targets.loc[targets["query_id"] == 0, "itemid"] = 15
    builder = FeatureBuilder(fit, history)
    blocks_ = iter_features(q, lists, prefix, builder, top_n=10, block=16)
    frame, _ = training_frame(blocks_, q, targets, session_folds(q, 2, seed=1), neg_per_query=4, seed=0)
    for name, config in ABLATIONS.items():
        part = frame[frame[keep_column(config)]]
        counts = part.groupby("query_id")["y"].agg(["sum", "size"])
        assert (counts["sum"] > 0).all(), name  # no query without a positive in any ablation
        assert (counts["size"] - counts["sum"] <= 4).all()
        rows = candidate_rows(part, config, 10)
        assert rows.all(), name  # negatives come from this ablation's own candidates
    assert 0 in frame.loc[frame[keep_column(ABLATIONS["full"])], "query_id"].to_numpy()
    assert 0 not in frame.loc[frame[keep_column(ABLATIONS["no_behavior"])], "query_id"].to_numpy()
    assert frame.groupby("query_id")["es"].nunique().eq(1).all() and frame["es"].any() and not frame["es"].all()


def toy_reranker_data(n_sessions=40):
    rng = np.random.default_rng(0)
    q = pd.DataFrame({"query_id": np.arange(n_sessions), "session_id": np.arange(n_sessions),
                      "prefix_len_groups": 2, "query_time_ms": 100})
    prefix = pd.DataFrame({"query_id": np.repeat(np.arange(n_sessions), 2),
                           "itemid": rng.integers(1, 20, 2 * n_sessions),
                           "event": rng.choice(["view", "addtocart"], 2 * n_sessions),
                           "distance": np.tile([1, 0], n_sessions)})
    targets = pd.DataFrame({"query_id": np.arange(n_sessions), "itemid": rng.integers(1, 20, n_sessions)})
    lists = {}
    for name in ["vstan", "gru4rec_item", "gru4rec"]:
        items = np.array([rng.choice(np.arange(1, 20), 10, replace=False) for _ in range(n_sessions)])
        lists[name] = (items, -np.sort(-rng.random((n_sessions, 10)), axis=1))
    fit = pd.DataFrame({"session_id": np.repeat(np.arange(50), 3), "itemid": rng.integers(1, 20, 150),
                        "event": rng.choice(["view", "addtocart", "transaction"], 150)})
    history = pd.DataFrame({"itemid": np.arange(1, 20), "timestamp": 0, "property": "categoryid",
                            "value": (np.arange(1, 20) % 3).astype(str)})
    return q, prefix, targets, lists, fit, history


def test_blockwise_features_do_not_depend_on_block_size():
    q, prefix, _, lists, fit, history = toy_reranker_data(12)
    builder = FeatureBuilder(fit, history)
    whole = pd.concat([t for _, t in iter_features(q, lists, prefix, builder, top_n=5, block=100)], ignore_index=True)
    parts = pd.concat([t for _, t in iter_features(q, lists, prefix, builder, top_n=5, block=5)], ignore_index=True)
    pd.testing.assert_frame_equal(whole, parts)


def test_reranker_train_and_out_of_fold_predict():
    pytest.importorskip("lightgbm")
    q, prefix, targets, lists, fit, history = toy_reranker_data()
    builder = FeatureBuilder(fit, history)
    blocks_ = lambda: iter_features(q, lists, prefix, builder, top_n=10, block=16)
    folds = session_folds(q, 2, seed=1)
    frame, coverage = training_frame(blocks_(), q, targets, folds, neg_per_query=4, seed=0)
    assert frame[keep_column(ABLATIONS["full"])].any()
    assert set(coverage) == set(ABLATIONS) and 0 < coverage["full"]["target_coverage"] <= 1
    params = {"objective": "lambdarank", "min_data_in_leaf": 1, "num_leaves": 4, "verbose": -1, "num_threads": 1}
    fold = frame["fold"].to_numpy()
    es = frame["es"].to_numpy()
    boosters = [train_booster(frame, ABLATIONS["full"], 10, params, 0, (fold != k) & ~es, (fold != k) & es, 20, 5)
                for k in [0, 1]]
    final = train_booster(frame, ABLATIONS["full"], 10, params, 0, np.ones(len(frame), bool), num_boost_round=3)
    assert final.num_trees() == 3
    finalize = lambda items, scores, rows: (items[:, :5], np.zeros((len(rows), 5), bool))
    out = predict_topk(blocks_(), {"oof": (ABLATIONS["full"], boosters), "final": (ABLATIONS["full"], final)},
                       q, finalize, folds)
    for topk, is_fb in out.values():
        assert topk.shape == (len(q), 5) and is_fb.shape == topk.shape and (topk[:, 0] != -1).all()


def test_uniform_source_config_only_changes_vstan_weights():
    selected = {"sknn": {"weights": {"view": 2}}, "vstan": {"structure": {"k": 1}, "weights": {"view": 1, "addtocart": 5}}}
    out = uniform_source_config(selected)
    assert out["vstan"]["weights"] == {"view": 1, "addtocart": 1, "transaction": 1}
    assert out["vstan"]["structure"] == {"k": 1} and out["sknn"] == selected["sknn"]


def test_ranked_lists_aligns_rows():
    items, _ = ranked_lists([2, 2, 1], [7, 8, 9], [0.1, 0.9, 0.5], [1, 2], width=3)
    assert items.tolist() == [[9, -1, -1], [8, 7, -1]]
