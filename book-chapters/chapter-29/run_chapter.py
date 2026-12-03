#!/usr/bin/env python3
"""Chapter 29 runner: Enterprise Programme Delivery, Resilience, Cold-Start Recovery and Flagship Capstone."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch35_program",
  "companion/ch35_coordinated_recovery",
  "companion/ch35_flagship6",
  "companion/ch35_programme_resilience",
  "companion/ch35_release_lab",
  "companion/ch35_delivery_fence",
  "companion/ch35_recipient_fence",
  "companion/ch35_aims_assurance"
]
CHAPTER_TESTS = [
  "companion/ch35_coordinated_recovery/test_integrated_recovery.py",
  "companion/ch35_coordinated_recovery/test_recovery.py",
  "companion/ch35_flagship6/test_capstone.py",
  "companion/ch35_programme_resilience/tests/test_t35.py",
  "companion/ch35_release_lab/test_release_lab.py",
  "companion/ch35_delivery_fence/test_fence.py",
  "companion/ch35_recipient_fence/test_recipient.py",
  "companion/ch35_aims_assurance/test_aims_assurance.py",
  "tests/test_ch35_program.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 29: Enterprise Programme Delivery, Resilience, Cold-Start Recovery and Flagship Capstone")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 29")
    args = parser.parse_args()

    print("Chapter 29: Enterprise Programme Delivery, Resilience, Cold-Start Recovery and Flagship Capstone")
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
