#!/usr/bin/env python3
"""Chapter 18 runner: Evaluation Engineering: From Unit Checks to Business Outcomes."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch20_eval_pyramid",
  "companion/ch20_eval_contract"
]
CHAPTER_TESTS = [
  "companion/ch20_eval_contract/test_eval_contract.py",
  "tests/test_ch20_eval_pyramid.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 18: Evaluation Engineering: From Unit Checks to Business Outcomes")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 18")
    args = parser.parse_args()

    print("Chapter 18: Evaluation Engineering: From Unit Checks to Business Outcomes")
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
