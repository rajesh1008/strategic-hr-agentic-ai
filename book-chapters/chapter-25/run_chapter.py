#!/usr/bin/env python3
"""Chapter 25 runner: Durable Workflows, Human Approval and Controlled Execution."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch14_controlled_actions",
  "chapters/ch16_routing",
  "age-of-agentic-ai/ch13_still_checking",
  "companion/ch35_delivery_fence",
  "companion/ch35_recipient_fence"
]
CHAPTER_TESTS = [
  "companion/ch35_delivery_fence/test_fence.py",
  "companion/ch35_recipient_fence/test_recipient.py",
  "tests/test_ch14_controlled_actions.py",
  "tests/test_ch16_routing.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 25: Durable Workflows, Human Approval and Controlled Execution")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 25")
    args = parser.parse_args()

    print("Chapter 25: Durable Workflows, Human Approval and Controlled Execution")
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
