"""Download of the deployment bundle (demo/fetch.py), with a small local zip."""
from __future__ import annotations

import hashlib
import sys
import zipfile
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from demo import fetch  # noqa: E402


@pytest.fixture
def manifest(tmp_path):
    archive = tmp_path / "source.zip"
    with zipfile.ZipFile(archive, "w") as z:
        z.writestr("bundle/data/processed/a.txt", "a")
        z.writestr("images/b.jpg", "b")
    return {"url": archive.as_uri(), "sha256": hashlib.sha256(archive.read_bytes()).hexdigest()}


def test_bundle_is_installed_once(tmp_path, manifest, monkeypatch):
    dest = tmp_path / "artifacts"
    monkeypatch.setattr(fetch, "ARTIFACTS", dest)
    assert fetch.install(manifest) is True
    assert (dest / "bundle/data/processed/a.txt").read_text() == "a" and (dest / "images/b.jpg").exists()
    assert not list(dest.glob("*.part"))
    assert fetch.install(manifest) is False


def test_corrupted_bundle_is_rejected(tmp_path, manifest, monkeypatch):
    dest = tmp_path / "artifacts"
    monkeypatch.setattr(fetch, "ARTIFACTS", dest)
    with pytest.raises(ValueError):
        fetch.install({**manifest, "sha256": "0" * 64})
    assert not list(dest.glob("*.part")) and not (dest / "bundle").exists()
