"""Top-K recommendation for one raw prefix, using the artifacts fitted on train (notebook 11 and the app).

A prefix is a list of ``(itemid, event, timestamp_ms)``. Events with the same timestamp form one
group (no order inside a group); the query time is the last timestamp. The result goes through
the same candidate filter and Popularity fallback as the evaluation.
"""
from __future__ import annotations

from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from rr.candidates import CandidateFilter, finalize_topk, item_sets
from rr.evaluation import fit_neighbour_model, recommend_neighbour
from rr.io import MODELS_RUN, REPORTS_RUN, read_json
from rr.models import popularity
from rr.rerank import (ABLATIONS, FeatureBuilder, candidate_table, model_inputs, ranked_lists,
                       uniform_source_config)
from rr.samples import BEHAVIORS, asof_property
from rr import gru as G

KINDS = ("knn", "gru4rec_item", "gru4rec", "rerank")


def prefix_frame(prefix, query_id: int = 0) -> tuple[pd.DataFrame, int]:
    """Long prefix table (query_id, itemid, event, distance, group_index) and the query time."""
    f = pd.DataFrame(list(prefix), columns=["itemid", "event", "timestamp"])
    if f.empty:
        raise ValueError("Prefix rỗng.")
    if not f["event"].isin(BEHAVIORS).all():
        raise ValueError(f"event phải thuộc {BEHAVIORS}.")
    f["itemid"] = f["itemid"].astype(np.int64)
    f["timestamp"] = f["timestamp"].astype(np.int64)
    f["group_index"] = f["timestamp"].rank(method="dense").astype(np.int64)
    f["distance"] = f["group_index"].max() - f["group_index"]
    f["query_id"] = query_id
    return f, int(f["timestamp"].max())


class Artifacts:
    """Data and models fitted on train, loaded once and shared by every recommender."""

    def __init__(self, root: Path):
        self.root = Path(root)
        self.protocol = read_json(self.root / "configs/protocol.json")
        processed = self.root / "data/processed"
        self.vocab = pd.read_parquet(processed / "item_vocab.parquet")
        self.history = pd.read_parquet(processed / "item_property_history.parquet")
        catalog = pd.read_parquet(processed / "item_catalog.parquet")
        # same rule as every evaluation (protocol candidates.use_availability): no sold-out items on screen
        self.filter = CandidateFilter.from_protocol(self.protocol, self.vocab, catalog, self.history,
                                                    "known_at_train_ms")
        self.events = pd.read_parquet(processed / "events_sessionized.parquet",
                                      columns=["event_id", "session_id", "group_index", "itemid", "event",
                                               "timestamp", "split"])
        self.events["split"] = self.events["split"].astype(str)
        self.train = self.events[self.events["split"] == "train"]
        weights = read_json(self.root / REPORTS_RUN / "05_popularity.json")["selected"]["fallback_weights"]
        n = self.protocol["candidates"]["fallback_top_n"]
        self.fb_items, self.fb_scores = (a[:n] for a in popularity(self.train, weights))
        self.max_groups = self.protocol["knn"]["max_prefix_groups"]
        self.idx_item = G.idx_to_itemid(self.vocab)

    @cached_property
    def knn_report(self) -> dict:
        return read_json(self.root / REPORTS_RUN / "06_knn.json")

    @cached_property
    def vstan_uniform(self):
        """VSTAN source of the reranker: selected structure, uniform behavior weights."""
        selected = uniform_source_config(self.knn_report["selected"])
        return selected, fit_neighbour_model("vstan", selected, self.train)

    @cached_property
    def builder(self) -> FeatureBuilder:
        return FeatureBuilder(self.train, self.history)

    def gru(self, name: str):
        folder = self.root / MODELS_RUN / name
        model = G.build_from_config(read_json(folder / "config.json"))
        model.load_state_dict(torch.load(folder / "model.pt"))
        return model.eval()

    def booster(self, fold: int):
        import lightgbm as lgb

        # read through Python: LightGBM's own file loader fails on non-ASCII project paths on Windows
        text = (self.root / MODELS_RUN / "reranker" / f"demo_fold{fold}.txt").read_text(encoding="utf-8")
        return lgb.Booster(model_str=text)

    def categories(self, items, t: int) -> np.ndarray:
        keys = pd.DataFrame({"itemid": np.asarray(items, dtype=np.int64), "query_time_ms": t})
        return asof_property(keys, self.history, "categoryid")["categoryid_asof"].to_numpy()


