"""Validation sessions of the replay page -> ``demo/artifacts/replay.json``.

The demo engine is refitted on Train + Validation and its rerankers are trained on Validation, so replaying a
Validation session with it would leak the answer. This script rebuilds the out-of-fold setting of notebook 08 instead:
layer 1 fitted on Train only, and each session scored by the reranker that never saw its fold. The lists of a seeded
sample of sessions are stored, so the app needs no extra model. The sample is drawn before any score is looked at.

The run is refused unless it reproduces ``reports/08_reranker`` (trees and NDCG@20). Test is never read.
Run (about 10 minutes): ``python -m demo.prepare.replay``.
"""
from __future__ import annotations

import gc
import time

import numpy as np
import pandas as pd

from demo.paths import ARTIFACTS, PROCESSED, ROOT

import torch

from rr.data.candidates import CandidateFilter
from rr.data.io import MODELS_RUN, read_json, write_json
from rr.data.samples import prefix_events
from rr.eval.evaluation import fit_neighbour_model
from rr.eval.metrics import evaluate
from rr.eval.pipeline import finalizer, load_events, load_protocol, load_split
from rr.models import gru as G
from rr.models.baselines import popularity
from rr.models.rerank import (ABLATIONS, FeatureBuilder, iter_features, predict_topk, session_folds, train_booster,
                              training_frame, uniform_source_config)

WIDTH = 200
CONFIG = "behavior_features"
MIN_GROUPS, MAX_GROUPS_SHOWN = 4, 12  # 3 to 11 replayed steps
N_CART, N_VIEW = 120, 60  # sessions with / without an add-to-cart


def choose_sessions(events: pd.DataFrame, seed: int) -> dict:
    """Seeded sample of sessions: ``session_id -> has an add-to-cart``."""
    size = events.groupby("session_id")["group_index"].max()
    size = size[(size >= MIN_GROUPS) & (size <= MAX_GROUPS_SHOWN)]
    cart = set(events.loc[events["event"].astype(str) == "addtocart", "session_id"])
    ids = np.sort(size.index.to_numpy())
    has = np.array([i in cart for i in ids])
    rng = np.random.default_rng(seed)
    return {int(i): flag for flag, n in [(True, N_CART), (False, N_VIEW)]
            for i in np.sort(rng.choice(ids[has == flag], size=n, replace=False))}


