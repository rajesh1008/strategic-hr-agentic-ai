#!/usr/bin/env python3
"""Execute every companion laboratory test file in clean isolated subprocesses,
recording exact test counts, pass/fail/error/skip status, runtime, and raw output."""

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

PROJ = Path(__file__).resolve().parents[1]
COMP = PROJ / "companion"
PY = sys.executable
REPORTS = PROJ / "reports"


def main():
    test_files = sorted(COMP.rglob("test_*.py"))
    results = []
    total_passed = 0
    total_failed = 0
    total_errors = 0
    total_skipped = 0

    t0_all = time.time()
    for tf in test_files:
        # Determine lab root (direct child dir of companion/)
        rel = tf.relative_to(COMP)
        lab = rel.parts[0]
        lab_dir = COMP / lab
        env = os.environ.copy()
        # Add both companion root and lab_dir to PYTHONPATH for cross-lab imports
        env["PYTHONPATH"] = f"{COMP}:{lab_dir}"
        t0 = time.time()
        proc = subprocess.run(
            [PY, "-m", "pytest", "-q", str(tf)],
            cwd=str(lab_dir),
            env=env,
            capture_output=True,
            text=True,
            timeout=120,
        )
        dt = round(time.time() - t0, 3)
        out = proc.stdout + ("\n" + proc.stderr if proc.stderr else "")
        m_pass = re.search(r"(\d+)\s+passed", out)
        m_fail = re.search(r"(\d+)\s+failed", out)
        m_err = re.search(r"(\d+)\s+error", out)
        m_skip = re.search(r"(\d+)\s+skipped", out)
        p = int(m_pass.group(1)) if m_pass else 0
        f = int(m_fail.group(1)) if m_fail else 0
        e = int(m_err.group(1)) if m_err else 0
        s = int(m_skip.group(1)) if m_skip else 0
        total_passed += p
        total_failed += f
        total_errors += e
        total_skipped += s
        status = "PASS" if proc.returncode == 0 else "FAIL"
        print(f"[{status:4s}] {str(rel):58s} | pass={p:3d} fail={f:2d} err={e:2d} skip={s:2d} | {dt:5.2f}s", flush=True)
        results.append({
            "lab": lab,
            "test_file": str(rel),
            "returncode": proc.returncode,
            "status": status,
            "passed": p,
            "failed": f,
            "errors": e,
            "skipped": s,
            "seconds": dt,
            "tail": out.strip()[-500:],
        })

    summary = {
        "checkpoint_baseline": "R64",
        "python": PY,
        "executed_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_test_files": len(test_files),
        "files_passed": sum(1 for r in results if r["status"] == "PASS"),
        "files_failed": sum(1 for r in results if r["status"] != "PASS"),
        "total_passed": total_passed,
        "total_failed": total_failed,
        "total_errors": total_errors,
        "total_skipped": total_skipped,
        "total_seconds": round(time.time() - t0_all, 2),
        "disjoint_isolated_shards": True,
        "results": results,
    }
    (PROJ / "TEST_INVENTORY.json").write_text(json.dumps(summary, indent=2))
    print("\n=== FULL COMPANION BASELINE SUMMARY ===")
    print(json.dumps({k: v for k, v in summary.items() if k != "results"}, indent=2))


if __name__ == "__main__":
    main()
