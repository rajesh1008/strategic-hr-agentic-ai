#!/usr/bin/env python3
"""Chapter 21 runner: Enterprise HR Data Platforms and Reference Architecture."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch13_reference_arch",
  "companion/ch13_hris_contract",
  "companion/ch13_34_platform_economics"
]
CHAPTER_TESTS = [
  "companion/ch13_hris_contract/test_hris_contract.py",
  "companion/ch13_hris_contract/test_protocol_sandbox.py",
  "companion/ch13_34_platform_economics/test_lab.py",
  "tests/test_ch13_reference_arch.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 21: Enterprise HR Data Platforms and Reference Architecture")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 21")
    args = parser.parse_args()

    print("Chapter 21: Enterprise HR Data Platforms and Reference Architecture")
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
