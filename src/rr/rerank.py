"""Multi-behavior reranker (protocol -> reranker), built so that the behavior signal can be isolated.

Candidates of a query = union of the top-N lists of the base models and the prefix items. A LightGBM
lambdarank model reorders them. Features come in named groups (``FEATURE_GROUPS``) so that an ablation
can switch the behavior signal off everywhere at once:

* per source: rank and ``score_gap`` = score minus the best score of that source for the query (a
  shift-invariant score, so a model refitted on train+validation keeps the scale the reranker learned);
  ``n_lists`` = number of selected sources that list the item;
* ``repeat`` (behavior-agnostic): is the item in the prefix, how often, distance of its last occurrence;
* ``behavior``: per-behavior counts and recency of the item in the prefix, carted-but-not-bought,
  session-level cart/purchase counts, same category as a carted item, co-cart graph scores, behavior-
  specific popularity and conversion rates of the item;
* ``popularity``: overall popularity (behavior-agnostic);
* ``category``: same category (as of t) as the last prefix group;
* ``context``: prefix length, distinct prefix items.

``ABLATIONS`` lists the configurations compared in notebook 09. ``no_behavior`` uses no behavior
information anywhere (item-only GRU4Rec and uniform-weight VSTAN as sources, no behavior features); the
difference to it is the contribution of the behavior signal.

Memory: features are built for one block of queries at a time (:func:`iter_features`); training keeps every
positive and a fixed number of sampled negatives per query, prediction scores every candidate. Which queries
are usable and which negatives are drawn is decided separately for each set of sources, so every ablation
trains on its own candidates only.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
import scipy.sparse as sp

from rr.models import ItemIndex, event_codes, rank_long
from rr.samples import BEHAVIORS, asof_property

VIEW, CART, BUY = (BEHAVIORS.index(b) for b in ("view", "addtocart", "transaction"))
MISSING_DISTANCE = 999.0

FEATURE_GROUPS = {
    "repeat": ["in_prefix", "prefix_count", "prefix_last_distance", "in_last_group"],
    "behavior": ["prefix_view", "prefix_addtocart", "prefix_transaction", "last_cart_distance",
                 "last_buy_distance", "carted_not_bought", "session_n_cart", "session_n_buy",
                 "cart_same_category", "cocart_from_strong", "cocart_from_views",
                 "pop_view", "pop_addtocart", "pop_transaction", "item_cart_rate", "item_buy_rate"],
    "popularity": ["pop_all"],
    "category": ["same_category_as_last"],
    "context": ["prefix_len_groups", "prefix_items"],
}
NO_BEHAVIOR_GROUPS = ["repeat", "popularity", "category", "context"]
ABLATIONS = {
    "no_behavior": {"sources": ["vstan", "gru4rec_item"], "groups": NO_BEHAVIOR_GROUPS},
    "behavior_features": {"sources": ["vstan", "gru4rec_item"], "groups": NO_BEHAVIOR_GROUPS + ["behavior"]},
    "full": {"sources": ["vstan", "gru4rec_item", "gru4rec"], "groups": NO_BEHAVIOR_GROUPS + ["behavior"]},
}


def uniform_source_config(selected: dict) -> dict:
    """Session-KNN selection with uniform behavior weights for VSTAN (protocol -> reranker.vstan_source)."""
    return {**selected, "vstan": {**selected["vstan"], "weights": {b: 1 for b in BEHAVIORS}}}


# ---------------------------------------------------------------- candidates
def candidate_table(query_ids, sources: dict, prefix: pd.DataFrame, top_n: int = 100) -> pd.DataFrame:
    """Long table (query_id, itemid, <name>_rank, <name>_score_gap, ...) over every source + prefix items.

    sources: name -> (items [n, W], scores [n, W]) aligned with ``query_ids``, ranked best-first (-1 padding).
    Missing rank -> ``top_n + 1``; missing score gap -> NaN.
    """
    query_ids = np.asarray(query_ids)
    table = prefix[["query_id", "itemid"]].drop_duplicates()
    for name, (items, scores) in sources.items():
        items, scores = np.asarray(items)[:, :top_n], np.asarray(scores, dtype=float)[:, :top_n]
        rows, cols = np.nonzero(items != -1)
        best = scores[:, :1]
        part = pd.DataFrame({"query_id": query_ids[rows], "itemid": items[rows, cols],
                             f"{name}_rank": cols + 1, f"{name}_score_gap": (scores - best)[rows, cols]})
        table = table.merge(part, on=["query_id", "itemid"], how="outer")
    for name in sources:
        table[f"{name}_rank"] = table[f"{name}_rank"].fillna(top_n + 1)
    table.attrs["top_n"] = top_n
    table.attrs["sources"] = list(sources)
    return table.sort_values(["query_id", "itemid"]).reset_index(drop=True)


# ---------------------------------------------------------------- co-cart graph
class CoCartGraph:
    """Item-item counts of co-occurrence in the same session among addtocart/transaction events.

    ``scores`` returns, for (query, candidate) pairs, sum over the given prefix items p of log1p(count(p, cand)).
    """

    def __init__(self, fit_events: pd.DataFrame):
        strong = fit_events[event_codes(fit_events["event"]) != VIEW]
        self.index = ItemIndex(strong["itemid"].to_numpy())
        n = len(self.index)
        if n == 0:
            self.matrix = sp.csr_matrix((0, 0))
            return
        sess = pd.factorize(strong["session_id"].to_numpy())[0]
        x = sp.csr_matrix((np.ones(len(sess)), (sess, self.index.pos(strong["itemid"].to_numpy()))),
                          shape=(sess.max() + 1, n))
        x.sum_duplicates()
        x.data[:] = 1.0
        c = (x.T @ x).tocsr()
        c.setdiag(0)
        c.eliminate_zeros()
        c.data = np.log1p(c.data)
        self.matrix = c

    def _pos(self, itemids):
        if len(self.index) == 0:
            return np.full(len(itemids), -1, dtype=np.int64)
        return self.index.pos(itemids)

    def scores(self, src_rows, src_items, n_rows: int, pair_rows, pair_items, chunk: int = 2_000_000) -> np.ndarray:
        out = np.zeros(len(pair_rows))
        sp_pos, cp_pos = self._pos(np.asarray(src_items)), self._pos(np.asarray(pair_items))
        keep = sp_pos >= 0
        if not keep.any() or not (cp_pos >= 0).any():
            return out
        q = sp.csr_matrix((np.ones(keep.sum()), (np.asarray(src_rows)[keep], sp_pos[keep])),
                          shape=(n_rows, len(self.index)))
        q.sum_duplicates()
        q.data[:] = 1.0
        m = (q @ self.matrix).tocsr()
        ok = np.flatnonzero(cp_pos >= 0)
        rows = np.asarray(pair_rows)
        for start in range(0, len(ok), chunk):
            sel = ok[start:start + chunk]
            out[sel] = np.asarray(m[rows[sel], cp_pos[sel]]).ravel()
        return out

    def neighbors(self, itemids, n: int = 20):
        """Items most often carted/bought together with ``itemids`` (those excluded): (items, scores) best first."""
        pos = self._pos(np.asarray(itemids, dtype=np.int64))
        pos = pos[pos >= 0]
        if not len(pos):
            return np.empty(0, dtype=np.int64), np.empty(0)
        total = np.asarray(self.matrix[pos].sum(axis=0)).ravel()
        total[pos] = 0.0
        found = np.flatnonzero(total > 0)
        order = found[np.lexsort((self.index.items[found], -total[found]))][:n]
        return self.index.items[order], total[order]


# ---------------------------------------------------------------- features
def _match_category(t: pd.DataFrame, cand_cat: pd.Series, ref: pd.DataFrame) -> np.ndarray:
    """1/0 if the candidate category equals one of the query's reference categories, NaN when unknown."""
    ref = ref.dropna(subset=["cat"])[["query_id", "cat"]].drop_duplicates().assign(hit=1.0)
    key = pd.DataFrame({"query_id": t["query_id"].to_numpy(), "cat": cand_cat.to_numpy()})
    same = key.merge(ref, on=["query_id", "cat"], how="left")["hit"].to_numpy()
    known = cand_cat.notna().to_numpy() & t["query_id"].isin(ref["query_id"]).to_numpy()
    return np.where(known, np.nan_to_num(same, nan=0.0), np.nan)


