#!/usr/bin/env python3
"""Chapter 4 runner: Discovering, Prioritising and Measuring AI Value."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch10_diagnose",
  "chapters/ch11_automate_keep",
  "age-of-agentic-ai/ch03_549_hours"
]
CHAPTER_TESTS = [
  "tests/test_ch10_diagnose.py",
  "tests/test_ch11_line.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 4: Discovering, Prioritising and Measuring AI Value")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 4")
    args = parser.parse_args()

    print("Chapter 4: Discovering, Prioritising and Measuring AI Value")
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
