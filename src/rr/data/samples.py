"""Prefix–target samples, vocabulary and as-of metadata lookup.

A query is the end of prefix (g1..gt) of a session with >= 2 timestamp groups; its target is
the set of distinct items of g(t+1). Prefixes are not materialised: :func:`get_prefix` reads
them back from the sessionized events by ``session_id`` and ``group_index <= prefix_len_groups``.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

BEHAVIORS = ["view", "addtocart", "transaction"]
PAD_IDX, UNK_IDX, FIRST_IDX = 0, 1, 2


def build_vocab(events: pd.DataFrame, min_support: int = 1) -> pd.DataFrame:
    """D5: items in ``events`` with count >= ``min_support``, sorted by itemid, item_idx from 2 (PAD=0, UNK=1)."""
    if min_support < 1:
        raise ValueError("min_support phải >= 1.")
    if min_support > 1:
        counts = events["itemid"].value_counts()
        items = np.sort(counts[counts >= min_support].index.to_numpy(dtype=np.int64))
    else:
        items = np.sort(events["itemid"].unique()).astype(np.int64)
    return pd.DataFrame({"itemid": items, "item_idx": np.arange(FIRST_IDX, FIRST_IDX + len(items), dtype=np.int64)})


def filter_events_by_vocab(events: pd.DataFrame, vocab: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Filter events to items in ``vocab`` and rebuild consecutive ``group_id`` and ``group_index`` per session."""
    keep_items = vocab["itemid"].to_numpy(dtype=np.int64)
    ev = events[events["itemid"].isin(keep_items)].copy()
    sort_cols = ["session_id", "timestamp", "event_id"] if "event_id" in ev else ["session_id", "timestamp"]
    ev = ev.sort_values(sort_cols, kind="stable").reset_index(drop=True)
    new_group = (
        ev["session_id"].ne(ev["session_id"].shift(fill_value=-1))
        | ev["timestamp"].ne(ev["timestamp"].shift(fill_value=-1))
    ).fillna(True)
    ev["group_id"] = new_group.cumsum().astype(np.int64)
    group_cols = ["group_id", "session_id", "visitorid", "timestamp"]
    if "split" in ev:
        group_cols.append("split")
    groups = ev.loc[new_group, group_cols].copy().reset_index(drop=True)
    groups["group_index"] = (groups.groupby("session_id", sort=False).cumcount() + 1).astype(np.int32)
    ev["group_index"] = ev["group_id"].map(groups.set_index("group_id")["group_index"]).astype(np.int32)
    return ev, groups


def encode(itemids, vocab: pd.DataFrame) -> np.ndarray:
    """Map itemid -> item_idx; unknown items -> UNK_IDX."""
    lookup = pd.Series(vocab["item_idx"].to_numpy(), index=vocab["itemid"].to_numpy())
    return lookup.reindex(np.asarray(itemids)).fillna(UNK_IDX).to_numpy(dtype=np.int64)


def build_queries(groups: pd.DataFrame, split: str, first_query_id: int = 0) -> pd.DataFrame:
    """One query per group that has a following group in the same session."""
    g = groups.sort_values(["session_id", "group_index"]).reset_index(drop=True)
    same_next = g["session_id"].eq(g["session_id"].shift(-1))
    next_group = g["group_id"].shift(-1)
    next_index = g["group_index"].shift(-1)
    if not (next_index[same_next] == g.loc[same_next, "group_index"] + 1).all():
        raise ValueError("group_index không liên tiếp trong phiên.")
    q = g.loc[same_next, ["session_id", "visitorid", "timestamp", "group_index"]].copy()
    q["target_group_id"] = next_group[same_next].astype(np.int64)
    q["target_time_ms"] = g["timestamp"].shift(-1)[same_next].astype(np.int64)
    q = q.rename(columns={"timestamp": "query_time_ms", "group_index": "prefix_len_groups"})
    q.insert(0, "split", split)
    q.insert(0, "query_id", np.arange(first_query_id, first_query_id + len(q), dtype=np.int64))
    q["prefix_len_groups"] = q["prefix_len_groups"].astype(np.int32)
    return q.reset_index(drop=True)


