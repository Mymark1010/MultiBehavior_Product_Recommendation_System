"""Inference for one session prefix with the configuration of notebook 09 (Test setting).

Layer 1 is fitted on Train + Validation (VSTAN rebuilt here, GRU4Rec loaded from ``demo/artifacts``), layer 2
uses the four frozen LightGBM rerankers of ``models/reranker`` (read only). Every step calls the project code
(:mod:`rr`) the same way :func:`rr.models.rerank.predict_topk` and notebook 09 do, for a single query:

prefix (g1..gt) -> VSTAN / GRU4Rec Top-200 -> candidates = Top-100 of each source ∪ prefix items
-> 29 features -> LightGBM score -> candidate filter at t + Popularity fallback -> Top-20.

``demo/prepare/check_engine.py`` checks that these lists equal the batch lists of the whole Test split.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

import numpy as np
import pandas as pd

from demo.paths import ARTIFACTS, DATA_ROOT, PROCESSED, ROOT

import lightgbm as lgb
import torch

from rr.data.candidates import finalize_topk
from rr.data.io import MODELS_RUN, read_json
from rr.data.samples import BEHAVIORS, asof_property, carted_not_bought, prefix_events
from rr.eval.evaluation import fit_neighbour_model
from rr.eval.pipeline import load_events, load_protocol
from rr.eval.scoring import fit_context
from rr.models import gru as G
from rr.models.baselines import popularity
from rr.models.rerank import (ABLATIONS, FEATURE_GROUPS, FeatureBuilder, cart_rule_lists, iter_features,
                              model_inputs, ranked_lists, uniform_source_config)

K = 20
WIDTH = 200
POOL = 200  # length of the ranked lists the shop rules choose from (their first K items are the official Top-20)
FIT_SPLITS = ["train", "validation"]
KNOWN_AT = "known_at_trainval_ms"
GRU_VARIANTS = ["gru4rec_item", "gru4rec"]
SOURCES = ["vstan", "gru4rec_item"]  # layer-1 sources of the reranker
TASKS = ["next", "strong"]

MODEL_LABELS = {
    "popularity": "Popularity",
    "vstan": "VSTAN",
    "gru4rec_item": "GRU4Rec gốc",
    "gru4rec": "GRU4Rec đa hành vi",
    "no_behavior": "Reranker không hành vi",
    "behavior_features": "Reranker có hành vi (đề xuất)",
    "rule_cart": "Luật: món trong giỏ",
}


class FastFeatureBuilder(FeatureBuilder):
    """:class:`FeatureBuilder` whose as-of category lookup reads only the history rows of the items asked for.

    ``merge_asof`` matches ``by="itemid"``, so dropping the rows of other items gives the same result; it only avoids
    sorting the 788k ``categoryid`` records for every single query (about 1 s -> a few ms).
    """

    def categories_as_of(self, items_times: pd.DataFrame) -> pd.Series:
        sub = self.history[self.history["itemid"].isin(np.unique(items_times["itemid"].to_numpy()))]
        return asof_property(items_times[["itemid", "query_time_ms"]], sub, "categoryid")["categoryid_asof"]


@dataclass
class Prefix:
    """A session prefix: ``groups[i]`` = list of ``(itemid, event)`` of timestamp group i+1, with its time."""
    groups: list
    times: list

    def frame(self, session_id: int = 0) -> pd.DataFrame:
        rows = [(session_id, gi + 1, int(item), str(event), int(ts))
                for gi, (evs, ts) in enumerate(zip(self.groups, self.times)) for item, event in evs]
        return pd.DataFrame(rows, columns=["session_id", "group_index", "itemid", "event", "timestamp"])


class Engine:
    def __init__(self, log=print):
        t0 = time.perf_counter()
        self.protocol = load_protocol(ROOT)
        selected = read_json(ROOT / "reports/07_gru4rec/metrics.json")["selected"]
        self.max_groups = self.protocol["knn"]["max_prefix_groups"]
        self.top_n = self.protocol["reranker"]["top_n"]
        catalog = pd.read_parquet(PROCESSED / "item_catalog.parquet")
        history = pd.read_parquet(PROCESSED / "item_property_history.parquet")
        events = load_events(DATA_ROOT)
        fit_events = events[events["split"].isin(FIT_SPLITS)].reset_index(drop=True)
        self.test_events = events[events["split"] == "test"].reset_index(drop=True)
        self.data_end_ms = int(events["timestamp"].max())
        self.fit_end_ms = int(fit_events["timestamp"].max())
        del events
        cfg = {"fallback_top_n": self.protocol["candidates"]["fallback_top_n"],
               "use_availability": self.protocol["candidates"]["use_availability"],
               "popularity": selected["popularity"]}
        self.vocab, self.flt, (self.fb_items, self.fb_scores) = fit_context(fit_events, catalog, history, KNOWN_AT, cfg)
        top = cfg["fallback_top_n"]
        self.pop_items, self.pop_scores = (a[:top] for a in popularity(
            fit_events, selected["popularity"]["popularity_behavior_weights"]))
        log(f"ngữ cảnh fit: {len(fit_events):,} sự kiện Train + Val, từ vựng {len(self.vocab):,}")
        # selected VSTAN has uniform behavior weights, so the base model and the reranker source are the same model
        self.vstan = fit_neighbour_model("vstan", uniform_source_config(selected["knn"]), fit_events)
        log("VSTAN đã dựng")
        self.idx_to_item = G.idx_to_itemid(self.vocab)
        self.gru = {}
        for v in GRU_VARIANTS:
            gcfg = read_json(ARTIFACTS / f"{v}.json")
            m = G.build_from_config(gcfg, n_items=int(self.vocab["item_idx"].max()) + 1)
            m.load_state_dict(torch.load(ARTIFACTS / f"{v}.pt"))
            m.eval()
            self.gru[v] = m
        log("GRU4Rec refit đã nạp")
        self.builder = FastFeatureBuilder(fit_events, history)
        log("đặc trưng Tầng 2 (thống kê, CoCartGraph) đã dựng")
        self.boosters = {(task, a): lgb.Booster(model_str=(DATA_ROOT / MODELS_RUN / "reranker" / f"{task}_{a}.txt")
                                                .read_text(encoding="utf-8")) for task in TASKS for a in ABLATIONS}
        self.load_seconds = round(time.perf_counter() - t0, 1)
        log(f"sẵn sàng sau {self.load_seconds}s")

    # ------------------------------------------------------------------ helpers
    def _finalize(self, items, scores, t_ms, fallback=None, k: int = K):
        fb_items, fb_scores = fallback or (self.fb_items, self.fb_scores)
        topk, sc, is_fb = finalize_topk(np.asarray(items, dtype=np.int64).reshape(1, -1), np.array([t_ms]), self.flt,
                                        fb_items, k, None if scores is None else np.asarray(scores).reshape(1, -1),
                                        fb_scores)
        keep = topk[0] != -1
        return [{"itemid": int(i), "score": None if np.isnan(s) else float(s), "fallback": bool(f)}
                for i, s, f in zip(topk[0][keep], sc[0][keep], is_fb[0][keep])]

    def popularity_list(self, t_ms: int, k: int = K):
        return self._finalize(np.empty(0), None, t_ms, (self.pop_items, self.pop_scores), k)

    def cocart(self, cart: list, t_ms: int, n: int = POOL) -> list:
        """Eligible items added to the cart or bought in the same sessions as the items of ``cart``, best first
        (same score as the feature ``cocart_from_strong``: sum of log1p of the co-occurrence counts)."""
        graph = self.builder.graph
        pos = graph.index.pos(cart) if len(graph.index) else np.empty(0, dtype=np.int64)
        score = np.asarray(graph.matrix[pos[pos >= 0]].sum(axis=0)).ravel() if (pos >= 0).any() else np.empty(0)
        order = np.argsort(-score, kind="stable")
        items = graph.index.items[order[score[order] > 0]]
        items = items[self.flt.eligible(items, t_ms) & ~np.isin(items, cart)]
        return [int(i) for i in items[:n]]

    # ------------------------------------------------------------------ main entry
    def recommend(self, prefix: Prefix, t_ms: int | None = None, explain: bool = True) -> dict:
        """Every list of the demo for one query at the end of ``prefix`` (time = time of its last group)."""
        if not prefix.groups:
            raise ValueError("Tiền tố rỗng: dùng popularity_list.")
        t_ms = int(prefix.times[-1] if t_ms is None else t_ms)
        ev = prefix.frame()
        n = len(prefix.groups)
        q = pd.DataFrame({"query_id": [0], "session_id": [0], "prefix_len_groups": np.array([n], dtype=np.int32),
                          "query_time_ms": [t_ms]})
        prefix_full = prefix_events(q, ev, ("itemid", "event"))
        pref = prefix_full[prefix_full["distance"] < self.max_groups]
        timing, lists, raw, pool = {}, {}, {}, {}

        t0 = time.perf_counter()
        raw["vstan"] = self.vstan.recommend(pref, np.array([0]), np.array([t_ms]), WIDTH)
        timing["vstan"] = time.perf_counter() - t0
        data = G.GroupData(ev, self.vocab)
        for v, m in self.gru.items():
            t0 = time.perf_counter()
            h = G.query_states(m, data, q)
            raw[v] = G.topn_items(m, h, self.idx_to_item, WIDTH)
            timing[v] = time.perf_counter() - t0
        lists["popularity"] = self.popularity_list(t_ms)
        for name in ["vstan", *GRU_VARIANTS]:
            lists[name] = self._finalize(raw[name][0][0], raw[name][1][0], t_ms)

        t0 = time.perf_counter()
        _, table = next(iter_features(q, {s: raw[s] for s in SOURCES}, pref, self.builder, self.top_n))
        timing["features"] = time.perf_counter() - t0
        t0 = time.perf_counter()
        explain_out, candidates = {}, None
        for task in TASKS:
            for a, config in ABLATIONS.items():
                mask, X = model_inputs(table, config, self.top_n)
                booster = self.boosters[(task, a)]
                score = booster.predict(X)
                part = table.loc[mask, ["query_id", "itemid"]]
                items, scores = ranked_lists(part["query_id"], part["itemid"], score, np.array([0]))
                lists[f"{task}/{a}"] = self._finalize(items[0], scores[0], t_ms)
                if a == "behavior_features":
                    pool[task] = self._finalize(items[0], scores[0], t_ms, k=POOL)
                if candidates is None:
                    candidates = self._candidates(table, mask)
                    n_unavailable = count_unavailable(self.flt, part["itemid"].to_numpy(), t_ms)
                if explain:
                    explain_out[f"{task}/{a}"] = self._explain(booster, X, part["itemid"].to_numpy(),
                                                      [r["itemid"] for r in lists[f"{task}/{a}"]])
        carted = carted_not_bought(prefix_full)
        items, scores = cart_rule_lists(carted, np.array([0]), WIDTH)
        lists["strong/rule_cart"] = self._finalize(items[0], scores[0], t_ms)
        timing["rerank"] = time.perf_counter() - t0
        return {"t_ms": t_ms, "prefix_len": n, "lists": lists, "candidates": candidates, "explain": explain_out,
                "pool": pool, "n_unavailable": n_unavailable,
                "same_category": table.loc[table["same_category_as_last"] == 1, "itemid"].astype(int).tolist(),
                "layer1": {s: [int(i) for i in raw[s][0][0][:10] if i != -1] for s in SOURCES},
                "timing_ms": {k: round(v * 1000) for k, v in timing.items()}}

    def _candidates(self, table: pd.DataFrame, mask) -> dict:
        c = table.loc[mask]
        rank = lambda s: c[f"{s}_rank"].to_numpy()
        return {"n": int(len(c)), "n_vstan": int((rank("vstan") <= self.top_n).sum()),
                "n_gru4rec_item": int((rank("gru4rec_item") <= self.top_n).sum()),
                "n_prefix": int((c["in_prefix"] == 1).sum()),
                "items": {int(i): {"vstan": int(a) if a <= self.top_n else None,
                                   "gru4rec_item": int(b) if b <= self.top_n else None, "in_prefix": bool(p)}
                          for i, a, b, p in zip(c["itemid"], rank("vstan"), rank("gru4rec_item"), c["in_prefix"])}}

    def _explain(self, booster, X: pd.DataFrame, itemids, shown, top: int = 6) -> dict:
        """LightGBM SHAP contributions (``pred_contrib``) of the shown items: the features that moved each score most."""
        pos = {int(i): k for k, i in enumerate(itemids)}
        rows = [pos[i] for i in shown if i in pos]
        if not rows:
            return {}
        contrib = booster.predict(X.iloc[rows], pred_contrib=True)
        names = list(X.columns)
        out = {}
        for r, c in zip(rows, contrib):
            order = np.argsort(-np.abs(c[:-1]))[:top]
            out[int(itemids[r])] = {"base": float(c[-1]), "features": [
                {"name": names[j], "group": group_of(names[j]), "value": _num(X.iloc[r, j]), "contrib": float(c[j])}
                for j in order if abs(c[j]) > 1e-9]}
        return out

    # ------------------------------------------------------------------ Test sessions (replay)
    def test_session(self, session_id: int) -> Prefix:
        e = self.test_events[self.test_events["session_id"] == session_id].sort_values(["group_index", "event_id"])
        if e.empty:
            raise KeyError(session_id)
        groups, times = [], []
        for _, g in e.groupby("group_index", sort=True):
            groups.append(list(zip(g["itemid"].astype(int), g["event"].astype(str))))
            times.append(int(g["timestamp"].iloc[0]))
        return Prefix(groups, times)


def count_unavailable(flt, itemids, t_ms: int) -> int:
    """Candidates removed by the ``available`` rule of the filter; 0 when the protocol turns the rule off."""
    return int((flt.availability(itemids, t_ms) == 0).sum()) if flt.use_availability else 0


def group_of(column: str) -> str:
    for group, cols in FEATURE_GROUPS.items():
        if column in cols:
            return group
    return "base"


def _num(v):
    v = float(v)
    return None if np.isnan(v) else v


def strong_events() -> set:
    return {b for b in BEHAVIORS if b != "view"}