class FeatureBuilder:
    """Everything computed from the fitting data once: item popularity / conversion rates and the co-cart graph."""

    def __init__(self, fit_events: pd.DataFrame, history: pd.DataFrame, graph: CoCartGraph | None = None):
        code = event_codes(fit_events["event"])
        counts = pd.DataFrame({"itemid": fit_events["itemid"].to_numpy(), "v": code == VIEW, "c": code == CART,
                               "b": code == BUY}).groupby("itemid").agg(n=("v", "size"), v=("v", "sum"),
                                                                        c=("c", "sum"), b=("b", "sum"))
        self.item_stats = pd.DataFrame({
            "pop_all": np.log1p(counts["n"]), "pop_view": np.log1p(counts["v"]),
            "pop_addtocart": np.log1p(counts["c"]), "pop_transaction": np.log1p(counts["b"]),
            "item_cart_rate": (counts["c"] + 1) / (counts["v"] + 20),
            "item_buy_rate": (counts["b"] + 1) / (counts["v"] + 20)}, index=counts.index)
        self.history = history[history["property"].astype(str) == "categoryid"]
        self.graph = graph if graph is not None else CoCartGraph(fit_events)

    def categories_as_of(self, items_times: pd.DataFrame) -> pd.Series:
        """Category (as of query time) of every row of a frame with ``itemid, query_time_ms``."""
        return asof_property(items_times[["itemid", "query_time_ms"]], self.history, "categoryid")["categoryid_asof"]

    def build(self, table: pd.DataFrame, queries: pd.DataFrame, prefix: pd.DataFrame) -> pd.DataFrame:
        """Every feature of ``FEATURE_GROUPS`` for the rows of ``candidate_table``.

        prefix: :func:`rr.samples.prefix_events` (``query_id, itemid, event, distance``); only data at or before t.
        """
        attrs = dict(table.attrs)
        t = table
        code = event_codes(prefix["event"])
        dist = prefix["distance"].to_numpy(dtype=float)
        p = pd.DataFrame({"query_id": prefix["query_id"].to_numpy(), "itemid": prefix["itemid"].to_numpy(),
                          "d": dist, "v": (code == VIEW).astype(np.int32), "c": (code == CART).astype(np.int32),
                          "b": (code == BUY).astype(np.int32),
                          "dc": np.where(code == CART, dist, np.inf), "db": np.where(code == BUY, dist, np.inf)})
        agg = p.groupby(["query_id", "itemid"]).agg(
            prefix_count=("d", "size"), prefix_last_distance=("d", "min"), prefix_view=("v", "sum"),
            prefix_addtocart=("c", "sum"), prefix_transaction=("b", "sum"), last_cart_distance=("dc", "min"),
            last_buy_distance=("db", "min")).reset_index()
        t = t.merge(agg, on=["query_id", "itemid"], how="left")
        t["in_prefix"] = t["prefix_last_distance"].notna().astype(int)
        t["in_last_group"] = t["prefix_last_distance"].eq(0).astype(int)
        for c in ["prefix_count", "prefix_view", "prefix_addtocart", "prefix_transaction"]:
            t[c] = t[c].fillna(0)
        for c in ["prefix_last_distance", "last_cart_distance", "last_buy_distance"]:
            t[c] = t[c].replace(np.inf, np.nan).fillna(MISSING_DISTANCE)
        t["carted_not_bought"] = ((t["prefix_addtocart"] > 0) & (t["prefix_transaction"] == 0)).astype(int)

        stats = self.item_stats
        t = t.join(stats, on="itemid")
        t[stats.columns] = t[stats.columns].fillna({c: 0.0 for c in stats.columns if c.startswith("pop_")})

        # query context
        ctx = queries[["query_id", "prefix_len_groups", "query_time_ms"]].copy()
        ctx["prefix_items"] = ctx["query_id"].map(prefix.groupby("query_id")["itemid"].nunique()).fillna(0)
        ctx["session_n_cart"] = ctx["query_id"].map(p.groupby("query_id")["c"].sum()).fillna(0)
        ctx["session_n_buy"] = ctx["query_id"].map(p.groupby("query_id")["b"].sum()).fillna(0)
        t = t.merge(ctx, on="query_id", how="left")

        # categories as of t: candidate vs last prefix group, candidate vs carted prefix items
        cand_cat = self.categories_as_of(t)
        times = ctx[["query_id", "query_time_ms"]]
        last = p.loc[p["d"] == 0, ["query_id", "itemid"]].drop_duplicates().merge(times, on="query_id")
        last["cat"] = self.categories_as_of(last).to_numpy()
        carted = p.loc[p["c"] == 1, ["query_id", "itemid"]].drop_duplicates().merge(times, on="query_id")
        carted["cat"] = self.categories_as_of(carted).to_numpy() if len(carted) else []
        t["same_category_as_last"] = _match_category(t, cand_cat, last)
        t["cart_same_category"] = _match_category(t, cand_cat, carted)

        # co-cart graph: from strong prefix items, and from viewed prefix items
        row_of = pd.Series(np.arange(len(ctx)), index=ctx["query_id"].to_numpy())
        pair_rows = row_of.reindex(t["query_id"].to_numpy()).to_numpy()
        src_rows = row_of.reindex(p["query_id"].to_numpy()).to_numpy()
        strong = (p["c"] + p["b"]).to_numpy() > 0
        t["cocart_from_strong"] = self.graph.scores(src_rows[strong], p["itemid"].to_numpy()[strong], len(ctx),
                                                    pair_rows, t["itemid"].to_numpy())
        t["cocart_from_views"] = self.graph.scores(src_rows[~strong], p["itemid"].to_numpy()[~strong], len(ctx),
                                                   pair_rows, t["itemid"].to_numpy())
        t = t.drop(columns=["query_time_ms"])
        t.attrs.update(attrs)
        return t


