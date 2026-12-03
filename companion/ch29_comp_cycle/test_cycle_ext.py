from datetime import date
from decimal import Decimal as D
import pytest
from cycle_ext import *

P = {10: D(88000), 25: D(97500), 50: D(112000), 75: D(126000), 90: D(141000)}

def test_interpolate_midpoint_and_edges():
    assert interpolate(P, 50) == D(112000)
    assert interpolate(P, 60) == D(112000) + D(14000) * D("0.4")
    assert interpolate(P, 10) == D(88000) and interpolate(P, 90) == D(141000)

def test_interpolate_refuses_extrapolation_and_nonmonotonic():
    with pytest.raises(ValueError): interpolate(P, 95)
    with pytest.raises(ValueError): interpolate({25: D(100), 50: D(90)}, 30)

def test_market_position_inverse_and_bands():
    assert market_position(D(112000), P) == 50.0
    assert market_position(D(80000), P) == "below P10" and market_position(D(150000), P) == "above P90"
    assert abs(market_position(interpolate(P, 60), P) - 60) < 0.05

def test_ageing_and_geo_keep_version():
    a = age_points(P, D("0.034"), 12)
    assert money(a[50]) == D("115808.00")
    g = geo_adjust(a, D("1.08"), "GEO-T")
    assert g["table"] == "GEO-T" and money(g["points"][50]) == money(a[50] * D("1.08"))
    with pytest.raises(ValueError): geo_adjust(a, D("3"), "GEO-T")

def test_metric_payout_curve():
    args = (D(940), D(1000), D(1080))
    assert metric_payout(D(939), *args) == 0
    assert metric_payout(D(940), *args) == 50
    assert metric_payout(D(1000), *args) == 100
    assert metric_payout(D(1080), *args) == 200 and metric_payout(D(2000), *args) == 200
    with pytest.raises(ValueError): metric_payout(D(1), D(5), D(5), D(9))

def test_pool_gate_and_weights():
    m = [{"name": "x", "weight": D(1), "threshold": D(1), "target": D(2), "max": D(3), "actual": D(2)}]
    assert pool_funding(m)["funding_pct"] == 100
    assert pool_funding(m, {"actual": D(1), "minimum": D(2)})["funding_pct"] == 0
    with pytest.raises(ValueError): pool_funding([{**m[0], "weight": D("0.9")}])

PLAN = {"id": "AIP", "entry_cutoff": date(2028, 10, 1), "pay_date": date(2029, 3, 15)}
def test_eligibility_rules():
    assert eligibility({"plan": "AIP", "hire_date": date(2028, 10, 1)}, PLAN)[0]
    assert not eligibility({"plan": "AIP", "hire_date": date(2028, 10, 2)}, PLAN)[0]
    assert eligibility({"plan": "AIP", "hire_date": date(2020, 1, 1), "leave_date": date(2028, 6, 1), "leaver_reason": "redundancy"}, PLAN)[0]
    assert not eligibility({"plan": "AIP", "hire_date": date(2020, 1, 1), "leave_date": date(2029, 3, 14), "leaver_reason": "resignation"}, PLAN)[0]
    assert not eligibility({"plan": "OTHER", "hire_date": date(2020, 1, 1)}, PLAN)[0]

Y0, Y1 = date(2028, 1, 1), date(2028, 12, 31)
def test_proration_full_split_leave_and_overlap():
    full = [dict(start=Y0, end=Y1, salary=D(100000), target_pct=D(10), fte=D(1))]
    assert prorated_target(full, Y0, Y1) == D("10000.00")
    half = [dict(start=Y0, end=date(2028, 7, 1), salary=D(100000), target_pct=D(10), fte=D(1), paid=False),
            dict(start=date(2028, 7, 2), end=Y1, salary=D(100000), target_pct=D(10), fte=D(1))]
    assert prorated_target(half, Y0, Y1) == D("5000.00")   # 2028 is a leap year: 183 + 183 days
    with pytest.raises(ValueError):
        prorated_target(full + [dict(start=date(2028, 6, 1), end=Y1, salary=D(1), target_pct=D(1), fte=D(1))], Y0, Y1)

