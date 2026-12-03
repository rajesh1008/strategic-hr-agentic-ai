#!/usr/bin/env python3
"""Chapter 6 runner: Job Architecture, Job Evaluation and Occupational Classification."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch12_data_readiness",
  "age-of-agentic-ai/ch08_defend_this_salary",
  "companion/ch12_ch27_job_skills",
  "companion/ch12_catalogue_publish"
]
CHAPTER_TESTS = [
  "companion/ch12_ch27_job_skills/test_job_skills.py",
  "companion/ch12_ch27_job_skills/test_ma_mobility.py",
  "companion/ch12_catalogue_publish/test_catalogue_publish.py",
  "tests/test_ch12_data_readiness.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 6: Job Architecture, Job Evaluation and Occupational Classification")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 6")
    args = parser.parse_args()

    print("Chapter 6: Job Architecture, Job Evaluation and Occupational Classification")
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
