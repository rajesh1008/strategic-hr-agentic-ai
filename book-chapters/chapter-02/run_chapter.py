#!/usr/bin/env python3
"""Chapter 2 runner: The CHRO’s AI Decision Framework."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch04_claim_ledger",
  "age-of-agentic-ai/ch01_which_case",
  "age-of-agentic-ai/ch02_twenty_one_ideas"
]
CHAPTER_TESTS = [
  "tests/test_ch04_claim_ledger.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 2: The CHRO’s AI Decision Framework")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 2")
    args = parser.parse_args()

    print("Chapter 2: The CHRO’s AI Decision Framework")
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
