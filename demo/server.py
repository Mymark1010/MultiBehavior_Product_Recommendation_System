"""Local web server of the demo (Python standard library only).

Run: ``python -m demo.server [--port 8765]`` then open http://localhost:8765.

Two modes share one engine (:mod:`demo.engine`):

* replay: a real Test session, cut at step t; the recommendation sees only g1..gt, the answer g(t+1) is
  revealed on demand and scored with the project's metric (NDCG@20);
* shop: the visitor builds a session (view / add to cart / buy) on a simulated clock just after the end of the
  data; there is no answer and nothing is evaluated.
"""
from __future__ import annotations

import argparse
import html
import json
import math
import random
import threading
import time
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import numpy as np
import pandas as pd

from demo.engine import MODEL_LABELS, POOL, Engine, Prefix
from demo.paths import ARTIFACTS, DEMO as DEMO_DIR, PROCESSED, WEB
from demo.shop import cart_items
from demo.taxonomy import BEHAVIOR_LABEL, DISCLAIMER, STORE_NAME, STORE_TAGLINE

from rr.data.io import read_json

STRONG = {"addtocart", "transaction"}
SHOP_STEP_MS = 60_000  # simulated time between two actions of the shop (same session: < 30 minutes)
SHOP_SESSION_GAP_MS = 35 * 60_000  # simulated gap (> 30 minutes) when switching to a new session
PAGE = 24
MAX_REPLAY_GROUPS = 60
IMAGE_EXCLUDE = DEMO_DIR / "prepare" / "image_exclude.json"


def excluded_photos() -> set[str]:
    """Downloaded photo files never shown (off-topic or unsuitable), from ``demo/prepare/image_exclude.json``."""
    if not IMAGE_EXCLUDE.exists():
        return set()
    spec = json.loads(IMAGE_EXCLUDE.read_text(encoding="utf-8"))
    return {f for k, v in spec.items() if not k.startswith("_") for f in v}


def ndcg_at(ranked: list, targets: set, k: int = 20) -> float:
    if not targets:
        return float("nan")
    dcg = sum(1 / math.log2(r + 2) for r, i in enumerate(ranked[:k]) if i in targets)
    idcg = sum(1 / math.log2(r + 2) for r in range(min(len(targets), k)))
    return dcg / idcg


