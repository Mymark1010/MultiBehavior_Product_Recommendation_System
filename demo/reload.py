"""Drop the old code of a running Streamlit app after a new version of the files arrives.

Streamlit Cloud updates the files without restarting the process. Streamlit only watches imported modules while a page is
open, so an update that arrives when nobody is on the app leaves the old modules in ``sys.modules``: the new
``streamlit_app.py`` then imports names that the old ``demo.shop`` does not have. The app calls :func:`refresh` first.
"""
from __future__ import annotations

import hashlib
import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGES = ("demo", "rr")
_lock = threading.Lock()  # several visitors can run the app at the same time
_loaded: str | None = None  # version of the code in memory; None: unknown


def code_version(root: Path = ROOT) -> str:
    """SHA-256 of the files kept in memory. The app file is left out: Streamlit reads it again on every run."""
    files = [p for folder in ("demo", "src/rr") for p in (root / folder).rglob("*.py") if p.name != "streamlit_app.py"]
    files += [p for p in (root / "demo/assets.json", root / "demo/artifacts/replay.json") if p.exists()]
    digest = hashlib.sha256()
    for path in sorted(files):
        digest.update(path.relative_to(root).as_posix().encode() + b"\0" + path.read_bytes() + b"\0")
    return digest.hexdigest()


def refresh(clear_cache, root: Path = ROOT) -> str:
    """Forget the project's modules and the cached engine when the files changed; returns the version of the files."""
    global _loaded
    with _lock:
        version = code_version(root)
        if version != _loaded:
            for name in list(sys.modules):
                if name.partition(".")[0] in PACKAGES and name != __name__:  # this module holds the lock
                    sys.modules.pop(name, None)
            clear_cache()
            _loaded = version
        return version
