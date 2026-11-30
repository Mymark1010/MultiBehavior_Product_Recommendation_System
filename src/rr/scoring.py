"""Fit frozen configurations and score one evaluation sample (notebooks 08-10).

:func:`fit_context` builds the vocabulary, candidate filter and Popularity fallback of a set of fitting
events; :func:`score_models` fits each model on them and scores the queries through that same filter,
fallback and metric code.
"""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from rr.candidates import CandidateFilter
from rr.evaluation import fit_neighbour_model, recommend_neighbour, run
from rr.models import popularity
from rr.samples import build_vocab, prefix_events

NON_NEURAL = ["popularity", "sknn", "stan", "vstan"]


def known_at_for(catalog: pd.DataFrame, fit_events: pd.DataFrame, column: str) -> pd.DataFrame:
    """Catalog with ``known_at = min(first fitting event, first property record)`` (protocol rule)."""
    first = fit_events.groupby("itemid")["timestamp"].min()
    out = catalog[["itemid", "first_property_ms"]].copy()
    ev = first.reindex(out["itemid"].to_numpy()).to_numpy(dtype=float)
    prop = out["first_property_ms"].astype("Float64").to_numpy(dtype=float, na_value=np.nan)
    known = np.fmin(ev, prop)
    out[column] = pd.array(np.where(np.isnan(known), pd.NA, known), dtype="Int64")
    return out


def topk_matrix(long: pd.DataFrame, query_ids, k: int = 20) -> np.ndarray:
    """Long ``query_id, rank, itemid`` table -> [n_queries, k] matrix aligned with ``query_ids`` (-1 padding)."""
    out = np.full((len(query_ids), k), -1, dtype=np.int64)
    row = pd.Series(np.arange(len(query_ids)), index=np.asarray(query_ids)).reindex(long["query_id"].to_numpy())
    if row.isna().any():
        raise ValueError("Danh sách Top-K chứa query ngoài bộ query.")
    out[row.to_numpy(dtype=np.int64), long["rank"].to_numpy() - 1] = long["itemid"].to_numpy()
    return out


def fit_context(fit_events: pd.DataFrame, catalog: pd.DataFrame, history: pd.DataFrame, known_at_column: str,
                cfg: dict):
    """(vocab, candidate filter, (fallback items, scores)) of the fitting data.

    ``cfg["use_availability"]`` (``protocol["candidates"]["use_availability"]``) is required so that no caller
    silently drops the rule.
    """
    if "use_availability" not in cfg:
        raise ValueError('cfg thiếu use_availability: truyền PROTOCOL["candidates"]["use_availability"].')
    vocab = build_vocab(fit_events)
    flt = CandidateFilter.from_frames(vocab, catalog, history, known_at_column,
                                      use_availability=bool(cfg["use_availability"]))
    top_n = cfg["fallback_top_n"]
    fallback = tuple(a[:top_n] for a in popularity(fit_events, cfg["popularity"]["fallback_weights"]))
    return vocab, flt, fallback


