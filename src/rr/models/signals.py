"""Extra signals of the extended reranker (notebooks 10-11): co-view graph, earlier sessions of the visitor, stock and pace.

Every signal of a query at time t uses only data at or before t:

* ``coview``: item-item graph built on the fitting events; candidates are scored from the last prefix groups.
* ``visitor``: items of the *earlier sessions* of the same visitor (events before the current session starts).
* ``stock_pace``: availability as of t, seconds since the previous group and since the session started.

``coview`` and ``visitor`` are also candidate sources (lists in the format of the base models), so they widen the pool.
Without ``visitor`` the reranker still uses the current session only (configuration ``session_signals``).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp

from rr.data.samples import asof_property
from rr.models.rerank import NO_BEHAVIOR_GROUPS, FeatureBuilder

BASE_GROUPS = NO_BEHAVIOR_GROUPS + ["behavior"]
SESSION_SOURCES = ["vstan", "gru4rec_item", "gru4rec", "coview"]
EXTENDED = {
    "session_signals": {"sources": SESSION_SOURCES, "groups": BASE_GROUPS + ["stock_pace"]},
    "full_signals": {"sources": SESSION_SOURCES + ["visitor"], "groups": BASE_GROUPS + ["visitor", "stock_pace"]},
}


# ---------------------------------------------------------------- co-view graph
class CoViewGraph:
    """Item-item weights of groups at most ``max_lag`` apart in one session.

    A pair a -> b at lag k adds 1/k forward and ``backward``/k backward; rows are divided by the square root of
    their sum, so that popular source items do not dominate.
    """

    def __init__(self, fit_events: pd.DataFrame, max_lag: int = 5, backward: float = 0.5):
        g = (fit_events[["session_id", "group_index", "itemid"]].drop_duplicates()
             .sort_values(["session_id", "group_index"], kind="stable"))
        self.items = np.unique(g["itemid"].to_numpy())
        n = len(self.items)
        item, session = np.searchsorted(self.items, g["itemid"].to_numpy()), g["session_id"].to_numpy()
        matrix = sp.csr_matrix((n, n))
        for lag in range(1, max_lag + 1):
            same = session[:-lag] == session[lag:]
            a, b = item[:-lag][same], item[lag:][same]
            keep = a != b
            m = sp.csr_matrix((np.full(keep.sum(), 1.0 / lag), (a[keep], b[keep])), shape=(n, n))
            matrix = matrix + m + backward * m.T
        total = np.maximum(np.asarray(matrix.sum(axis=1)).ravel(), 1.0)
        self.matrix = (sp.diags(1.0 / np.sqrt(total)) @ matrix).tocsr()

    def recommend(self, prefix: pd.DataFrame, query_ids, width: int = 100, max_groups: int = 5, decay: float = 0.6):
        """(items, scores) of every query from its last ``max_groups`` groups, weight ``decay ** distance``."""
        p = prefix[prefix["distance"] < max_groups].drop_duplicates(["query_id", "itemid", "distance"])
        p = p[p["itemid"].isin(self.items)]
        rows = pd.Series(np.arange(len(query_ids)), index=np.asarray(query_ids)).reindex(p["query_id"]).to_numpy()
        q = sp.csr_matrix((decay ** p["distance"].to_numpy(dtype=float),
                           (rows, np.searchsorted(self.items, p["itemid"].to_numpy()))),
                          shape=(len(query_ids), len(self.items)))
        m = (q @ self.matrix).tocsr()
        items, scores = _empty_lists(len(query_ids), width)
        for r in range(m.shape[0]):
            lo, hi = m.indptr[r], m.indptr[r + 1]
            top = np.lexsort((m.indices[lo:hi], -m.data[lo:hi]))[:width]
            items[r, :len(top)] = self.items[m.indices[lo:hi][top]]
            scores[r, :len(top)] = m.data[lo:hi][top]
        return items, scores


def _empty_lists(n: int, width: int):
    return np.full((n, width), -1, dtype=np.int64), np.full((n, width), np.nan)


# ---------------------------------------------------------------- earlier sessions of the visitor
def visitor_history(queries: pd.DataFrame, events: pd.DataFrame, known_items, width: int = 100):
    """Items the visitor touched in earlier sessions, most recent first.

    events: ``session_id, visitorid, itemid, event, timestamp`` of every split up to the evaluated one.
    Only events strictly before the first event of the query's session are used.
    Returns ``((items, scores), table)``: lists aligned with ``queries`` (score = -days before the session) and one
    row per (session_id, itemid) with ``hist_count, hist_cart, hist_buy, hist_days``.
    """
    sessions = queries[["session_id", "visitorid"]].drop_duplicates()
    start = events.loc[events["session_id"].isin(sessions["session_id"])].groupby("session_id")["timestamp"].min()
    sessions = sessions.assign(start=sessions["session_id"].map(start))
    past = events.loc[events["visitorid"].isin(sessions["visitorid"]) & events["itemid"].isin(known_items),
                      ["visitorid", "itemid", "event", "timestamp"]]
    h = sessions.merge(past, on="visitorid")
    h = h[h["timestamp"] < h["start"]]
    kind = h["event"].astype(str)
    h = (h.assign(cart=kind.eq("addtocart"), buy=kind.eq("transaction")).groupby(["session_id", "itemid"])
         .agg(hist_count=("cart", "size"), hist_cart=("cart", "sum"), hist_buy=("buy", "sum"),
              last=("timestamp", "max"), start=("start", "first")).reset_index())
    h["hist_days"] = (h["start"] - h["last"]) / 86_400_000
    h = h.sort_values(["session_id", "hist_days", "itemid"], kind="stable")
    rank = h.groupby("session_id").cumcount().to_numpy()
    h, rank = h[rank < width], rank[rank < width]
    row_of = pd.Series(np.arange(len(sessions)), index=sessions["session_id"].to_numpy())
    items, scores = _empty_lists(len(sessions), width)
    rows = row_of.reindex(h["session_id"]).to_numpy()
    items[rows, rank], scores[rows, rank] = h["itemid"].to_numpy(), -h["hist_days"].to_numpy()
    at = row_of.reindex(queries["session_id"]).to_numpy()
    return (items[at], scores[at]), h.drop(columns=["last", "start"]).reset_index(drop=True)


# ---------------------------------------------------------------- pace of the session
def session_pace(queries: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """``gap_prev_s`` (last prefix group minus the one before) and ``session_age_s`` of every query."""
    g = events.groupby(["session_id", "group_index"])["timestamp"].first().rename("ts").reset_index()
    by = g.groupby("session_id")["ts"]
    g["gap_prev_s"], g["session_age_s"] = by.diff() / 1000, (g["ts"] - by.transform("min")) / 1000
    return queries[["query_id", "session_id", "prefix_len_groups"]].merge(
        g, left_on=["session_id", "prefix_len_groups"], right_on=["session_id", "group_index"],
        how="left")[["query_id", "gap_prev_s", "session_age_s"]]


class SignalBuilder(FeatureBuilder):
    """:class:`FeatureBuilder` plus the ``visitor`` and ``stock_pace`` feature groups."""

    def __init__(self, fit_events, history, visitor_table: pd.DataFrame, pace: pd.DataFrame, graph=None):
        super().__init__(fit_events, history, graph)
        self.stock = history[history["property"].astype(str) == "available"]
        self.visitor_table, self.pace = visitor_table, pace

    def build(self, table, queries, prefix):
        t = super().build(table, queries, prefix)
        key = t[["query_id", "itemid"]].merge(queries[["query_id", "session_id", "query_time_ms"]], on="query_id",
                                              how="left")
        seen = key.merge(self.visitor_table, on=["session_id", "itemid"], how="left")
        for c in ["hist_count", "hist_cart", "hist_buy"]:
            t[c] = seen[c].fillna(0).to_numpy(dtype=float)
        t["hist_days"] = seen["hist_days"].to_numpy(dtype=float)
        stock = asof_property(key[["itemid", "query_time_ms"]], self.stock, "available")["available_asof"]
        t["available_now"] = pd.to_numeric(stock, errors="coerce").to_numpy(dtype=float, na_value=np.nan)
        pace = key[["query_id"]].merge(self.pace, on="query_id", how="left")
        for c in ["gap_prev_s", "session_age_s"]:
            t[c] = pace[c].to_numpy(dtype=float)
        return t
