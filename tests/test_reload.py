"""New code in a process that still holds the old modules (demo/reload.py)."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SCRIPT = """
import sys
sys.dont_write_bytecode = True
from pathlib import Path
root = Path(sys.argv[1]); sys.path.insert(0, str(root))
shop = root / "demo/shop.py"; cleared = []
import demo.shop  # the process started with the old code, before demo.reload existed
shop.write_text("NEW = 2\\n", encoding="utf-8")
try:
    from demo.shop import NEW
    raise SystemExit("the old module should still be in memory")
except ImportError:
    pass
from demo.reload import refresh
clear = lambda: cleared.append(1)
first = refresh(clear, root)
from demo.shop import NEW
assert NEW == 2 and len(cleared) == 1
kept = sys.modules["demo.shop"]
assert refresh(clear, root) == first and len(cleared) == 1 and sys.modules["demo.shop"] is kept  # nothing changed
(root / "demo/streamlit_app.py").write_text("x = 1\\n", encoding="utf-8")
assert refresh(clear, root) == first  # read again by Streamlit on every run
shop.write_text("NEW = 3\\n", encoding="utf-8")
from demo.reload import refresh
assert refresh(clear, root) != first and len(cleared) == 2
from demo.shop import NEW
assert NEW == 3
"""


def test_changed_files_replace_the_modules_in_memory(tmp_path):
    (tmp_path / "demo").mkdir()
    (tmp_path / "demo/__init__.py").write_text("", encoding="utf-8")
    (tmp_path / "demo/shop.py").write_text("OLD = 1\n", encoding="utf-8")
    (tmp_path / "demo/reload.py").write_bytes((ROOT / "demo/reload.py").read_bytes())
    done = subprocess.run([sys.executable, "-B", "-c", SCRIPT, str(tmp_path)], capture_output=True, text=True, cwd=tmp_path)
    assert done.returncode == 0, done.stderr
