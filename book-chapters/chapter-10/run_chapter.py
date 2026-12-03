#!/usr/bin/env python3
"""Chapter 10 runner: Enterprise Compensation Strategy, Pay Equity and Benefits."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch29_pay",
  "age-of-agentic-ai/ch09_the_pay_gap",
  "age-of-agentic-ai/ch10_people_who_left",
  "companion/ch29_comp_cycle"
]
CHAPTER_TESTS = [
  "companion/ch29_comp_cycle/test_comp_cycle.py",
  "companion/ch29_comp_cycle/test_cycle_ext.py",
  "tests/test_ch29_pay.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 10: Enterprise Compensation Strategy, Pay Equity and Benefits")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 10")
    args = parser.parse_args()

    print("Chapter 10: Enterprise Compensation Strategy, Pay Equity and Benefits")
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