def add_features(table: pd.DataFrame, queries: pd.DataFrame, prefix: pd.DataFrame, fit_events: pd.DataFrame,
                 history: pd.DataFrame, graph: CoCartGraph | None = None) -> pd.DataFrame:
    """:meth:`FeatureBuilder.build` for a single table. fit_events must never include the evaluated split."""
    return FeatureBuilder(fit_events, history, graph).build(table, queries, prefix)


def iter_features(queries: pd.DataFrame, sources: dict, prefix: pd.DataFrame, builder: FeatureBuilder,
                  top_n: int = 100, block: int = 5000):
    """Yield ``(row positions, feature table)`` for consecutive blocks of queries (float32 features).

    sources: name -> (items, scores) aligned with ``queries``.
    """
    qids = queries["query_id"].to_numpy()
    prefix = prefix.sort_values("query_id", kind="stable")
    pq = prefix["query_id"].to_numpy()
    for start in range(0, len(qids), block):
        rows = np.arange(start, min(start + block, len(qids)))
        ids = qids[rows]
        lo, hi = np.searchsorted(pq, ids.min(), "left"), np.searchsorted(pq, ids.max(), "right")
        part = prefix.iloc[lo:hi]
        part = part[part["query_id"].isin(ids)]
        table = candidate_table(ids, {n: (v[0][rows], v[1][rows]) for n, v in sources.items()}, part, top_n)
        table = builder.build(table, queries.iloc[rows], part)
        floats = table.select_dtypes("float64").columns
        table[floats] = table[floats].astype(np.float32)
        yield rows, table


