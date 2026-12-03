#!/usr/bin/env python3
"""Chapter 8 runner: Talent Acquisition, Assessment and Internal Mobility."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch24_candidate_path",
  "age-of-agentic-ai/ch05_46_days",
  "companion/ch08_24_service_roster"
]
CHAPTER_TESTS = [
  "companion/ch08_24_service_roster/test_service_roster.py",
  "tests/test_ch24_candidate_path.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 8: Talent Acquisition, Assessment and Internal Mobility")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 8")
    args = parser.parse_args()

    print("Chapter 8: Talent Acquisition, Assessment and Internal Mobility")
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
