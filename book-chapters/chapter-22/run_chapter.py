#!/usr/bin/env python3
"""Chapter 22 runner: Agent Fabric, Context Engineering and Policy Engines."""
from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
CHAPTER_DIRS = [
  "chapters/ch03_agentic_systems",
  "chapters/ch15_guardrails",
  "companion/ch13_context_gate"
]
CHAPTER_TESTS = [
  "companion/ch13_context_gate/test_context_gate.py",
  "tests/test_ch03_agentic.py",
  "tests/test_ch15_guardrails.py"
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Chapter 22: Agent Fabric, Context Engineering and Policy Engines")
    parser.add_argument("--list", action="store_true", help="List code folders and tests for Chapter 22")
    args = parser.parse_args()

    print("Chapter 22: Agent Fabric, Context Engineering and Policy Engines")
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