def build_targets(queries: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Long table: one row per (query, distinct target item) with behaviors and repeat flag."""
    ev = events[["session_id", "group_id", "group_index", "itemid", "event"]]
    first_seen = ev.groupby(["session_id", "itemid"], observed=True)["group_index"].min().rename("first_group_index")
    tgt = ev[ev["group_id"].isin(queries["target_group_id"])]
    bit = {name: 1 << i for i, name in enumerate(BEHAVIORS)}
    tgt = tgt.assign(_bit=tgt["event"].astype(str).map(bit).astype(np.int8))
    masks = (tgt.drop_duplicates(["group_id", "itemid", "_bit"])
             .groupby(["group_id", "itemid"], observed=True)["_bit"].sum())
    names = {m: [b for i, b in enumerate(BEHAVIORS) if m >> i & 1] for m in range(1, 2 ** len(BEHAVIORS))}
    behaviors = pd.Series([names[int(m)] for m in masks.to_numpy()], index=masks.index, name="behaviors")
    out = behaviors.reset_index().merge(
        queries[["query_id", "target_group_id", "session_id", "prefix_len_groups"]],
        left_on="group_id", right_on="target_group_id", validate="many_to_one")
    out = out.join(first_seen, on=["session_id", "itemid"])
    out["target_is_repeat"] = out["first_group_index"] <= out["prefix_len_groups"]
    out = out[["query_id", "itemid", "behaviors", "target_is_repeat"]]
    return out.sort_values(["query_id", "itemid"]).reset_index(drop=True)


def get_prefix(events: pd.DataFrame, query) -> pd.DataFrame:
    """Events of the prefix of one query (a row/dict with session_id and prefix_len_groups)."""
    mask = events["session_id"].eq(query["session_id"]) & events["group_index"].le(query["prefix_len_groups"])
    return events.loc[mask].sort_values(["group_index", "event_id"] if "event_id" in events else ["group_index"])


def prefix_events(queries: pd.DataFrame, events: pd.DataFrame, columns=("itemid", "event"),
                  max_groups: int | None = None, chunk: int = 50_000) -> pd.DataFrame:
    """Prefix events of many queries: query_id, group_index, distance (0 = last prefix group), columns.

    ``max_groups`` keeps only the most recent prefix groups (distance < max_groups). Queries are
    processed in chunks so that long sessions (many queries x many events) stay memory bound.
    """
    ev = events[["session_id", "group_index", *columns]]
    ev = ev[ev["session_id"].isin(queries["session_id"].unique())]
    parts = []
    q_all = queries[["query_id", "session_id", "prefix_len_groups"]]
    for start in range(0, len(q_all), chunk):
        merged = q_all.iloc[start:start + chunk].merge(ev, on="session_id")
        keep = merged["group_index"] <= merged["prefix_len_groups"]
        if max_groups is not None:
            keep &= merged["group_index"] > merged["prefix_len_groups"] - max_groups
        merged = merged[keep]
        merged = merged.assign(distance=(merged["prefix_len_groups"] - merged["group_index"]).astype(np.int32))
        parts.append(merged.drop(columns=["session_id", "prefix_len_groups"]))
    if not parts:
        return pd.DataFrame(columns=["query_id", "group_index", *columns, "distance"])
    return pd.concat(parts, ignore_index=True)


def asof_property(keys: pd.DataFrame, history: pd.DataFrame, prop: str, time_col: str = "query_time_ms"):
    """Latest ``prop`` value with timestamp <= time for every (itemid, time) row of ``keys``.

    Returns a frame aligned with ``keys`` (same index) with ``<prop>_asof`` and ``<prop>_asof_ms``.
    """
    right = (history.loc[history["property"].astype(str) == prop, ["itemid", "timestamp", "value"]]
             .sort_values("timestamp", kind="stable"))
    left = keys[["itemid", time_col]].reset_index().sort_values(time_col, kind="stable")
    merged = pd.merge_asof(left, right, left_on=time_col, right_on="timestamp", by="itemid",
                           direction="backward", allow_exact_matches=True)
    merged = merged.set_index("index").reindex(keys.index)
    return pd.DataFrame({f"{prop}_asof": merged["value"].astype("string"),
                         f"{prop}_asof_ms": merged["timestamp"].astype("Int64")}, index=keys.index)


def flag_same_as_last(queries: pd.DataFrame, targets: pd.DataFrame, events: pd.DataFrame) -> np.ndarray:
    """True where the target item set is exactly the item set of the last prefix group (aligned with queries)."""
    ev = events[["session_id", "group_index", "itemid"]].drop_duplicates()
    last = queries[["query_id", "session_id", "prefix_len_groups"]].merge(
        ev, left_on=["session_id", "prefix_len_groups"], right_on=["session_id", "group_index"])[["query_id", "itemid"]]
    tgt = targets[["query_id", "itemid"]].drop_duplicates()
    q = queries["query_id"]
    n_last = q.map(last.groupby("query_id").size()).fillna(0).to_numpy()
    n_tgt = q.map(tgt.groupby("query_id").size()).fillna(0).to_numpy()
    n_both = q.map(last.merge(tgt, on=["query_id", "itemid"]).groupby("query_id").size()).fillna(0).to_numpy()
    return (n_last == n_tgt) & (n_both == n_tgt) & (n_tgt > 0)


def carted_not_bought(prefix: pd.DataFrame) -> pd.DataFrame:
    """Items added to cart and not bought within each prefix, most recent first (then itemid).

    prefix: :func:`prefix_events` (``query_id, itemid, event, distance``). Returns ``query_id, itemid, distance``
    where ``distance`` is that of the latest addtocart.
    """
    event = prefix["event"].astype(str)
    cart = prefix[event == "addtocart"].groupby(["query_id", "itemid"], as_index=False)["distance"].min()
    bought = prefix.loc[event == "transaction", ["query_id", "itemid"]].drop_duplicates().assign(bought=True)
    out = cart.merge(bought, on=["query_id", "itemid"], how="left")
    out = out[out["bought"].isna()].drop(columns="bought")
    return out.sort_values(["query_id", "distance", "itemid"]).reset_index(drop=True)
