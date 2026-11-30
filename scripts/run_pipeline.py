"""Run the protocol v1.5 notebooks in order (training happens here).

    python scripts/run_pipeline.py --check           # only verify environment, protocol, data, disk, memory
    python scripts/run_pipeline.py --list            # show the steps
    python scripts/run_pipeline.py                   # validation only: 05 → 09, then 11
    python scripts/run_pipeline.py --from 08         # resume at a step
    python scripts/run_pipeline.py --test            # 10 rehearsal, then 10 on test (once per frozen configuration)

Notebooks 01-04 are not run: the 30-minute data did not change and every notebook verifies it by SHA-256.
Outputs go to reports/v1.5 and models/v1.5; earlier results are left untouched. Progress is appended to
reports/v1.5/progress.log. The run stops at the first failing notebook.
"""
from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VALIDATION_STEPS = ["05", "06", "07", "08", "09", "11"]
TEST_STEPS = ["10:validation", "10:test"]
MIN_FREE_GB = 3.0
COMFORTABLE_RAM_GB = 4.0


def preflight(test: bool) -> bool:
    """Everything that would otherwise stop the run hours later. Reads hashes of the data, trains nothing."""
    import shutil

    sys.path.insert(0, str(ROOT / "src"))
    try:
        import lightgbm  # noqa: F401
        import nbclient  # noqa: F401
        import psutil
        import torch  # noqa: F401

        from rr.pipeline import load_protocol, verify_data

        protocol = load_protocol(ROOT)
        splits = ("train", "validation", "test") if test else ("train", "validation")
        files = verify_data(ROOT, splits=splits)
    except Exception as error:
        print(f"KHÔNG ĐẠT: {error}")
        print("Chạy bằng Python của .venv và kiểm tra protocol / dữ liệu.")
        return False
    disk = shutil.disk_usage(ROOT).free / 2**30
    memory = psutil.virtual_memory().available / 2**30
    print(f"protocol v{protocol['version']} | {len(files)} tệp dữ liệu khớp SHA-256 | ổ đĩa trống {disk:.1f} GB | "
          f"RAM trống {memory:.1f} GB")
    if disk < MIN_FREE_GB:
        print(f"KHÔNG ĐẠT: cần ít nhất {MIN_FREE_GB} GB ổ đĩa trống.")
        return False
    if memory < COMFORTABLE_RAM_GB:
        print(f"CẢNH BÁO: RAM trống dưới {COMFORTABLE_RAM_GB:.0f} GB, nên đóng trình duyệt / ứng dụng khác.")
    return True


def run_notebook(step: str) -> None:
    import nbformat
    from nbclient import NotebookClient

    number, _, split = step.partition(":")
    if split:
        os.environ["RR_FINAL_SPLIT"] = split
    path = next((ROOT / "notebooks").glob(f"{number}_*.ipynb"))
    notebook = nbformat.read(path, as_version=4)
    client = NotebookClient(notebook, timeout=None, kernel_name="python3",
                            resources={"metadata": {"path": str(path.parent)}})
    try:
        client.execute()
    finally:  # keep the outputs (also of a failed cell); the git filter strips them on commit
        nbformat.write(notebook, path)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--from", dest="start", help="first step to run, e.g. 08")
    parser.add_argument("--test", action="store_true", help="run notebook 10 (rehearsal, then test) instead")
    parser.add_argument("--list", action="store_true", help="only show the steps")
    parser.add_argument("--check", action="store_true", help="only run the checks before training")
    args = parser.parse_args()

    steps = TEST_STEPS if args.test else VALIDATION_STEPS
    if args.start:
        matches = [i for i, s in enumerate(steps) if s.startswith(args.start)]
        if not matches:
            parser.error(f"--from phải là một trong {steps}")
        steps = steps[matches[0]:]
    print("Các bước:", ", ".join(steps))
    if args.list:
        return 0

    if not preflight(args.test):
        return 1
    if args.check:
        return 0
    log = ROOT / "reports/v1.5/progress.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    os.environ["RR_PROGRESS_LOG"] = str(log)
    print(f"Theo dõi tiến độ từng epoch/cấu hình trong {log.relative_to(ROOT)}")
    for step in steps:
        start = time.time()
        print(f"[{time.strftime('%H:%M')}] chạy {step} …", flush=True)
        try:
            run_notebook(step)
        except Exception as error:
            print(f"LỖI ở bước {step} sau {(time.time() - start) / 60:.0f} phút:\n{str(error)[-3000:]}")
            return 1
        print(f"[{time.strftime('%H:%M')}] xong {step} ({(time.time() - start) / 60:.0f} phút)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
