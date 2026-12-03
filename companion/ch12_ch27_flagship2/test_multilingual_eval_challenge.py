"""Tests for R66 distinct multilingual skills evaluation and evidence-state distinction."""

import pytest
from multilingual_eval_challenge import grant_proficiency_state, run_benchmark


def test_multilingual_benchmark_abstain_gate_rejects_all_unknowns():
    res = run_benchmark()
    assert res["dataset_label"] == "author_labelled_synthetic_evaluation"
    assert res["independent_field_validation"] is False
    by_m = {m["method"]: m for m in res["methods"]}
    hyb = by_m["hybrid_svd_margin_abstain"]
    assert hyb["unsafe_unknown_proposals"] == 0
    assert hyb["unknown_rejection_rate"] == 1.0
    assert hyb["precision"] == 1.0
    assert hyb["recall_known"] >= 0.85


def test_course_completion_never_grants_demonstrated_competence():
    c = grant_proficiency_state("course_completed", assessor_signed=True)
    assert c["resulting_state"] == "LEARNING_COMPLETED_ONLY"
    assert c["eligible_for_critical_role_slating"] is False

    inf = grant_proficiency_state("inferred_from_project", assessor_signed=False)
    assert inf["resulting_state"] == "INFERRED_UNVERIFIED"
    assert inf["eligible_for_critical_role_slating"] is False

    pend = grant_proficiency_state("panel_demonstrated", assessor_signed=False)
    assert pend["resulting_state"] == "PENDING_ASSESSOR_SIGNOFF"
    assert pend["eligible_for_critical_role_slating"] is False

    ok = grant_proficiency_state("panel_demonstrated", assessor_signed=True)
    assert ok["resulting_state"] == "DEMONSTRATED_COMPETENCE"
    assert ok["eligible_for_critical_role_slating"] is True
