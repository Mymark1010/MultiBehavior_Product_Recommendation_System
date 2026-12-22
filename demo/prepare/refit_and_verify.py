"""Stage 1-2 of the demo: refit layer 1 on Train + Validation and check that the demo reproduces the report.

Follows notebook 09 step by step (same functions, frozen configuration, seed and thread count), but writes
only to ``demo/artifacts``:

* ``gru4rec_item.pt`` / ``gru4rec.pt``: GRU4Rec (item-only, multi-behavior) refitted on Train + Validation
  (notebook 09 trained them in memory and did not save them);
* ``test_batch.npz``: Top-20 of every model for every Test query (base models: next task; rerankers: both tasks);
* ``verification.json``: per-query NDCG@20 of the base models against ``data/processed/results/test_per_query.parquet``
  and the reranker scores against ``reports/09_final/metrics.json``.

Nothing in configs/, models/, reports/ or data/ is written; the frozen files are fingerprinted before and after.
Run: ``python -m demo.prepare.refit_and_verify`` (about 30-60 minutes on CPU, mostly GRU4Rec training).
"""
from __future__ import annotations

import json
import time

import numpy as np
import pandas as pd

from demo.paths import ARTIFACTS, PROCESSED, ROOT

import lightgbm as lgb
import torch

from rr.data.io import MODELS_RUN, fingerprint, read_json, require, write_json
from rr.data.samples import prefix_events
from rr.eval.evaluation import fit_neighbour_model, recommend_neighbour, run
from rr.eval.metrics import evaluate
from rr.eval.pipeline import finalizer, load_events, load_protocol, load_split, slices, task_data, verify_data
from rr.eval.scoring import fit_context, score_models
from rr.models.rerank import (ABLATIONS, FeatureBuilder, cart_rule_lists, iter_features, predict_topk,
                              uniform_source_config)

SPLIT = "test"
FIT_SPLITS = ["train", "validation"]
KNOWN_AT = "known_at_trainval_ms"
VARIANTS = ["gru4rec_item", "gru4rec"]
WIDTH = 200
LOG = ARTIFACTS / "prepare.log"


def log(msg: str) -> None:
    line = f"{pd.Timestamp.now(tz='UTC'):%H:%M:%S} {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def frozen_fingerprints() -> dict:
    files = read_json(ROOT / "reports/09_final/frozen.json")["files"]
    return {p: fingerprint(ROOT / p) for p in files}