class Recommender:
    """One model of :data:`KINDS` behind the same input and output format.

    ``rerank`` uses the out-of-fold booster ``fold``: for a validation session pass the fold that did not
    train on it.
    """

    def __init__(self, root: Path, model: str = "knn", width: int = 200, artifacts: Artifacts | None = None):
        if model not in KINDS:
            raise ValueError(model)
        self.data = artifacts or Artifacts(root)
        self.kind, self.width = model, width
        if model == "knn":
            report = self.data.knn_report
            self.selected = report["selected"]
            self.family = max(self.selected,
                              key=lambda f: report["runs"][self.selected[f]["best_run"]]["all"]["ndcg@20"])
            self.model = fit_neighbour_model(self.family, self.selected, self.data.train)
        elif model != "rerank":
            self.model = self.data.gru(model)
        else:
            self.sources = {"vstan": None, "gru4rec_item": self.data.gru("gru4rec_item"),
                            "gru4rec": self.data.gru("gru4rec")}
            self.boosters = {}

    def _gru_candidates(self, model, f: pd.DataFrame):
        ev = f.assign(session_id=0)[["session_id", "group_index", "itemid", "event"]]
        data = G.GroupData(ev, self.data.vocab)
        q = pd.DataFrame({"session_id": [0], "prefix_len_groups": [int(f["group_index"].max())]})
        return G.topn_items(model, G.query_states(model, data, q), self.data.idx_item, self.width)

    def candidates(self, f: pd.DataFrame, t: int, fold: int = 0):
        """(items [1, W], scores [1, W], feature table or None) before the candidate filter."""
        recent = f[f["distance"] < self.data.max_groups]
        if self.kind == "knn":
            return (*recommend_neighbour(self.model, self.family, self.selected, recent, [0], [t], self.width), None)
        if self.kind != "rerank":
            return (*self._gru_candidates(self.model, f), None)
        selected, vstan = self.data.vstan_uniform
        lists = {"vstan": recommend_neighbour(vstan, "vstan", selected, recent, [0], [t], self.width),
                 "gru4rec_item": self._gru_candidates(self.sources["gru4rec_item"], f),
                 "gru4rec": self._gru_candidates(self.sources["gru4rec"], f)}
        top_n = self.data.protocol["reranker"]["top_n"]
        query = pd.DataFrame({"query_id": [0], "prefix_len_groups": [int(f["group_index"].max())],
                              "query_time_ms": [t]})
        table = candidate_table([0], lists, recent, top_n)
        table = self.data.builder.build(table, query, recent)
        rows, X = model_inputs(table, ABLATIONS["full"], top_n)
        if fold not in self.boosters:
            self.boosters[fold] = self.data.booster(fold)
        part = table.loc[rows].reset_index(drop=True)
        items, scores = ranked_lists(part["query_id"], part["itemid"], self.boosters[fold].predict(X), [0], self.width)
        return items, scores, part

    def recommend(self, prefix, k: int = 20, exclude_seen: bool = False, fold: int = 0) -> pd.DataFrame:
        f, t = prefix_frame(prefix)
        items, scores, features = self.candidates(f, t, fold)
        d = self.data
        topk, sc, fb = finalize_topk(items, np.array([t]), d.filter, d.fb_items, k, scores, d.fb_scores,
                                     exclude=item_sets(f, [0]) if exclude_seen else None)
        keep = topk[0] != -1
        out = pd.DataFrame({"rank": np.arange(1, keep.sum() + 1), "item_id": topk[0][keep], "score": sc[0][keep],
                            "is_fallback": fb[0][keep]})
        out.insert(3, "category_id", d.categories(out["item_id"], t))
        self.last_features = None if features is None else features.set_index("itemid")
        self.last_candidates = items[0][items[0] != -1]  # model ranking before the candidate filter
        return out
