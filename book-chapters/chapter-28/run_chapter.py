#!/usr/bin/env python3
"""Chapter 28 runner: AgentOps, Observability, Incidents and Continuous Monitoring."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch23_monitoring",
  "age-of-agentic-ai/ch12_year_two",
  "companion/ch35_programme_resilience"
]
CHAPTER_TESTS = [
  "companion/ch35_programme_resilience/tests/test_t35.py",
  "tests/test_ch23_monitoring.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 28: AgentOps, Observability, Incidents and Continuous Monitoring")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 28")
    args = parser.parse_args()

    print("Chapter 28: AgentOps, Observability, Incidents and Continuous Monitoring")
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
