#!/usr/bin/env python3
"""Chapter 23 runner: Identity, Data Boundaries, Build-or-Buy and Enterprise Integration."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch18_boundaries",
  "chapters/ch19_build_buy",
  "companion/ch13_context_gate",
  "companion/ch13_hris_contract"
]
CHAPTER_TESTS = [
  "companion/ch13_context_gate/test_context_gate.py",
  "companion/ch13_hris_contract/test_hris_contract.py",
  "companion/ch13_hris_contract/test_protocol_sandbox.py",
  "tests/test_ch18_boundaries.py",
  "tests/test_ch19_build_buy.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 23: Identity, Data Boundaries, Build-or-Buy and Enterprise Integration")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 23")
    args = parser.parse_args()

    print("Chapter 23: Identity, Data Boundaries, Build-or-Buy and Enterprise Integration")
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
