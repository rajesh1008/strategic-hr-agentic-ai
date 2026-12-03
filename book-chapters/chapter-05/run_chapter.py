#!/usr/bin/env python3
"""Chapter 5 runner: Workforce Planning, Labour-Market Intelligence and Capacity."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch31_restructuring",
  "age-of-agentic-ai/ch04_seats_and_people",
  "companion/ch31_wfp",
  "companion/ch31_33_flagship3"
]
CHAPTER_TESTS = [
  "companion/ch31_wfp/tests/test_wfp.py",
  "companion/ch31_33_flagship3/test_workforce.py",
  "tests/test_ch31_restructuring.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 5: Workforce Planning, Labour-Market Intelligence and Capacity")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 5")
    args = parser.parse_args()

    print("Chapter 5: Workforce Planning, Labour-Market Intelligence and Capacity")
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