def main() -> None:
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    torch.set_num_threads(4)  # as notebook 09
    t_start = time.perf_counter()
    frozen = read_json(ROOT / "reports/09_final/frozen.json")["files"]
    before = frozen_fingerprints()
    require(before == frozen, "Tệp đóng băng đã khác frozen.json: dừng.")
    protocol = load_protocol(ROOT)
    final = read_json(ROOT / "reports/09_final/metrics.json")
    selected = read_json(ROOT / "reports/07_gru4rec/metrics.json")["selected"]
    seed = protocol["seed"]
    max_groups = protocol["knn"]["max_prefix_groups"]
    rr = protocol["reranker"]

    verify_data(ROOT, splits=(SPLIT,))
    catalog = pd.read_parquet(PROCESSED / "item_catalog.parquet")
    history = pd.read_parquet(PROCESSED / "item_property_history.parquet")
    events = load_events(ROOT)
    eval_q, eval_t = load_split(ROOT, SPLIT, events)
    fit_events = events[events["split"].isin(FIT_SPLITS)].reset_index(drop=True)
    eval_events = events[events["split"] == SPLIT].reset_index(drop=True)
    del events
    cfg = {"popularity": selected["popularity"], "knn_selected": selected["knn"],
           "fallback_top_n": protocol["candidates"]["fallback_top_n"],
           "use_availability": protocol["candidates"]["use_availability"], "max_groups": max_groups,
           "max_len": protocol["long_sessions"]["gru_train_max_prefix_groups"] + 1, "seed": seed, "width": WIDTH,
           "root": ROOT}
    vocab, flt, (fb_items, fb_scores) = fit_context(fit_events, catalog, history, KNOWN_AT, cfg)
    prefix_full = prefix_events(eval_q, eval_events, ("itemid", "event"))
    prefix = prefix_full[prefix_full["distance"] < max_groups]
    next_task = task_data("next", eval_q, eval_t, prefix_full)
    log(f"{len(eval_q):,} query Test | fit {len(fit_events):,} sự kiện | vocab {len(vocab):,}")

    # ---- layer 1 (notebook 09, cell 7)
    quiet = lambda m: log(m.strip())
    res, _ = score_models(fit_events, eval_events, eval_q, eval_t, catalog, history, KNOWN_AT,
                          {**cfg, "models": ["popularity", "vstan"]}, "skip", log=quiet,
                          keep_topk=("popularity", "vstan"))
    variants = {v: {**selected["gru"][v]["config"], "epochs": selected["gru"][v]["epochs"]} for v in VARIANTS}
    res2, models = score_models(fit_events, eval_events, eval_q, eval_t, catalog, history, KNOWN_AT,
                                {**cfg, "models": VARIANTS, "gru_variants": variants}, "train", log=quiet,
                                keep_topk=VARIANTS, keep_lists=("gru4rec_item",))
    res.update(res2)
    for v in VARIANTS:
        torch.save(models[v].state_dict(), ARTIFACTS / f"{v}.pt")
        write_json(ARTIFACTS / f"{v}.json", {**variants[v], "n_items": int(models["n_items"]),
                                             "vocabulary": "train+validation", "fit_splits": FIT_SPLITS,
                                             "fit_seconds": res[v]["fit_seconds"]})
    log("đã lưu GRU4Rec refit")

    reported = pd.read_parquet(PROCESSED / "results/test_per_query.parquet")
    check_base = {}
    batch = {"query_id": eval_q["query_id"].to_numpy()}
    for name in ["popularity", "vstan", *VARIANTS]:
        topk = res[name]["topk"][0]
        batch[f"base/{name}"] = topk
        mine = slices(topk, next_task)["all"]
        ref = reported[reported["model"] == name].set_index("query_id")["ndcg@20"].reindex(mine.index)
        diff = np.abs(mine.to_numpy() - ref.to_numpy())
        check_base[name] = {"ndcg@20": float(mine.mean()), "reported": float(ref.mean()),
                            "reported_metrics_json": final["results"][name]["all"]["ndcg@20"],
                            "queries": int(len(diff)), "queries_differing": int((diff > 1e-9).sum()),
                            "max_abs_diff": float(diff.max())}
        log(f"{name}: NDCG {mine.mean():.6f} | báo cáo {ref.mean():.6f} | lệch {int((diff > 1e-9).sum())} query")

    # ---- layer 2 (notebook 09, cell 11)
    knn = fit_neighbour_model("vstan", uniform_source_config(selected["knn"]), fit_events)
    lists = {"vstan": recommend_neighbour(knn, prefix, eval_q["query_id"].to_numpy(),
                                          eval_q["query_time_ms"].to_numpy(), WIDTH),
             "gru4rec_item": res["gru4rec_item"]["lists"]}
    del knn
    builder = FeatureBuilder(fit_events, history)
    check_rerank = {}
    for task_name in rr["tasks"]:
        task = next_task if task_name == "next" else task_data(task_name, eval_q, eval_t, prefix_full)
        q, t, rows = task["queries"], task["targets"], task["rows"]
        sources = {n: (v[0][rows], v[1][rows]) for n, v in lists.items()}
        task_prefix = prefix[prefix["query_id"].isin(q["query_id"])]
        boosters = {n: (ABLATIONS[n], lgb.Booster(model_str=(ROOT / MODELS_RUN / "reranker" / f"{task_name}_{n}.txt")
                                                   .read_text(encoding="utf-8"))) for n in ABLATIONS}
        out = predict_topk(iter_features(q, sources, task_prefix, builder, rr["top_n"], 5000), boosters, q,
                           finalizer(q, flt, fb_items, fb_scores))
        batch[f"{task_name}/query_id"] = q["query_id"].to_numpy()
        mine = {}
        for key, (topk, _) in out.items():
            batch[f"{task_name}/{key}"] = topk
            mine[key] = evaluate(topk, q, t)[0]["all"]["ndcg@20"]
        if task_name != "next":
            items, scores = cart_rule_lists(task["carted"], q["query_id"].to_numpy(), WIDTH)
            rep, _, topk, _ = run(items, scores, q, t, flt, fb_items, fb_scores)
            batch[f"{task_name}/rule_cart"] = topk
            mine["rule: cart items"] = rep["all"]["ndcg@20"]
        ref = final["reranker"][task_name]["reports"]
        check_rerank[task_name] = {k: {"ndcg@20": v, "reported": ref[k]["all"]["ndcg@20"],
                                       "abs_diff": abs(v - ref[k]["all"]["ndcg@20"])} for k, v in mine.items()}
        log(f"reranker {task_name}: " + ", ".join(f"{k} {v:.6f} (báo cáo {ref[k]['all']['ndcg@20']:.6f})"
                                                 for k, v in mine.items()))

    np.savez_compressed(ARTIFACTS / "test_batch.npz", **batch)
    after = frozen_fingerprints()
    require(after == before, "Tệp đóng băng bị thay đổi trong lúc chạy.")
    write_json(ARTIFACTS / "verification.json", {
        "generated_at_utc": pd.Timestamp.now(tz="UTC").isoformat(), "split": SPLIT, "fit_splits": FIT_SPLITS,
        "torch_version": torch.__version__, "lightgbm_version": lgb.__version__,
        "note": "demo reproduction of notebook 09 on Test; not a new evaluation (reports/09_final stays the reference)",
        "frozen_files_unchanged": True, "base_models": check_base, "reranker": check_rerank,
        "seconds": round(time.perf_counter() - t_start, 1)})
    log(f"xong sau {time.perf_counter() - t_start:.0f}s")
    print(json.dumps({"base": check_base, "reranker": check_rerank}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
