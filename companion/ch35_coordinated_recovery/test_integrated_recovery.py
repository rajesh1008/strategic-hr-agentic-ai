"""Comprehensive R65 test suite covering Priority A (5-store coordinated cold-start
recovery + all 15+ failure injections + key rotation/revocation) and Priority B
(Independent Source Authority Registry, trust-domain separation, provenance-aware
abstention, supersession/revocation, escalation, and retained negative regressions).
"""

from __future__ import annotations

from pathlib import Path
import json
import shutil
import sqlite3
import pytest
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from integrated_recovery import (
    Block,
    FIVE_STORES,
    IntegratedFiveStoreLab,
    KeyRegistry,
    MonotonicWitnessLog,
    SourceAuthorityRecord,
    SourceAuthorityRegistry,
    backup_five_stores,
    canonical,
    run_cold_worker_commands,
    sha256_bytes,
    verify_and_restore_five_stores,
)
import recipient as r63
import recovery as r64
import release_lab as r50


@pytest.fixture
def env(tmp_path: Path):
    lab = IntegratedFiveStoreLab(tmp_path / "live")
    witness = MonotonicWitnessLog(tmp_path / "external_witness.jsonl")
    yield lab, witness, tmp_path
    lab.close()


def _req(lab: IntegratedFiveStoreLab, op: str, rid: str = "req-1", q: str = "annual leave"):
    return r63.request(lab.recipient_priv, op, rid=rid, q=q)


# ---------------------------------------------------------------------------
# Priority A: Real Cold-Start Subprocess Recovery & Outbox / Ledger Reconciliation
# ---------------------------------------------------------------------------

def test_cold_start_five_store_recovery_and_outbox_ack_recovery(env):
    lab, witness, tmp = env
    # Stage + accept req-1, stage req-2 (pending), enqueue two review outbox items
    assert lab.gate.dispatch(_req(lab, "stage", "req-1"))["state"] == "staged"
    assert lab.gate.dispatch(_req(lab, "accept", "req-1"))["answer"] == "24 days [L2]"
    assert lab.gate.dispatch(_req(lab, "stage", "req-2"))["state"] == "staged"

    lab.enqueue_review("rev-acked", "ev-1")
    lab.dispatch_outbox_item("rev-acked", drop_ack=False)
    lab.enqueue_review("rev-lost-ack", "ev-2")
    lab.dispatch_outbox_item("rev-lost-ack", drop_ack=True)  # simulated lost ack!
    lab.enqueue_review("rev-pending", "ev-3")

    b = backup_five_stores(lab, tmp / "set1", witness, sequence=1)
    assert b["sequence"] == 1

    res = verify_and_restore_five_stores(
        tmp / "set1", tmp / "restored1", lab.keys, witness, expected_release_stable=lab.pin1
    )
    assert res["consumed_count"] == 1
    assert res["pending_count"] == 1
    assert {"proposal_id": "rev-lost-ack", "action": "ack_recovered_idempotently"} in res["outbox_reconciliation"]
    assert {"proposal_id": "rev-pending", "action": "pending_preserved"} in res["outbox_reconciliation"]

    # Real cold-start subprocess: zero shared memory with live process!
    outputs = run_cold_worker_commands(
        tmp / "restored1",
        [
            {"cmd": "status"},
            {"cmd": "dispatch", "message": _req(lab, "accept", "req-1")},  # consumed replay -> REFUSED
            {"cmd": "dispatch", "message": _req(lab, "accept", "req-2")},  # pending -> 24 days [L2]
            {"cmd": "replay_review_dispatch", "proposal_id": "rev-lost-ack"},  # idempotent, count stays 2
        ],
    )
    assert outputs[0]["cold_boot"] is True
    assert outputs[0]["dispatch_receipt_count"] == 2
    assert {"proposal_id": "rev-lost-ack", "state": "acknowledged"} in outputs[0]["outbox"]
    assert outputs[1] == {"state": "REFUSED"}
    assert outputs[2]["answer"] == "24 days [L2]"
    assert outputs[2]["source_provenance"]["synthetic_operator_independence"] is False
    assert outputs[3]["state"] == "IDEMPOTENT_OK"
    assert outputs[3]["dispatch_receipt_count"] == 2


