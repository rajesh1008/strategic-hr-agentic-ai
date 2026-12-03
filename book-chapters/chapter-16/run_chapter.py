#!/usr/bin/env python3
"""Chapter 16 runner: Organisation Design, Contingent Work, Global Mobility and Worker Voice."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch32_voice",
  "companion/ch32_status",
  "companion/ch26_28_32_ex"
]
CHAPTER_TESTS = [
  "companion/ch32_status/tests/test_status.py",
  "companion/ch26_28_32_ex/tests/test_ex.py",
  "tests/test_ch32_voice.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 16: Organisation Design, Contingent Work, Global Mobility and Worker Voice")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 16")
    args = parser.parse_args()

    print("Chapter 16: Organisation Design, Contingent Work, Global Mobility and Worker Voice")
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
