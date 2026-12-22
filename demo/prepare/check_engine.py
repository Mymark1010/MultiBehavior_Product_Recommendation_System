"""Check that the one-query engine of the demo returns the same Top-20 as the batch run of notebook 09.

Compares, for a seeded sample of Test queries (plus every query of the curated sessions when they exist), the
lists of :class:`demo.engine.Engine` with ``demo/artifacts/test_batch.npz`` (written by ``refit_and_verify``).
Writes ``demo/artifacts/engine_check.json``. Run: ``python -m demo.prepare.check_engine [n_sample]``.
"""
from __future__ import annotations

import json
import sys

import numpy as np
import pandas as pd

from demo.engine import Engine, Prefix
from demo.paths import ARTIFACTS, PROCESSED

from rr.data.io import read_json, write_json


def main(n_sample: int = 400) -> dict:
    batch = dict(np.load(ARTIFACTS / "test_batch.npz"))
    queries = pd.read_parquet(PROCESSED / "samples/test_queries.parquet")
    queries = queries.set_index("query_id").loc[batch["query_id"]].reset_index()
    rng = np.random.default_rng(2026)
    pick = set(rng.choice(len(queries), size=min(n_sample, len(queries)), replace=False).tolist())
    curated = ARTIFACTS / "sessions.json"
    if curated.exists():
        ids = {s["session_id"] for s in read_json(curated)}
        pick |= set(np.flatnonzero(queries["session_id"].isin(ids).to_numpy()).tolist())
    engine = Engine()
    row_of = {task: pd.Series(np.arange(len(batch[f"{task}/query_id"])), index=batch[f"{task}/query_id"])
              for task in ["next", "strong"]}
    checks = {}

    def compare(key, mine, ref):
        ref = [int(i) for i in ref if i != -1]
        c = checks.setdefault(key, {"queries": 0, "identical": 0, "same_set": 0, "examples": []})
        c["queries"] += 1
        c["identical"] += mine == ref
        c["same_set"] += set(mine) == set(ref)
        if mine != ref and len(c["examples"]) < 5:
            c["examples"].append({"mine": mine, "batch": ref})

    sessions = {}
    for r in sorted(pick):
        qr = queries.iloc[r]
        sid, n = int(qr["session_id"]), int(qr["prefix_len_groups"])
        if sid not in sessions:
            sessions[sid] = engine.test_session(sid)
        full = sessions[sid]
        out = engine.recommend(Prefix(full.groups[:n], full.times[:n]), explain=False)
        if int(qr["query_time_ms"]) != out["t_ms"]:
            raise ValueError("Thời điểm truy vấn khác dữ liệu mẫu.")
        ids = lambda key: [x["itemid"] for x in out["lists"][key]]
        for name in ["popularity", "vstan", "gru4rec_item", "gru4rec"]:
            compare(name, ids(name), batch[f"base/{name}"][r])
        qid = int(qr["query_id"])
        for task in ["next", "strong"]:
            if qid in row_of[task].index:
                k = row_of[task][qid]
                for a in ["no_behavior", "behavior_features"]:
                    compare(f"{task}/{a}", ids(f"{task}/{a}"), batch[f"{task}/{a}"][k])
                if task == "strong":
                    compare("strong/rule_cart", ids("strong/rule_cart"), batch["strong/rule_cart"][k])
    for c in checks.values():
        c["identical_rate"] = c["identical"] / c["queries"]
    result = {"n_queries": len(pick), "load_seconds": engine.load_seconds, "lists": checks}
    write_json(ARTIFACTS / "engine_check.json", result)
    print(json.dumps({k: {x: v[x] for x in ["queries", "identical", "same_set"]} for k, v in checks.items()},
                     indent=1))
    return result


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 400)