def test_awards_cap_scale_and_cents_exact():
    ppl = [{"id": str(i), "target": D("1000.01") + i, "rating": r} for i, r in enumerate([5, 5, 5, 4, 4, 3, 1])]
    a = awards(ppl, D("100.37"))
    assert a["scale"] < 1 and a["paid"] == a["pool"]          # exact to the cent, no overshoot
    assert a["awards"]["6"] == 0
    b = awards([{"id": str(i), "target": D(1000), "rating": r} for i, r in enumerate([3, 2, 1])], D(100))
    assert b["scale"] == 1 and b["paid"] <= b["pool"]
    with pytest.raises(ValueError): awards([{"id": "x", "target": D(1), "rating": 6}], D(100))

def test_awards_no_scaling_when_under_pool():
    a = awards([{"id": "a", "target": D(1000), "rating": 3}], D(100))
    assert a["scale"] == 1 and a["awards"]["a"] == D("1000.00")

E = {"id": "X1", "currency": "USD", "old_salary": D(104000), "new_salary": D(107900), "bonus": D("12846.11"),
     "pension_er": D(4316), "benefits_er": D(11240), "readback_id": "RB", "batch_id": "MB", "bonus_run": "AIP",
     "pension_file": "PRV", "benefits_id": "BEN"}
def test_statement_sources_and_totals():
    st = statement(E)
    assert st["increase_pct"] == D("3.8") and st["total_cash_and_benefits"] == D("136302.11")
    assert all(src for _, _, src in st["lines"])

def test_narrative_binding():
    st = statement(E)
    assert check_narrative("Your salary rises by 3,900 (3.8%) to 107,900 from 1 April.", st) == []
    f = check_narrative("A rise of 4,000, guaranteed again next year.", st)
    assert any(x.startswith("NUM") for x in f) and any(x.startswith("TONE") for x in f)

def _props(n_mgr, size, lenient=None):
    out = []
    for m in range(n_mgr):
        for i in range(size):
            top = (i % 10) < (7 if m == lenient else 3)
            out.append({"id": f"{m}-{i}", "manager": f"M{m}", "rating": 4 if top else 3, "proposed_pct": 4.0,
                        "guide_lo": 2.5 if not top else 3.5, "guide_hi": 5.5, "group": "FM"[i % 2]})
    return out

def test_calibration_flags_lenient_manager_only():
    c = calibration(_props(10, 30, lenient=4))
    assert [f["manager"] for f in c["flags"] if f["type"] == "DISTRIBUTION"] == ["M4"]

def test_calibration_small_team_and_offguideline():
    p = _props(3, 30) + [{"id": "s", "manager": "MS", "rating": 5, "proposed_pct": 9.0, "guide_lo": 4.5, "guide_hi": 7.0, "group": "F"}]
    c = calibration(p)
    assert {"SMALL_TEAM", "OFF_GUIDELINE"} <= {f["type"] for f in c["flags"]}

def _w(i, sex, cat, basic, var=D(0)):
    return {"id": i, "sex": sex, "category": cat, "hourly_basic": D(basic), "hourly_variable": D(var), "hourly_total": D(basic) + D(var)}

def test_art9_values():
    ws = [_w("m1", "M", "A", 20), _w("m2", "M", "A", 30), _w("f1", "F", "A", 18), _w("f2", "F", "A", 22)]
    r = art9_indicators(ws)
    assert r["a_mean_gap"] == D("20.00") and r["c_median_gap"] == D("20.00")
    assert r["f_quartiles_female_share"] == [1.0, 0.0, 1.0, 0.0]   # sorted 18F, 20M, 22F, 30M
    assert r["b_mean_variable_gap"] is None and r["e_share_receiving_variable"] == {"F": 0.0, "M": 0.0}

def test_reporting_cadence():
    assert reporting_due(300, 2027) == reporting_due(300, 2028) == "report"
    assert [y for y in range(2026, 2034) if reporting_due(200, y) == "report"] == [2027, 2030, 2033]
    assert [y for y in range(2026, 2035) if reporting_due(120, y) == "report"] == [2031, 2034]
    assert reporting_due(99, 2027).startswith("voluntary") and reporting_due(300, 2026) == "none"

