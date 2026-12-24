"""Build the deployment bundle of the Streamlit app: one zip with every untracked file the engine reads.

Run ``python -m demo.prepare.bundle`` (``--dry-run``: check and measure only, nothing is written), then upload
``demo/artifacts/demo_assets.zip`` to the GitHub release named in ``URL`` and commit ``demo/assets.json``.

The Parquet files keep only the columns the demo reads (visitor ids and transaction ids are left out) and are read back
and compared with the originals. Models and photos are copied unchanged; excluded photos are left out.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import shutil
import zipfile

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from demo.paths import ARTIFACTS, DEMO, HAS_PROJECT_DATA, ROOT
from demo.server import excluded_photos

from rr.eval.pipeline import EVENT_COLUMNS

URL = ("https://github.com/Mymark1010/MultiBehavior_Product_Recommendation_System/releases/download/"
       "demo-assets-v1/demo_assets.zip")
ARCHIVE = ARTIFACTS / "demo_assets.zip"
RESERVE = 1 << 30  # free space left on the disk after the build

PARQUET = {  # project file -> columns read by the demo (None: all)
    "data/processed/events_filtered.parquet": EVENT_COLUMNS,
    "data/processed/item_catalog.parquet": None,
    "data/processed/item_property_history.parquet": None,
    "data/processed/samples/test_queries.parquet": ["query_id", "session_id", "prefix_len_groups"],
    "data/processed/results/test_per_query.parquet": ["model", "query_id", "ndcg@20"],
}
RERANKERS = [f"models/reranker/{task}_{a}.txt" for task in ("next", "strong") for a in ("no_behavior", "behavior_features")]
LICENSE = """# Demo assets: sources and licences

**Data and models** (`bundle/data`, `bundle/models`, `catalog.parquet`, `*.pt`): adapted from the "Retailrocket recommender
system dataset" by Retailrocket (Roman Zykov), https://www.kaggle.com/datasets/retailrocket/ecommerce-dataset, licensed under
CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/).
Changes: events cleaned, filtered and split into sessions; visitor and transaction ids removed; item labels, prices and
departments simulated; recommendation models trained on the result.
These adapted files are shared under the same licence, CC BY-NC-SA 4.0: credit the source, no commercial use, share alike.
Retailrocket does not endorse this project.

**Photos** (`images/`): resized photos from Wikimedia Commons, Open Food Facts and Open Beauty Facts, each under its own
free licence. Author, licence and source of every photo: `demo/artifacts/images/credits.json` in the project repository.
"""


def slim_parquet(path, columns) -> bytes:
    """The file with the given columns only, compressed with zstd; raises if reading it back differs."""
    frame = pd.read_parquet(path, columns=columns)
    sink = io.BytesIO()
    pq.write_table(pa.Table.from_pandas(frame), sink, compression="zstd", compression_level=12)
    pd.testing.assert_frame_equal(pd.read_parquet(io.BytesIO(sink.getvalue())), frame, check_exact=True)
    return sink.getvalue()


def entries():
    """(name in the zip, content) for every file; names are relative to ``demo/artifacts``."""
    yield "bundle/LICENSE.md", LICENSE.encode("utf-8")
    for path, columns in PARQUET.items():
        yield f"bundle/{path}", slim_parquet(ROOT / path, columns)
    for path in RERANKERS:
        yield f"bundle/{path}", (ROOT / path).read_bytes()
    for name in ("catalog.parquet", "gru4rec.pt", "gru4rec_item.pt"):
        yield name, (ARTIFACTS / name).read_bytes()
    skip = excluded_photos()
    photos = json.loads((ARTIFACTS / "images/credits.json").read_text(encoding="utf-8"))["photos"]
    for name in sorted({p["file"] for p in photos} - skip):
        yield f"images/{name}", (ARTIFACTS / "images" / name).read_bytes()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="kiểm tra và đo dung lượng, không ghi tệp")
    args = parser.parse_args()
    if not HAS_PROJECT_DATA:
        raise SystemExit("Cần data/processed của dự án để tạo gói.")
    sizes, archive = {}, None
    if not args.dry_run:
        free = shutil.disk_usage(ARTIFACTS).free
        if free < RESERVE + 300 * 2**20:
            raise SystemExit(f"Ổ đĩa chỉ còn {free / 2**20:.0f} MB trống; cần ít nhất {(RESERVE >> 20) + 300} MB.")
        archive = zipfile.ZipFile(ARCHIVE, "w")
    for name, content in entries():
        key = "images/" if name.startswith("images/") else name
        sizes[key] = sizes.get(key, 0) + len(content)
        if archive:
            info = zipfile.ZipInfo(name)  # fixed date: the same inputs give the same SHA-256
            info.compress_type = zipfile.ZIP_DEFLATED if name.endswith((".txt", ".md")) else zipfile.ZIP_STORED
            archive.writestr(info, content)
    for name, size in sizes.items():
        print(f"{size / 2**20:8.1f} MB  {name}")
    print(f"{sum(sizes.values()) / 2**20:8.1f} MB  tổng")
    if archive:
        archive.close()
        digest = hashlib.sha256()
        with ARCHIVE.open("rb") as f:
            while block := f.read(1 << 20):
                digest.update(block)
        manifest = {"url": URL, "bytes": ARCHIVE.stat().st_size, "sha256": digest.hexdigest()}
        with (DEMO / "assets.json").open("w", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(manifest, indent=2) + "\n")
        print(manifest)


if __name__ == "__main__":
    main()