# ---------------------------------------------------------------- model inputs and labels
def candidate_rows(table: pd.DataFrame, config: dict, top_n: int | None = None) -> np.ndarray:
    """Rows of ``table`` that are candidates of a configuration: prefix items + items of a *selected* source."""
    top_n = top_n or table.attrs.get("top_n", 100)
    missing = [s for s in config["sources"] if f"{s}_rank" not in table]
    if missing:
        raise ValueError(f"Bảng ứng viên thiếu nguồn {missing}.")
    listed = np.column_stack([table[f"{s}_rank"].to_numpy() <= top_n for s in config["sources"]])
    return listed.any(axis=1) | (table["in_prefix"].to_numpy() == 1)


def keep_column(config: dict) -> str:
    """Column of :func:`training_frame` marking the training rows of the configurations with these sources."""
    return "keep:" + "+".join(config["sources"])


def model_inputs(table: pd.DataFrame, config: dict, top_n: int | None = None):
    """Rows and feature matrix for one ablation configuration.

    Rows = prefix items + items listed by a *selected* source (so a source switched off adds no candidates).
    Returns (row mask over ``table``, X DataFrame).
    """
    top_n = top_n or table.attrs.get("top_n", 100)
    sources = config["sources"]
    rows = candidate_rows(table, config, top_n)
    listed = np.column_stack([table[f"{s}_rank"].to_numpy() <= top_n for s in sources])
    cols = [c for s in sources for c in (f"{s}_rank", f"{s}_score_gap")]
    X = table.loc[rows, cols].copy()
    X["n_lists"] = listed[rows].sum(axis=1)
    for group in config["groups"]:
        for c in FEATURE_GROUPS[group]:
            X[c] = table.loc[rows, c].to_numpy()
    return rows, X.astype(np.float32)  # one dtype: no float64 copy inside LightGBM (counts stay exact)


