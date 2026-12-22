"""Simulated shop catalog of the vocabulary items -> ``demo/artifacts/catalog.parquet`` + ``departments.json``.

Display category = latest ``categoryid`` record of the item (the reranker itself still reads categories as of t).
Root categories -> departments by decreasing item count; leaf categories -> product types of the department,
round-robin by decreasing item count, so that the largest leaves of a department get distinct types.
Items without a categoryid record go to a general department, their type spread by itemid (display only).
Names add a neutral descriptor; prices are illustrative (log-uniform in the type's range, fixed by itemid), since
the original price property is hashed. Popularity shown in the shop = event counts on Train + Validation.
Run: ``python -m demo.prepare.catalog``.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from demo.paths import ARTIFACTS, PROCESSED, ROOT
from demo.taxonomy import DEPARTMENTS, DESCRIPTORS, OTHER_DEPARTMENT, type_key

from rr.data.io import write_json
from rr.eval.pipeline import load_events


def _unit(itemid: np.ndarray, salt: int) -> np.ndarray:
    """Deterministic pseudo-random number in [0, 1) per item (Knuth multiplicative hash)."""
    return ((itemid.astype(np.uint64) * np.uint64(2654435761) + np.uint64(salt)) % np.uint64(2**32)) / 2**32


def _nice_price(k: np.ndarray) -> np.ndarray:
    """Thousands of VND -> VND ending like a shop price (49.000, 1.290.000, 12.900.000)."""
    step = np.where(k < 100, 1, np.where(k < 1000, 10, 100))
    return ((np.round(k / step) * step - step / 10 * (step > 1)) * 1000).astype(np.int64).clip(min=9000)


def build() -> pd.DataFrame:
    vocab = pd.read_parquet(PROCESSED / "item_vocab.parquet")
    history = pd.read_parquet(PROCESSED / "item_property_history.parquet")
    tree = pd.read_parquet(PROCESSED / "category_tree.parquet").set_index("categoryid")
    cats = history[history["property"].astype(str) == "categoryid"].sort_values(["itemid", "timestamp"], kind="stable")
    latest = cats.groupby("itemid").tail(1).set_index("itemid")["value"].astype(int)

    events = load_events(ROOT)
    fit = events[events["split"].isin(["train", "validation"])]
    counts = fit.groupby("itemid").size()
    code = fit["event"].astype(str)
    carts = fit[code == "addtocart"].groupby("itemid").size()
    buys = fit[code == "transaction"].groupby("itemid").size()

    c = pd.DataFrame({"itemid": vocab["itemid"].to_numpy()})
    c["categoryid"] = latest.reindex(c["itemid"]).fillna(-1).astype(int).to_numpy()
    c["root"] = tree["root_categoryid"].reindex(c["categoryid"]).fillna(-1).astype(int).to_numpy()
    c["n_events"] = counts.reindex(c["itemid"]).fillna(0).astype(int).to_numpy()
    c["n_cart"] = carts.reindex(c["itemid"]).fillna(0).astype(int).to_numpy()
    c["n_buy"] = buys.reindex(c["itemid"]).fillna(0).astype(int).to_numpy()

    roots = c.loc[c["root"] >= 0, "root"].value_counts()
    roots = roots.sort_values(ascending=False, kind="stable")
    dept_of_root = {int(r): i for i, r in enumerate(roots.index)}
    if len(dept_of_root) > len(DEPARTMENTS):
        raise ValueError("Nhiều danh mục gốc hơn số ngành hàng giả lập.")
    other = len(DEPARTMENTS)
    c["dept"] = c["root"].map(dept_of_root).fillna(other).astype(int)

    type_idx = pd.Series(0, index=c.index)
    for d, part in c[c["dept"] != other].groupby("dept"):
        leaves = part["categoryid"].value_counts().sort_values(ascending=False, kind="stable").index
        n_types = len(DEPARTMENTS[d][2])
        of_leaf = {int(leaf): i % n_types for i, leaf in enumerate(leaves)}
        type_idx[part.index] = part["categoryid"].map(of_leaf).to_numpy()
    unknown = c["dept"] == other
    type_idx[unknown] = c.loc[unknown, "itemid"].to_numpy() % len(OTHER_DEPARTMENT[2])
    c["type_idx"] = type_idx.astype(int)
    spec = lambda d: DEPARTMENTS[d] if d < other else OTHER_DEPARTMENT
    types = [spec(d)[2][t] for d, t in zip(c["dept"], c["type_idx"])]
    ids = c["itemid"].to_numpy()
    c["type"] = [t[0] for t in types]
    c["emoji"] = [t[1] for t in types]
    c["type_key"] = [type_key(d, t) for d, t in zip(c["dept"], c["type_idx"])]
    desc = [DESCRIPTORS[k] for k in (_unit(ids, 7) * len(DESCRIPTORS)).astype(int)]
    c["name"] = [f"{t[0]} {d} – Mẫu {i}" for t, d, i in zip(types, desc, ids)]
    lo = np.array([t[3] for t in types], float)
    hi = np.array([t[4] for t in types], float)
    c["price"] = _nice_price(lo * (hi / lo) ** _unit(ids, 13))
    # Popularity rank inside the product type: photos are dealt round-robin along it (see demo.prepare.images).
    order = c.sort_values(["type_key", "n_events", "itemid"], ascending=[True, False, True], kind="stable")
    c["photo_rank"] = order.groupby("type_key").cumcount().reindex(c.index).astype(int)
    c["subcategory"] = [f"{t} · nhóm {k}" if k >= 0 else f"{t} · chưa có danh mục trong dữ liệu"
                        for t, k in zip(c["type"], c["categoryid"])]

    departments = []
    for d in range(other + 1):
        name, colour, types = spec(d)
        part = c[c["dept"] == d]
        departments.append({"id": d, "name": name, "color": colour, "emoji": types[0][1],
                            "root_categoryid": int(roots.index[d]) if d < len(roots) else None,
                            "n_items": int(len(part)), "n_leaf_categories": int(part["categoryid"].nunique())})
    departments = [d for d in departments if d["n_items"]]
    write_json(ARTIFACTS / "departments.json", departments)
    c.to_parquet(ARTIFACTS / "catalog.parquet", index=False)
    return c


if __name__ == "__main__":
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    cat = build()
    print(cat.head())
    print(cat.groupby("dept").size())
