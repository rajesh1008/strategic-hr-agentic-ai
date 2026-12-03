#!/usr/bin/env python3
"""Chapter 13 runner: India HR, Global Operations and Regional Labour Regimes."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch09_gulf_asia",
  "companion/ch29_india_reconcile",
  "companion/ch29_compliance_rules"
]
CHAPTER_TESTS = [
  "companion/ch29_india_reconcile/test_india_reconcile.py",
  "companion/ch29_india_reconcile/test_india_statutory_2026.py",
  "companion/ch29_compliance_rules/test_payroll_rules.py",
  "tests/test_ch09_gulf_asia.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 13: India HR, Global Operations and Regional Labour Regimes")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 13")
    args = parser.parse_args()

    print("Chapter 13: India HR, Global Operations and Regional Labour Regimes")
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
