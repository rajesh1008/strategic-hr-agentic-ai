"""Isolated cold-start worker process for R65 five-store coordinated recovery.

Invoked with `python -I cold_worker.py <restored_dir>`. Retains ZERO in-memory objects
from the pre-backup live process; reconstructs all five SQLite connections, key registry,
source authority registry, and recipient gate strictly from restored on-disk files.
"""

from __future__ import annotations

from pathlib import Path
import json
import sqlite3
import sys

from cryptography.hazmat.primitives.asymmetric.ed25519 import (
    Ed25519PrivateKey,
    Ed25519PublicKey,
)

COMP_ROOT = Path(__file__).resolve().parents[1]
for rel in (
    "ch35_coordinated_recovery",
    "ch35_recipient_fence",
    "ch35_delivery_fence",
    "ch35_flagship6",
    "ch35_release_lab",
    "ch13_hris_contract",
    "ch17_signed_provenance",
    "ch13_context_gate",
    "ch17_grounded_retrieval",
):
    p = str(COMP_ROOT / rel)
    if p not in sys.path:
        sys.path.insert(0, p)

import hris_contract as hris
import signed_policy as policy
import context_gate as cg
import fence as r62
import recipient as r63
import capstone as r61
import release_lab as r50
import integrated_recovery as ir


def load_cold_runtime(restore_dir: Path):
    restore_dir = Path(restore_dir)
    manifest = json.loads((restore_dir / "manifest.json").read_bytes())
    cfg = json.loads((restore_dir / "cold_config.json").read_bytes())

    # Reconstruct HRIS mirror strictly from restored hris.db
    mirror = hris.Mirror(restore_dir / "hris.db", "A", "workday")

    # Reconstruct Policy Boundary strictly from restored policy.db + public keys
    author_pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg["policy_author_public_hex"]))
    reviewer_pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg["policy_reviewer_public_hex"]))
    issuer_priv = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(cfg["issuer_private_hex"]))
    boundary = policy.Boundary(restore_dir / "policy.db", author_pub, reviewer_pub, issuer_priv.public_key())

    # Build minimal ReadService wrapper bound ONLY to restored DBs (never re-initialising!)
    svc = object.__new__(r61.ReadService)
    svc.mirror = mirror
    svc.boundary = boundary
    svc.issuer = issuer_priv
    svc.grant = cg.Grant("lab-sts", "hr-policy", "hr-reader", "E1", "A", "employee-self-service", "policy:read", 3, 1100)

    # Reconstruct Fence strictly from restored fence.db
    fact_key1 = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg["fact_key1_public_hex"]))
    f = r62.Fence(
        restore_dir / "fence.db",
        svc,
        fact_key1,
        cfg["fact_evidence1"],
        bytes.fromhex(cfg["fact_sig1_hex"]),
    )

    # Reconstruct RecipientGate strictly from restored DBs + key config
    fact_key2 = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg["fact_key2_public_hex"]))
    recipient_pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg["recipient_public_hex"]))
    env_signer = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(cfg["envelope_signer_private_hex"]))
    gate = r63.RecipientGate(
        f,
        fact_key2,
        cfg["fact_claim2"],
        bytes.fromhex(cfg["fact_sig2_hex"]),
        recipient_pub,
        env_signer,
    )

    # Reconstruct Release Controller & Review Dispatcher strictly from restored DBs
    rollout = r50.Rollout(restore_dir / "release.db")
    review_pub = Ed25519PublicKey.from_public_bytes(bytes.fromhex(cfg["review_approver_public_hex"]))
    dispatcher = r61.LocalReviewDispatcher(restore_dir / "review_dispatch.db", review_pub)

    # Reconstruct KeyRegistry & SourceAuthorityRegistry strictly from restored files
    keys = ir.KeyRegistry.from_public(manifest["key_version_references"])
    source_reg = ir.SourceAuthorityRegistry.from_state(cfg["source_registry_state"], keys)

    # Verify restored epoch/fingerprint match manifest on cold boot
    if f.epoch() != manifest["logical_epoch"] or f.fingerprint() != manifest["fingerprint"]:
        raise ir.Block("cold boot epoch/fingerprint mismatch")

    return {
        "service": svc,
        "fence": f,
        "gate": gate,
        "rollout": rollout,
        "dispatcher": dispatcher,
        "source_registry": source_reg,
        "manifest": manifest,
    }


def handle_command(rt: dict, cmd: dict) -> dict:
    kind = cmd.get("cmd")
    if kind == "dispatch":
        msg = cmd["message"]
        now = cmd.get("now", 1000)
        res = rt["gate"].dispatch(msg, now=now)
        if "answer" in res:
            verdict = rt["source_registry"].evaluate(
                tenant="A",
                jurisdiction="GB",
                policy_group="field",
                clause_key="annual leave",
                proposed_answer=res["answer"],
                now=now,
            )
            if verdict["decision"] != "ADMIT":
                return {"state": "ABSTAIN_AND_ESCALATE", "verdict": verdict}
            res["source_provenance"] = {
                "source_refs": verdict["source_refs"],
                "trust_domains": verdict["trust_domains"],
                "synthetic_operator_independence": False,
            }
        return res

    if kind == "status":
        outbox = rt["fence"].db.execute(
            "SELECT proposal_id, state FROM review_outbox ORDER BY outbox_id"
        ).fetchall()
        rel = rt["rollout"].state()
        return {
            "cold_boot": True,
            "epoch": rt["fence"].epoch(),
            "release_generation": rel[0],
            "release_stable": rel[1],
            "dispatch_receipt_count": rt["dispatcher"].count(),
            "outbox": [{"proposal_id": pid, "state": st} for pid, st in outbox],
        }

    if kind == "replay_review_dispatch":
        pid = cmd["proposal_id"]
        now = cmd.get("now", 1000)
        row = rt["fence"].db.execute(
            "SELECT proposal_json, approval_json, approval_sig_hex, state FROM review_outbox WHERE proposal_id=?",
            (pid,),
        ).fetchone()
        if not row:
            return {"state": "REFUSED", "reason": "missing_outbox"}
        proposal = json.loads(row[0])
        approval = json.loads(row[1])
        sig = bytes.fromhex(row[2])
        receipt = rt["dispatcher"].dispatch(proposal, approval, sig, now=now)
        return {
            "state": "IDEMPOTENT_OK",
            "receipt": receipt,
            "dispatch_receipt_count": rt["dispatcher"].count(),
        }

    return {"state": "REFUSED", "reason": "closed_command"}


def main() -> None:
    restore_dir = Path(sys.argv[1])
    rt = load_cold_runtime(restore_dir)
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line:
                continue
            try:
                cmd = json.loads(line)
                out = handle_command(rt, cmd)
            except Exception as exc:
                out = {"state": "REFUSED", "error": str(exc)}
            print(json.dumps(out), flush=True)
    finally:
        rt["fence"].close()
        rt["service"].close()
        rt["rollout"].close()
        rt["dispatcher"].db.close()


if __name__ == "__main__":
    main()
