import math, sys, os, dataclasses
from datetime import date
import numpy as np, pytest
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import markov, survival, demand, fan, skills_bbba as sb, allocate, controls as C
from wfp_data import STATES, FLOWS, ROLE_UNITS


# Markov
def test_rows_sum_to_one():
    P, n = markov.estimate_P(); assert np.allclose(P.sum(axis=1), 1)

def test_mle_is_counts_over_rows():
    P, n = markov.estimate_P(); assert P[0, 4] == pytest.approx(6 / 160)

def test_state_without_observations_raises():
    bad = {k: dict(v) for k, v in FLOWS.items()}; bad["platform_ops"] = {}
    with pytest.raises(ValueError):
        markov.estimate_P(bad)

def test_projection_conserves_people():
    P, _ = markov.estimate_P(); path, exits = markov.project([19, 14, 102, 0], P, 6)
    assert path[-1].sum() + exits.sum() == pytest.approx(135)

def test_fundamental_matrix_matches_geometric_for_single_state():
    P, _ = markov.estimate_P(); N, eq = markov.expected_quarters_remaining(P)
    assert eq[3] == pytest.approx(1 / (1 - P[3, 3]))     # platform_ops only feeds itself

def test_posterior_wider_for_small_rows():
    d = markov.posterior_draws(n=3000, rng=np.random.default_rng(1))
    w = lambda i: np.subtract(*np.percentile(d[:, i, 4], [95, 5]))
    assert w(3) > 3 * w(2)


# Survival
def test_km_beats_naive_under_censoring():
    t, e = survival.synthetic_spells(); km = survival.kaplan_meier(t, e)
    assert survival.km_leaver_share(km, 8) > survival.naive_leaver_share(t, e, 8)

def test_km_no_censoring_equals_empirical():
    t = np.array([1, 2, 2, 3, 5]); e = np.ones(5, int); km = survival.kaplan_meier(t, e)
    assert survival.km_leaver_share(km, 2) == pytest.approx(3 / 5)

def test_annual_to_quarterly_compounds_back():
    q = survival.annual_to_quarterly(0.15); assert 1 - (1 - q) ** 4 == pytest.approx(0.15)
    assert q > 0.15 / 4


# Demand and bridge
def test_capacity_formula():
    assert demand.fte_needed(330, 1.0) == pytest.approx(1.0)

def test_bad_shrinkage():
    with pytest.raises(ValueError):
        demand.fte_needed(100, 1, shrink=1.0)

def test_break_even_growth():
    a = 0.225; g = demand.volume_break_even("hr_admin")
    assert (1 + g) * (1 - a) == pytest.approx(1)

def test_bridge_clean_and_exception():
    assert demand.bridge()["exceptions"] == []
    b = dict(demand.BRIDGE); b["payroll_payees"] = 139
    assert ("payroll", 2) in demand.bridge(b)["exceptions"]


# Fan and Monte Carlo
def test_fan_end_counts_match_printed():
    for c, end in (("base", 131), ("plan", 120), ("high", 113)):
        assert fan.glide(c)["end"] == end

def test_fan_high_row_matches_printed_exactly():
    r = fan.glide("high")
    assert (r["end"], r["leavers"], r["redeployed"], r["at_risk"], r["hires"], r["carried"]) == (113, 20, 8, 0, 6, 15)

def test_fan_identity():
    for c in ("base", "plan", "high"):
        r = fan.glide(c); assert 135 - r["leavers"] - r["redeployed"] - r["at_risk"] + r["hires"] == r["end"]

def test_monte_carlo_reproducible_and_bounded():
    a, b = fan.monte_carlo(500, 7), fan.monte_carlo(500, 7)
    assert a["p_any_at_risk"] == b["p_any_at_risk"] and 0 <= a["p_any_at_risk"] <= 1
    lo, mid, hi = a["end_p10_p50_p90"]; assert lo <= mid <= hi

def test_monte_carlo_returns_no_people():
    m = fan.monte_carlo(200, 3); assert "employee" not in str(m).lower()


# Skills and BBBA
def test_supply_falls_without_hiring():
    sup = sb.skills_supply([19, 14, 102, 0]); assert sup["data_quality"][-1] < sup["data_quality"][0]

def test_claimed_automation_never_counts():
    o = dict(sb.OPTIONS["automate"], status="Claimed"); assert math.isinf(sb.option_cost("automate", o, 4))

def test_lead_time_excludes_option():
    assert math.isinf(sb.option_cost("build", sb.OPTIONS["build"], 1))

def test_borrow_cap_leaves_unfilled_when_urgent():
    plan, _ = sb.choose(4.0, 1); kinds = [p[0] for p in plan]
    assert kinds == ["borrow", "unfilled"] and plan[0][1] == pytest.approx(1.0)

def test_no_gap_no_plan():
    assert sb.choose(0, 4) == ([], 0.0)


# Allocation
def test_allocation_conserves_surplus():
    r = allocate.solve(seat_weeks=30)
    placed = {}
    for k, v in r["allocation"].items():
        placed[k.split("->")[0]] = placed.get(k.split("->")[0], 0) + v
    for role, s in allocate.SURPLUS.items():
        assert placed.get(role, 0) + r["at_risk"][role] == s

def test_allocation_respects_capacity():
    r = allocate.solve(seat_weeks=30); assert r["seat_weeks_used"] <= 30
    for v, cap in allocate.VACANCIES.items():
        assert sum(n for k, n in r["allocation"].items() if k.endswith("->" + v)) <= cap

def test_more_seats_never_more_risk():
    risks = [sum(allocate.solve(seat_weeks=w)["at_risk"].values()) for w in (21, 30, 33, 41, 60)]
    assert risks == sorted(risks, reverse=True)

