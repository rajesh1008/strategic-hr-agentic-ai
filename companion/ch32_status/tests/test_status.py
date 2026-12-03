import os, sys
from datetime import date
import pytest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "ch31_wfp"))
import rules as R, classify as C, agency as A, lifecycle as L, cost as K, orgdesign as O, status_data as D
import skills_bbba as BB


def review(i, on=None):
    e = D.ENGAGEMENTS[i]
    facts = C.attest(C.propose_facts(e["sow"]), "counsel", e["attest"], e["extra"])
    return C.status_review(e, facts, on or e["on"])

# rules
def test_register_clean():
    assert R.check_register() == []

def test_overlap_detected():
    bad = R.RULES + [R.Rule("US-FLSA-IC-2026", "US", "status", R.GUIDANCE, date(2027, 1, 1), None, "x")]
    assert any("overlapping" in p for p in R.check_register(bad))

def test_unknown_kind_detected():
    assert R.check_register([R.Rule("X", "US", "status", "opinion", date(2027, 1, 1), None, "x")])

def test_us_rule_switches_on_22_january_2027():
    ids = lambda d: [r.rid for r in R.applicable("US", "status", d) if r.kind != R.HYPOTHETICAL]
    assert ids(date(2027, 1, 21)) == ["US-FLSA-IC-2024"]
    assert ids(date(2027, 1, 22)) == ["US-FLSA-IC-2027"]

def test_no_record_before_read_date():
    assert [r for r in R.applicable("US", "status", date(2026, 6, 1)) if r.kind != R.HYPOTHETICAL] == []

def test_california_gets_federal_and_state():
    ids = {r.rid for r in R.applicable("US-CA", "status", date(2027, 3, 1))}
    assert {"US-FLSA-IC-2027", "US-CA-ABC"} <= ids

def test_germany_gets_eu_records_only_from_2_december_2026():
    assert "EU-PWD-PRESUMPTION" not in {r.rid for r in R.applicable("DE", "status", date(2026, 12, 1))}
    assert "EU-PWD-PRESUMPTION" in {r.rid for r in R.applicable("DE", "status", date(2026, 12, 2))}

# classification
def test_engine_never_records_status():
    for i in range(len(D.ENGAGEMENTS)):
        assert review(i)["status"] is None

def test_model_label_refused():
    assert any(p.startswith("REFUSE") for p in review(4)["problems"])

def test_label_field_refused():
    e = dict(D.ENGAGEMENTS[1], label="contractor")
    assert any(p.startswith("REFUSE") for p in C.status_review(e, {}, date(2027, 3, 1))["problems"])

def test_unattested_fact_flagged():
    pk = C.status_review(D.ENGAGEMENTS[1], {"exclusive": {"value": True, "attested_by": None}}, date(2027, 3, 1))
    assert "fact exclusive not attested" in pk["problems"]

def test_attest_needs_person():
    with pytest.raises(ValueError):
        C.attest([], "", {})

def test_proposer_negation_needs_person():
    props = C.propose_facts(D.ENGAGEMENTS[2]["sow"])
    assert any(p["fact"] == "can_substitute" and p["value"] is True for p in props)  # "No substitute" fools it
    facts = C.attest(props, "counsel", D.ENGAGEMENTS[2]["attest"])
    assert facts["can_substitute"]["value"] is False

def test_e1_high_and_abc_employee():
    pk = review(0)
    assert pk["misclassification_risk"] == "high"
    assert pk["indicators"]["US-CA-ABC"]["employee_unless_all_shown"] is True

def test_abc_all_shown_is_not_presumed_employee():
    e = {"id": "Z", "juris": "US-CA", "engaged_as": "contractor"}
    f = {k: {"value": v, "attested_by": "c"} for k, v in
         {"takes_our_instructions": False, "usual_course": False, "established_trade": True}.items()}
    assert C.status_review(e, f, date(2027, 3, 1))["indicators"]["US-CA-ABC"]["employee_unless_all_shown"] is False

def test_e2_low_with_core_note():
    pk = review(1)
    assert pk["misclassification_risk"] == "low" and "independent" in pk["core_note"]

def test_e4_germany_high():
    assert review(3)["misclassification_risk"] == "high"