def main() -> dict:
    t0 = time.perf_counter()
    log = lambda m: print(f"{time.perf_counter() - t0:6.0f}s {m}", flush=True)
    torch.set_num_threads(4)
    protocol = load_protocol(ROOT)
    seed, rr = protocol["seed"], protocol["reranker"]
    selected = read_json(ROOT / "reports/07_gru4rec/metrics.json")["selected"]
    report = read_json(ROOT / "reports/08_reranker/metrics.json")
    vocab = pd.read_parquet(PROCESSED / "item_vocab.parquet")
    history = pd.read_parquet(PROCESSED / "item_property_history.parquet")
    events = load_events(ROOT)
    train = events[events["split"] == "train"].reset_index(drop=True)
    val = events[events["split"] == "validation"].reset_index(drop=True)
    queries, targets = load_split(ROOT, "validation", events)
    del events
    flt = CandidateFilter.from_protocol(protocol, vocab, pd.read_parquet(PROCESSED / "item_catalog.parquet"), history,
                                        "known_at_train_ms")
    fb = [a[:protocol["candidates"]["fallback_top_n"]]
          for a in popularity(train, selected["popularity"]["fallback_weights"])]
    chosen = choose_sessions(val, seed)
    qids = queries["query_id"].to_numpy()
    prefix = prefix_events(queries, val, ("itemid", "event"))
    prefix = prefix[prefix["distance"] < protocol["knn"]["max_prefix_groups"]]
    folds = session_folds(queries, 2, seed=seed)

    knn = fit_neighbour_model("vstan", uniform_source_config(selected["knn"]), train)
    sources = {"vstan": knn.recommend(prefix, qids, queries["query_time_ms"].to_numpy(), WIDTH)}
    del knn
    log("VSTAN (Train)")
    folder = ROOT / MODELS_RUN / "gru4rec_item"
    model = G.build_from_config(read_json(folder / "config.json"))
    model.load_state_dict(torch.load(folder / "model.pt"))
    with torch.no_grad():
        states = G.query_states(model.eval(), G.GroupData(val, vocab), queries)
        sources["gru4rec_item"] = G.topn_items(model, states, G.idx_to_itemid(vocab), WIDTH)
    del model, states
    sources = {n: (i[:, :rr["top_n"]].copy(), x[:, :rr["top_n"]].copy()) for n, (i, x) in sources.items()}  # all the reranker reads
    log("GRU4Rec (Train)")
    builder = FeatureBuilder(train, history)
    del train, history
    gc.collect()

    blocks = lambda: iter_features(queries, sources, prefix, builder, rr["top_n"], 5000)
    frame, _ = training_frame(blocks(), queries, targets, folds, rr["negatives_per_query"], seed)
    log(f"bảng học: {len(frame):,} dòng")
    fold, es = frame["fold"].to_numpy(), frame["es"].to_numpy(dtype=bool)
    boosters = []
    for k in (0, 1):  # booster k never sees fold k
        boosters.append(train_booster(frame, ABLATIONS[CONFIG], rr["top_n"], report["params"], seed,
                                      (fold != k) & ~es, (fold != k) & es))
        gc.collect()
        log(f"booster {k}: {boosters[-1].best_iteration} cây")
    del frame, fold, es
    gc.collect()
    topk, _ = predict_topk(blocks(), {CONFIG: (ABLATIONS[CONFIG], boosters)}, queries, finalizer(queries, flt, *fb),
                           folds)[CONFIG]
    ndcg = float(evaluate(topk, queries, targets)[0]["all"]["ndcg@20"])
    reported = report["tasks"]["next"]
    trees = [int(b.best_iteration) for b in boosters]
    expected = float(reported["reports"][CONFIG]["all"]["ndcg@20"])
    log(f"NDCG@20 {ndcg:.6f}, notebook 08 {expected:.6f}; cây {trees}")
    if trees != reported["iterations"][CONFIG] or abs(ndcg - expected) > 1e-9:
        raise SystemExit("Không tái lập được notebook 08: không ghi replay.json.")

    truth = targets.groupby("query_id")["itemid"].apply(set).reindex(qids)
    rank = np.array([next((r for r, i in enumerate(row, 1) if i in t), 99) for row, t in zip(topk, truth)])
    row_of = {(int(s), int(n)): r for r, (s, n) in enumerate(zip(queries["session_id"], queries["prefix_len_groups"]))}
    sessions = []
    shown = val[val["session_id"].isin(chosen)].sort_values(["session_id", "group_index", "event_id"])
    for sid, s in shown.groupby("session_id"):
        groups = [[[int(i), str(e)] for i, e in zip(g["itemid"], g["event"])] for _, g in s.groupby("group_index")]
        lists = [topk[row_of[(int(sid), t)]].tolist() for t in range(1, len(groups))]
        sessions.append({"session_id": int(sid), "cart": chosen[int(sid)], "groups": groups, "lists": lists})
    result = {"split": "validation", "model": f"Reranker next, {CONFIG}, out-of-fold (notebook 08)", "seed": seed,
              "all_queries": {"n": int(len(qids)), "hr@10": float((rank <= 10).mean()),
                              "hr@20": float((rank <= 20).mean()), "ndcg@20": ndcg, "ndcg@20_reported": expected},
              "sessions": sessions}
    write_json(ARTIFACTS / "replay.json", result)
    log(f"đã ghi {len(sessions)} phiên")
    return result


if __name__ == "__main__":
    main()
