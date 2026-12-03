#!/usr/bin/env python3
"""Chapter 17 runner: People Analytics, Causal Inference, Uplift and Decision Science."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch28_people_analytics",
  "companion/ch28_31_quant_lab",
  "companion/ch28_31_causal_measurement"
]
CHAPTER_TESTS = [
  "companion/ch28_31_quant_lab/test_advanced_quant_extensions.py",
  "companion/ch28_31_quant_lab/test_quant_lab.py",
  "companion/ch28_31_causal_measurement/test_lab.py",
  "tests/test_ch28_people_analytics.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 17: People Analytics, Causal Inference, Uplift and Decision Science")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 17")
    args = parser.parse_args()

    print("Chapter 17: People Analytics, Causal Inference, Uplift and Decision Science")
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