def test_jpa_conditions_all_required():
    s = date(2027, 6, 7)
    assert jpa_status("A", D("4.99"), False, None, s, date(2028, 1, 1)) == "BELOW_THRESHOLD"
    assert jpa_status("A", D("-5.0"), False, None, s, date(2028, 1, 1)) == "JOINT_PAY_ASSESSMENT_REQUIRED"
    assert jpa_status("A", D("6"), True, None, s, date(2028, 1, 1)) == "JUSTIFIED_RECORDED"
    assert jpa_status("A", D("6"), False, date(2027, 12, 7), s, date(2028, 1, 1)) == "REMEDIED_IN_WINDOW"
    assert jpa_status("A", D("6"), False, date(2027, 12, 8), s, date(2028, 1, 1)) == "JOINT_PAY_ASSESSMENT_REQUIRED"
    assert jpa_status("A", D("6"), False, None, s, date(2027, 12, 7)).startswith("REMEDY_WINDOW_OPEN")
    assert jpa_status("A", None, False, None, s, date(2028, 1, 1)) == "NO_COMPARISON"

def test_add_months_end_of_month():
    assert add_months(date(2027, 8, 31), 6) == date(2028, 2, 29)
    assert add_months(date(2027, 6, 7), 6) == date(2027, 12, 7)

def test_suppress_small_cells():
    s = suppress({"A": {"n_m": 4, "n_f": 30}, "B": {"n_m": 5, "n_f": 5}})
    assert s["A"]["restricted"] and not s["B"]["restricted"]

def test_lti_units_and_vesting():
    u = lti_units(D(900000), D("48.20"), {"PSU": D("0.6"), "RSU": D("0.4")})
    assert u == {"PSU": 11203, "RSU": 7468}
    v = vesting(7468, date(2028, 3, 1), "ratable3")
    assert sum(n for _, n in v) == 7468 and v[-1] == (date(2031, 3, 1), 2490)
    with pytest.raises(ValueError): lti_units(D(1), D(1), {"PSU": D("0.5")})

def test_rtsr_rank_and_schedule():
    assert percentile_rank(5, [1, 2, 3, 4, 6, 7, 8, 9]) == 50.0
    assert percentile_rank(5, [1, 2, 3, 4, 6, 7, 8, 9, 10]) == 44.44   # 4 of 9 others below
    assert rtsr_vesting(24.9, False) == 0 and rtsr_vesting(25, False) == 50 and rtsr_vesting(50, False) == 100
    assert rtsr_vesting(90, False) == 200 and rtsr_vesting(80, True) == 100

def test_benefit_eligibility_entry_dates():
    rule = {"version": "R", "classes": {"salaried"}, "min_hours": 30, "waiting_days": 30, "entry": "first_of_month_after"}
    ok = benefit_eligibility({"class": "salaried", "weekly_hours": 40, "hire_date": date(2028, 3, 3)}, rule, date(2028, 5, 1))
    assert ok["eligible"] and ok["entry_date"] == "2028-05-01"
    no = benefit_eligibility({"class": "hourly", "weekly_hours": 20, "hire_date": date(2028, 1, 1)}, rule, date(2028, 5, 1))
    assert not no["eligible"] and len(no["reasons"]) == 2

def test_life_event_window():
    assert life_event_window(date(2028, 6, 10), date(2028, 7, 10), 30)
    assert not life_event_window(date(2028, 6, 10), date(2028, 7, 11), 30)
    assert not life_event_window(date(2028, 6, 10), date(2028, 6, 9), 30)

def test_uk_auto_enrolment_categories():
    assert uk_ae(30, 67, D(28000))["category"].startswith("eligible")
    assert uk_ae(21, 67, D(28000))["category"].startswith("non-eligible")
    assert uk_ae(40, 67, D(6240))["category"].startswith("entitled")
    assert uk_ae(40, 67, D(60000))["qualifying_earnings"] == D(44030)
    assert uk_ae(80, 67, D(60000))["category"] == "outside duties"

def test_401k_limits_and_true_up():
    r = k401([D(420000) / 24] * 24, D(8), [(D(3), D(1)), (D(2), D("0.5"))])
    assert r["deferral"] == D("25500.00") and r["match_paid"] == D("12900.00") and r["true_up"] == D("2100.00")
    r2 = k401([D(4000)] * 24, D(6), [(D(3), D(1)), (D(2), D("0.5"))])
    assert r2["true_up"] == 0 and r2["match_paid"] == D("3840.00")

def test_provider_reconciliation_blocks():
    r = reconcile_provider({"a": D(1), "b": D(2)}, {"a": D(1), "b": D(2)})
    assert r["sign_off_allowed"]
    r = reconcile_provider({"a": D(1), "b": D(2)}, {"a": D("1.02"), "c": D(2)})
    assert r == {"missing": ["b"], "unexpected": ["c"], "mismatch": ["a"], "sign_off_allowed": False}