# exemption and retro
def test_exemption_outcomes():
    r = {x["id"]: C.exemption_review(x, date(2027, 6, 1))["result"] for x in D.EXEMPT}
    assert r == {"X1": "exempt candidate", "X2": "non-exempt", "X3": "needs counsel"}

def test_exemption_threshold_boundary():
    x = {"id": "B", "weekly_salary": 684.0, "salary_basis": True, "duties": {"primary_duty_test": True, "attested_by": "p"}}
    assert C.exemption_review(x, date(2027, 6, 1))["result"] == "exempt candidate"
    x["weekly_salary"] = 683.99
    assert C.exemption_review(x, date(2027, 6, 1))["result"] == "non-exempt"

def test_exemption_never_plain_exempt():
    assert all(C.exemption_review(x, date(2027, 6, 1))["result"] != "exempt" for x in D.EXEMPT)

def test_retro_ledger_values():
    led = C.retro_ledger(D.X2_WEEKS, 16.0, 104, 26)
    assert led["estimate"] == 1392.0 and len(led["lines"]) == 13

def test_retro_lookback_excludes_old_weeks():
    led = C.retro_ledger([{"week": 1, "hours": 50}], 10.0, 104, 200)
    assert led["lines"] == []

def test_retro_half_time_when_paid_straight():
    led = C.retro_ledger([{"week": 1, "hours": 42, "paid_straight_time": True}], 10.0, 104, 1)
    assert led["estimate"] == 10.0

# agency clocks
def test_awr_results():
    got = {k: A.awr_clock(v)["complete_week"] for k, v in D.AWR.items()}
    assert got == {"A1 continuous": 12, "A2 four-week break": 16, "A3 seven-week break": 24,
                   "A4 ten weeks sick": 22, "A5 new role notified": 21}

def test_awr_six_week_break_carries_seven_resets():
    six = [(w, "work") for w in range(1, 6)] + [(w, "break:any") for w in range(6, 12)] + [(w, "work") for w in range(12, 30)]
    assert A.awr_clock(six)["complete_week"] == 18
    assert "reset" in str(A.awr_clock(D.AWR["A3 seven-week break"])["trace"])

def test_awr_sickness_over_28_resets():
    w = [(i, "work") for i in range(1, 4)] + [(i, "break:sickness") for i in range(4, 33)] + [(i, "work") for i in range(33, 60)]
    assert A.awr_clock(w)["complete_week"] == 44

def test_awr_unknown_state():
    with pytest.raises(ValueError):
        A.awr_clock([(1, "holiday?")])

def test_aueg_gap_rule():
    d1 = A.aueg_clock(D.AUEG["D1 gap 6 weeks"]); d2 = A.aueg_clock(D.AUEG["D2 gap 4 months"])
    assert d1["over_max"] and d1["max_end"] == date(2028, 7, 3)
    assert not d2["over_max"] and d2["counted_from"] == date(2028, 2, 1)

def test_aueg_gap_exactly_three_months_counts():
    a = [(date(2027, 1, 1), date(2027, 3, 31)), (date(2027, 6, 30), date(2027, 7, 31))]
    assert A.aueg_clock(a)["counted_from"] == date(2027, 1, 1)

def test_vote_after_more_than_three_months():
    assert not A.betrvg_vote(date(2027, 1, 4), date(2027, 4, 4)) and A.betrvg_vote(date(2027, 1, 4), date(2027, 4, 5))

def test_de_disguised_supply_flagged():
    r = A.before_assignment_de({"hartwell_instructs": True})
    assert any(x.startswith("DE-4") for x in r) and any(x.startswith("DE-1") for x in r)

def test_india_threshold_and_core():
    r = A.india_contract_labour(D.HYD)
    assert r[0].startswith("IN-1") and any("MS-1" in x and x.startswith("IN-2") for x in r)
    small = {"id": "s", "contracts": [{"id": "c", "activity": "security", "headcount": 49, "core": False}]}
    assert A.india_contract_labour(small) == []

def test_india_exception_recorded_still_asks_for_evidence():
    s = {"id": "s", "contracts": [{"id": "c", "activity": "engineering", "headcount": 10, "core": True, "sudden_increase": True}]}
    assert A.india_contract_labour(s)[0].startswith("IN-3")

