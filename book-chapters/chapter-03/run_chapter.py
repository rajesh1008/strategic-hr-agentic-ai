#!/usr/bin/env python3
"""Chapter 3 runner: HR Operating Models, Economics and Transformation Strategy."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch02_strategic_hr",
  "chapters/ch08_global_ops",
  "chapters/ch34_operating_model",
  "companion/ch08_24_service_roster",
  "companion/ch13_34_platform_economics",
  "companion/ch34_operating_model_economics"
]
CHAPTER_TESTS = [
  "companion/ch08_24_service_roster/test_service_roster.py",
  "companion/ch13_34_platform_economics/test_lab.py",
  "companion/ch34_operating_model_economics/tests/test_t34.py",
  "tests/test_ch02_econ.py",
  "tests/test_ch08_global_ops.py",
  "tests/test_ch34_operating_model.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 3: HR Operating Models, Economics and Transformation Strategy")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 3")
    args = parser.parse_args()

    print("Chapter 3: HR Operating Models, Economics and Transformation Strategy")
    print("Code folders:")
    for d in CHAPTER_DIRS:
        print(f"  - {d}")
    print("Test suites:")
    for t in CHAPTER_TESTS:
        print(f"  - {t}")

    if args.list:
        return 0
    if not CHAPTER_TESTS:
        print("No automated pytest files mapped directly; inspect the modules above.")
        return 0

    for t in CHAPTER_TESTS:
        print(f"\n>>> pytest -q {t}")
        res = subprocess.run([sys.executable, "-m", "pytest", "-q", t], cwd=REPO_ROOT)
        if res.returncode != 0:
            return res.returncode
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
