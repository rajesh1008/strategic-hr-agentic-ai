#!/usr/bin/env python3
"""Chapter 15 runner: Employee Relations, Investigations, Safety and Responsible Workforce Design."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch30_relations",
  "companion/ch26_28_32_ex"
]
CHAPTER_TESTS = [
  "companion/ch26_28_32_ex/tests/test_ex.py",
  "tests/test_ch30_relations.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 15: Employee Relations, Investigations, Safety and Responsible Workforce Design")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 15")
    args = parser.parse_args()

    print("Chapter 15: Employee Relations, Investigations, Safety and Responsible Workforce Design")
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