def test_allocation_outputs_counts_only():
    r = allocate.solve(); assert all(isinstance(v, int) for v in r["allocation"].values())

def test_non_adjacent_pairs_unused():
    r = allocate.solve(seat_weeks=60); assert "hr_admin->facilities_other_div" not in r["allocation"]


# Controls
def _setup():
    panel = C.Principal("p", "human", {"selection_panel", "panel_chair"}, {"select"}, b"k1")
    hrd = C.Principal("h", "human", {"hr_director"}, set(), b"k2")
    cou = C.Principal("c", "human", {"employment_counsel"}, set(), b"k3")
    m = C.Method("v2", date(2028, 4, 24), {f"SC-{i}": "PASS" for i in range(1, 9)}, impact_table_reviewed=True)
    kw = dict(employee_ref="case-1", outcome="selected_for_redundancy", panel=("p", "q"), rationale="r",
              effective=date(2028, 7, 3), appeal_route="appeal manager")
    d = C.decide(panel, m, **kw)
    ap = [C.sign(panel, d.digest(), "panel_chair"), C.sign(hrd, d.digest(), "hr_director"), C.sign(cou, d.digest(), "employment_counsel")]
    disp = C.Dispatcher("tok", {"p": b"k1", "h": b"k2", "c": b"k3"})
    return panel, hrd, cou, m, kw, d, ap, disp

def test_registry_refuses_person_fields():
    with pytest.raises(C.BoundaryError):
        C.ToolRegistry().register("x", lambda: [], {"site", "retention_risk"}, "planning")

def test_registry_refuses_non_rolecount_output():
    reg = C.ToolRegistry(); reg.register("x", lambda: [{"employee_id": 1}], {"site"}, "planning")
    with pytest.raises(C.BoundaryError):
        reg.call(C.make_agent("a"), "x")

def test_agent_cannot_get_decide_scope():
    with pytest.raises(C.BoundaryError):
        C.grant(C.make_agent("a"), "dispatch")

def test_agent_cannot_decide():
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    a = C.make_agent("a"); a.scopes.add("select"); a.roles.add("selection_panel")   # even if mis-provisioned
    with pytest.raises(C.BoundaryError):
        C.decide(a, m, **kw)

def test_failing_or_unjustified_method_refused():
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    m2 = dataclasses.replace(m, checks={**m.checks, "SC-6": "WARN"})
    with pytest.raises(C.BoundaryError):
        C.decide(panel, m2, **kw)
    m3 = dataclasses.replace(m, impact_table_reviewed=False)
    with pytest.raises(C.BoundaryError):
        C.decide(panel, m3, **kw)

def test_decider_must_be_on_panel():
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    with pytest.raises(C.BoundaryError):
        C.decide(panel, m, **dict(kw, panel=("q", "r")))

def test_dispatch_ok():
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    assert disp.dispatch_notice("tok", d, ap, date(2028, 7, 1)) == d.digest()

@pytest.mark.parametrize("mut,why", [
    (lambda d, ap: ("bad", d, ap, date(2028, 7, 1)), "credential"),
    (lambda d, ap: ("tok", d, ap[:2], date(2028, 7, 1)), "missing"),
    (lambda d, ap: ("tok", dataclasses.replace(d, rationale="x"), ap, date(2028, 7, 1)), "different version"),
    (lambda d, ap: ("tok", d, ap, date(2028, 8, 1)), "legal floor"),
    (lambda d, ap: ("tok", d, [dict(ap[0], sig="0" * 64)] + ap[1:], date(2028, 7, 1)), "bad signature"),
    (lambda d, ap: ("tok", dataclasses.replace(d, appeal_route=""), [dict(a, digest=dataclasses.replace(d, appeal_route="").digest()) for a in ap], date(2028, 7, 1)), "signature"),
])
def test_dispatch_refusals(mut, why):
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    with pytest.raises(C.BoundaryError, match=why):
        disp.dispatch_notice(*mut(d, ap))
    assert disp.log[-1][0] == "REFUSED"

def test_one_person_two_roles_refused():
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    ap2 = [ap[0], C.sign(panel, d.digest(), "hr_director"), ap[2]]
    with pytest.raises(C.BoundaryError, match="more than one"):
        disp.dispatch_notice("tok", d, ap2, date(2028, 7, 1))

def test_agent_cannot_sign():
    with pytest.raises(C.BoundaryError):
        C.sign(C.make_agent("a"), "x", "hr_director")

def test_screen_catches_both_id_forms_names_and_fields():
    f = C.screen_output("HW-310003, 310009; Priya Shah; absence and rating", ["Priya Shah"])
    kinds = [k for k, _ in f]
    assert kinds.count("ID") == 2 and "NAME" in kinds and kinds.count("RESTRICTED") == 2

def test_screen_ignores_counts_and_agent_word():
    assert C.screen_output("Manchester 29 roles; 22.5% absorbed; agents draft; 120,000 dirhams") == []

def test_no_appeal_route_refused_even_when_properly_signed():
    panel, hrd, cou, m, kw, d, ap, disp = _setup()
    d0 = C.decide(panel, m, **dict(kw, appeal_route=""))
    ap0 = [C.sign(panel, d0.digest(), "panel_chair"), C.sign(hrd, d0.digest(), "hr_director"), C.sign(cou, d0.digest(), "employment_counsel")]
    with pytest.raises(C.BoundaryError, match="no appeal route"):
        disp.dispatch_notice("tok", d0, ap0, date(2028, 7, 1))
    assert disp.log[-1] == ("REFUSED", "case-1", "no appeal route stated")
