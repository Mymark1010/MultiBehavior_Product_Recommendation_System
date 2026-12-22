"""Product photos of the simulated shop (illustration only; RetailRocket has no pictures).

Steps:

* ``python -m demo.prepare.images --candidates``: for every product type used by the catalog, search Wikimedia
  Commons (freely licensed photos: CC0, public domain, CC BY, CC BY-SA) with the type's English query, download
  small previews to ``demo/artifacts/image_candidates/`` and draw contact sheets for a manual choice;
* ``python -m demo.prepare.images``: download the chosen photos listed in ``demo/prepare/image_selection.json``
  (URL, author, licence of each), crop them square to ``demo/artifacts/images/{type_key}_{k}.jpg`` and write the
  credits to ``demo/artifacts/images/credits.json``;
* ``python -m demo.prepare.images --more``: widen the photo set of the product types with many items. Each type
  gets a target proportional to its item count (6 to 24 photos); new candidates come from a second Commons query
  (a synonym) and, for food and cosmetics, from Open Food Facts / Open Beauty Facts (product photos, CC BY-SA).
  They are downloaded once to ``demo/artifacts/image_pool/`` (the chosen ones are reused by the build step) and
  drawn on contact sheets for a manual choice.

Within a product type, items get photos round-robin by popularity rank (catalog column ``photo_rank``), so the
items shown side by side on a department page or in a recommendation list rarely share a picture.
"""
from __future__ import annotations

import argparse
import hashlib
import html
import io
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

import pandas as pd
from PIL import Image, ImageDraw

from demo.paths import ARTIFACTS, DEMO
from demo.taxonomy import all_types, type_key

from rr.data.io import write_json

API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "session-recsys-demo/1.0 (educational demo)"}
SELECTION = DEMO / "prepare" / "image_selection.json"
OUT = ARTIFACTS / "images"
CANDIDATES = ARTIFACTS / "image_candidates"
POOL = ARTIFACTS / "image_pool"
POOL_SIZE = "500px"  # standard Commons thumbnail width: usually cached, so not throttled
SIZE = 480
N_CANDIDATES = 10


def _get(url: str, timeout: int = 30, tries: int = 6) -> bytes:
    """GET with back-off on 429/503 (honours Retry-After), as Wikimedia asks of automated clients."""
    for attempt in range(tries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=HEADERS), timeout=timeout) as r:
                return r.read(6_000_000)
        except urllib.error.HTTPError as exc:
            if exc.code not in (429, 503) or attempt == tries - 1:
                raise
            wait = exc.headers.get("Retry-After")
            time.sleep(min(30.0, float(wait) if wait and wait.isdigit() else 5 * 2 ** attempt))  # capped: skip, retry later
    raise RuntimeError("unreachable")


def preview(url: str) -> str:
    """Small standard-size Commons thumbnail (often already cached) of a 960 px thumbnail URL."""
    return url.replace("/960px-", "/250px-").replace("/640px-", "/250px-")


def preview_path(key: str, r: dict):
    """Preview file of a candidate, named by its URL so that a new search can never mismatch it."""
    return CANDIDATES / f"{key}_{hashlib.sha1(r['download'].encode()).hexdigest()[:10]}.jpg"


