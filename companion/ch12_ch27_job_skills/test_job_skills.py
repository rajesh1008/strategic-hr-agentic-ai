from datetime import date
import pytest
from jobarch import *
from skills import *

D08 = {"Payroll Specialist": {"skills": 150, "effort": 78, "responsibility": 126, "working_conditions": 58},
       "Logistics Coordinator": {"skills": 140, "effort": 74, "responsibility": 128, "working_conditions": 67},
       "Customer Escalations Analyst": {"skills": 138, "effort": 88, "responsibility": 120, "working_conditions": 59}}

def test_d08_totals_reproduce_table_8_5():
    assert {k: total(v) for k, v in D08.items()} == {"Payroll Specialist": 412, "Logistics Coordinator": 409, "Customer Escalations Analyst": 405}

def test_d08_old_scheme_puts_escalations_a_grade_down():
    rows = compare_schemes({"P": 404, "L": 401, "E": 361}, {"P": 412, "L": 409, "E": 405}, {})
    moved = [r["job"] for r in rows if r["moved"]]
    assert moved == ["E"] and len({r["new_grade"] for r in rows}) == 1

def test_equal_value_screen_within_two_percent():
    assert equal_value(412, 405) and not equal_value(404, 361) and equal_value(100, 98) and not equal_value(100, 97)

def test_total_requires_every_factor():
    with pytest.raises(ValueError): total({"skills": 1, "effort": 1, "responsibility": 1})

def test_degree_points_and_bounds():
    assert degree_points("skills", 6) == 350 and degree_points("working_conditions", 1) == 25
    with pytest.raises(ValueError): degree_points("skills", 7)

def test_panel_consensus_median_and_dispute():
    r = panel_consensus([{"skills": 3, "effort": 2, "responsibility": 2, "working_conditions": 2},
                         {"skills": 3, "effort": 3, "responsibility": 2, "working_conditions": 2},
                         {"skills": 2, "effort": 2, "responsibility": 2, "working_conditions": 4}])
    assert r["degrees"] == {"skills": 3, "effort": 2, "responsibility": 2, "working_conditions": 2}
    assert r["disputes"] == ["working_conditions"]

def test_grade_outside_structure_raises():
    with pytest.raises(ValueError): grade_for(520)

def test_architecture_validation_rules():
    jobs = [Job("A", "Analyst", "F", "P", "P3", 8, "v1"), Job("B", "analyst ", "F", "P", "P4", 9, "v1"),
            Job("C", "Lead", "F", "M", "P2", 8, ""), Job("D", "X", "F", "P", "P1", 9, "v1")]
    f = validate_architecture(jobs)
    assert any("B: same title" in x for x in f) and any("C: level P2 not on track M" in x for x in f)
    assert any("C: no approved" in x for x in f) and any("D: grade 9 outside" in x for x in f)
    assert validate_architecture([Job("A", "Analyst", "F", "P", "P3", 8, "v1")]) == []

def test_normalise_strips_boilerplate_and_separates_level():
    n = normalise_jd("Sr. HR Spec. Equal opportunity employer, all welcome")
    assert n["level_cues"] == ["P4"] and "human" in n["tokens"] and "specialist" in n["tokens"]
    assert "opportunity" not in n["tokens"] and "senior" not in n["tokens"]

def test_match_routes_by_threshold_and_margin():
    bm = {"A": normalise_jd("process payroll gross net deductions")["tokens"],
          "B": normalise_jd("coordinate shipments carriers warehouse")["tokens"]}
    assert match(normalise_jd("run payroll gross to net and deductions")["tokens"], bm)["route"] == "PROPOSE_TO_ANALYST"
    assert match(normalise_jd("team reports")["tokens"], bm)["route"] == "ANALYST_QUEUE"
    tie = {"A": ["payroll", "shipments"], "B": ["payroll", "shipments"]}
    assert match(["payroll", "shipments"], tie)["route"] == "ANALYST_QUEUE"     # no margin between candidates

def test_crosswalk_consistency_checks():
    good = dict(CROSSWALK["software developer"], nco_8digit="2512.0100")
    assert check_crosswalk(good) == []
    bad = dict(good, onet="15-1253.00", esco="2511.1", nco2015_unit="2511")
    f = check_crosswalk(bad)
    assert len(f) == 3

