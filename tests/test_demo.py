"""Tests of the demo (demo/): metric parity, prefix construction, simulated catalog, read-only use of the project."""
from __future__ import annotations

import ast
import json
import re
import math
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
import sys

sys.path.insert(0, str(ROOT))

from demo.engine import Prefix  # noqa: E402
from demo.server import ndcg_at, web_file  # noqa: E402
from rr.data.samples import prefix_events  # noqa: E402
from rr.eval.metrics import per_query_metrics  # noqa: E402

ARTIFACTS = ROOT / "demo/artifacts"


def test_ndcg_matches_project_metric():
    rng = np.random.default_rng(0)
    for _ in range(200):
        ranked = rng.choice(60, size=20, replace=False).tolist()
        targets = set(rng.choice(60, size=rng.integers(1, 6), replace=False).tolist())
        ref = per_query_metrics(np.array([ranked]), [0], pd.DataFrame({"query_id": 0, "itemid": sorted(targets)}))
        assert math.isclose(ndcg_at(ranked, targets), float(ref["ndcg@20"].iloc[0]), abs_tol=1e-12)


def test_prefix_frame_distances():
    p = Prefix(groups=[[(10, "view")], [(11, "view"), (12, "addtocart")], [(10, "transaction")]], times=[1, 2, 3])
    ev = p.frame()
    assert ev["group_index"].tolist() == [1, 2, 2, 3]
    q = pd.DataFrame({"query_id": [0], "session_id": [0], "prefix_len_groups": [3], "query_time_ms": [3]})
    pref = prefix_events(q, ev, ("itemid", "event"))
    assert pref.sort_values(["group_index", "itemid"])["distance"].tolist() == [2, 1, 1, 0]


def test_demo_never_writes_outside_artifacts():
    """Static check: no write call in demo/ names a protected project folder."""
    protected = ("configs", "models", "reports", "data/", "notebooks", "src")
    for path in (ROOT / "demo").rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        # Names derived from ARTIFACTS: constants, variables and path helpers built from it (to a fixed point).
        derived = {"ARTIFACTS"}
        uses = lambda expr: bool({n.id for n in ast.walk(expr) if isinstance(n, ast.Name)} & derived)
        for _ in range(5):
            for node in ast.walk(tree):
                if isinstance(node, ast.Assign) and uses(node.value):
                    derived |= {t.id for t in node.targets if isinstance(t, ast.Name)}
                if isinstance(node, ast.FunctionDef) and any(
                        isinstance(r, ast.Return) and r.value is not None and uses(r.value) for r in ast.walk(node)):
                    derived.add(node.name)
        for node in ast.walk(tree):
            if isinstance(node, ast.Call) and getattr(node.func, "attr", getattr(node.func, "id", "")) in {
                    "write_json", "to_parquet", "save", "savez_compressed", "write_text", "write_bytes"}:
                name = getattr(node.func, "attr", getattr(node.func, "id", ""))
                if name in {"write_text", "write_bytes"}:  # path.write_text(content): the path is the receiver
                    dest = node.func.value
                else:
                    dest = node.args[1] if name == "save" and len(node.args) > 1 else node.args[0]  # torch.save(obj, path)
                target = ast.unparse(dest)
                assert uses(dest), (path, target)
                assert not any(p in target for p in protected), (path, target)


@pytest.mark.skipif(not (ARTIFACTS / "catalog.parquet").exists(), reason="chưa chạy demo.prepare.catalog")
def test_catalog_covers_vocabulary_consistently():
    cat = pd.read_parquet(ARTIFACTS / "catalog.parquet")
    vocab = pd.read_parquet(ROOT / "data/processed/item_vocab.parquet")
    assert set(cat["itemid"]) == set(vocab["itemid"])
    assert cat["name"].str.len().gt(0).all()
    known = cat[cat["categoryid"] >= 0]
    assert known.groupby("categoryid")["type"].nunique().max() == 1  # same category -> same product type
    assert known.groupby("root")["dept"].nunique().max() == 1  # same root -> same department
    assert cat["price"].gt(0).all() and cat["name"].is_unique  # illustrative price; itemid keeps names distinct
    assert cat.groupby("type_key")["type"].nunique().max() == 1
    ranks = cat.groupby("type_key")["photo_rank"]  # photos are dealt along a 0..n-1 popularity rank per type
    assert (ranks.min() == 0).all() and (ranks.max() + 1 == ranks.size()).all() and (ranks.nunique() == ranks.size()).all()


@pytest.mark.skipif(not (ARTIFACTS / "verification.json").exists(), reason="chưa chạy demo.prepare.refit_and_verify")
def test_reproduction_matches_report():
    import json
    v = json.loads((ARTIFACTS / "verification.json").read_text(encoding="utf-8"))
    for name, x in v["base_models"].items():
        assert abs(x["ndcg@20"] - x["reported_metrics_json"]) < 5e-4, name
    for task, rows in v["reranker"].items():
        for key, x in rows.items():
            assert x["abs_diff"] < 5e-4, (task, key)


def test_static_files_stay_inside_web_folder():
    assert web_file("index.html") is not None
    for bad in ["../server.py", "..\\server.py", "../../configs/protocol.json", "nope.js", ""]:
        assert web_file(bad) is None, bad


@pytest.mark.skipif(not (ARTIFACTS / "catalog.parquet").exists(), reason="chưa chạy demo.prepare.catalog")
def test_photo_selection_covers_catalog_with_free_licences():
    """Every product type of the catalog has chosen photos, each freely licensed and credited."""
    selection = json.loads((ROOT / "demo/prepare/image_selection.json").read_text(encoding="utf-8"))
    cat = pd.read_parquet(ARTIFACTS / "catalog.parquet", columns=["type_key"])
    assert set(cat["type_key"]) <= set(selection)
    for photos in selection.values():
        assert photos
        for ph in photos:
            assert re.match(r"(CC0|Public domain|PD|CC BY(-SA)? \d)", ph["license"], re.I), ph
            hosts = ("https://commons.wikimedia.org/", "https://world.openfoodfacts.org/", "https://world.openbeautyfacts.org/")
            assert ph["landing"].startswith(hosts) and ph["download"].startswith("https://")



@pytest.mark.skipif(not (ARTIFACTS / "images" / "credits.json").exists(), reason="chưa chạy demo.prepare.images")
def test_excluded_photos_are_known_and_every_type_keeps_a_photo():
    """The denylist names downloaded photos only, and removing them leaves at least one photo per product type."""
    from demo.server import excluded_photos

    photos = json.loads((ARTIFACTS / "images" / "credits.json").read_text(encoding="utf-8"))["photos"]
    skip = excluded_photos()
    assert skip and skip <= {ph["file"] for ph in photos}
    kept = {ph["type_key"] for ph in photos if ph["file"] not in skip}
    assert kept == {ph["type_key"] for ph in photos}
    assert not any(ph["title"].startswith("EFTA") and ph["file"] not in skip for ph in photos)
