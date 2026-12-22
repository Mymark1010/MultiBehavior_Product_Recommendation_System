"""Curated Test sessions of the replay mode -> ``demo/artifacts/sessions.json``.

Sessions of 2..30 timestamp groups, drawn with a fixed seed inside strata (length, cart/purchase, behavior helps,
misses) from the batch lists of ``refit_and_verify`` so that the list shows successes and failures alike.
Run after ``refit_and_verify``: ``python -m demo.prepare.sessions``.
"""
from __future__ import annotations

import math

import numpy as np
import pandas as pd

from demo.paths import ARTIFACTS, PROCESSED, ROOT

from rr.data.io import write_json
from rr.eval.pipeline import load_events

SEED = 2026


def ndcg_rows(topk: np.ndarray, qids: np.ndarray, targets: pd.DataFrame) -> pd.Series:
    tg = targets.groupby("query_id")["itemid"].apply(set)
    out = []
    for q, row in zip(qids, topk):
        t = tg.get(q, set())
        dcg = sum(1 / math.log2(r + 2) for r, i in enumerate(row[:20]) if i in t)
        idcg = sum(1 / math.log2(r + 2) for r in range(min(len(t), 20)))
        out.append(dcg / idcg if idcg else np.nan)
    return pd.Series(out, index=qids)


def main() -> list:
    batch = dict(np.load(ARTIFACTS / "test_batch.npz"))
    queries = pd.read_parquet(PROCESSED / "samples/test_queries.parquet")
    targets = pd.read_parquet(PROCESSED / "samples/test_targets.parquet", columns=["query_id", "itemid",
                                                                                  "has_strong_behavior"])
    events = load_events(ROOT)
    ev = events[events["split"] == "test"]
    code = ev["event"].astype(str)
    s = pd.DataFrame({"n_groups": ev.groupby("session_id")["group_index"].max(),
                      "n_items": ev.groupby("session_id")["itemid"].nunique(),
                      "n_cart": (code == "addtocart").groupby(ev["session_id"]).sum(),
                      "n_buy": (code == "transaction").groupby(ev["session_id"]).sum(),
                      "start": ev.groupby("session_id")["timestamp"].min(),
                      "end": ev.groupby("session_id")["timestamp"].max()})
    nb = ndcg_rows(batch["next/behavior_features"], batch["next/query_id"], targets)
    strong_t = targets[targets["has_strong_behavior"]]
    sb = ndcg_rows(batch["strong/behavior_features"], batch["strong/query_id"], strong_t)
    sn = ndcg_rows(batch["strong/no_behavior"], batch["strong/query_id"], strong_t)
    q = queries.set_index("query_id")
    s["next_ndcg"] = nb.groupby(q.loc[nb.index, "session_id"].to_numpy()).mean()
    s["strong_gain"] = (sb - sn).groupby(q.loc[sb.index, "session_id"].to_numpy()).max()
    s["n_queries"] = q.groupby("session_id").size()
    s = s[(s["n_groups"] >= 2) & (s["n_groups"] <= 30) & s["n_queries"].notna()]
    rng = np.random.default_rng(SEED)
    strata = [
        ("Phiên ngắn (2–3 bước), chỉ xem", (s["n_groups"] <= 3) & (s["n_cart"] + s["n_buy"] == 0), 5),
        ("Phiên vừa (4–9 bước), chỉ xem", s["n_groups"].between(4, 9) & (s["n_cart"] + s["n_buy"] == 0), 6),
        ("Phiên dài (10–30 bước)", s["n_groups"] >= 10, 6),
        ("Có thêm giỏ, chưa mua", (s["n_cart"] > 0) & (s["n_buy"] == 0) & (s["n_groups"] >= 3), 6),
        ("Có thêm giỏ và mua", (s["n_buy"] > 0) & (s["n_groups"] >= 3), 6),
        ("Hành vi giúp xếp đúng (strong)", s["strong_gain"] > 0.2, 6),
        ("Reranker next trượt ở mọi bước", (s["next_ndcg"] == 0) & (s["n_groups"] >= 3), 5),
    ]
    chosen, used = [], set()
    for label, mask, n in strata:
        pool = s[mask & ~s.index.isin(used)]
        pick = pool.index.to_numpy()[rng.permutation(len(pool))[:n]]
        for sid in sorted(pick, key=lambda x: (s.loc[x, "n_groups"], x)):
            r = s.loc[sid]
            used.add(int(sid))
            chosen.append({"session_id": int(sid), "category": label, "n_groups": int(r["n_groups"]),
                           "n_items": int(r["n_items"]), "n_cart": int(r["n_cart"]), "n_buy": int(r["n_buy"]),
                           "minutes": round((r["end"] - r["start"]) / 60000, 1),
                           "next_ndcg_mean": None if pd.isna(r["next_ndcg"]) else round(float(r["next_ndcg"]), 3)})
    write_json(ARTIFACTS / "sessions.json", chosen)
    print(pd.DataFrame(chosen).groupby("category").size())
    return chosen


if __name__ == "__main__":
    main()
