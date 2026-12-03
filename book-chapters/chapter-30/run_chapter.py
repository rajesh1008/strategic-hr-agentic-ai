#!/usr/bin/env python3
"""Chapter 30 runner: Executive Assurance, Human-Capital Reporting and the Six-Month Board Plan."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch36_table",
  "age-of-agentic-ai/ch15_month_six",
  "companion/ch36_board_story"
]
CHAPTER_TESTS = [
  "companion/ch36_board_story/tests/test_t36.py",
  "tests/test_ch36_table.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 30: Executive Assurance, Human-Capital Reporting and the Six-Month Board Plan")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 30")
    args = parser.parse_args()

    print("Chapter 30: Executive Assurance, Human-Capital Reporting and the Six-Month Board Plan")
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