def feature_group_of(column: str) -> str:
    for group, cols in FEATURE_GROUPS.items():
        if column in cols:
            return group
    return "base"


def label(table: pd.DataFrame, targets: pd.DataFrame) -> np.ndarray:
    key = targets[["query_id", "itemid"]].drop_duplicates().assign(y=1)
    return table[["query_id", "itemid"]].merge(key, on=["query_id", "itemid"], how="left")["y"].fillna(0).to_numpy(dtype=int)


def session_folds(queries: pd.DataFrame, n_folds: int = 2, seed: int = 0) -> np.ndarray:
    """Fold id per query, all queries of one session in the same fold."""
    sessions = queries["session_id"].unique()
    rng = np.random.default_rng(seed)
    fold_of = pd.Series(rng.permutation(len(sessions)) % n_folds, index=sessions)
    return fold_of.reindex(queries["session_id"].to_numpy()).to_numpy()


# ---------------------------------------------------------------- training and prediction
def training_frame(blocks, queries: pd.DataFrame, targets: pd.DataFrame, folds, neg_per_query: int = 60,
                   seed: int = 0) -> tuple[pd.DataFrame, dict]:
    """Training rows from :func:`iter_features` blocks.

    For each set of sources separately (column :func:`keep_column`): only queries with a positive among the
    candidates of those sources, every such positive and at most ``neg_per_query`` of their negatives (uniform,
    seeded). Adds ``y``, ``fold`` and ``es`` (True for 1/8 of the sessions of every fold, used to early-stop a booster
    that trains on that fold, never the fold it scores). Also returns per-ablation candidate coverage over *all* queries.
    """
    rng = np.random.default_rng(seed)
    ids = queries["query_id"].to_numpy()
    fold_of = pd.Series(np.asarray(folds), index=ids)
    parts, cover = [], {n: [0, 0] for n in ABLATIONS}
    for _, table in blocks:
        top_n = table.attrs.get("top_n")
        table["y"] = label(table, targets).astype(np.int8)
        positive = table["y"].to_numpy() == 1
        qid = table["query_id"].to_numpy()
        order = rng.random(len(table))
        kept = {}
        for name, config in ABLATIONS.items():
            if not all(f"{s}_rank" in table for s in config["sources"]):
                continue
            rows = candidate_rows(table, config, top_n)
            cover[name][0] += int(rows.sum())
            cover[name][1] += int((rows & positive).sum())
            column = keep_column(config)
            if column in kept:
                continue
            y = rows & positive
            has_pos = pd.Series(y).groupby(qid).transform("max").to_numpy()
            negative = rows & has_pos & ~positive
            rank = pd.Series(np.where(negative, order, np.inf)).groupby(qid).rank(method="first").to_numpy()
            kept[column] = y | (negative & (rank <= neg_per_query))
        for column, mask in kept.items():
            table[column] = mask
        part = table[np.logical_or.reduce(list(kept.values()))]
        features = [c for c in part.columns if c not in ("query_id", "itemid", "y") and part[c].dtype != bool]
        parts.append(part.astype({c: np.float32 for c in features}))
    frame = pd.concat(parts, ignore_index=True)
    del parts
    frame["fold"] = fold_of.reindex(frame["query_id"].to_numpy()).to_numpy()
    used = frame[["query_id", "fold"]].drop_duplicates("query_id")
    used["session_id"] = pd.Series(queries["session_id"].to_numpy(), index=ids).reindex(used["query_id"].to_numpy()).to_numpy()
    es_of = pd.Series(False, index=used["query_id"].to_numpy())
    for k, group in used.groupby("fold"):  # inside every fold, so that each training side has its own part
        es_of.loc[group["query_id"].to_numpy()] = session_folds(group, 8, seed=seed + 1 + int(k)) == 0
    frame["es"] = es_of.reindex(frame["query_id"].to_numpy()).to_numpy()
    n_targets = len(targets[["query_id", "itemid"]].drop_duplicates())
    coverage = {n: {"candidates_per_query": c / len(queries), "target_coverage": h / n_targets}
                for n, (c, h) in cover.items()}
    return frame, coverage


