"""Download the deployment bundle on a machine without the project data (Streamlit Community Cloud).

``demo/assets.json`` (written by ``python -m demo.prepare.bundle``) gives the URL, size and SHA-256 of one zip. The zip is
checked before it is unpacked into ``demo/artifacts``; a marker written last makes an interrupted download start again.
"""
from __future__ import annotations

import hashlib
import json
import urllib.request
import zipfile
from pathlib import Path

from demo.paths import ARTIFACTS, DEMO, HAS_PROJECT_DATA

MANIFEST = DEMO / "assets.json"
BLOCK = 1 << 20


def download(url: str, target: Path, sha256: str) -> None:
    digest = hashlib.sha256()
    with urllib.request.urlopen(url, timeout=60) as response, target.open("wb") as out:
        while block := response.read(BLOCK):
            digest.update(block)
            out.write(block)
    if digest.hexdigest() != sha256:
        target.unlink()
        raise ValueError(f"Gói dữ liệu tải về không khớp mã SHA-256: {url}")


def install(manifest: dict) -> bool:
    """Download and unpack the bundle into ``demo/artifacts``; False when this version is already there."""
    marker = ARTIFACTS / "bundle" / "installed.txt"
    if marker.exists() and marker.read_text(encoding="utf-8") == manifest["sha256"]:
        return False
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    archive = ARTIFACTS / "demo_assets.part"
    download(manifest["url"], archive, manifest["sha256"])
    with zipfile.ZipFile(archive) as z:
        z.extractall(ARTIFACTS)
    archive.unlink()
    marker.parent.mkdir(exist_ok=True)
    marker.write_text(manifest["sha256"], encoding="utf-8")
    return True


def ensure_assets() -> bool:
    if HAS_PROJECT_DATA:
        return False
    if not MANIFEST.exists():
        raise FileNotFoundError(2, "Chưa có gói dữ liệu triển khai", str(MANIFEST))
    return install(json.loads(MANIFEST.read_text(encoding="utf-8")))
