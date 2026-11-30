"""Steps shared by the protocol v1.5 notebooks (05-11): protocol, verified data, slices, report headers."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from rr.candidates import finalize_topk
from rr.evaluation import load_samples
from rr.io import environment, fingerprint, read_json, rel, require, utc_now, verify_inputs
from rr.metrics import paired_bootstrap, per_query_metrics
from rr.samples import carted_not_bought, flag_same_as_last, rest_of_session_targets

PROTOCOL_VERSION = "1.5.0"
EVENT_COLUMNS = ["event_id", "session_id", "group_index", "itemid", "event", "timestamp", "split"]


def load_protocol(root: Path) -> dict:
    protocol = read_json(Path(root) / "configs/protocol.json")
    require(protocol["version"] == PROTOCOL_VERSION,
            f"Notebook viết cho protocol v{PROTOCOL_VERSION}, đang có v{protocol['version']}.")
    return protocol


def verify_data(root: Path, splits=("train", "validation")) -> dict:
    """Check the processed data against the hashes recorded by notebooks 02-04; return path -> fingerprint.

    The 30-minute data did not change in v1.4/v1.5, so notebooks 01-04 do not need to run again.
    """
    root = Path(root)
    reports = {n: read_json(root / f"reports/{n}/metrics.json")["artifacts"]
               for n in ["02_session_split", "03_metadata", "04_samples"]}
    wanted = {"02_session_split": ["events_sessionized.parquet"],
              "03_metadata": ["item_property_history.parquet", "item_catalog.parquet", "category_tree.parquet"],
              "04_samples": ["item_vocab.parquet"] + [f"samples/{s}_{k}.parquet" for s in splits
                                                      for k in ["queries", "targets"]]}
    expected = {f"data/processed/{f}": reports[step][f"data/processed/{f}"] for step, files in wanted.items()
                for f in files}
    return verify_inputs(root, {p: {"bytes": v["bytes"], "sha256": v["sha256"]} for p, v in expected.items()})


def load_events(root: Path) -> pd.DataFrame:
    events = pd.read_parquet(Path(root) / "data/processed/events_sessionized.parquet", columns=EVENT_COLUMNS)
    events["split"] = events["split"].astype(str)
    return events


def load_split(root: Path, split: str, events: pd.DataFrame):
    """Queries (with ``target_equals_last_group``) and targets of one split."""
    queries, targets = load_samples(root, split)
    queries = queries.copy()
    queries["target_equals_last_group"] = flag_same_as_last(queries, targets, events[events["split"] == split])
    return queries, targets


def subset_ndcg(topk, queries: pd.DataFrame, targets: pd.DataFrame, k: int = 20) -> dict:
    """Per-query NDCG@k (Series indexed by query_id) on the slices used in paired comparisons.

    ``all``; ``strong_behavior_targets`` / ``new_targets`` (scored against those targets only);
    ``other_queries`` (target differs from the last prefix group); ``cart_targets_in_cart`` /
    ``cart_targets_not_in_cart`` when targets carry ``in_cart``.
    """
    topk = np.asarray(topk)
    ids = queries["query_id"].to_numpy()

    def score(rows, part):
        m = per_query_metrics(topk[rows], ids[rows], part, ks=(k,))
        return pd.Series(m[f"ndcg@{k}"].to_numpy(), index=m["query_id"].to_numpy())

    everything = np.ones(len(ids), dtype=bool)
    out = {"all": score(everything, targets)}
    slices = [("strong_behavior_targets", "has_strong_behavior", True), ("new_targets", "target_is_repeat", False),
              ("cart_targets_in_cart", "in_cart", True), ("cart_targets_not_in_cart", "in_cart", False)]
    for name, column, flag in slices:
        if column in targets:
            part = targets[targets[column] == flag]
            rows = np.isin(ids, part["query_id"].unique())
            if rows.any():
                out[name] = score(rows, part)
    if "target_equals_last_group" in queries:
        other = ~queries["target_equals_last_group"].to_numpy(dtype=bool)
        if other.any():
            out["other_queries"] = out["all"][other]
    return out


def paired(a: pd.Series, b: pd.Series, protocol: dict) -> dict:
    """Paired bootstrap of mean(a - b) over the same queries."""
    require(a.index.equals(b.index), "Hai bên phải cùng bộ query theo cùng thứ tự.")
    cfg = protocol["evaluation"]["paired_bootstrap"]
    return paired_bootstrap(a.to_numpy(), b.to_numpy(), cfg["n_resamples"], cfg["seed"], cfg["level"])


def header(root: Path, notebook: str, protocol: dict, inputs: dict) -> dict:
    path = Path(root) / "configs/protocol.json"
    return {"generated_at_utc": utc_now(), **environment(), "notebook": f"notebooks/{notebook}",
            "protocol": {"path": rel(path, Path(root)), "version": protocol["version"], **fingerprint(path)},
            "inputs": inputs}


def read_run_report(root: Path, relative: str) -> dict:
    """A report of an earlier v1.5 notebook, refused if it was made with another protocol file."""
    root = Path(root)
    require((root / relative).exists(), f"Thiếu {relative}: chạy notebook trước đó.")
    report = read_json(root / relative)
    require(report["status"] == "PASS", f"{relative} chưa PASS.")
    require(report["protocol"]["sha256"] == fingerprint(root / "configs/protocol.json")["sha256"],
            f"{relative} được tạo với protocol khác: chạy lại notebook sinh ra nó.")
    return report


def unchanged(root: Path, inputs: dict) -> None:
    require(all(fingerprint(Path(root) / p) == v for p, v in inputs.items()), "Đầu vào thay đổi trong lúc chạy.")


def task_data(task: str, queries: pd.DataFrame, targets: pd.DataFrame, events: pd.DataFrame,
              prefix: pd.DataFrame) -> dict:
    """Queries and targets of one task (protocol -> evaluation.tasks).

    queries/targets: next-interaction samples of a split; events: that split's events; prefix: full prefix of
    every query (:func:`rr.samples.prefix_events`). Returns ``queries``, ``targets`` (purchase tasks carry
    ``in_cart``: item in the cart and not bought within the prefix), ``rows`` (positions of the queries in the
    input), ``has_cart`` (prefix contains an addtocart/transaction) and ``carted`` (for the rule baseline).
    """
    if task == "next":
        t = targets
    elif task == "strong":
        t = targets[targets["has_strong_behavior"]]
    elif task == "strong_rest":
        t = rest_of_session_targets(queries, events)
    else:
        raise ValueError(task)
    keep = queries["query_id"].isin(t["query_id"]).to_numpy()
    q = queries[keep]
    if task != "next" and "target_equals_last_group" in q:
        q = q.drop(columns="target_equals_last_group")  # defined for next-interaction targets only
    carted = carted_not_bought(prefix[prefix["query_id"].isin(q["query_id"])])
    if task != "next":
        t = t.merge(carted[["query_id", "itemid"]].assign(in_cart=True), on=["query_id", "itemid"], how="left")
        t["in_cart"] = t["in_cart"].notna()
    strong_q = prefix.loc[prefix["event"].astype(str) != "view", "query_id"].unique()
    return {"queries": q.reset_index(drop=True), "targets": t.reset_index(drop=True), "rows": np.flatnonzero(keep),
            "has_cart": q["query_id"].isin(strong_q).to_numpy(), "carted": carted}


def slices(topk, task: dict) -> dict:
    """:func:`subset_ndcg` of a task plus the strata ``cart_prefix`` / ``view_only_prefix``."""
    out = subset_ndcg(topk, task["queries"], task["targets"])
    for name, mask in [("cart_prefix", task["has_cart"]), ("view_only_prefix", ~task["has_cart"])]:
        if mask.any():
            out[name] = out["all"][mask]
    return out


def finalizer(queries: pd.DataFrame, flt, fallback_items, fallback_scores):
    """``finalize`` argument of :func:`rr.rerank.predict_topk`: the shared filter and Popularity fallback."""
    times = queries["query_time_ms"].to_numpy()

    def finalize(items, scores, rows):
        topk, _, is_fallback = finalize_topk(items, times[rows], flt, fallback_items, 20, scores, fallback_scores)
        return topk, is_fallback
    return finalize
