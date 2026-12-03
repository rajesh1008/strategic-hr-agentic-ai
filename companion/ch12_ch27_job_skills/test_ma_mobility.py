"""Isolated tests for the R34 additions (synthetic data)."""
from datetime import date
import pytest
from jobarch import normalise_jd
from skills import Store, Evidence
import ma_mobility as mm

BM = {"A": normalise_jd("process payroll calculate gross to net pay deductions reconcile payroll registers")["tokens"],
      "B": normalise_jd("coordinate shipments schedule carriers track deliveries transport documents")["tokens"]}
JOB = {"A": "KR-104", "B": "KR-210"}

def acq(i, desc, level="B3", grade="G7", title="Coordinator"):
    return {"id": i, "title": title, "level": level, "grade": grade, "incumbents": 3, "description": desc}

def test_clear_match_is_proposed_not_decided():
    r = mm.map_jobs([acq("X1", "schedule carriers, track deliveries and coordinate shipments")], BM, JOB)[0]
    assert r["status"] == "PROPOSED" and r["proposed_job"] == "KR-210" and r["proposed_level"] == "P3"

def test_unknown_level_and_weak_match_queue():
    r = mm.map_jobs([acq("X2", "classify goods under tariff codes", level="B9")], BM, JOB)[0]
    assert r["status"] == "ANALYST_QUEUE" and len(r["reasons"]) == 2 and r["proposed_job"] is None

def test_title_cue_conflict_queues():
    r = mm.map_jobs([acq("X3", "Senior coordinator: schedule carriers and track deliveries", title="Senior Coordinator")], BM, JOB)[0]
    assert r["status"] == "ANALYST_QUEUE" and "conflicts" in r["reasons"][0]

def test_many_to_one_across_grades_flagged():
    A = [acq("X1", "", grade="G7"), acq("X2", "", grade="G8")]
    rows = [{"acquired": "X1", "status": "PROPOSED", "proposed_job": "J", "proposed_level": "P3"},
            {"acquired": "X2", "status": "PROPOSED", "proposed_job": "J", "proposed_level": "P3"}]
    assert mm.conflicts(rows, A) == [{"target": ("J", "P3"), "acquired": ["X1", "X2"], "grades": ["G7", "G8"]}]

def test_pay_check_flags_only():
    rows = [{"acquired": "X1", "status": "PROPOSED", "proposed_level": "P3"}]
    pay = {"X1": [100.0, 200.0, 300.0]}
    assert mm.pay_check(rows, pay, {"P3": (150.0, 250.0)}) == [{"acquired": "X1", "level": "P3", "above_max": 1, "below_min": 1}]
    assert pay["X1"] == [100.0, 200.0, 300.0]

def test_skill_mapping_rules():
    ours = {"a": {"label": "Carrier scheduling", "esco_uri": None}, "b": {"label": "x", "esco_uri": "u:1"}}
    out = mm.map_skills([{"label": "y", "esco_uri": "u:1"}, {"label": "carrier-scheduling", "esco_uri": None}, {"label": "z"}], ours)
    assert [o["status"] for o in out] == ["MAPPED", "PROPOSED", "QUEUE"]

def store():
    st = Store({"s1": {"label": "s1", "pace": "stable", "esco_uri": None}, "s2": {"label": "s2", "pace": "fast", "esco_uri": None}})
    T = date(2027, 11, 1)
    st.add(Evidence("P1", "s1", 3, "assessment", "a", date(2027, 1, 1)), "x"); st.add(Evidence("P1", "s2", 3, "assessment", "b", date(2027, 1, 1)), "x")
    st.add(Evidence("P2", "s1", 3, "assessment", "c", date(2027, 1, 1)), "x"); st.add(Evidence("P2", "s2", 3, "assessment", "d", date(2023, 1, 1)), "x")
    st.add(Evidence("P3", "s1", 4, "assessment", "e", date(2027, 1, 1)), "x"); st.add(Evidence("P3", "s2", 4, "assessment", "f", date(2027, 1, 1)), "x")
    st.evidence.append(Evidence("P4", "s1", 4, "inferred", "g", date(2027, 1, 1), status="proposed"))
    return st, T

def test_only_opted_in_people_considered():
    st, T = store(); sl = mm.mobility_shortlist(st, ["P1", "P2", "P3", "P4"], {"s1": 3, "s2": 3}, {"P1": True, "P2": True, "P3": False, "P4": True}, T)
    assert "P3" not in [r["person"] for r in sl]

def test_stale_evidence_not_counted_but_listed_for_refresh():
    st, T = store(); sl = {r["person"]: r for r in mm.mobility_shortlist(st, ["P1", "P2"], {"s1": 3, "s2": 3}, {"P1": True, "P2": True}, T)}
    assert sl["P1"]["readiness"] == "ready now" and sl["P2"]["gaps"] == [("s2", None, 3)] and sl["P2"]["refresh"] == ["d"]

def test_inferred_skills_never_count():
    st, T = store(); sl = mm.mobility_shortlist(st, ["P4"], {"s1": 3}, {"P4": True}, T)
    assert sl[0]["gaps"] == [("s1", None, 3)]

def test_slate_requires_interim_cover_when_nobody_ready():
    s = mm.succession_slate([{"person": "P2", "readiness": "longer-term development"}])
    assert s["interim_cover_required"] and "talent panel" in s["decided_by"]

def test_readiness_bands():
    assert mm.readiness([]) == "ready now"
    assert mm.readiness([{"have": 2, "need": 3}]).startswith("ready with")
    assert mm.readiness([{"have": 1, "need": 3}]) == "longer-term development"

def test_nco_codes_format_and_flags():
    assert mm.check_nco(mm.NCO2015["payroll clerk"], "4313") == []
    assert "more than one candidate: analyst must choose" in mm.check_nco(mm.NCO2015["software developer"], "2512")
    assert any("residual" in f for f in mm.check_nco(mm.NCO2015["compensation and benefits specialist"], "2423"))
    assert mm.check_nco({"candidates": [("4313.01", "x")]}, "4313")[0].endswith("eight-digit form")