def square(data: bytes, size: int) -> Image.Image:
    im = Image.open(io.BytesIO(data)).convert("RGB")
    w, h = im.size
    s = min(w, h)
    im = im.crop(((w - s) // 2, (h - s) // 2, (w - s) // 2 + s, (h - s) // 2 + s))
    return im.resize((size, size), Image.LANCZOS)


def used_types() -> list[tuple[str, str, str]]:
    cat = pd.read_parquet(ARTIFACTS / "catalog.parquet", columns=["type_key"])
    used = set(cat["type_key"])
    return [(type_key(d, t), spec[0], spec[2]) for d, t, spec in all_types() if type_key(d, t) in used]


def _text(meta: dict, field: str) -> str:
    raw = (meta.get(field) or {}).get("value", "")
    return html.unescape(re.sub(r"<[^>]+>", "", str(raw))).strip()


def search(query: str, limit: int = N_CANDIDATES, offset: int = 0) -> list[dict]:
    """Photos of Commons for a query, with the metadata needed to credit them."""
    qs = urllib.parse.urlencode({
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 50,
        "gsroffset": offset,
        "gsrsearch": f"{query} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|extmetadata|size|mime",
        "iiurlwidth": 960, "iiextmetadatafilter": "LicenseShortName|Artist|LicenseUrl|ObjectName"})
    pages = json.loads(_get(f"{API}?{qs}")).get("query", {}).get("pages", {})
    out = []
    for p in sorted(pages.values(), key=lambda p: p.get("index", 0)):
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata", {})
        w, h = ii.get("width", 0), ii.get("height", 0)
        if ii.get("mime") not in ("image/jpeg", "image/png") or min(w, h) < 400 or not 0.6 <= w / max(h, 1) <= 1.8:
            continue
        lic = _text(meta, "LicenseShortName")
        if not re.match(r"(CC0|Public domain|PD|CC BY(-SA)? \d)", lic, re.I):
            continue
        out.append({"title": _text(meta, "ObjectName") or p["title"][5:], "creator": _text(meta, "Artist")[:120],
                    "license": lic, "license_url": _text(meta, "LicenseUrl"), "landing": ii.get("descriptionurl", ""),
                    "source": "Wikimedia Commons", "download": ii.get("thumburl") or ii["url"]})
    return out[:limit]


def candidates():
    CANDIDATES.mkdir(parents=True, exist_ok=True)
    done = CANDIDATES / "candidates.json"
    meta = json.loads(done.read_text(encoding="utf-8")) if done.exists() else {}
    for key, name, query in used_types():
        if meta.get(key, {}).get("results"):
            continue  # resume: keep the earlier search (preview files are numbered by its order)
        try:
            meta[key] = {"name": name, "query": query, "results": search(query)}
        except Exception as exc:  # noqa: BLE001 - report and continue with the next type
            print("search failed", key, query, exc)
            meta[key] = {"name": name, "query": query, "results": []}
        time.sleep(1.0)  # one request at a time, as Wikimedia's API etiquette asks
    write_json(CANDIDATES / "candidates.json", meta)  # resumable: searches are kept even if previews stop

    def fetch(job):
        key, k, r = job
        path = preview_path(key, r)
        if path.exists():
            return True
        try:
            square(_get(preview(r["download"]), tries=2), 160).save(path, quality=80)
            time.sleep(0.3)
            return True
        except Exception:  # noqa: BLE001 - broken link: the candidate is simply missing from the sheet
            return False

    jobs = [(key, k, r) for key, m in meta.items() for k, r in enumerate(m["results"])]
    ok = [fetch(job) for job in jobs]  # sequential: thumbnails are rate limited per client
    print(f"{sum(ok)}/{len(jobs)} previews", flush=True)
    contact_sheets(meta)


def contact_sheets(meta: dict, per_sheet: int = 10, cell: int = 110):
    keys = list(meta)
    for s in range(0, len(keys), per_sheet):
        part = keys[s:s + per_sheet]
        sheet = Image.new("RGB", (170 + N_CANDIDATES * cell, len(part) * cell), "white")
        draw = ImageDraw.Draw(sheet)
        for row, key in enumerate(part):
            draw.text((4, row * cell + 40), f"{key}\n{meta[key]['query']}", fill="black")
            for k, r in enumerate(meta[key]["results"][:N_CANDIDATES]):
                path = preview_path(key, r)
                if path.exists():
                    sheet.paste(Image.open(path).resize((cell - 8, cell - 8)), (170 + k * cell, row * cell + 4))
                    draw.text((172 + k * cell, row * cell + 5), str(k), fill="yellow")
        sheet.save(CANDIDATES / f"sheet_{s // per_sheet:02d}.jpg", quality=80)


# Second Commons query per product type (a synonym of the first one).
MORE_QUERIES = {
    "d00t0": "over-ear headphones", "d00t1": "portable speaker", "d00t2": "compact camera", "d00t3": "LCD television",
    "d00t4": "smart watch", "d00t5": "condenser microphone", "d00t6": "gamepad", "d00t7": "phone charger",
    "d01t0": "polo shirt", "d01t1": "summer dress", "d01t2": "denim trousers", "d01t3": "winter coat",
    "d01t4": "running shoes", "d01t5": "leather bag", "d01t6": "cap headwear", "d01t7": "aviator sunglasses",
    "d02t0": "couch", "d02t1": "desk lamp", "d02t2": "cushion", "d02t3": "clock", "d02t4": "houseplant",
    "d02t5": "drapes", "d02t6": "picture frames", "d02t7": "candles", "d03t0": "notebook computer",
    "d03t1": "keyboard keys", "d03t2": "wireless mouse", "d03t3": "inkjet printer", "d03t4": "hard disk drive",
    "d03t5": "LCD monitor", "d03t6": "spiral notebook", "d03t7": "ballpoint pen", "d04t0": "electric rice cooker",
    "d04t1": "coffee machine", "d04t2": "microwave", "d04t3": "washer appliance", "d04t4": "desk fan",
    "d04t5": "steam iron", "d04t6": "vacuum", "d04t7": "kettle", "d05t0": "lip gloss", "d05t1": "perfume",
    "d05t2": "moisturizer", "d05t3": "hair dryer", "d05t4": "toothbrush", "d05t5": "dietary supplement",
    "d05t6": "cosmetic products", "d05t7": "shampoo", "d06t0": "city bike", "d06t1": "football ball",
    "d06t2": "tent", "d06t3": "shuttlecock", "d06t4": "exercise mat", "d06t5": "kettlebell", "d06t6": "rucksack",
    "d06t7": "drinking bottle", "d07t0": "baby carriage", "d07t1": "feeding bottle", "d07t2": "stuffed toy",
    "d07t3": "building blocks toy", "d07t4": "children clothing", "d07t5": "nappy", "d07t6": "picture book",
    "d07t7": "model car", "d08t0": "helmet", "d08t1": "tyre", "d08t2": "dash cam", "d08t3": "engine oil",
    "d08t4": "headlamp", "d08t5": "car seat", "d09t0": "coffee", "d09t1": "tea", "d09t2": "biscuits",
    "d09t3": "cashew nuts", "d09t4": "orange juice", "d09t5": "chocolate", "d10t0": "skillet",
    "d10t1": "chef knife", "d10t2": "lunch box", "d10t3": "tableware", "d10t4": "coffee mug",
    "d10t5": "chopping board", "d11t0": "hardcover books", "d11t1": "crayons", "d11t2": "wall calendar",
    "d11t3": "pair of scissors", "d11t4": "ring binder", "d12t0": "pet food", "d12t1": "cat scratching post",
    "d12t2": "cat bed", "d12t3": "dog leash", "d13t0": "cordless drill", "d13t1": "screwdriver",
    "d13t2": "measuring tape", "d13t3": "claw hammer", "d14t0": "seedling pots", "d14t1": "watering cans",
    "d14t2": "camping chair", "d15t0": "classical guitar", "d15t1": "electronic keyboard", "d15t2": "drums",
    "d15t3": "cornet", "d16t0": "watch", "d16t1": "wedding ring", "d16t2": "bangle", "d16t3": "pendant necklace",
    "d17t0": "gift wrapping", "d17t1": "postcard", "d17t2": "balloon", "d18t0": "luggage",
    "d18t1": "travel neck pillow", "d18t2": "umbrellas", "d19t0": "mobile phone", "d19t1": "phone cover",
    "d19t2": "charging cable", "d20t0": "LP record", "d21t0": "paintbrush", "d25t0": "storage boxes",
    "d25t1": "torch light", "d25t2": "key ring", "d25t3": "mirror", "d25t4": "basket", "d25t5": "vase",
    "d25t6": "towel", "d25t7": "house slippers",
}
# Food and cosmetics: product photos of Open Food Facts / Open Beauty Facts (CC BY-SA 3.0).
FACTS = {
    "d09t0": ("food", "coffee"), "d09t1": ("food", "tea"), "d09t2": ("food", "biscuits"), "d09t3": ("food", "nuts"),
    "d09t4": ("food", "juice"), "d09t5": ("food", "chocolate"), "d05t0": ("beauty", "lipstick"),
    "d05t1": ("beauty", "perfume"), "d05t2": ("beauty", "cream"), "d05t6": ("beauty", "cleanser"),
    "d05t7": ("beauty", "shampoo"),
}
FACTS_SITE = {"food": "https://world.openfoodfacts.org", "beauty": "https://world.openbeautyfacts.org"}


def facts_search(kind: str, query: str, limit: int) -> list[dict]:
    site = FACTS_SITE[kind]
    qs = urllib.parse.urlencode({"search_terms": query, "json": 1, "page_size": 60,
                                 "fields": "code,product_name,image_front_url"})
    products = json.loads(_get(f"{site}/cgi/search.pl?{qs}")).get("products", [])
    name = "Open Food Facts" if kind == "food" else "Open Beauty Facts"
    return [{"title": (p.get("product_name") or query)[:120], "creator": f"{name} contributors", "license": "CC BY-SA 3.0",
             "license_url": "https://creativecommons.org/licenses/by-sa/3.0/", "landing": f"{site}/product/{p['code']}",
             "source": name, "download": p["image_front_url"]}
            for p in products if p.get("image_front_url") and p.get("code")][:limit]


def photo_targets() -> pd.Series:
    """Photos wanted per product type: about one per 90 items, between 6 and 24 (types under 20 items: 3)."""
    n = pd.read_parquet(ARTIFACTS / "catalog.parquet", columns=["type_key"]).groupby("type_key").size()
    return n.apply(lambda x: int(min(24, max(6, -(-x // 90)))) if x >= 20 else 3)


def pool_path(key: str, url: str):
    return POOL / f"{key}_{hashlib.sha1(url.encode()).hexdigest()[:10]}.jpg"


def more():
    """Candidates for wider photo sets (see the module docstring)."""
    POOL.mkdir(parents=True, exist_ok=True)
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    taken = {ph["landing"] for photos in selection.values() for ph in photos}
    done = POOL / "pool.json"
    pool = json.loads(done.read_text(encoding="utf-8")) if done.exists() else {}
    queries = {key: query for key, _, query in used_types()}
    for key, target in photo_targets().items():
        need = target - len(selection.get(key, []))
        if need <= 0 or key in pool:
            continue
        want = -(-need * 17 // 10) + 2
        found, seen = [], set(taken)
        sources = []
        try:
            if key in FACTS:
                sources.append(facts_search(*FACTS[key], limit=want))
                time.sleep(6)  # Open Food Facts asks for at most 10 searches per minute
            sources.append(search(MORE_QUERIES[key], limit=want))
            sources.append(search(queries[key], limit=want, offset=40))  # deeper results of the first query
        except Exception as exc:  # noqa: BLE001
            print("search failed", key, exc, flush=True)
        for k in range(max(map(len, sources), default=0)):  # interleave the sources
            for src in sources:
                if k < len(src) and src[k]["landing"] not in seen:
                    seen.add(src[k]["landing"])
                    found.append(src[k])
        pool[key] = {"name": dict((k, n) for k, n, _ in used_types())[key], "need": need, "results": found[:want]}
        time.sleep(1.0)
    write_json(done, pool)
    n_ok = 0
    for key, m in pool.items():
        for r in m["results"]:
            if r["source"] == "Wikimedia Commons":
                r["download"] = r["download"].replace("/960px-", f"/{POOL_SIZE}-")
            path = pool_path(key, r["download"])
            if path.exists():
                n_ok += 1
                continue
            try:
                square(_get(r["download"], tries=3), SIZE).save(path, quality=84, optimize=True, progressive=True)
                n_ok += 1
            except Exception:  # noqa: BLE001 - broken link or throttled: left out of the sheet (a rerun retries it)
                pass
            time.sleep(0.5)  # steady pace, well under the thumbnail rate limit
    write_json(done, pool)
    print(f"{n_ok} pool photos", flush=True)
    pool_sheets(pool)


def pool_sheets(pool: dict, per_sheet: int = 6, per_row: int = 12, cell: int = 110):
    keys = [k for k in pool if pool[k]["results"]]
    for s in range(0, len(keys), per_sheet):
        part = keys[s:s + per_sheet]
        rows = [(key, r0) for key in part for r0 in range(0, len(pool[key]["results"]), per_row)]
        sheet = Image.new("RGB", (170 + per_row * cell, len(rows) * cell), "white")
        draw = ImageDraw.Draw(sheet)
        for row, (key, r0) in enumerate(rows):
            if r0 == 0:
                draw.text((4, row * cell + 30), f"{key} cần {pool[key]['need']}\n{pool[key]['name']}", fill="black")
            for j, r in enumerate(pool[key]["results"][r0:r0 + per_row]):
                path = pool_path(key, r["download"])
                if path.exists():
                    sheet.paste(Image.open(path).resize((cell - 8, cell - 8)), (170 + j * cell, row * cell + 4))
                draw.text((172 + j * cell, row * cell + 5), str(r0 + j), fill="yellow")
        sheet.save(POOL / f"sheet_{s // per_sheet:02d}.jpg", quality=80)


def build():
    selection = json.loads(SELECTION.read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(key, k, r) for key, rs in selection.items() for k, r in enumerate(rs)]

    def fetch(job):
        key, k, r = job
        path = OUT / f"{key}_{k}.jpg"
        if not path.exists():
            try:
                cached = pool_path(key, r["download"])
                data = cached.read_bytes() if cached.exists() else _get(r["download"])
                square(data, SIZE).save(path, quality=84, optimize=True, progressive=True)
            except Exception as exc:  # noqa: BLE001 - a missing photo only shrinks its type's set
                print("skip", key, k, exc, flush=True)
                return None
            time.sleep(0.3)
        return {"file": path.name, "type_key": key,
                **{f: r[f] for f in ("title", "creator", "license", "license_url", "landing", "source")}}

    credits = [c for c in map(fetch, jobs) if c is not None]
    counts = {}
    for c in credits:
        counts[c["type_key"]] = counts.get(c["type_key"], 0) + 1
    write_json(OUT / "credits.json", {"counts": counts, "photos": credits})
    print(f"{len(credits)} photos for {len(counts)} product types -> {OUT}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Ảnh minh họa cho cửa hàng giả lập")
    parser.add_argument("--candidates", action="store_true", help="tìm ảnh ứng viên và dựng bảng ảnh để chọn")
    parser.add_argument("--more", action="store_true", help="tìm thêm ảnh cho các loại có nhiều sản phẩm")
    args = parser.parse_args()
    candidates() if args.candidates else more() if args.more else build()