def score_models(fit_events: pd.DataFrame, eval_events: pd.DataFrame, eval_q: pd.DataFrame, eval_t: pd.DataFrame,
                 catalog: pd.DataFrame, history: pd.DataFrame, known_at_column: str, cfg: dict, neural: str,
                 neural_models=None, log=print, keep_topk=(), keep_lists=()):
    """Fit the frozen configuration of each model on ``fit_events`` and score ``eval_q``.

    ``cfg``: ``popularity``, ``knn_selected`` (frozen configs), ``fallback_top_n``, ``use_availability``,
    ``max_groups``, ``max_len``, ``seed``, ``width``, ``root`` and optionally
    ``models`` (names to score, default every name of ``NON_NEURAL`` + GRU variants),
    ``gru_variants`` (``{name: config}`` of GRU4Rec models) and
    ``model_dir`` (folder with ``<name>/model.pt``, default ``root/models``).
    ``neural``: ``"load"`` (saved models, vocabulary must equal theirs), ``"train"`` (retrain with the selected
    epochs on ``fit_events``),
    ``"reuse"`` (``neural_models`` from an earlier call with the same vocabulary) or ``"skip"``.
    Returns ``(results, models)``; ``results[name] = {"report", "per_query", "fit_seconds", "query_seconds"}``,
    plus ``"topk"`` = (Top-K item matrix, is_fallback matrix) for ``keep_topk`` and ``"lists"`` =
    (raw candidate items, scores) for ``keep_lists``.
    """
    import torch

    from rr import gru as G

    if fit_events["timestamp"].max() >= eval_q["query_time_ms"].min():
        raise ValueError("Dữ liệu fit phải nằm trước mọi query đánh giá.")
    gru_variants = cfg.get("gru_variants") or {}
    wanted = list(cfg.get("models") or NON_NEURAL + list(gru_variants))
    unknown = set(wanted) - set(NON_NEURAL) - set(gru_variants)
    if unknown:
        raise ValueError(f"Mô hình không biết: {sorted(unknown)}")
    width, seed = cfg["width"], cfg["seed"]
    model_dir = cfg.get("model_dir") or cfg["root"] / "models"
    qids, qtimes = eval_q["query_id"].to_numpy(), eval_q["query_time_ms"].to_numpy()
    vocab, flt, (fb_items, fb_scores) = fit_context(fit_events, catalog, history, known_at_column, cfg)
    pop_items = pop_scores = None
    if "popularity" in wanted:
        top_n = cfg["fallback_top_n"]
        pop_items, pop_scores = (a[:top_n] for a in popularity(fit_events, cfg["popularity"]["popularity_behavior_weights"]))
    prefix_full = prefix_events(eval_q, eval_events, ("itemid", "event"))
    prefix = prefix_full[prefix_full["distance"] < cfg["max_groups"]]
    lists, fit_s, query_s = {}, {}, {}

    def timed(name, fit_fn, rec_fn):
        t0 = time.perf_counter(); model = fit_fn(); fit_s[name] = time.perf_counter() - t0
        t0 = time.perf_counter(); lists[name] = rec_fn(model); query_s[name] = time.perf_counter() - t0
        log(f"  {name}: fit {fit_s[name]:.0f}s, query {query_s[name]:.0f}s")
        return model

    empty = np.empty((len(eval_q), 0), dtype=np.int64)
    if "popularity" in wanted:
        lists["popularity"], fit_s["popularity"], query_s["popularity"] = (empty, None), 0.0, 0.0
    sel = cfg.get("knn_selected", {})
    for fam in [f for f in ["sknn", "stan", "vstan"] if f in wanted]:
        timed(fam, lambda fam=fam: fit_neighbour_model(fam, sel, fit_events),
              lambda m, fam=fam: recommend_neighbour(m, fam, sel, prefix, qids, qtimes, width))

    models = dict(neural_models or {})
    neural_wanted = [n for n in wanted if n in gru_variants]
    if neural != "skip" and neural_wanted:
        n_items = int(vocab["item_idx"].max()) + 1
        if neural == "reuse" and n_items != models["n_items"]:
            raise ValueError("Vocabulary khác vocabulary của mô hình dùng lại.")

        def fit_gru(name, gcfg):
            if neural == "reuse":
                return models[name]
            if neural == "load":
                if n_items != gcfg["n_items"]:
                    raise ValueError(f"{name}: vocabulary khác vocabulary của mô hình đã lưu.")
                m = G.build_from_config(gcfg, n_items=n_items)
                m.load_state_dict(torch.load(model_dir / name / "model.pt"))
                return m
            torch.manual_seed(seed)
            m = G.build_from_config(gcfg, n_items=n_items)
            data = G.GroupData(fit_events, vocab)
            G.fit(m, data, data.windows(cfg["max_len"]), gcfg["epochs"], lr=gcfg["lr"], batch_size=gcfg["batch_size"],
                  n_neg=gcfg["n_neg"], seed=seed, loss=gcfg["loss"], bpreg=gcfg["bpreg"], elu=gcfg["elu"],
                  sample_alpha=gcfg["sample_alpha"])
            return m

        for name, gcfg in gru_variants.items():
            if name in wanted:
                models[name] = timed(name, lambda name=name, gcfg=gcfg: fit_gru(name, gcfg), lambda m: G.topn_items(
                    m, G.query_states(m, G.GroupData(eval_events, vocab), eval_q), G.idx_to_itemid(vocab), width))

        models["n_items"] = n_items

    results = {}
    for name, (items, scores) in lists.items():
        if name == "popularity":
            rep, pq, topk, is_fb = run(empty, None, eval_q, eval_t, flt, pop_items, pop_scores)
        else:
            rep, pq, topk, is_fb = run(items, scores, eval_q, eval_t, flt, fb_items, fb_scores)
        results[name] = {"report": rep, "per_query": pq, "fit_seconds": round(fit_s[name] or 0.0, 1),
                         "query_seconds": round(query_s[name], 1)}
        if name in keep_topk:
            results[name]["topk"] = (topk, is_fb)
        if name in keep_lists:
            results[name]["lists"] = (items, scores)
    return results, models