class Demo:
    def __init__(self):
        self.lock = threading.Lock()
        self.engine = Engine()
        cat = pd.read_parquet(ARTIFACTS / "catalog.parquet")
        self.departments = read_json(ARTIFACTS / "departments.json")
        self.dept = {d["id"]: d for d in self.departments}
        self.catalog = cat.set_index("itemid", drop=False)
        self.by_dept = {d: g.sort_values(["n_events", "itemid"], ascending=[False, True])["itemid"].to_numpy()
                        for d, g in cat.groupby("dept")}
        self.sessions = read_json(ARTIFACTS / "sessions.json") if (ARTIFACTS / "sessions.json").exists() else []
        self.verification = read_json(ARTIFACTS / "verification.json") if (ARTIFACTS / "verification.json").exists() else None
        q = pd.read_parquet(PROCESSED / "samples/test_queries.parquet", columns=["query_id", "session_id", "prefix_len_groups"])
        self.query_of = {(int(s), int(n)): int(i) for i, s, n in q.itertuples(index=False)}
        official = pd.read_parquet(PROCESSED / "results/test_per_query.parquet")
        self.official = {m: g.set_index("query_id")["ndcg@20"] for m, g in official.groupby("model")}
        groups = self.engine.test_events.groupby("session_id")["group_index"].max()
        self.random_pool = groups[(groups >= 3) & (groups <= 30)].index.to_numpy()
        self.clock_start = self.engine.data_end_ms + 3_600_000
        credits = ARTIFACTS / "images" / "credits.json"
        credits = read_json(credits) if credits.exists() else {"counts": {}, "photos": []}
        skip = excluded_photos()
        photos = [ph for ph in credits["photos"] if ph["file"] not in skip]
        counts = {}
        for ph in photos:
            counts[ph["type_key"]] = counts.get(ph["type_key"], 0) + 1
        self.credits = {"counts": counts, "photos": photos, "n_excluded": len(credits["photos"]) - len(photos)}
        self.credit_of = {ph["file"]: ph for ph in photos}
        self.photos_of = {}  # product type -> photo files shown (downloaded, minus the excluded ones)
        for ph in photos:
            self.photos_of.setdefault(ph["type_key"], []).append(ph["file"])
        for d in self.departments:  # department tile: first photo of its most common product type
            part = cat[cat["dept"] == d["id"]]
            d["cover"] = f"/img/type/{part['type_key'].mode().iat[0]}.jpg" if len(part) else None

    # ------------------------------------------------------------ catalog
    def item(self, itemid: int) -> dict:
        r = self.catalog.loc[int(itemid)]
        d = self.dept[int(r["dept"])]
        return {"itemid": int(itemid), "name": r["name"], "type": r["type"], "emoji": r["emoji"],
                "dept": int(r["dept"]), "dept_name": d["name"], "color": d["color"], "subcategory": r["subcategory"],
                "categoryid": int(r["categoryid"]), "n_events": int(r["n_events"]), "n_cart": int(r["n_cart"]),
                "n_buy": int(r["n_buy"]), "price": int(r["price"]), "photo": self.photo_name(itemid) is not None}

    def photo_credit(self, itemid: int) -> dict | None:
        """Attribution of the illustrative photo of an item (author, licence, source page), shown on its page."""
        name = self.photo_name(itemid)
        ph = self.credit_of.get(name) if name else None
        return ph and {k: ph.get(k) for k in ("title", "creator", "license", "license_url", "landing", "source")}

    def photo_name(self, itemid: int) -> str | None:
        """Illustrative photo of an item, if photos were built: dealt round-robin along the popularity rank of the
        item inside its product type, so neighbours on a page or in a recommendation list rarely share a picture."""
        row = self.catalog.loc[int(itemid)]
        files = self.photos_of.get(row["type_key"])
        return files[int(row["photo_rank"]) % len(files)] if files else None

    def photo_file(self, name: str):
        target = (ARTIFACTS / "images" / name).resolve()
        return target if (ARTIFACTS / "images").resolve() in target.parents and target.is_file() else None

    def items(self, ids) -> dict:
        return {int(i): self.item(i) for i in set(int(x) for x in ids) if int(i) in self.catalog.index}

    def svg(self, itemid: int) -> str:
        it = self.item(itemid)
        c = it["color"]
        return f"""<svg xmlns="http://www.w3.org/2000/svg" width="240" height="240" viewBox="0 0 240 240">
<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{c}" stop-opacity="0.18"/>
<stop offset="1" stop-color="{c}" stop-opacity="0.45"/></linearGradient></defs>
<rect width="240" height="240" rx="18" fill="url(#g)"/>
<circle cx="120" cy="104" r="66" fill="#ffffff" fill-opacity="0.75"/>
<text x="120" y="128" font-size="70" text-anchor="middle" font-family="Segoe UI Emoji, Apple Color Emoji, Noto Color Emoji, sans-serif">{it['emoji']}</text>
<rect x="0" y="196" width="240" height="44" fill="{c}" fill-opacity="0.85"/>
<text x="120" y="224" font-size="17" fill="#fff" text-anchor="middle" font-family="Segoe UI, Arial, sans-serif">mẫu {it['itemid']}</text>
<text x="12" y="24" font-size="11" fill="{c}" font-family="Segoe UI, Arial, sans-serif">ẢNH MINH HỌA</text>
</svg>"""

    # ------------------------------------------------------------ recommendations
    def _pack(self, result: dict, extra_ids=()) -> dict:
        ids = set(extra_ids)
        for lst in result["lists"].values():
            ids.update(x["itemid"] for x in lst)
        for v in result["layer1"].values():
            ids.update(v)
        result["items"] = self.items(ids)
        return result

    def replay(self, session_id: int, t: int) -> dict:
        with self.lock:
            full = self.engine.test_session(session_id)
            n = len(full.groups)
            if not 1 <= t < n:
                raise ValueError(f"t phải trong 1..{n - 1}")
            res = self.engine.recommend(Prefix(full.groups[:t], full.times[:t]))
        nxt = full.groups[t]
        targets = {"next": sorted({i for i, _ in nxt}), "strong": sorted({i for i, e in nxt if e in STRONG})}
        evaluation = {}
        for task, keys in [("next", ["popularity", "vstan", "gru4rec_item", "gru4rec", "next/no_behavior",
                                     "next/behavior_features"]),
                           ("strong", ["popularity", "vstan", "gru4rec_item", "gru4rec", "strong/rule_cart",
                                       "strong/no_behavior", "strong/behavior_features"])]:
            tg = set(targets[task])
            if not tg:
                continue
            rows = []
            for key in keys:
                ranked = [x["itemid"] for x in res["lists"][key]]
                ranks = {i: ranked.index(i) + 1 for i in tg if i in ranked}
                rows.append({"key": key, "label": MODEL_LABELS[key.split("/")[-1]], "ndcg": ndcg_at(ranked, tg),
                             "ranks": ranks, "hit": bool(ranks)})
            cands = res["candidates"]["items"]
            evaluation[task] = {"rows": rows, "in_candidates": [i for i in tg if i in cands],
                                "n_targets": len(tg)}
        qid = self.query_of.get((session_id, t))
        official = {m: float(s.get(qid, np.nan)) for m, s in self.official.items()} if qid is not None else {}
        res.update({"session_id": session_id, "t": t, "n_groups": n, "targets": targets, "evaluation": evaluation,
                    "query_id": qid, "official_ndcg": {k: v for k, v in official.items() if not math.isnan(v)}})
        return self._pack(res, targets["next"])

    def session(self, session_id: int) -> dict:
        with self.lock:
            full = self.engine.test_session(session_id)
        if len(full.groups) > MAX_REPLAY_GROUPS:
            raise ValueError("Phiên quá dài cho giao diện phát lại.")
        meta = next((s for s in self.sessions if s["session_id"] == session_id), None)
        groups = [{"time_ms": ts, "events": [{"itemid": int(i), "event": e} for i, e in g]}
                  for g, ts in zip(full.groups, full.times)]
        return {"session_id": session_id, "groups": groups, "meta": meta,
                "items": self.items(i for g in full.groups for i, _ in g)}

    def live(self, groups: list, session_no: int = 1) -> dict:
        groups = [[(int(i), str(e)) for i, e in g] for g in groups if g]
        for g in groups:
            for i, e in g:
                if e not in BEHAVIOR_LABEL or i not in self.catalog.index:
                    raise ValueError("Sự kiện không hợp lệ.")
        base_t = self.clock_start + max(0, int(session_no) - 1) * SHOP_SESSION_GAP_MS
        times = [base_t + k * SHOP_STEP_MS for k in range(len(groups))]
        with self.lock:
            if not groups:
                t = base_t
                pop = self.engine.popularity_list(t)
                res = {"t_ms": t, "prefix_len": 0, "empty": True, "explain": {}, "candidates": None,
                       "layer1": {}, "pool": {"popularity": self.engine.popularity_list(t, POOL)},
                       "lists": {k: pop for k in ["popularity", "next/behavior_features",
                                                                "strong/behavior_features"]}}
            else:
                res = self.engine.recommend(Prefix(groups, times))
                res["cocart"] = self.engine.cocart(cart_items(groups), res["t_ms"])
        return self._pack(res, [i for g in groups for i, _ in g])

    # ------------------------------------------------------------ shop pages
    def home(self) -> dict:
        with self.lock:
            best = self.engine.popularity_list(self.clock_start)
        rows = []
        for d in self.departments:
            top = self.by_dept.get(d["id"], [])[:12]
            if len(top):
                rows.append({"dept": d, "items": [int(i) for i in top]})
        ids = [x["itemid"] for x in best] + [i for r in rows for i in r["items"]]
        return {"bestsellers": [x["itemid"] for x in best], "rows": rows, "items": self.items(ids)}

    def department(self, dept: int, page: int) -> dict:
        all_ids = self.by_dept.get(dept, np.array([], dtype=np.int64))
        ids = [int(i) for i in all_ids[page * PAGE:(page + 1) * PAGE]]
        return {"dept": self.dept[dept], "page": page, "pages": max(1, math.ceil(len(all_ids) / PAGE)), "ids": ids,
                "items": self.items(ids)}

    def search(self, text: str) -> dict:
        text = text.strip().lower()
        cat = self.catalog
        if text.isdigit() and int(text) in cat.index:
            ids = [int(text)]
        elif text:
            dept_names = {d["id"]: d["name"].lower() for d in self.departments}
            hay = cat["name"].str.lower() + " " + cat["dept"].map(dept_names).fillna("")
            hit = cat[hay.str.contains(text, regex=False)]
            hit = hit.reset_index(drop=True).sort_values(["n_events", "itemid"], ascending=[False, True])
            ids = hit["itemid"].head(48).astype(int).tolist()
        else:
            ids = []
        return {"ids": ids, "items": self.items(ids)}

    def random_session(self) -> int:
        return int(random.choice(self.random_pool))

    def meta(self) -> dict:
        v = self.verification
        return {"store": STORE_NAME, "tagline": STORE_TAGLINE, "disclaimer": DISCLAIMER,
                "departments": self.departments, "behavior_labels": BEHAVIOR_LABEL, "model_labels": MODEL_LABELS,
                "clock_start_ms": self.clock_start, "shop_step_ms": SHOP_STEP_MS,
                "load_seconds": self.engine.load_seconds, "n_photos": len(self.credits["photos"]),
                "verification": v and {
                    "base": {k: {"ndcg": x["ndcg@20"], "reported": x["reported"],
                                 "queries_differing": x["queries_differing"]} for k, x in v["base_models"].items()},
                    "reranker": {t: {k: {"ndcg": x["ndcg@20"], "reported": x["reported"]} for k, x in r.items()}
                                 for t, r in v["reranker"].items()}},
                "sessions": self.sessions}