def train_booster(frame: pd.DataFrame, config: dict, top_n: int, params: dict, seed: int, train_mask,
                  valid_mask=None, num_boost_round: int = 1000, early_stopping: int = 50):
    """LightGBM lambdarank on the rows of ``frame`` (sorted by query) selected by the masks.

    Only the rows sampled for this configuration's sources are used (:func:`keep_column`).
    With ``valid_mask`` training stops early on it; without, exactly ``num_boost_round`` rounds are run.
    """
    import lightgbm as lgb

    rows, X = model_inputs(frame, config, top_n)
    column = keep_column(config)
    if column in frame:
        sampled = frame[column].to_numpy(dtype=bool)
        X = X[sampled[rows]]
        rows = rows & sampled
    part = frame.loc[rows, ["query_id", "y"]]
    X = X.reset_index(drop=True)
    qid, y = part["query_id"].to_numpy(), part["y"].to_numpy()

    def dataset(mask):
        mask = np.asarray(mask)[rows]
        if not mask.any():
            raise ValueError("Không còn dòng nào để train / early stopping.")
        sizes = pd.Series(qid[mask]).groupby(qid[mask], sort=False).size().to_numpy()
        return lgb.Dataset(X[mask], y[mask], group=sizes, free_raw_data=False)

    kwargs = {}
    if valid_mask is not None:
        kwargs = {"valid_sets": [dataset(valid_mask)],
                  "callbacks": [lgb.early_stopping(early_stopping, verbose=False)]}
    return lgb.train({**params, "seed": seed}, dataset(train_mask), num_boost_round=num_boost_round, **kwargs)


def ranked_lists(query_ids_of_rows, itemids, scores, query_ids, width: int = 200):
    """Order candidates by reranker score -> (items [n, width], scores [n, width]) aligned with ``query_ids``."""
    row_of = pd.Series(np.arange(len(query_ids)), index=np.asarray(query_ids))
    rows = row_of.reindex(np.asarray(query_ids_of_rows)).to_numpy()
    return rank_long(rows, np.asarray(itemids), np.asarray(scores, dtype=float), len(query_ids), width)


def predict_topk(blocks, models: dict, queries: pd.DataFrame, finalize, folds=None) -> dict:
    """Score every candidate block by block with many rerankers at once.

    models: name -> (config, booster) or (config, [booster of fold 0, booster of fold 1, ...]); a list means
    out-of-fold: queries of fold k are scored by booster k, which must not have been trained on fold k.
    finalize(items, scores, row positions) -> (topk, is_fallback): the shared candidate filter and fallback.
    Returns name -> (topk, is_fallback) aligned with ``queries``.
    """
    out = {name: [] for name in models}
    qids = queries["query_id"].to_numpy()
    for rows, table in blocks:
        top_n = table.attrs.get("top_n", 100)
        ids = qids[rows]
        fold_of = None if folds is None else pd.Series(np.asarray(folds)[rows], index=ids)
        cache = {}
        for name, (config, booster) in models.items():
            key = (tuple(config["sources"]), tuple(config["groups"]))
            if key not in cache:
                mask, X = model_inputs(table, config, top_n)
                cache[key] = (table.loc[mask, ["query_id", "itemid"]], X)
            part, X = cache[key]
            if isinstance(booster, (list, tuple)):
                score = np.empty(len(X))
                row_fold = fold_of.reindex(part["query_id"].to_numpy()).to_numpy()
                for k, b in enumerate(booster):
                    held = row_fold == k
                    if held.any():
                        score[held] = b.predict(X[held])
            else:
                score = booster.predict(X)
            items, scores = ranked_lists(part["query_id"], part["itemid"], score, ids)
            out[name].append(finalize(items, scores, rows))
    return {name: tuple(np.concatenate([p[i] for p in parts]) for i in range(2)) for name, parts in out.items()}


def cart_rule_lists(carted: pd.DataFrame, query_ids, width: int = 200):
    """Baseline of the purchase-intent task: items in the cart and not bought, most recently added first.

    carted: :func:`rr.samples.carted_not_bought`.
    """
    return ranked_lists(carted["query_id"], carted["itemid"], -carted["distance"].to_numpy(dtype=float),
                        query_ids, width)