def test_crosswalk_flags_unverified_and_close():
    assert any("quality" in x for x in check_crosswalk(CROSSWALK["compensation and benefits specialist"]))
    assert all(any("eight-digit" in x for x in check_crosswalk(v)) for v in CROSSWALK.values())

T = date(2027, 11, 1)
def store():
    return Store({"a": {"label": "A", "pace": "stable", "esco_uri": None}, "f": {"label": "F", "pace": "fast", "esco_uri": None}})

def test_source_precedence_and_staleness():
    st = store()
    st.add(Evidence("p", "a", 2, "self_declared", "s1", date(2027, 1, 1)), "p")
    st.add(Evidence("p", "a", 3, "manager_confirmed", "m1", date(2026, 1, 1)), "m")
    assert current_level(st, "p", "a", T)["provenance"][0] == "manager_confirmed"
    st.add(Evidence("p", "f", 3, "self_declared", "s2", date(2025, 6, 1)), "p")   # fast pace: 24 months -> stale
    r = current_level(st, "p", "f", T)
    assert r["level"] is None and r["review"] == ["s2"]

def test_certification_expiry():
    st = store(); st.add(Evidence("p", "f", 3, "certification", "c1", date(2025, 1, 1), valid_until=date(2027, 10, 31)), "feed")
    assert current_level(st, "p", "f", date(2027, 10, 31))["level"] == 3
    assert current_level(st, "p", "f", T)["level"] is None

def test_add_validates():
    st = store()
    with pytest.raises(ValueError): st.add(Evidence("p", "a", 5, "self_declared", "x", T), "p")
    with pytest.raises(ValueError): st.add(Evidence("p", "zz", 1, "self_declared", "x", T), "p")
    with pytest.raises(ValueError): st.add(Evidence("p", "a", 1, "gossip", "x", T), "p")

def test_inference_never_counts_and_forbidden_sources_refused():
    st = store()
    e = infer(st, "p", "a", 3, [{"source": "project_record", "ref": "PRJ-1"}], T)
    assert e.status == "proposed" and current_level(st, "p", "a", T)["level"] is None
    assert infer(st, "p", "a", 3, [{"source": "keystrokes", "ref": "k"}], T).startswith("REFUSED")
    assert infer(st, "p", "a", 3, [{"source": "unknown_feed", "ref": "k"}], T).startswith("REFUSED")
    assert infer(st, "p", "a", 3, [], T).startswith("REFUSED")

def test_only_employee_can_respond_and_decline_suppresses():
    st = store(); e = infer(st, "p", "a", 3, [{"source": "job_history", "ref": "h"}], T)
    with pytest.raises(PermissionError): respond(st, e, "manager", "accept", T)
    respond(st, e, "p", "decline", T)
    assert infer(st, "p", "a", 3, [{"source": "job_history", "ref": "h"}], date(2028, 6, 1)).startswith("SUPPRESSED")
    assert isinstance(infer(st, "p", "a", 3, [{"source": "job_history", "ref": "h"}], date(2028, 11, 2)), Evidence)

def test_correction_records_employee_level():
    st = store(); e = infer(st, "p", "a", 4, [{"source": "completed_course", "ref": "c"}], T)
    new = respond(st, e, "p", "correct", T, level=2)
    assert new.source == "self_declared" and new.level == 2 and current_level(st, "p", "a", T)["level"] == 2
    with pytest.raises(ValueError): respond(st, new, "p", "accept", T)

def test_dispute_does_not_overwrite():
    st = store(); st.add(Evidence("p", "a", 2, "manager_confirmed", "m1", date(2027, 6, 1)), "m")
    ev = st.evidence[0]; r = dispute(st, ev, "p", "reason")
    assert r["status"] == "UNDER_REVIEW" and st.evidence[0].level == 2
    with pytest.raises(PermissionError): dispute(st, ev, "someone", "x")

def test_gaps_use_current_evidence_only():
    st = store(); st.add(Evidence("p", "a", 3, "assessment", "as", date(2027, 1, 1)), "ld")
    infer(st, "p", "f", 4, [{"source": "project_record", "ref": "r"}], T)
    g = gaps(st, "p", {"a": 3, "f": 2}, T)
    assert [x["skill"] for x in g] == ["f"] and g[0]["have"] is None
