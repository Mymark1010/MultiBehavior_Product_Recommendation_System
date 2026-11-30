import numpy as np
import pandas as pd
import pytest

from rr.samples import build_queries, build_targets
from rr.scoring import known_at_for, topk_matrix

MIN = 60_000


def test_known_at_uses_fit_events_and_first_property():
    catalog = pd.DataFrame({"itemid": [1, 2, 3], "first_property_ms": pd.array([50, pd.NA, 5], dtype="Int64")})
    fit = pd.DataFrame({"itemid": [1, 2, 2], "timestamp": [100, 30, 20]})
    out = known_at_for(catalog, fit, "known_at_fit_ms").set_index("itemid")["known_at_fit_ms"]
    assert out.tolist() == [50, 20, 5]
    assert str(out.dtype) == "Int64"


def test_topk_matrix_aligns_and_pads():
    long = pd.DataFrame({"query_id": [9, 9, 4], "rank": [1, 2, 1], "itemid": [70, 71, 72]})
    m = topk_matrix(long, [4, 9, 5], k=3)
    assert m.tolist() == [[72, -1, -1], [70, 71, -1], [-1, -1, -1]]
    with pytest.raises(ValueError):
        topk_matrix(long, [4], k=3)


def session_events(session_id, start, items_events):
    return [{"session_id": session_id, "group_index": i + 1, "group_id": session_id * 100 + i, "visitorid": session_id,
             "timestamp": start + i * MIN, "itemid": item, "event": event}
            for i, (item, event) in enumerate(items_events)]


def test_score_models_subset_and_gru_variants():
    pytest.importorskip("torch")
    from rr.scoring import score_models

    rows = []
    for v in range(1, 21):  # train sessions: 10 -> 11 (cart) -> 12
        rows += session_events(v, v * 10 * MIN, [(10, "view"), (11, "addtocart"), (12, "view")])
    fit_ev = pd.DataFrame(rows)
    test_ev = pd.DataFrame(session_events(99, 2500 * MIN, [(10, "view"), (11, "view"), (77, "view")]))  # 77 OOV
    groups = test_ev[["group_id", "session_id", "visitorid", "timestamp", "group_index"]]
    tq = build_queries(groups, "test", first_query_id=100)
    tt = build_targets(tq, test_ev)
    catalog = pd.DataFrame({"itemid": [10, 11, 12, 77], "first_property_ms": pd.array([pd.NA] * 4, dtype="Int64")})
    known = known_at_for(catalog, fit_ev, "known_at_train_ms")
    history = pd.DataFrame({"itemid": pd.Series([], dtype=np.int64), "timestamp": pd.Series([], dtype=np.int64),
                            "property": pd.Series([], dtype=str), "value": pd.Series([], dtype=str)})
    gru = {"hidden": 8, "dropout": 0.0, "constrained": True, "epochs": 2, "lr": 0.01, "batch_size": 4, "n_neg": 2,
           "loss": "cross-entropy", "bpreg": 1.0, "elu": 0.5, "sample_alpha": 0.5}
    w = {"view": 1, "addtocart": 1, "transaction": 1}
    cfg = {"popularity": {"fallback_weights": w, "popularity_behavior_weights": w}, "fallback_top_n": 10,
           "max_groups": 50, "max_len": 10, "seed": 0, "width": 5, "root": None, "model_dir": "unused",
           "use_availability": True, "models": ["popularity", "gru4rec_item", "gru4rec"],
           "gru_variants": {"gru4rec_item": {**gru, "use_behavior": False}, "gru4rec": gru}}
    res, models = score_models(fit_ev, test_ev, tq, tt, known, history, "known_at_train_ms", cfg, "train",
                               log=lambda m: None, keep_topk=("gru4rec",), keep_lists=("gru4rec_item",))
    assert sorted(res) == ["gru4rec", "gru4rec_item", "popularity"]
    assert not models["gru4rec_item"].use_behavior and models["gru4rec"].use_behavior
    assert res["gru4rec"]["topk"][0].shape == (len(tq), 20) and "topk" not in res["gru4rec_item"]
    assert res["gru4rec_item"]["lists"][0].shape == (len(tq), 5)
    assert all(r["report"]["all"]["n_queries"] == len(tq) for r in res.values())  # OOV target stays in the denominator
    again, _ = score_models(fit_ev, test_ev, tq, tt, known, history, "known_at_train_ms", cfg, "reuse",
                            neural_models=models, log=lambda m: None)
    assert again["gru4rec"]["report"]["all"]["ndcg@20"] == res["gru4rec"]["report"]["all"]["ndcg@20"]
    no_flag = {k: v for k, v in cfg.items() if k != "use_availability"}
    with pytest.raises(ValueError):  # the availability rule must be passed explicitly
        score_models(fit_ev, test_ev, tq, tt, known, history, "known_at_train_ms", no_flag, "skip")
    for removed in ["srgnn", "spop", "sr", "vsknn", "repeat_last", "itemknn"]:  # removed from scope
        with pytest.raises(ValueError):
            score_models(fit_ev, test_ev, tq, tt, known, history, "known_at_train_ms", {**cfg, "models": [removed]},
                         "skip")
