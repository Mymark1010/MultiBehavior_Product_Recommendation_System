"""Paths of the demo. Every output of the demo lives under ``demo/artifacts``; the project is only read."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
ARTIFACTS = DEMO / "artifacts"
WEB = DEMO / "web"
# Data and rerankers: the project's own files, or the deployment bundle (demo/fetch.py) on a machine without them.
BUNDLE = ARTIFACTS / "bundle"
HAS_PROJECT_DATA = (ROOT / "data/processed/events_filtered.parquet").exists()
DATA_ROOT = ROOT if HAS_PROJECT_DATA else BUNDLE
PROCESSED = DATA_ROOT / "data/processed"

if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

# Folders the demo must never write to (checked by tests/test_demo_readonly.py).
PROTECTED = ["configs", "models", "reports", "data", "notebooks", "src"]