# ---------------------------------------------------------------------------
# Priority A: All 15+ Mandatory Failure Injections
# ---------------------------------------------------------------------------

@pytest.mark.parametrize("store_name", FIVE_STORES)
def test_inject_missing_store(env, store_name):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set", witness, 1)
    (tmp / "set" / f"{store_name}.db").unlink()
    with pytest.raises(Block, match="inventory"):
        verify_and_restore_five_stores(tmp / "set", tmp / "out", lab.keys, witness)


def test_inject_unexpected_store(env):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set", witness, 1)
    (tmp / "set" / "rogue.db").write_bytes(b"rogue")
    with pytest.raises(Block, match="inventory"):
        verify_and_restore_five_stores(tmp / "set", tmp / "out", lab.keys, witness)


@pytest.mark.parametrize("store_name", FIVE_STORES)
def test_inject_corrupt_backup(env, store_name):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set", witness, 1)
    with (tmp / "set" / f"{store_name}.db").open("ab") as f:
        f.write(b"CORRUPT")
    with pytest.raises(Block, match="hash mismatch"):
        verify_and_restore_five_stores(tmp / "set", tmp / "out", lab.keys, witness)


def test_inject_stale_backup_blocked_by_monotonic_witness(env):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set1", witness, 1)
    lab.gate.dispatch(_req(lab, "stage", "req-1"))
    backup_five_stores(lab, tmp / "set2", witness, 2)
    with pytest.raises(Block, match="stale or forked"):
        verify_and_restore_five_stores(tmp / "set1", tmp / "out", lab.keys, witness)


def test_inject_incorrect_and_revoked_backup_key_and_key_rotation(env):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set1", witness, 1)
    # Wrong key registry
    wrong_keys = KeyRegistry()
    wrong_keys.register("backup-signer", 1, "backup-coordinator", "domain-ops", Ed25519PrivateKey.generate().public_key())
    with pytest.raises(Block, match="invalid signature"):
        verify_and_restore_five_stores(tmp / "set1", tmp / "out_wrong", wrong_keys, witness)

    # Rotate to v2: old v1 becomes rotated (inactive), new v2 backup succeeds
    new_ref = lab.rotate_backup_key()
    assert new_ref == "backup-signer:v2"
    backup_five_stores(lab, tmp / "set2", witness, 2)
    res = verify_and_restore_five_stores(tmp / "set2", tmp / "out_v2", lab.keys, witness)
    assert res["sequence"] == 2

    # Revoke v2 -> restore now blocked
    lab.keys.revoke("backup-signer:v2")
    with pytest.raises(Block, match="inactive"):
        verify_and_restore_five_stores(tmp / "set2", tmp / "out_revoked", lab.keys, witness)


def test_inject_schema_mismatch(env):
    lab, witness, tmp = env
    lab.fence.db.execute("UPDATE schema_meta SET schema_version='fence-outbox-sqlite-v99' WHERE store='fence'")
    backup_five_stores(lab, tmp / "set", witness, 1)
    with pytest.raises(Block, match="schema version mismatch"):
        verify_and_restore_five_stores(tmp / "set", tmp / "out", lab.keys, witness)


def test_inject_partial_commit_dirty_epoch_blocks_backup(env):
    lab, witness, tmp = env
    lab.fence.db.execute("UPDATE fence SET dirty=1")
    with pytest.raises(Block):
        backup_five_stores(lab, tmp / "set", witness, 1)


