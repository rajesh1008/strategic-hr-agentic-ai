#!/usr/bin/env python3
"""Chapter 7 runner: Enterprise Skills Intelligence and Knowledge Architecture."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch27_skills",
  "age-of-agentic-ai/ch06_overlooked_for_promotion",
  "companion/ch12_ch27_flagship2",
  "companion/ch27_31_inclusion_market"
]
CHAPTER_TESTS = [
  "companion/ch12_ch27_flagship2/test_flagship_skills.py",
  "companion/ch12_ch27_flagship2/test_multilingual_eval_challenge.py",
  "companion/ch27_31_inclusion_market/test_lab.py",
  "companion/ch27_31_inclusion_market/test_privacy_release_guard.py",
  "tests/test_ch27_skills.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 7: Enterprise Skills Intelligence and Knowledge Architecture")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 7")
    args = parser.parse_args()

    print("Chapter 7: Enterprise Skills Intelligence and Knowledge Architecture")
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