# lifecycle and dispatcher
def _approved(juris="UK"):
    rec = {"id": "r", "juris": juris, "state": "requested"}
    L.move(rec, "status_reviewed", "C", "counsel", "pk")
    L.move(rec, "representatives_informed", "ER", "employee_relations", "s99-consent" if juris == "DE" else "pack")
    L.move(rec, "approved", "B", "budget_owner", "sig")
    return rec

def test_agent_cannot_move():
    with pytest.raises(PermissionError):
        L.move({"state": "requested"}, "status_reviewed", L.AGENT, "counsel", "pk")

def test_wrong_role_refused():
    with pytest.raises(PermissionError):
        L.move({"state": "requested"}, "status_reviewed", "B", "budget_owner", "pk")

def test_skip_state_refused():
    with pytest.raises(PermissionError):
        L.move({"state": "requested"}, "approved", "B", "budget_owner")

def test_dispatcher_binds_signature_to_record():
    keys = {"B": b"k"}; d = L.Dispatcher(b"own", keys); rec = _approved(); rec["equal_terms_from_week"] = 13
    sig = L.sign(keys["B"], "B", L.digest(rec))
    rec["weeks"] = 104  # changed after signing
    assert d.activate(rec, {"by": "B", "sig": sig}, date(2027, 3, 1), {}) == "REFUSE: approval not bound to this record"

def test_dispatcher_sends_when_all_hold():
    keys = {"B": b"k"}; d = L.Dispatcher(b"own", keys); rec = _approved(); rec["equal_terms_from_week"] = 13
    sig = L.sign(keys["B"], "B", L.digest(rec))
    assert d.activate(rec, {"by": "B", "sig": sig}, date(2027, 3, 1), {"awr_week": 12}) == "SENT"

def test_dispatcher_refuses_over_max():
    keys = {"B": b"k"}; d = L.Dispatcher(b"own", keys); rec = _approved("DE")
    sig = L.sign(keys["B"], "B", L.digest(rec))
    assert d.activate(rec, {"by": "B", "sig": sig}, date(2028, 8, 1), {"over_max": True}).startswith("REFUSE")

# cost
def test_ch31_borrow_reproduced():
    assert round(BB.option_cost("borrow", {"cost": 26000, "lead": 1, "p": 0.95}, 4), 2) == 27518.42

def test_awr_raises_borrow_above_buy():
    uk = K.uk_agency_cost(52, 362.3188, 410.0, 0.15, 0.20)
    assert uk["total"] == pytest.approx(28632.0, abs=0.01)
    assert BB.option_cost("borrow", {"cost": uk["total"], "lead": 1, "p": 0.95}, 4) > BB.option_cost("buy", BB.OPTIONS["buy"], 4)

def test_de_unfillable_months():
    assert K.de_agency_cost(24, 3000, 3450, 0.21, 0.18)["unfillable_months"] == 6

# organisation design
def test_spans_layers_and_layer_removal():
    pos = O.build_tree(D.SEED, D.UNITS)
    b = O.spans_layers(pos)["UK field"]; a = O.spans_layers(O.remove_layer(pos, "UK field", "area"))["UK field"]
    assert a["layers"] == b["layers"] - 1 and a["managers"] < b["managers"]

def test_rights_flags_agent_select():
    r = O.check_rights(D.RIGHTS)
    assert any("DR-2" in x for x in r) and len(r) == 2

def test_dependencies_suppress_and_refuse_metadata():
    res = [{"team": "a", "depends_on": ["b"]}] * 12 + [{"team": "c", "depends_on": ["a"]}] * 5
    out = O.team_dependencies(res)
    assert ("a", "b") in out["pairs_shown"] and out["teams_below_min"] == ["c"]
    with pytest.raises(ValueError):
        O.team_dependencies([{"team": "a", "depends_on": [], "sender": "x"}])

def test_triggers_size_threshold_uk():
    assert not any("s.188" in t[1] for t in O.triggers({"juris": "UK", "dismissals_proposed": 19}))
    assert any("s.188" in t[1] for t in O.triggers({"juris": "UK", "dismissals_proposed": 20}))

def test_triggers_de_threshold_20_voting():
    assert O.triggers({"juris": "DE", "voting_employees": 20, "kind": "organisation"}) == []
    assert O.triggers({"juris": "DE", "voting_employees": 21, "kind": "organisation"})

def test_nl_marked_unverified():
    assert O.triggers({"juris": "NL"})[0][2] == "unverified"