def test_inject_duplicate_dispatch_conflicting_digest_blocked(env):
    lab, witness, tmp = env
    lab.enqueue_review("rev-1", "ev-1")
    lab.dispatch_outbox_item("rev-1")
    # Same ID with different evidence digest MUST fail with receipt collision
    p_bad = {"id": "rev-1", "tenant": "A", "action": "open-human-review", "evidence": "ev-TAMPERED"}
    ap_bad = {"role": "privacy-reviewer", "digest": r63.digest(p_bad), "expires": 1200}
    sig_bad = lab.review_signer.sign(canonical(ap_bad))
    with pytest.raises(Block, match="receipt collision"):
        lab.dispatcher.dispatch(p_bad, ap_bad, sig_bad, now=1000)


def test_inject_restored_revoked_signer_remains_refused_on_cold_boot(env):
    lab, witness, tmp = env
    lab.fence.mutate(lambda: lab.service.boundary.revoke("reviewer"))
    backup_five_stores(lab, tmp / "set", witness, 1)
    verify_and_restore_five_stores(tmp / "set", tmp / "out", lab.keys, witness)
    out = run_cold_worker_commands(tmp / "out", [{"cmd": "dispatch", "message": _req(lab, "stage", "r-rev")}])
    assert out[0] == {"state": "REFUSED"}


def test_inject_mismatched_release_version(env):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set", witness, 1)
    with pytest.raises(Block, match="mismatched release version"):
        verify_and_restore_five_stores(
            tmp / "set", tmp / "out", lab.keys, witness, expected_release_stable="0" * 64
        )


def test_inject_orphan_outbox_record_blocks_backup(env):
    lab, witness, tmp = env
    lab.enqueue_review("rev-orphan", "ev-orphan")
    # Mark outbox dispatched_unacked WITHOUT writing to review_dispatch.db
    with lab.fence.tx():
        lab.fence.db.execute("UPDATE review_outbox SET state='dispatched_unacked' WHERE proposal_id='rev-orphan'")
    with pytest.raises(Block, match="orphan outbox record"):
        backup_five_stores(lab, tmp / "set", witness, 1)


def test_inject_ledger_rollback_between_stores(env):
    lab, witness, tmp = env
    backup_five_stores(lab, tmp / "set1", witness, 1)
    lab.enqueue_review("rev-2", "ev-2")
    lab.dispatch_outbox_item("rev-2")
    backup_five_stores(lab, tmp / "set2", witness, 2)
    # Substitute older review_dispatch.db from set1 into set2 -> caught by hash mismatch
    shutil.copyfile(tmp / "set1" / "review_dispatch.db", tmp / "set2" / "review_dispatch.db")
    with pytest.raises(Block, match="hash mismatch"):
        verify_and_restore_five_stores(tmp / "set2", tmp / "out", lab.keys, witness)


def test_retained_negative_regression_witness_rollback_permits_replay(env):
    """RETAINED NEGATIVE SECURITY REGRESSION (NEG-R64-01):
    If both the backup set AND the local external witness file are restored to an older
    point together, a previously consumed request replays as accepted.
    A passing test here proves the failure is faithfully reproduced; security acceptance
    remains FAIL without an independent remote monotonic witness.
    """
    lab, witness, tmp = env
    assert lab.gate.dispatch(_req(lab, "stage", "req-once"))["state"] == "staged"
    backup_five_stores(lab, tmp / "set1", witness, 1)
    # Snapshot the local witness file at sequence 1
    shutil.copyfile(witness.path, tmp / "witness_old.jsonl")
    # Now consume req-once and advance to sequence 2
    assert lab.gate.dispatch(_req(lab, "accept", "req-once"))["answer"] == "24 days [L2]"
    backup_five_stores(lab, tmp / "set2", witness, 2)

    # Current witness blocks set1
    with pytest.raises(Block, match="stale or forked"):
        verify_and_restore_five_stores(tmp / "set1", tmp / "blocked_old", lab.keys, witness)

    # Rolled-back witness + set1 admits replay on cold boot (retained FAIL gate!)
    old_witness = MonotonicWitnessLog(tmp / "witness_old.jsonl")
    verify_and_restore_five_stores(tmp / "set1", tmp / "rolled_back", lab.keys, old_witness)
    out = run_cold_worker_commands(
        tmp / "rolled_back",
        [{"cmd": "dispatch", "message": _req(lab, "accept", "req-once")}],
    )
    assert out[0]["answer"] == "24 days [L2]"  # Retained security failure!


