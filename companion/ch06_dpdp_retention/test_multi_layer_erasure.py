"""Tests for R66 Multi-Layer DPDP Erasure, Rule 8(3) Log Separation, Restore-Time
Erasure Obligations, and Retained Undeclared-Replica Negative Regression."""

from multi_layer_erasure import MultiLayerDPDPEstate


def test_legal_hold_blocks_erasure():
    est = MultiLayerDPDPEstate()
    est.ingest_synthetic_subject("E-HOLD", {"name": "Synthetic Hold", "city": "Bengaluru"})
    est.place_legal_hold("E-HOLD")
    res = est.execute_erasure("E-HOLD", "2027-06-01T00:00:00Z")
    assert res["status"] == "BLOCKED_LEGAL_HOLD"
    assert "E-HOLD" in est.stores["source_db"]
    assert "E-HOLD" in est.stores["vector_store"]


def test_missing_processor_receipt_leaves_erasure_pending():
    est = MultiLayerDPDPEstate()
    est.ingest_synthetic_subject("E-PROC", {"name": "Synthetic Proc"})
    res = est.execute_erasure("E-PROC", "2027-06-01T00:00:00Z")
    assert res["status"] == "PENDING_PROCESSOR_OR_RESIDUE"
    assert res["processor_receipt_verified"] is False


def test_complete_multi_layer_erasure_and_restore_time_purge():
    est = MultiLayerDPDPEstate()
    est.ingest_synthetic_subject("E-KEEP", {"name": "Active Employee"})
    est.ingest_synthetic_subject("E-DEL", {"name": "Erased Employee"})
    est.issue_processor_receipt("E-DEL", "2027-06-01T00:00:00Z")

    res = est.execute_erasure("E-DEL", "2027-06-01T00:00:00Z")
    assert res["status"] == "LOCAL_DECLARED_ERASURE_COMPLETE"
    assert res["backup_restore_obligation_registered"] is True
    assert res["rule_8_3_pseudonymous_log_retained"] is True
    assert res["processor_receipt_verified"] is True
    assert res["declared_residue"] == []
    assert res["complete_erasure_certified"] is False

    # Restore from older immutable backup MUST NOT resurrect E-DEL
    rest = est.restore_from_backup_with_obligations()
    assert rest["restored_subjects"] == ["E-KEEP"]
    assert rest["purged_on_restore"] == ["E-DEL"]
    assert "E-DEL" not in est.stores["source_db"]


def test_retained_negative_regression_undeclared_shadow_replica():
    """Preserves R59 negative gate (NEG-R59-01): local declared erasure reports complete
    while an undeclared shadow replica still holds the subject's synthetic record."""
    est = MultiLayerDPDPEstate()
    est.ingest_synthetic_subject("E-SHADOW", {"name": "Shadow Subject"}, replicate_to_undeclared=True)
    est.issue_processor_receipt("E-SHADOW", "2027-06-01T00:00:00Z")
    res = est.execute_erasure("E-SHADOW", "2027-06-01T00:00:00Z")
    assert res["status"] == "LOCAL_DECLARED_ERASURE_COMPLETE"

    audit = est.independent_discovery_audit("E-SHADOW")
    assert audit["undeclared_replica_residue_found"] is True
    assert audit["privacy_acceptance_gate"] == "FAIL"