DEMO: Demo | None = None
CONTENT = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
           ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png", ".jpg": "image/jpeg", ".ico": "image/x-icon"}


def _clean(o):
    if isinstance(o, float) and (math.isnan(o) or math.isinf(o)):
        return None
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return _clean(float(o))
    return o


def web_file(name: str):
    """File of demo/web for a request path, or None (outside demo/web or missing)."""
    target = (WEB / name).resolve()
    return target if WEB.resolve() in target.parents and target.is_file() else None


class Handler(BaseHTTPRequestHandler):
    server_version = "DemoRR/1.0"

    def log_message(self, fmt, *args):  # quiet: one line per API call
        if self.path.startswith("/api/"):
            print(f"{time.strftime('%H:%M:%S')} {self.command} {self.path[:90]}", flush=True)

    def _send(self, status, body: bytes, ctype: str, cache: bool = False):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "public, max-age=86400" if cache else "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, obj, status=HTTPStatus.OK):
        self._send(status, json.dumps(_clean(obj), ensure_ascii=False).encode("utf-8"), "application/json; charset=utf-8")

    def _error(self, status, message):
        self._json({"error": message}, status)

    def do_GET(self):
        url = urlparse(self.path)
        qs = {k: v[0] for k, v in parse_qs(url.query).items()}
        path = url.path
        try:
            if path == "/":
                return self._file("index.html")
            if path.startswith("/static/"):
                return self._file(path[len("/static/"):])
            if path.startswith("/img/type/") and path.endswith(".jpg"):  # first photo of a product type
                files = DEMO.photos_of.get(path[len("/img/type/"):-4])
                target = DEMO.photo_file(files[0]) if files else None
                if target is None:
                    return self._error(HTTPStatus.NOT_FOUND, "Không có ảnh.")
                return self._send(HTTPStatus.OK, target.read_bytes(), CONTENT[".jpg"], cache=True)
            if path.startswith("/img/"):  # /img/{itemid}: photo of the item, or a generated card without photos
                itemid = int(path[5:].split(".")[0])
                name = DEMO.photo_name(itemid)
                target = DEMO.photo_file(name) if name else None
                if target is not None:
                    return self._send(HTTPStatus.OK, target.read_bytes(), CONTENT[".jpg"], cache=True)
                return self._send(HTTPStatus.OK, DEMO.svg(itemid).encode("utf-8"), CONTENT[".svg"], cache=True)
            api = {
                "/api/meta": lambda: DEMO.meta(),
                "/api/session": lambda: DEMO.session(int(qs["id"])),
                "/api/replay": lambda: DEMO.replay(int(qs["id"]), int(qs["t"])),
                "/api/random_session": lambda: {"session_id": DEMO.random_session()},
                "/api/home": lambda: DEMO.home(),
                "/api/department": lambda: DEMO.department(int(qs["id"]), int(qs.get("page", 0))),
                "/api/search": lambda: DEMO.search(qs.get("q", "")),
                "/api/item": lambda: {"item": DEMO.item(int(qs["id"])), "credit": DEMO.photo_credit(int(qs["id"]))},
                "/api/credits": lambda: DEMO.credits,
            }
            if path in api:
                return self._json(api[path]())
            self._error(HTTPStatus.NOT_FOUND, "Không có trang này.")
        except (KeyError, ValueError) as exc:
            self._error(HTTPStatus.BAD_REQUEST, f"Yêu cầu không hợp lệ: {html.escape(str(exc))}")

    def do_POST(self):
        try:
            if urlparse(self.path).path != "/api/live":
                return self._error(HTTPStatus.NOT_FOUND, "Không có API này.")
            length = int(self.headers.get("Content-Length", 0))
            if length > 1_000_000:
                return self._error(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, "Phiên quá lớn.")
            body = json.loads(self.rfile.read(length) or b"{}")
            groups = body.get("groups", [])
            session_no = body.get("session_no", 1)
            if len(groups) > 200:
                raise ValueError("Phiên quá dài.")
            self._json(DEMO.live(groups, session_no=session_no))
        except (KeyError, ValueError, TypeError) as exc:
            self._error(HTTPStatus.BAD_REQUEST, f"Yêu cầu không hợp lệ: {html.escape(str(exc))}")

    def _file(self, name: str):
        target = web_file(name)
        if target is None:
            return self._error(HTTPStatus.NOT_FOUND, "Không có tệp này.")
        self._send(HTTPStatus.OK, target.read_bytes(), CONTENT.get(target.suffix, "application/octet-stream"))


def main():
    global DEMO
    parser = argparse.ArgumentParser(description="Demo hệ gợi ý theo phiên")
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    DEMO = Demo()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Demo sẵn sàng: http://localhost:{args.port}", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