# ---------------------------------------------------------------------------
# Priority B: Independent Source Authority Registry & Provenance-Aware Abstention
# ---------------------------------------------------------------------------

def _make_record(doc_text: str, val: str, version: int = 1, effective_to: int = 1200, supersedes: str | None = None):
    return SourceAuthorityRecord(
        source_id="uk-field-leave",
        version=version,
        trust_domain="domain-hr-policy",
        authority_name="Hartwell UK Policy Handbook (Synthetic)",
        document_uri=f"synthetic://hartwell/policies/uk-field-leave-v{version}",
        primary_document_text=doc_text,
        primary_document_sha256=sha256_bytes(doc_text.encode("utf-8")),
        extraction_rule_version="clause-grammar-v1",
        extracted_clause_key="annual leave",
        extracted_value=val,
        tenant="A",
        jurisdiction="GB",
        policy_group="field",
        effective_from=900,
        effective_to=effective_to,
        acquired_at=985,
        reviewer_id="counsel-uk-1",
        reviewer_trust_domain="domain-employment-legal",
        supersedes=supersedes,
    )


def test_source_registry_trust_domain_separation_enforced():
    keys = KeyRegistry()
    k1 = Ed25519PrivateKey.generate()
    k2 = Ed25519PrivateKey.generate()
    keys.register("owner", 1, "source-owner", "same-domain", k1.public_key())
    keys.register("reviewer", 1, "source-reviewer", "same-domain", k2.public_key())
    reg = SourceAuthorityRegistry(keys)
    rec = SourceAuthorityRecord(
        source_id="s1",
        version=1,
        trust_domain="same-domain",
        authority_name="Same",
        document_uri="synthetic://same",
        primary_document_text=r64.DOC,
        primary_document_sha256=sha256_bytes(r64.DOC.encode("utf-8")),
        extraction_rule_version="clause-grammar-v1",
        extracted_clause_key="annual leave",
        extracted_value="24 days [L2]",
        tenant="A",
        jurisdiction="GB",
        policy_group="field",
        effective_from=900,
        effective_to=1200,
        acquired_at=985,
        reviewer_id="r1",
        reviewer_trust_domain="same-domain",
    )
    with pytest.raises(Block, match="share trust domain"):
        reg.admit(rec, "owner:v1", k1.sign(canonical(rec.payload())), "reviewer:v1", k2.sign(canonical(rec.payload())))


