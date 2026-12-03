#!/usr/bin/env python3
"""Chapter 12 runner: Employment Classification, Discrimination Law and Global Compliance."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch05_jurisdiction_map",
  "chapters/ch07_adverse_impact",
  "companion/ch29_compliance_rules",
  "companion/ch32_status"
]
CHAPTER_TESTS = [
  "companion/ch29_compliance_rules/test_payroll_rules.py",
  "companion/ch32_status/tests/test_status.py",
  "tests/test_ch05_law.py",
  "tests/test_ch07_impact.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 12: Employment Classification, Discrimination Law and Global Compliance")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 12")
    args = parser.parse_args()

    print("Chapter 12: Employment Classification, Discrimination Law and Global Compliance")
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
