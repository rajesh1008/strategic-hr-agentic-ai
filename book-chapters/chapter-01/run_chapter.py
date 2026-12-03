#!/usr/bin/env python3
"""Chapter 1 runner: Strategic HR in the Age of Agentic AI."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch00_sample",
  "chapters/ch01_moved_too_fast"
]
CHAPTER_TESTS = [
  "tests/test_ch01_moved_too_fast.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 1: Strategic HR in the Age of Agentic AI")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 1")
    args = parser.parse_args()

    print("Chapter 1: Strategic HR in the Age of Agentic AI")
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