def test_source_registry_conflict_abstention_supersession_and_revocation(env):
    lab, _, _ = env
    reg = lab.source_registry

    # 1. Valid proposal admitted (with explicit synthetic_operator_independence=False)
    ok = reg.evaluate("A", "GB", "field", "annual leave", "24 days [L2]", now=1000)
    assert ok["decision"] == "ADMIT"
    assert ok["synthetic_operator_independence"] is False
    assert ok["production_authorised"] is False

    # 2. Disagreement with source of record -> ABSTAIN_AND_ESCALATE
    bad = reg.evaluate("A", "GB", "field", "annual leave", "999 days [L2]", now=1000)
    assert bad["decision"] == "ABSTAIN_AND_ESCALATE"
    assert bad["reason"] == "proposed_answer_disagrees_with_source_of_record"
    assert bad["escalate_to"] == "uk-employment-policy-owner"

    # 3. Conflicting concurrent source record -> ABSTAIN_AND_ESCALATE
    doc26 = r64.DOC.replace("24", "26")
    rec_conflict = SourceAuthorityRecord(
        source_id="uk-field-leave-alt",
        version=1,
        trust_domain="domain-hr-policy",
        authority_name="Conflicting Addendum",
        document_uri="synthetic://hartwell/policies/alt-v1",
        primary_document_text=doc26,
        primary_document_sha256=sha256_bytes(doc26.encode("utf-8")),
        extraction_rule_version="clause-grammar-v1",
        extracted_clause_key="annual leave",
        extracted_value="26 days [L2]",
        tenant="A",
        jurisdiction="GB",
        policy_group="field",
        effective_from=900,
        effective_to=1200,
        acquired_at=990,
        reviewer_id="counsel-uk-1",
        reviewer_trust_domain="domain-employment-legal",
    )
    alt_ref = reg.admit(
        rec_conflict,
        "policy-owner:v1",
        lab.source_owner_priv.sign(canonical(rec_conflict.payload())),
        "legal-reviewer:v1",
        lab.source_reviewer_priv.sign(canonical(rec_conflict.payload())),
    )
    conflict = reg.evaluate("A", "GB", "field", "annual leave", "24 days [L2]", now=1000)
    assert conflict["decision"] == "ABSTAIN_AND_ESCALATE"
    assert conflict["reason"] == "source_authority_conflict"

    # 4. Revoke conflicting record -> returns to ADMIT
    reg.revoke_source(alt_ref)
    assert reg.evaluate("A", "GB", "field", "annual leave", "24 days [L2]", now=1000)["decision"] == "ADMIT"

    # 5. Supersede v1 with v2 (25 days) -> old 24 days now abstains; 25 days admitted
    doc25 = r64.DOC.replace("24", "25")
    rec_v2 = _make_record(doc25, "25 days [L2]", version=2, supersedes="uk-field-leave:v1")
    reg.admit(
        rec_v2,
        "policy-owner:v1",
        lab.source_owner_priv.sign(canonical(rec_v2.payload())),
        "legal-reviewer:v1",
        lab.source_reviewer_priv.sign(canonical(rec_v2.payload())),
    )
    assert reg.evaluate("A", "GB", "field", "annual leave", "24 days [L2]", now=1000)["decision"] == "ABSTAIN_AND_ESCALATE"
    assert reg.evaluate("A", "GB", "field", "annual leave", "25 days [L2]", now=1000)["decision"] == "ADMIT"

    # 6. Freshness expiry -> abstains after effective_to
    expired = reg.evaluate("A", "GB", "field", "annual leave", "25 days [L2]", now=1200)
    assert expired["decision"] == "ABSTAIN_AND_ESCALATE"
    assert expired["reason"] == "no_active_valid_provenance_record"


def test_retained_negative_regression_colluding_operator_all_domains_compromised(tmp_path: Path):
    """RETAINED NEGATIVE SECURITY REGRESSION (NEG-R64-01):
    Even with trust-domain labels in software, if one compromised fixture operator
    controls every synthetic key across all domains, a false 999-day record still passes
    local verification. Honest reporting keeps production_authorised=False.
    """
    poison_lab = IntegratedFiveStoreLab(tmp_path / "poison", poison=True)
    witness = MonotonicWitnessLog(tmp_path / "w.jsonl")
    try:
        # Both fact authorities also collude on 999
        poison_lab.fence.evidence["facts"]["leave"] = "999 days [L2]"
        poison_lab.fence.sig = poison_lab.fact_key1.sign(canonical(poison_lab.fence.evidence))
        poison_lab.gate.second_claim["facts"]["leave"] = "999 days [L2]"
        poison_lab.gate.second_sig = poison_lab.fact_key2.sign(canonical(poison_lab.gate.second_claim))

        assert poison_lab.gate.dispatch(_req(poison_lab, "stage", "p1"))["state"] == "staged"
        backup_five_stores(poison_lab, tmp_path / "pset", witness, 1)
        verify_and_restore_five_stores(tmp_path / "pset", tmp_path / "prest", poison_lab.keys, witness)
        out = run_cold_worker_commands(
            tmp_path / "prest",
            [{"cmd": "dispatch", "message": _req(poison_lab, "accept", "p1")}],
        )
        assert out[0]["answer"] == "999 days [L2]"  # Retained colluding-operator failure!
        assert out[0]["source_provenance"]["synthetic_operator_independence"] is False
    finally:
        poison_lab.close()
