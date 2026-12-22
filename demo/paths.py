"""Paths of the demo. Every output of the demo lives under ``demo/artifacts``; the project is only read."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEMO = ROOT / "demo"
ARTIFACTS = DEMO / "artifacts"
WEB = DEMO / "web"
PROCESSED = ROOT / "data/processed"

if str(ROOT / "src") not in sys.path:
    sys.path.insert(0, str(ROOT / "src"))

# Folders the demo must never write to (checked by tests/test_demo_readonly.py).
PROTECTED = ["configs", "models", "reports", "data", "notebooks", "src"]
