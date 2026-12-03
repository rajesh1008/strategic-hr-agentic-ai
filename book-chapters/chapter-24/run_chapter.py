#!/usr/bin/env python3
"""Chapter 24 runner: Governed Retrieval, Model Gateways and Source Provenance."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch17_surface_brain",
  "companion/ch17_grounded_retrieval",
  "companion/ch17_signed_provenance"
]
CHAPTER_TESTS = [
  "companion/ch17_grounded_retrieval/test_hr_agentops.py",
  "companion/ch17_grounded_retrieval/test_hr_retrieval.py",
  "companion/ch17_signed_provenance/test_signed_policy.py",
  "tests/test_ch17_surface_brain.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 24: Governed Retrieval, Model Gateways and Source Provenance")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 24")
    args = parser.parse_args()

    print("Chapter 24: Governed Retrieval, Model Gateways and Source Provenance")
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
